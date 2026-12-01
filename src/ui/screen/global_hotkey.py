"""Configurable Windows global shortcut using RegisterHotKey (no keylogging)."""

import ctypes
import os
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication, QObject, Signal

WM_HOTKEY = 0x0312
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_NOREPEAT = 0x4000
HOTKEY_ID = 0x6A17
MOD_ALT = 0x0001
DEFAULT_HOTKEY = "Ctrl+Shift+T"

class _WindowsHotkeyFilter(QAbstractNativeEventFilter):
    def __init__(self, callback):
        super().__init__()
        self._callback = callback
        self.hotkey_id = HOTKEY_ID

    def nativeEventFilter(self, event_type, message):
        if bytes(event_type) not in (b"windows_dispatcher_MSG", b"windows_generic_MSG"):
            return False, 0
        try:
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == WM_HOTKEY and int(msg.wParam) == self.hotkey_id:
                self._callback()
        except (TypeError, ValueError, OverflowError):
            pass
        return False, 0

class GlobalScreenHotkey(QObject):
    triggered = Signal()
    shortcut_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._registered = False
        self._filter = None
        self._user32 = None
        self.error_message = ""
        self.shortcut = DEFAULT_HOTKEY
        self._active_id = HOTKEY_ID

    @staticmethod
    def _parse_shortcut(shortcut: str) -> tuple[int, int]:
        parts = shortcut.strip().upper().split("+")
        key = parts[-1]
        modifiers = parts[:-1]

        modifier_map = {
            "CTRL": MOD_CONTROL,
            "SHIFT": MOD_SHIFT,
            "ALT": MOD_ALT
        }

        if (
            len(key) != 1
            or key not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
            or not modifiers
            or len(set(modifiers)) != len(modifiers)
            or any(m not in modifier_map for m in modifiers)
            or not any(m in ("CTRL", "ALT") for m in modifiers)
        ):
            raise ValueError(
                "Hãy dùng Ctrl hoặc Alt kết hợp với "
                "một chữ cái hoặc chữ số. "
                "Có thể kết hợp thêm Shift."
            )

        flags = MOD_NOREPEAT

        for modifier in modifiers:
            flags |= modifier_map[modifier]

        return flags, ord(key)

    def start(self, shortcut: str | None = None) -> bool:
        shortcut = self.shortcut if shortcut is None else shortcut
        self.error_message = ""

        try:
            modifiers, key = self._parse_shortcut(shortcut)
        except ValueError as exc:
            self.error_message = str(exc)
            return False

        if self._registered:
            if (modifiers, key) == self._parse_shortcut(self.shortcut):
                return True

        if os.name != "nt":
            self.error_message = (
                "Phím tắt toàn hệ thống hiện chỉ hỗ trợ Windows."
            )
            return False

        app = QCoreApplication.instance()

        if app is None:
            self.error_message = (
                "Cần QApplication trước khi đăng ký phím tắt."
            )
            return False

        self._user32 = ctypes.WinDLL(
            "user32", use_last_error=True
        )

        register = self._user32.RegisterHotKey
        register.argtypes = [
            wintypes.HWND,
            ctypes.c_int,
            ctypes.c_uint,
            ctypes.c_uint
        ]
        register.restype = wintypes.BOOL

        unregister = self._user32.UnregisterHotKey
        unregister.argtypes = [
            wintypes.HWND,
            ctypes.c_int
        ]
        unregister.restype = wintypes.BOOL

        # Chọn ID khác nếu đã có phím tắt đang hoạt động
        new_id = HOTKEY_ID

        if self._registered:
            new_id = (
                HOTKEY_ID + 1
                if self._active_id == HOTKEY_ID
                else HOTKEY_ID
            )

        # Đăng ký phím mới trước khi hủy phím cũ
        success = bool(
            register(None, new_id, modifiers, key)
        )

        if not success:
            error_code = ctypes.get_last_error()

            self.error_message = (
                f"Không đăng ký được {shortcut} "
                f"(Windows error {error_code}). "
                "Có thể tổ hợp phím đang được sử dụng."
            )

            return False

        # Chỉ hủy phím cũ sau khi đăng ký mới thành công
        if self._registered:
            if not unregister(None, self._active_id):
                unregister(None, new_id)

                self.error_message = (
                    "Không thể hủy đăng ký phím tắt cũ."
                )
                return False

        # Khởi tạo Native Event Filter nếu chưa có
        if self._filter is None:
            self._filter = _WindowsHotkeyFilter(
                self.triggered.emit
            )
            self._filter.hotkey_id = new_id
            app.installNativeEventFilter(self._filter)
        else:
            self._filter.hotkey_id = new_id

        self._active_id = new_id
        self.shortcut = shortcut
        self._registered = True

        self.shortcut_changed.emit(self.shortcut)

        return True

    def stop(self):
        if self._registered and self._user32 is not None:
            unregister = self._user32.UnregisterHotKey
            unregister.argtypes = [wintypes.HWND, ctypes.c_int]
            unregister.restype = wintypes.BOOL
            unregister(None, self._active_id)
            self._registered = False
        app = QCoreApplication.instance()
        if app is not None and self._filter is not None:
            app.removeNativeEventFilter(self._filter)
        self._filter = None
