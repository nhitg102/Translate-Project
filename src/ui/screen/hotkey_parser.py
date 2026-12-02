"""Pure-Python validation of one Windows global hotkey chord.

Qt's QKeySequenceEdit emits portable text such as ``Ctrl+Alt+F8``.
RegisterHotKey accepts one chord, not multi-step shortcuts like Ctrl+K, Ctrl+C.
"""

from __future__ import annotations

import re

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

_MODIFIERS = {
    "CTRL": MOD_CONTROL,
    "CONTROL": MOD_CONTROL,
    "ALT": MOD_ALT,
    "SHIFT": MOD_SHIFT,
    "META": MOD_WIN,
    "WIN": MOD_WIN,
    "WINDOWS": MOD_WIN,
}

# Windows virtual-key values. Non-US keyboard punctuation can vary by layout,
# so keep the supported set focused on stable virtual keys.
_SPECIAL_KEYS = {
    "SPACE": 0x20,
    "TAB": 0x09,
    "RETURN": 0x0D,
    "ENTER": 0x0D,
    "BACKSPACE": 0x08,
    "DELETE": 0x2E,
    "DEL": 0x2E,
    "INSERT": 0x2D,
    "INS": 0x2D,
    "HOME": 0x24,
    "END": 0x23,
    "LEFT": 0x25,
    "UP": 0x26,
    "RIGHT": 0x27,
    "DOWN": 0x28,
    "PAGEUP": 0x21,
    "PGUP": 0x21,
    "PAGEDOWN": 0x22,
    "PGDOWN": 0x22,
    "ESC": 0x1B,
    "ESCAPE": 0x1B,
}

_ERROR = (
    "Phím tắt cần một tổ hợp, ví dụ Ctrl+Shift+T, Ctrl+Alt+S "
    "hoặc Alt+F8. Hỗ trợ chữ A-Z, số 0-9, F1-F24, Space, "
    "Tab, Enter và phím điều hướng. "
    "Không hỗ trợ chuỗi nhiều bước như Ctrl+K, Ctrl+C."
)


def parse_hotkey(shortcut: str) -> tuple[int, int]:
    """Convert a single Qt portable hotkey to (MOD flags, Windows VK)."""
    if not isinstance(shortcut, str) or not shortcut.strip():
        raise ValueError(_ERROR)

    # A comma denotes a multi-step QKeySequence in portable text (e.g.
    # Ctrl+K, Ctrl+C). RegisterHotKey cannot register that kind of sequence.
    if "," in shortcut:
        raise ValueError(_ERROR)

    parts = [p.strip().upper() for p in shortcut.split("+")]
    if len(parts) < 2 or any(not part for part in parts):
        raise ValueError(_ERROR)

    key_name = parts[-1]
    modifiers = parts[:-1]
    flags = MOD_NOREPEAT
    used = set()

    for modifier in modifiers:
        value = _MODIFIERS.get(modifier)
        if value is None or value in used:
            raise ValueError(_ERROR)
        used.add(value)
        flags |= value

    # Requiring Ctrl/Alt/Win (or Shift with an F key) avoids hijacking
    # ordinary typing, such as Shift+A in other applications.
    function_key = re.fullmatch(r"F([1-9]|1\d|2[0-4])", key_name)
    if len(key_name) == 1 and key_name in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
        vk = ord(key_name)
    elif function_key:
        vk = 0x70 + int(function_key.group(1)) - 1
    else:
        vk = _SPECIAL_KEYS.get(key_name)

    if vk is None:
        raise ValueError(_ERROR)
    if not used.intersection({MOD_CONTROL, MOD_ALT, MOD_WIN}):
        if not (function_key and MOD_SHIFT in used):
            raise ValueError(_ERROR)

    # Windows controls this Secure Attention Sequence; never register it.
    if (
        vk == _SPECIAL_KEYS["DELETE"]
        and MOD_CONTROL in used
        and MOD_ALT in used
    ):
        raise ValueError("Ctrl+Alt+Delete là tổ hợp hệ thống của Windows.")

    return flags, vk
