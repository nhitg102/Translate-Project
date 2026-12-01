"""Dịch file DOCX/PDF có lớp văn bản/TXT bằng TranslationManager hiện có.

PDF -> DOCX: trích xuất văn bản có thể chọn, không tái tạo bố cục PDF.
DOCX -> DOCX: giữ paragraphs/tables/styles/images; định dạng *trong cùng đoạn*
có thể thay đổi vì dịch theo đoạn để đảm bảo nghĩa.
"""

from __future__ import annotations

import re
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

MAX_FILE_BYTES = 30 * 1024 * 1024
MAX_PDF_PAGES = 120
MAX_SOURCE_CHARS = 300_000
MAX_CHUNK_CHARS = 2800
SOURCE_SUFFIXES = frozenset({".txt", ".docx", ".pdf"})


@dataclass(frozen=True)
class DocumentTranslationResult:
    source_path: Path
    output_path: Path
    source_language: str
    target_language: str
    translated_blocks: int
    source_chars: int
    preview: str
    skipped_paragraphs: int = 0


def output_suffix(source_path: str | Path) -> str:
    suffix = Path(source_path).suffix.lower()
    if suffix == ".txt":
        return ".txt"
    if suffix in (".docx", ".pdf"):
        return ".docx"
    raise ValueError("Chỉ hỗ trợ .txt, .docx và PDF có thể chọn văn bản.")


def recommended_output(source_path: str | Path, target_language: str) -> Path:
    path = Path(source_path)
    return path.with_name(f"{path.stem}_{target_language}{output_suffix(path)}")


