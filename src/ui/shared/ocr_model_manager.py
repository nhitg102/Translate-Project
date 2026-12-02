"""Shared, asynchronous OCR model manager for Image and Screen UIs.

One long-lived worker per language. Both workers preload at app start; the UI
never blocks waiting for models. Requests are queued until each model is ready.
PDF scan continues using its existing per-document worker (separate lifecycle).
"""
from __future__ import annotations

from collections import deque
from itertools import count
import json
from pathlib import Path
import sys

from PySide6.QtCore import QObject, QProcess, QTimer, Signal


ROOT = Path(__file__).resolve().parents[3]
PREFIX = "__OCR_RESULT__"


class OCRModelManager(QObject):
    # request id -> parsed JSON result; warmup responses are status-only
    request_finished = Signal(int, object)
    # language -> one of: starting, warming, ready, error, stopped
    status_changed = Signal(str, str)

    def __init__(self, parent=None, *, interpreters=None):
        super().__init__(parent)
        self._interpreters = interpreters or {
            "en": Path(sys.executable),
            "vi": ROOT / ".venv-vietocr" / "Scripts" / "python.exe",
        }
        self._processes: dict[str, QProcess] = {}
        self._states = {"en": "stopped", "vi": "stopped"}
        self._queued = {"en": deque(), "vi": deque()}
        self._active = {"en": None, "vi": None}
        self._ids = count(1)
        self._closed = False
        self._preload_started = False

    def status(self, language: str) -> str:
        return self._states.get(language, "unsupported")

    def preload(self, first_language: str = "en") -> None:
        """Start after MainWindow.show(): prioritize current source then the other."""
        if self._closed or self._preload_started:
            return
        self._preload_started = True
        first = first_language if first_language in self._states else "en"
        second = "vi" if first == "en" else "en"
        self._ensure_started(first)
        # Stagger process startup to reduce initial CPU spikes without blocking.
        QTimer.singleShot(500, lambda: self._ensure_started(second))

    def recognize(self, image_path: str | Path, language: str) -> int:
        request_id = next(self._ids)
        if self._closed:
            self._emit_error_later(request_id, "OCR manager đã đóng.")
            return request_id
        if language not in self._states:
            self._emit_error_later(request_id, f"Ngôn ngữ OCR không hỗ trợ: {language}")
            return request_id
        path = Path(image_path)
        if not path.is_file():
            self._emit_error_later(request_id, f"Không tìm thấy ảnh: {path}")
            return request_id
        self._queued[language].append((request_id, str(path)))
        self._ensure_started(language)
        self._send_next(language)
        return request_id

    def _emit_error_later(self, request_id: int, message: str) -> None:
        # Crucial: controller sets self._ocr_request_id after recognize() returns.
        QTimer.singleShot(0, lambda: self.request_finished.emit(
            request_id, {"ok": False, "error": message}
        ))

    def _set_state(self, language: str, state: str) -> None:
        if self._states[language] != state:
            self._states[language] = state
            self.status_changed.emit(language, state)
            print(f"[OCR-MODEL] {language}: {state}", flush=True)

    def _ensure_started(self, language: str) -> None:
        if self._closed or language not in self._states:
            return
        if self._states[language] in ("ready", "starting", "warming"):
            return

        interpreter = Path(self._interpreters[language])
        if not interpreter.is_file():
            self._fail(language, f"Không tìm thấy Python OCR: {interpreter}")
            return

        proc = self._processes.get(language)
        if proc is None:
            proc = QProcess(self)
            proc.setWorkingDirectory(str(ROOT))
            proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
            proc.started.connect(lambda lang=language: self._on_started(lang))
            proc.readyReadStandardOutput.connect(lambda lang=language: self._read_output(lang))
            proc.errorOccurred.connect(
                lambda _error, lang=language: self._on_error(lang)
            )
            proc.finished.connect(
                lambda _code, _status, lang=language: self._on_finished(lang)
            )
            self._processes[language] = proc

        if proc.state() != QProcess.ProcessState.NotRunning:
            return
        self._set_state(language, "starting")
        proc.start(str(interpreter), ["-X", "utf8", "-u", "-m", "src.services.vietocr_worker"])

    def _on_started(self, language: str) -> None:
        if self._closed:
            return
        self._set_state(language, "warming")
        command = json.dumps({"command": "warmup", "source_language": language}) + "\n"
        self._processes[language].write(command.encode("utf-8"))

    def _read_output(self, language: str) -> None:
        proc = self._processes[language]
        while proc.canReadLine():
            line = bytes(proc.readLine()).decode("utf-8", errors="replace").strip()
            if not line.startswith(PREFIX):
                # Keep the worker's import/model errors observable in the terminal.
                if line:
                    print(f"[OCR-WORKER:{language}] {line[:400]}", flush=True)
                continue
            try:
                result = json.loads(line[len(PREFIX):])
            except (ValueError, TypeError) as exc:
                self._fail(language, f"OCR worker trả JSON không hợp lệ: {exc}")
                continue
            if not isinstance(result, dict):
                self._fail(language, "OCR worker trả dữ liệu không hợp lệ")
                continue

            if result.get("warmup") is True:
                if result.get("ok"):
                    self._set_state(language, "ready")
                    print(
                        f"[OCR-WARMUP] {language}: {result.get('elapsed_ms', 0):.0f} ms"
                        f" | PID {result.get('worker_pid')}", flush=True
                    )
                    self._send_next(language)
                else:
                    self._fail(language, str(result.get("error", "Không thể nạp model")))
                continue

            active = self._active[language]
            if active is None:
                continue  # e.g. response after a cancelled/failed command
            self._active[language] = None
            request_id, _path = active
            # Matching response id protects against stale worker outputs.
            received_id = result.get("request_id", request_id)
            if received_id != request_id:
                self.request_finished.emit(request_id, {
                    "ok": False, "error": "Mã yêu cầu OCR không khớp"
                })
            else:
                self.request_finished.emit(request_id, result)
            self._send_next(language)

    def _send_next(self, language: str) -> None:
        if self._closed or self._states[language] != "ready" or self._active[language] is not None:
            return
        if not self._queued[language]:
            return
        active = self._queued[language].popleft()
        self._active[language] = active
        request_id, path = active
        message = json.dumps({
            "command": "recognize", "source_language": language,
            "image_path": path, "request_id": request_id,
        }, ensure_ascii=False) + "\n"
        proc = self._processes[language]
        if proc.write(message.encode("utf-8")) == -1:
            self._fail(language, "Không gửi được yêu cầu đến OCR worker")

    def _fail(self, language: str, message: str) -> None:
        self._set_state(language, "error")
        print(f"[OCR-ERROR] {language}: {message}", flush=True)
        active = self._active[language]
        self._active[language] = None
        pending = list(self._queued[language])
        self._queued[language].clear()
        if active is not None:
            self._emit_error_later(active[0], message)
        for request_id, _path in pending:
            self._emit_error_later(request_id, message)
        proc = self._processes.get(language)
        # Invalid worker output should not leave a running unusable process.
        if proc is not None and proc.state() != QProcess.ProcessState.NotRunning:
            proc.kill()

    def _on_error(self, language: str) -> None:
        if not self._closed:
            self._fail(language, self._processes[language].errorString())

    def _on_finished(self, language: str) -> None:
        if self._closed:
            return
        if self._states[language] != "error":
            self._fail(language, "Tiến trình OCR đã dừng bất ngờ")
        elif self._queued[language]:
            # A new request may have arrived while an erroneous process was exiting.
            QTimer.singleShot(0, lambda: self._ensure_started(language))

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        for language, proc in self._processes.items():
            if proc.state() != QProcess.ProcessState.NotRunning:
                proc.terminate()
                if not proc.waitForFinished(250):
                    proc.kill()
                    proc.waitForFinished(750)
            self._set_state(language, "stopped")
        self._processes.clear()
        for queue in self._queued.values():
            queue.clear()
        self._active = {"en": None, "vi": None}
