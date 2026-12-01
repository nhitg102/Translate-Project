from typing import TypeVar

from PySide6.QtCore import QPoint
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QWidget,
    QToolButton,
    QPushButton,
    QComboBox,
    QKeySequenceEdit
)

from ..shared.ui_loader import load_ui
from .settings_store import SettingsStore

# Feature Flags
DEFAULT_LANGUAGE_ENABLED = True
ALLOW_BACKGROUND_ENABLED = False
HOTKEY_ENABLED = False

WidgetType = TypeVar("WidgetType", bound=QWidget)

class SettingsPanel:
    def __init__(
        self,
        parent: QWidget,
        anchor: QToolButton,
        store: SettingsStore
    ):
        # 1. Nạp giao diện và lưu thành phần hỗ trợ
        self.widget = load_ui("settings_panel.ui", parent)
        self.parent = parent
        self.anchor = anchor
        self.store = store

        # Đảm bảo panel che nội dung phía sau
        self.widget.setAutoFillBackground(True)

        # 2. Tìm các dòng cài đặt
        self.default_language_row = self._find(
            QWidget, "defaultLanguageRow"
        )
        self.allow_background_row = self._find(
            QWidget, "allowBackgroundRow"
        )
        self.hotkey_row = self._find(
            QWidget, "hotkeyRow"
        )

        # 3. Tìm các widget điều khiển
        self.language_combo = self._find(
            QComboBox, "defaultLanguageComboBox"
        )
        self.background_combo = self._find(
            QComboBox, "allowBackgroundComboBox"
        )
        self.hotkey_edit = self._find(
            QKeySequenceEdit, "hotkeyEdit"
        )

        self.close_button = self._find(
            QToolButton, "closeSettingsButton"
        )
        self.reset_button = self._find(
            QPushButton, "resetButton"
        )
        self.cancel_button = self._find(
            QPushButton, "cancelButton"
        )
        self.save_button = self._find(
            QPushButton, "saveButton"
        )

        # 4. Áp dụng Feature Flags
        self.default_language_row.setVisible(
            DEFAULT_LANGUAGE_ENABLED
        )
        self.allow_background_row.setVisible(
            ALLOW_BACKGROUND_ENABLED
        )
        self.hotkey_row.setVisible(
            HOTKEY_ENABLED
        )

        self.hotkey_edit.setKeySequence(
            QKeySequence("Ctrl+Shift+T")
        )

        # 5. Kết nối sự kiện
        self.close_button.clicked.connect(self.close)
        self.cancel_button.clicked.connect(self.close)
        self.reset_button.clicked.connect(self.reset)
        self.save_button.clicked.connect(self.save)

        # 6. Trạng thái ban đầu
        self.widget.hide()

    def _find(
        self,
        widget_type: type[WidgetType],
        name: str
    ) -> WidgetType:
        widget = self.widget.findChild(widget_type, name)

        if widget is None:
            raise RuntimeError(
                f"Thiếu widget trong settings_panel.ui: {name}"
            )

        return widget

    def load_settings(self) -> None:
        language = self.store.get_default_language()

        self.language_combo.setCurrentIndex(
            0 if language == "en" else 1
        )

    def reset(self) -> None:
        # Chỉ khôi phục giá trị trên giao diện
        # Chưa lưu cho đến khi nhấn Save
        if DEFAULT_LANGUAGE_ENABLED:
            self.language_combo.setCurrentIndex(0)

    def save(self) -> None:
        if DEFAULT_LANGUAGE_ENABLED:
            language = (
                "en"
                if self.language_combo.currentIndex() == 0
                else "vi"
            )

            self.store.set_default_language(language)

        self.close()

    def reposition(self) -> None:
        if not self.widget.isVisible():
            return

        # Căn mép phải panel theo nút Settings
        position = self.anchor.mapTo(
            self.parent,
            QPoint(
                self.anchor.width(),
                self.anchor.height() + 8
            )
        )

        x = position.x() - self.widget.width()
        y = position.y()

        # Giữ panel trong vùng cửa sổ chính
        x = max(
            8,
            min(
                x,
                self.parent.width() - self.widget.width() - 8
            )
        )

        self.widget.move(x, y)
        self.widget.raise_()

    def open(self) -> None:
        self.load_settings()

        self.widget.show()
        self.widget.adjustSize()

        self.reposition()

    def close(self) -> None:
        self.widget.hide()

    def toggle(self) -> None:
        if self.widget.isVisible():
            self.close()
        else:
            self.open()