def _split_chunks(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Tách gần ranh giới câu/từ để mỗi API call ngắn hơn giới hạn 5000 ký tự."""
    remaining = text.strip()
    pieces: list[str] = []
    while remaining:
        if len(remaining) <= max_chars:
            pieces.append(remaining)
            break
        prefix = remaining[: max_chars + 1]
        # Chỉ cắt tại dấu tách từ; tránh chẻ giữa từ khi có thể.
        candidates = [m.end() for m in re.finditer(r"(?<=[.!?;:])\s+|\s+", prefix)]
        split_at = max((pos for pos in candidates if pos <= max_chars), default=max_chars)
        piece = remaining[:split_at].strip()
        if not piece:
            split_at = max_chars
            piece = remaining[:split_at]
        pieces.append(piece)
        remaining = remaining[split_at:].lstrip()
    return pieces


class DocumentTranslationService:
    """Không phụ thuộc Qt, không tạo Azure client mới; dùng manager được cấp."""

    def __init__(
        self,
        translation_manager,
        pdf_scan_ocr: Callable[[Path, int, str], str] | None = None,
    ):
        self.manager = translation_manager
        # Optional override for tests; production uses the existing OCR worker.
        self.pdf_scan_ocr = pdf_scan_ocr

    def translate_file(
        self,
        source_path: str | Path,
        output_path: str | Path,
        source_language: str,
        target_language: str,
        progress: Callable[[int], None] | None = None,
    ) -> DocumentTranslationResult:
        source = Path(source_path).expanduser().resolve()
        output = Path(output_path).expanduser().resolve()
        if not source.is_file():
            raise FileNotFoundError(f"Không tìm thấy file: {source}")
        suffix = output_suffix(source)
        if output.suffix.lower() != suffix:
            raise ValueError(f"File kết quả phải có đuôi {suffix}.")
        if output == source:
            raise ValueError("Không thể ghi đè file gốc. Hãy chọn tên file khác.")
        if source.stat().st_size > MAX_FILE_BYTES:
            raise ValueError("File vượt quá 30 MB, chưa hỗ trợ trong bản này.")
        if source_language not in ("en", "vi") or target_language not in ("en", "vi"):
            raise ValueError("Hiện chỉ hỗ trợ dịch Anh ↔ Việt.")
        if source_language == target_language:
            raise ValueError("Ngôn ngữ nguồn và đích phải khác nhau.")
        if output.exists():
            raise FileExistsError(f"File kết quả đã tồn tại: {output}")

        total_chars = 0
        count_blocks = 0
        previews = []
        skipped = 0

        def translate_block(text: str) -> str:
            nonlocal total_chars, count_blocks
            if not text.strip():
                return text
            total_chars += len(text)
            if total_chars > MAX_SOURCE_CHARS:
                raise ValueError("Tài liệu vượt quá 300.000 ký tự; hãy chia thành các file nhỏ.")
            pieces = _split_chunks(text)
            results = [
                str(self.manager.translate(
                    chunk,
                    source_language=source_language,
                    target_language=target_language,
                ))
                for chunk in pieces
            ]
            result = " ".join(results)
            count_blocks += 1
            if len(previews) < 3:
                previews.append(result[:200])
            if progress:
                progress(count_blocks)
            return result

        # Đọc và dịch trước; chỉ lưu kết quả nếu hoàn thành thành công.
        if source.suffix.lower() == ".txt":
            content = source.read_text(encoding="utf-8-sig")
            chunks = re.split(r"(\n\s*\n)", content)
            translated = [
                translate_block(part) if part.strip() else part
                for part in chunks
            ]
            out_text = "".join(translated)
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(out_text, encoding="utf-8-sig")

        elif source.suffix.lower() == ".docx":
            from docx import Document
            document = Document(str(source))
            seen_parts = set()

            def edit_paragraph(paragraph):
                nonlocal skipped
                # Không đụng tới hyperlink/field; giữ chúng nguyên để tránh
                # xóa link và làm hỏng các field tự động.
                if paragraph._p.xpath(".//w:hyperlink") or paragraph._p.xpath(".//w:fldChar"):
                    skipped += 1
                    return
                runs = [r for r in paragraph.runs if r.text]
                if not runs:
                    return
                # Bảo vệ ảnh nếu văn bản và drawing cùng thuộc một run.
                if any(r._r.xpath(".//w:drawing") for r in runs):
                    skipped += 1
                    return
                original = "".join(r.text for r in runs)
                if not original.strip():
                    return
                translated = translate_block(original)
                # Giữ dấu cách nằm đầu/cuối; giữ styling của run đầu.
                first = runs[0]
                first.text = translated
                for other in runs[1:]:
                    other.text = ""

            def walk_container(container):
                for paragraph in container.paragraphs:
                    edit_paragraph(paragraph)
                for table in container.tables:
                    for row in table.rows:
                        for cell in row.cells:
                            walk_container(cell)

            walk_container(document)
            for section in document.sections:
                for attr in ("header", "footer", "first_page_header",
                             "first_page_footer", "even_page_header",
                             "even_page_footer"):
                    part = getattr(section, attr)
                    if part.is_linked_to_previous:
                        continue
                    part_name = str(part.part.partname)
                    if part_name in seen_parts:
                        continue
                    seen_parts.add(part_name)
                    walk_container(part)
            if count_blocks == 0:
                raise ValueError("DOCX không có đoạn văn bản hỗ trợ dịch.")
            output.parent.mkdir(parents=True, exist_ok=True)
            document.save(str(output))

        elif source.suffix.lower() == ".pdf":
            from pypdf import PdfReader
            from docx import Document

            reader = PdfReader(str(source))
            if reader.is_encrypted:
                raise ValueError("PDF có mật khẩu, chưa được hỗ trợ.")
            if len(reader.pages) > MAX_PDF_PAGES:
                raise ValueError(f"PDF quá {MAX_PDF_PAGES} trang, hãy chia nhỏ.")

            output_doc = Document()
            any_text = False
            scan_page_count = 0

            # Lazy: only load PyMuPDF and OCR worker for pages without text.
            with ExitStack() as stack:
                render_doc = None
                ocr_session = None

                for index, page in enumerate(reader.pages):
                    extracted = page.extract_text() or ""

                    if not extracted.strip():
                        scan_page_count += 1
                        if self.pdf_scan_ocr is not None:
                            # Test adapter; avoids a real AI model.
                            extracted = self.pdf_scan_ocr(source, index, source_language)
                        else:
                            try:
                                import pymupdf
                            except ImportError as exc:
                                raise RuntimeError(
                                    "PDF scan cần PyMuPDF. Cài: "
                                    "python -m pip install -r requirements.txt"
                                ) from exc

                            if render_doc is None:
                                render_doc = stack.enter_context(pymupdf.open(str(source)))
                            if ocr_session is None:
                                from src.document.pdf_scan_ocr import PDFScanOCRSession
                                ocr_session = stack.enter_context(PDFScanOCRSession())
                            extracted = ocr_session.read_page(
                                render_doc[index], index, source_language
                            )

                    if index:
                        output_doc.add_page_break()
                    if not extracted.strip():
                        continue

                    any_text = True
                    # A PDF has no reliable paragraphs: keep blank-line separation.
                    paragraphs = re.split(r"\n\s*\n", extracted)
                    for paragraph in paragraphs:
                        original = re.sub(
                            r"(?<!\n)\n(?!\n)", " ", paragraph
                        ).strip()
                        if original:
                            output_doc.add_paragraph(translate_block(original))

            if not any_text:
                raise ValueError(
                    "PDF không có văn bản trích xuất được; "
                    "OCR không nhận diện được chữ trong các trang scan."
                )

            output.parent.mkdir(parents=True, exist_ok=True)
            output_doc.save(str(output))
        else:
            raise ValueError("Định dạng file không hỗ trợ.")

        return DocumentTranslationResult(
            source_path=source, output_path=output,
            source_language=source_language, target_language=target_language,
            translated_blocks=count_blocks,
            source_chars=total_chars,
            preview="\n".join(previews)[:500],
            skipped_paragraphs=skipped,
        )
