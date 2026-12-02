"""Hotkey validation tests: pure Python; PySide6/Windows not required."""
import unittest

from src.ui.screen.hotkey_parser import (
    MOD_ALT, MOD_CONTROL, MOD_NOREPEAT, MOD_SHIFT, MOD_WIN,
    parse_hotkey,
)


class TestHotkeyParser(unittest.TestCase):
    def test_ctrl_shift_letter(self):
        self.assertEqual(
            parse_hotkey("Ctrl+Shift+T"),
            (MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT, ord("T")),
        )

    def test_ctrl_alt_shift_letter(self):
        self.assertEqual(
            parse_hotkey("Ctrl+Alt+Shift+R"),
            (MOD_CONTROL | MOD_ALT | MOD_SHIFT | MOD_NOREPEAT, ord("R")),
        )

    def test_alt_function_key(self):
        self.assertEqual(
            parse_hotkey("Alt+F8"),
            (MOD_ALT | MOD_NOREPEAT, 0x77),
        )

    def test_ctrl_function_key(self):
        self.assertEqual(
            parse_hotkey("Ctrl+F12"),
            (MOD_CONTROL | MOD_NOREPEAT, 0x7B),
        )

    def test_number(self):
        self.assertEqual(
            parse_hotkey("Ctrl+Alt+2"),
            (MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, ord("2")),
        )

    def test_space(self):
        self.assertEqual(
            parse_hotkey("Ctrl+Space"),
            (MOD_CONTROL | MOD_NOREPEAT, 0x20),
        )

    def test_win_key(self):
        self.assertEqual(
            parse_hotkey("Meta+F9"),
            (MOD_WIN | MOD_NOREPEAT, 0x78),
        )

    def test_navigation(self):
        self.assertEqual(
            parse_hotkey("Ctrl+Alt+PgDown"),
            (MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, 0x22),
        )

    def test_modifier_order_and_case(self):
        self.assertEqual(parse_hotkey("shift+ctrl+t"), parse_hotkey("Ctrl+Shift+T"))

    def test_invalid(self):
        for combo in (
            "", "T", "Shift+T", "Ctrl+Shift", "Ctrl+Ctrl+T",
            "Ctrl+Foo", "Ctrl+F25", "Ctrl+K, Ctrl+C", "Ctrl+Alt+Delete",
        ):
            with self.subTest(combo=combo), self.assertRaises(ValueError):
                parse_hotkey(combo)


if __name__ == "__main__":
    unittest.main()
