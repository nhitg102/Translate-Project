"""Điều phối dịch ảnh trong hai trang Image của TranslationPanel."""

from pathlib import Path
from typing import TypeVar

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, Slot, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QLabel, QMessageBox,
    QPlainTextEdit, QPushButton, QStackedWidget, QWidget,
)

from src.storage.database import close_thread_connection
from src.ui.shared.ocr_model_manager import OCRModelManager


ROOT = Path(__file__).resolve().parents[3]
WidgetType = TypeVar("WidgetType", bound=QWidget)


class ImageTranslationController(QObject):
    translation_completed = Signal(str, str, str, str)
    def __init__(self, panel, task_manager, translation_manager, ocr_manager: OCRModelManager, parent=None):
        super().__init__(parent)
        self.widget = panel.widget
        self.language_controller = panel.language_controller
        self.task_manager = task_manager
        self.translation_manager = translation_manager
        self.ocr_manager = ocr_manager
        self.ocr_manager.request_finished.connect(self._ocr_finished)

        # 1. Các widget được khai báo trong translation_panel.ui.
        self.preview_stack = self._find(QStackedWidget, "imagePreviewStack")
        self.preview = self._find(QLabel, "imagePreviewLabel")
        self.file_label = self._find(QLabel, "imageFileLabel")
        self.choose_button = self._find(QPushButton, "imageChooseButton")
        self.change_button = self._find(QPushButton, "imageChangeButton")
        self.clear_button = self._find(QPushButton, "imageClearButton")
        self.translate_button = self._find(QPushButton, "imageTranslateButton")
        self.result_text = self._find(QPlainTextEdit, "imageResultText")

        # 2. Trạng thái của riêng mode Image.
        self.image_path: Path | None = None
        self._original_pixmap = QPixmap()
        self._last_image_dir = Path.home() / "Pictures"
        if not self._last_image_dir.is_dir():
            self._last_image_dir = Path.home()
        self._ocr_busy = False
        self._task_id: int | None = None
        self._request_pair: tuple[str, str] | None = None
        self._stale = False
        self._ocr_source_text: str | None = None
        self._ocr_request_id: int | None = None
        self._closed = False

        # 4. Kết nối UI, ngôn ngữ và TaskManager dùng chung.
        self.choose_button.clicked.connect(self.choose_image)
        self.change_button.clicked.connect(self.choose_image)
        self.clear_button.clicked.connect(self.clear_image)
        self.translate_button.clicked.connect(self.start_translation)
        self.language_controller.direction_changed.connect(self._language_changed)
        self.task_manager.task_succeeded.connect(self._translation_success)
        self.task_manager.task_failed.connect(self._translation_failed)
        self.preview.installEventFilter(self)
        self.clear_image()
    def _find(self, widget_type: type[WidgetType], name: str) -> WidgetType:
        widget = self.widget.findChild(widget_type, name)
        if widget is None:
            raise RuntimeError(f"Thiếu widget Image: {name}")
        return widget

    @property
    def busy(self) -> bool:
        return self._ocr_busy or self._task_id is not None

    def _update_buttons(self) -> None:
        available = not self._closed and not self.busy
        has_image = self.image_path is not None
        self.choose_button.setEnabled(available)
        self.change_button.setEnabled(available and has_image)
        self.clear_button.setEnabled(available and has_image)
        self.translate_button.setEnabled(available and has_image)

    @Slot()
    def choose_image(self) -> None:
        if self._closed or self.busy:
            return
        picker = QFileDialog(
            self.widget,
            "Chọn ảnh cần dịch",
            str(self._last_image_dir),
            "Ảnh (*.png *.jpg *.jpeg *.bmp *.webp);;Tất cả tệp (*)",
        )
        picker.setOption(QFileDialog.Option.DontUseNativeDialog, True)
        picker.setFileMode(QFileDialog.FileMode.ExistingFile)
        picker.setAcceptMode(QFileDialog.AcceptMode.AcceptOpen)
        if picker.exec() != QDialog.DialogCode.Accepted:
            return
        selected = picker.selectedFiles()
        if not selected:
            return
        path = Path(selected[0])
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            QMessageBox.warning(self.widget, "Ảnh không hợp lệ", "Không thể mở ảnh đã chọn.")
            return

        self.image_path = path
        self._original_pixmap = pixmap
        self._last_image_dir = path.parent
        self.file_label.setText(path.name)
        self.file_label.setToolTip(str(path))
        self.preview_stack.setCurrentIndex(1)
        self.result_text.clear()
        self._update_buttons()
        self._fit_preview()
        QTimer.singleShot(0, self._fit_preview)

    @Slot()
    def clear_image(self) -> None:
        if self._closed or self.busy:
            return
        self.image_path = None
        self._original_pixmap = QPixmap()
        self.preview.clear()
        self.file_label.setText("Chưa chọn ảnh")
        self.file_label.setToolTip("")
        self.preview_stack.setCurrentIndex(0)
        self.result_text.clear()
        self._update_buttons()

    def eventFilter(self, watched, event):
        if watched is self.preview and event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self._fit_preview()
        return super().eventFilter(watched, event)

    def _fit_preview(self) -> None:
        if self._closed or self._original_pixmap.isNull():
            return
        size = self.preview.contentsRect().size()
        if size.width() <= 0 or size.height() <= 0:
            return
        self.preview.setPixmap(self._original_pixmap.scaled(
            size, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        ))

    @Slot(str, str)
    def _language_changed(self, _source, _target) -> None:
        # Không hủy worker giữa chừng; bỏ kết quả cũ kể cả khi đổi chiều rồi đổi lại.
        if self.busy:
            self._stale = True
        self.result_text.clear()
        if self.image_path is not None:
            self.result_text.setPlainText("Đã đổi chiều dịch. Hãy dịch lại ảnh.")

    @Slot()
    def start_translation(self) -> None:
        path = self.image_path
        if self._closed or self.busy or path is None:
            return
        if not path.is_file():
            self.result_text.setPlainText("Không tìm thấy ảnh. Hãy chọn lại ảnh.")
            return
        pair = self.language_controller.get_languages()
        if pair not in (("en", "vi"), ("vi", "en")):
            self.result_text.setPlainText("Chỉ hỗ trợ Anh ↔ Việt.")
            return
        self._request_pair = pair
        self._stale = False
        self._ocr_source_text = None
        self._ocr_busy = True
        self.result_text.setPlainText("Đang nhận diện ảnh (đợi model nếu chưa sẵn sàng)...")
        self._update_buttons()
        self._ocr_request_id = self.ocr_manager.recognize(path, pair[0])

    @Slot(int, object)
    def _ocr_finished(self, request_id: int, result: object) -> None:
        if self._closed or not self._ocr_busy or request_id != self._ocr_request_id:
            return
        self._ocr_request_id = None
        self._ocr_busy = False
        pair = self._request_pair
        if pair is None or not self._context_valid():
            self._finish("Đã đổi chiều dịch. Hãy dịch lại ảnh.")
            return
        if not isinstance(result, dict) or not result.get("ok"):
            error = result.get("error", "Lỗi OCR không xác định") if isinstance(result, dict) else "Dữ liệu OCR không hợp lệ"
            self._finish(f"OCR thất bại: {error}")
            return
        print(f"[OCR-PERF] {pair[0]} "
              f"{'CACHE' if result.get('cached') else 'COMPUTE'} "
              f"{float(result.get('elapsed_ms', 0)):.0f} ms | "
              f"PID {result.get('worker_pid')}", flush=True)
        text = result.get("text")
        if not isinstance(text, str) or not text.strip():
            self._finish("Không tìm thấy chữ trong ảnh.")
            return
        self._translate_text(text.strip(), pair)

    def _context_valid(self) -> bool:
        return (
            not self._stale
            and self._request_pair is not None
            and self._request_pair == self.language_controller.get_languages()
        )

    def _translate_text(self, text: str, pair: tuple[str, str]) -> None:
        self._ocr_source_text = text
        source, target = pair
        self.result_text.setPlainText("Đang dịch văn bản trong ảnh...")

        def task():
            try:
                return self.translation_manager.translate(
                    text, source_language=source, target_language=target,
                )
            finally:
                close_thread_connection()

        try:
            self._task_id = self.task_manager.start_task(task)
        except Exception as error:
            self._finish(f"Không thể bắt đầu dịch: {error}")
            return
        self._update_buttons()

    @Slot(int, object)
    def _translation_success(self, task_id, result) -> None:
        if self._closed or task_id != self._task_id:
            return
        if not self._context_valid():
            self._finish("Đã đổi chiều dịch. Hãy dịch lại ảnh.")
            return
        pair = self._request_pair
        original = self._ocr_source_text
        translated = str(result)
        self._finish(translated)
        if original and translated.strip() and pair is not None:
            self.translation_completed.emit(original, translated, pair[0], pair[1])

    @Slot(int, str)
    def _translation_failed(self, task_id, error) -> None:
        if self._closed or task_id != self._task_id:
            return
        if not self._context_valid():
            self._finish("Đã đổi chiều dịch. Hãy dịch lại ảnh.")
            return
        self._finish(f"Dịch thất bại: {error}")

    def _finish(self, message: str) -> None:
        self._ocr_busy = False
        self._task_id = None
        self._request_pair = None
        self._ocr_source_text = None
        self._ocr_request_id = None
        self._stale = False
        if not self._closed:
            self.result_text.setPlainText(message)
            self._update_buttons()

    @Slot()
    def close(self) -> None:
        # Manager chung được đóng một lần từ MainWindow.
        self._closed = True
        self._ocr_request_id = None
