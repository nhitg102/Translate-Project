"""Quản lý chọn tệp và thông tin tài liệu; chưa tích hợp Backend dịch."""

from pathlib import Path
from typing import TypeVar

from PySide6.QtCore import QObject, Qt, Slot
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QLabel, QMessageBox,
    QPushButton, QStackedWidget, QWidget,
)

from .translation.translation_panel import TranslationPanel

WidgetType = TypeVar("WidgetType", bound=QWidget)

class DocumentTranslationController(QObject):
    def __init__(self, panel: TranslationPanel, parent=None):
        super().__init__(parent)
        self.widget = panel.widget

        # 1. Tìm widget có sẵn trong translation_panel.ui.
        self.file_stack = self._find(QStackedWidget, "documentFileStack")
        self.file_label = self._find(QLabel, "documentFileLabel")
        self.size_label = self._find(QLabel, "documentSizeLabel")
        self.choose_button = self._find(QPushButton, "documentChooseButton")
        self.change_button = self._find(QPushButton, "documentChangeButton")
        self.clear_button = self._find(QPushButton, "documentClearButton")
        self.translate_button = self._find(QPushButton, "documentTranslateButton")
        self.result_label = self._find(QLabel, "documentResultLabel")
        self.result_size_label = self._find(QLabel, "documentResultSizeLabel")
        self.status_label = self._find(QLabel, "documentStatusLabel")
        self.save_button = self._find(QPushButton, "documentSaveButton")

        # Tên tệp là văn bản thuần, không phải HTML.
        self.file_label.setTextFormat(Qt.TextFormat.PlainText)

        # 2. Trạng thái của mode Document.
        self.document_path: Path | None = None
        self._last_document_dir = Path.home() / "Documents"
        if not self._last_document_dir.is_dir():
            self._last_document_dir = Path.home()

        # 3. Kết nối các thao tác độc lập với Backend.
        self.choose_button.clicked.connect(self.choose_document)
        self.change_button.clicked.connect(self.choose_document)
        self.clear_button.clicked.connect(self.clear_document)
        self.clear_document()

    def _find(self, widget_type: type[WidgetType], name: str) -> WidgetType:
        widget = self.widget.findChild(widget_type, name)
        if widget is None:
            raise RuntimeError(f"Thiếu widget Document: {name}")
        return widget

    @staticmethod
    def _format_size(size: int) -> str:
        amount = float(size)
        for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
            if amount < 1024 or unit == "TiB":
                return f"{size} B" if unit == "B" else f"{amount:.1f} {unit}"
            amount /= 1024
        raise ValueError("Dung lượng không hợp lệ")

    def _update_buttons(self) -> None:
        has_document = self.document_path is not None
        self.choose_button.setEnabled(True)
        self.change_button.setEnabled(has_document)
        self.clear_button.setEnabled(has_document)

        # Chưa có interface dịch tài liệu. Không giả lập kết quả.
        self.translate_button.setEnabled(False)
        self.save_button.setEnabled(False)
        self.translate_button.setToolTip("Chức năng dịch tài liệu chưa khả dụng.")
        self.save_button.setToolTip("Chưa có tài liệu đã dịch để lưu.")

    def _reset_output(self) -> None:
        self.result_label.setText("Chưa có kết quả")
        self.result_size_label.clear()
        self.status_label.setText("Chức năng dịch tài liệu chưa khả dụng.")

    @Slot()
    def choose_document(self) -> None:
        # Chưa giới hạn phần mở rộng khi Backend chưa xác nhận định dạng.
        picker = QFileDialog(
            self.widget,
            "Chọn tài liệu cần dịch",
            str(self._last_document_dir),
            "Tất cả tệp (*)",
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
        try:
            if not path.is_file():
                raise OSError("Tệp đã chọn không tồn tại hoặc không phải tệp.")
            size = path.stat().st_size
        except OSError as error:
            QMessageBox.warning(self.widget, "Không thể chọn tệp", str(error))
            return

        self.document_path = path
        self._last_document_dir = path.parent
        self.file_label.setText(path.name)
        self.size_label.setText(self._format_size(size))
        self.file_stack.setCurrentIndex(1)
        self._reset_output()
        self._update_buttons()

    @Slot()
    def clear_document(self) -> None:
        # Chỉ bỏ lựa chọn khỏi UI, tuyệt đối không xóa tệp trên ổ đĩa.
        self.document_path = None
        self.file_label.setText("Chưa chọn tệp")
        self.size_label.clear()
        self.file_stack.setCurrentIndex(0)
        self._reset_output()
        self._update_buttons()
