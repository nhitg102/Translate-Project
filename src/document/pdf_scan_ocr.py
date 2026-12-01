"""OCR pages of scanned PDFs using the existing VietOCR/RapidOCR worker.

Runs in a single separate .venv-vietocr Python process for the entire document.
This keeps PyTorch out of the PySide6 environment and reuses the loaded OCR model.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

PREFIX = "__OCR_RESULT__"
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class PDFScanOCRSession:
    def __init__(self, python_path: str | Path | None = None, dpi: int = 190):
        self.python_path = Path(python_path) if python_path else (
            PROJECT_ROOT / ".venv-vietocr" / "Scripts" / "python.exe"
        )
        if not 72 <= dpi <= 300:
            raise ValueError("PDF scan DPI phải từ 72 đến 300.")
        self.dpi = dpi
        self.proc = None
        self.tmp = None

    def __enter__(self):
        if not self.python_path.is_file():
            raise RuntimeError(
                "Thiếu môi trường OCR .venv-vietocr. "
                f"Không tìm thấy: {self.python_path}"
            )
        self.tmp = tempfile.TemporaryDirectory(prefix="translate_pdf_scan_")
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        self.proc = subprocess.Popen(
            [
                str(self.python_path),
                "-X", "utf8", "-u", "-m", "src.services.vietocr_worker",
            ],
            cwd=str(PROJECT_ROOT),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=flags,
        )
        return self

    def read_page(self, page, page_index: int, language: str) -> str:
        """Render a PyMuPDF page and obtain detected text from the OCR worker."""
        if self.proc is None or self.tmp is None:
            raise RuntimeError("OCR session chưa được mở.")
        if language not in ("en", "vi"):
            raise ValueError("Ngôn ngữ OCR chỉ hỗ trợ en hoặc vi.")

        image_path = Path(self.tmp.name) / f"page_{page_index + 1:03}.png"
        pix = page.get_pixmap(dpi=self.dpi, alpha=False)
        pix.save(str(image_path))
        del pix

        try:
            request = {"image_path": str(image_path), "source_language": language}
            if self.proc.poll() is not None:
                raise RuntimeError("Tiến trình OCR đã dừng.")
            assert self.proc.stdin is not None
            assert self.proc.stdout is not None
            self.proc.stdin.write(json.dumps(request, ensure_ascii=False) + "\n")
            self.proc.stdin.flush()

            logs = []
            for _ in range(500):
                line = self.proc.stdout.readline()
                if not line:
                    raise RuntimeError(
                        "Worker OCR dừng mà không trả về kết quả. "
                        + " | ".join(logs[-4:])
                    )
                line = line.strip()
                if not line.startswith(PREFIX):
                    if line:
                        logs.append(line[-500:])
                        logs = logs[-12:]
                    continue

                response = json.loads(line[len(PREFIX):])
                if not response.get("ok", False):
                    raise RuntimeError(
                        f"OCR trang {page_index + 1} lỗi: "
                        f"{response.get('error', 'Không rõ nguyên nhân')}"
                    )
                return str(response.get("text", "")).strip()

            raise RuntimeError("Worker OCR xuất quá nhiều log mà chưa có kết quả.")
        finally:
            image_path.unlink(missing_ok=True)

    def __exit__(self, *_):
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.terminate()
            try:
                self.proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
            if self.proc.stdout is not None:
                self.proc.stdout.close()
            if self.proc.stdin is not None:
                self.proc.stdin.close()
        if self.tmp is not None:
            self.tmp.cleanup()
