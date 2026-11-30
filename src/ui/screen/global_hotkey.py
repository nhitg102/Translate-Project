"""Windows Ctrl+Shift+T global shortcut using RegisterHotKey (no keylogging)."""

import ctypes
import os
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication, QObject, Signal

WM_HOTKEY = 0x0312
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_NOREPEAT = 0x4000
HOTKEY_ID = 0x6A17


class _WindowsHotkeyFilter(QAbstractNativeEventFilter):
    def __init__(self, callback):
        super().__init__()
        self._callback = callback

    def nativeEventFilter(self, event_type, message):
        if bytes(event_type) not in (b"windows_dispatcher_MSG", b"windows_generic_MSG"):
            return False, 0
        try:
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == WM_HOTKEY and int(msg.wParam) == HOTKEY_ID:
                self._callback()
        except (TypeError, ValueError, OverflowError):
            pass
        return False, 0


class GlobalScreenHotkey(QObject):
    triggered = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._registered = False
        self._filter = None
        self._user32 = None
        self.error_message = ""

    def start(self):
        if self._registered:
            return True
        if os.name != "nt":
            self.error_message = "Phím tắt toàn hệ thống hiện chỉ hỗ trợ Windows."
            return False
        app = QCoreApplication.instance()
        if app is None:
            self.error_message = "Cần QApplication trước khi đăng ký phím tắt."
            return False
        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        register = self._user32.RegisterHotKey
        register.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_uint, ctypes.c_uint]
        register.restype = wintypes.BOOL
        self._filter = _WindowsHotkeyFilter(self.triggered.emit)
        app.installNativeEventFilter(self._filter)
        success = bool(register(None, HOTKEY_ID, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT, ord("T")))
        if not success:
            error_code = ctypes.get_last_error()
            app.removeNativeEventFilter(self._filter)
            self._filter = None
            self.error_message = (
                f"Không đăng ký được Ctrl+Shift+T (Windows error {error_code}). "
                "Có thể phím đã được ứng dụng khác sử dụng. "
                "Vẫn có thể dùng menu OCR → Quét vùng màn hình."
            )
            return False
        self._registered = True
        return True

    def stop(self):
        if self._registered and self._user32 is not None:
            unregister = self._user32.UnregisterHotKey
            unregister.argtypes = [wintypes.HWND, ctypes.c_int]
            unregister.restype = wintypes.BOOL
            unregister(None, HOTKEY_ID)
            self._registered = False
        app = QCoreApplication.instance()
        if app is not None and self._filter is not None:
            app.removeNativeEventFilter(self._filter)
        self._filter = None
