"""Hotkey -> gray selection -> OCR subprocess -> translation worker -> floating result.

Only the source language in the existing UI chooses OCR engine. No second
language selector and no Azure key in the OCR subprocess.
"""

import tempfile
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, QRect, Slot, Signal
from PySide6.QtWidgets import QApplication, QMessageBox

from src.storage.database import close_thread_connection
from src.ui.shared.ocr_model_manager import OCRModelManager
from src.ui.screen.region_overlay import ScreenRegionOverlay
from src.ui.screen.translation_popup import ScreenTranslationPopup



class ScreenTranslationController(QObject):
    translation_completed = Signal(str, str, str, str)

    def __init__(self, language_getter, task_manager, translation_manager, ocr_manager: OCRModelManager, parent=None):
        super().__init__(parent)
        self.language_getter = language_getter
        self.task_manager = task_manager
        self.translation_manager = translation_manager
        self.ocr_manager = ocr_manager
        self.ocr_manager.request_finished.connect(self._ocr_finished)
        self.popup = ScreenTranslationPopup()
        self._overlay = None
        self._ocr_busy = False
        self._request_pair = None
        self._source_text = ""
        self._translation_task_id = None
        self._temp_dir = tempfile.TemporaryDirectory(prefix="translate_screen_")
        self._shot_number = 0
        self._ocr_request_id = None
        self.task_manager.task_succeeded.connect(self._translation_success)
        self.task_manager.task_failed.connect(self._translation_failed)

    @Slot()
    def start_selection(self):
        if self._ocr_busy or self._translation_task_id is not None:
            self.popup.display("Đang xử lý", "Đợi lần quét hiện tại hoàn tất rồi thử lại.")
            return
        if self._overlay is not None:
            return
        direction = self.language_getter()
        if direction not in (("en", "vi"), ("vi", "en")):
            QMessageBox.warning(None, "Ngôn ngữ", "Hiện chỉ hỗ trợ Anh ↔ Việt.")
            return
        self.popup.hide()
        # Nhuong mot vong ve cho cua so ket qua bien mat truoc khi chup man hinh.
        QTimer.singleShot(130, self._begin_overlay)

    def _begin_overlay(self):
        if self._overlay is not None or self._ocr_busy:
            return
        overlay = ScreenRegionOverlay()
        self._overlay = overlay
        overlay.selected.connect(self._selected)
        overlay.cancelled.connect(self._cancelled)
        try:
            overlay.begin()
        except Exception as exc:
            self._overlay = None
            overlay.deleteLater()
            QMessageBox.warning(None, "Không chụp được màn hình", str(exc))

    @Slot()
    def _cancelled(self):
        self._overlay = None

    @Slot(object, QRect)
    def _selected(self, pixmap, selected_rect):
        self._overlay = None
        self._shot_number += 1
        image_path = Path(self._temp_dir.name) / f"screen_{self._shot_number}.png"
        if not pixmap.save(str(image_path), "PNG"):
            QMessageBox.warning(None, "Lỗi chụp ảnh", "Không lưu được ảnh vùng chọn.")
            return
        source, target = self.language_getter()
        self._request_pair = (source, target)
        self._source_text = ""
        self._ocr_busy = True
        self.popup.display("Đang OCR", "Đang nhận diện vùng đã chọn...", selected_rect)
        self._ocr_request_id = self.ocr_manager.recognize(image_path, source)

    @Slot(int, object)
    def _ocr_finished(self, request_id, result):
        if not self._ocr_busy or request_id != self._ocr_request_id:
            return
        self._ocr_request_id = None
        self._ocr_busy = False
        if self._request_pair != self.language_getter():
            self.popup.display(
                "Đã đổi ngôn ngữ",
                "Hãy sử dụng phím tắt để quét lại."
            )
            return
        if not isinstance(result, dict) or not result.get("ok"):
            error = result.get("error", "Lỗi OCR không xác định") if isinstance(result, dict) else "Dữ liệu OCR không hợp lệ"
            self.popup.display("OCR thất bại", error)
            return
        text = str(result.get("text", "")).strip()
        if not text:
            self.popup.display("Không tìm thấy chữ", "Thử chọn vùng lớn hơn hoặc ảnh rõ hơn.")
            return
        print(f"[OCR-PERF] screen "
              f"{'CACHE' if result.get('cached') else 'COMPUTE'} "
              f"{float(result.get('elapsed_ms', 0)):.0f} ms | "
              f"PID {result.get('worker_pid')}", flush=True)
        self._source_text = text
        self.popup.display("Đang dịch", "Vui lòng chờ...")
        self._start_translation()

    def _start_translation(self):
        source, target = self._request_pair
        text = self._source_text

        def task():
            try:
                return self.translation_manager.translate(
                    text, source_language=source, target_language=target
                )
            finally:
                close_thread_connection()

        try:
            self._translation_task_id = self.task_manager.start_task(task)
        except Exception as exc:
            self.popup.display("Không bắt đầu được dịch", str(exc))

    def _translation_success(self, task_id, translated_text):
        if task_id != self._translation_task_id:
            return
        self._translation_task_id = None
        if self._request_pair != self.language_getter():
            self.popup.display(
                "Đã đổi ngôn ngữ",
                "Hãy sử dụng phím tắt để quét lại."
            )
            return
        translated_text = str(translated_text)
        source, target = self._request_pair
        self.popup.display(
            f"Bản dịch {source.upper()} → {target.upper()}",
            translated_text, copyable=True
        )
        # Signal hien co duoc HistoryUIController lang nghe de luu History.
        self.translation_completed.emit(self._source_text, translated_text, source, target)

    def _translation_failed(self, task_id, error):
        if task_id != self._translation_task_id:
            return
        self._translation_task_id = None
        self.popup.display("Dịch thất bại", str(error))

    def close(self):
        self.popup.close()
        if self._overlay is not None:
            self._overlay.close()
            self._overlay = None
        # Worker owned by MainWindow's shared OCRModelManager.
        self._ocr_request_id = None
        self._temp_dir.cleanup()
