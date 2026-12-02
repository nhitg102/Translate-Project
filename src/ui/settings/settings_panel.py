from typing import TypeVar

from PySide6.QtCore import QPoint
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QWidget,
    QToolButton,
    QPushButton,
    QComboBox,
    QKeySequenceEdit,
    QMessageBox
)

from ..screen.global_hotkey import (
    GlobalScreenHotkey,
    DEFAULT_HOTKEY
)
from ..shared.ui_loader import load_ui
from .settings_store import SettingsStore

# Feature Flags
DEFAULT_LANGUAGE_ENABLED = True
ALLOW_BACKGROUND_ENABLED = False
HOTKEY_ENABLED = True

WidgetType = TypeVar("WidgetType", bound=QWidget)

class SettingsPanel:
    def __init__(
        self,
        parent: QWidget,
        anchor: QToolButton,
        store: SettingsStore,
        hotkey: GlobalScreenHotkey
    ):
        # 1. Nạp giao diện và lưu thành phần hỗ trợ
        self.widget = load_ui("settings_panel.ui", parent)
        self.parent = parent
        self.anchor = anchor
        self.store = store
        self.hotkey = hotkey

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

        self.hotkey_edit.setMaximumSequenceLength(1)

        self.hotkey_edit.setKeySequence(
            QKeySequence(DEFAULT_HOTKEY)
        )

        self.hotkey_edit.setToolTip(
            "Bấm vào ô rồi giữ Ctrl/Alt/Shift + phím muốn chọn. "
            "Ví dụ Ctrl+Shift+T, Ctrl+Alt+S, Alt+F8. "
            "Mỗi lần chỉ lưu một tổ hợp."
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

        if HOTKEY_ENABLED:
            self.hotkey_edit.setKeySequence(
                QKeySequence(self.store.get_hotkey())
            )

    def reset(self) -> None:
        # Chỉ khôi phục lựa chọn trên giao diện
        if DEFAULT_LANGUAGE_ENABLED:
            self.language_combo.setCurrentIndex(0)

        if HOTKEY_ENABLED:
            self.hotkey_edit.setKeySequence(
                QKeySequence(DEFAULT_HOTKEY)
            )

    def save(self) -> None:
        # 1. Kiểm tra và đăng ký Hotkey
        if HOTKEY_ENABLED:
            shortcut = self.hotkey_edit.keySequence().toString(
                QKeySequence.SequenceFormat.PortableText
            )

            if not self.hotkey.start(shortcut):
                QMessageBox.warning(
                    self.widget,
                    "Hotkey",
                    self.hotkey.error_message
                )
                return

            self.store.set_hotkey(shortcut)

        # 2. Lưu ngôn ngữ mặc định
        if DEFAULT_LANGUAGE_ENABLED:
            language = (
                "en"
                if self.language_combo.currentIndex() == 0
                else "vi"
            )

            self.store.set_default_language(language)

        # 3. Đóng Settings khi thành công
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

        # Nhả phím tắt đang hoạt động: nếu không Windows có thể bắt
        # Ctrl+Shift+T trước khi QKeySequenceEdit kịp ghi nhận.
        if HOTKEY_ENABLED:
            self.hotkey.stop()

        self.widget.show()
        self.widget.adjustSize()

        self.reposition()

    def close(self) -> None:
        self.widget.hide()

        # Cancel/đóng Settings phải khôi phục hotkey đã lưu.
        # Sau Save thành công, hotkey mới đã được đăng ký rồi.
        if HOTKEY_ENABLED and not self.hotkey.is_registered:
            saved = self.store.get_hotkey()
            if not self.hotkey.start(saved):
                QMessageBox.warning(
                    self.parent,
                    "Không thể khôi phục hotkey",
                    self.hotkey.error_message,
                )

    def toggle(self) -> None:
        if self.widget.isVisible():
            self.close()
        else:
            self.open()
