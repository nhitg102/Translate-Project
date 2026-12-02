from PySide6.QtCore import QSettings
from ..screen.global_hotkey import DEFAULT_HOTKEY

class SettingsStore:
    DEFAULT_LANGUAGE = "en"

    def __init__(self):
        self.settings = QSettings("TNT", "TNT Translate")

    def get_default_language(self) -> str:
        language = self.settings.value(
            "translation/default_language",
            self.DEFAULT_LANGUAGE,
            type=str
        )

        if language in ("en", "vi"):
            return language

        return self.DEFAULT_LANGUAGE

    def set_default_language(self, language: str) -> None:
        if language not in ("en", "vi"):
            raise ValueError("Ngôn ngữ không hợp lệ")

        self.settings.setValue(
            "translation/default_language",
            language
        )
        self.settings.sync()

    def get_hotkey(self) -> str:
        shortcut = self.settings.value(
            "screen/hotkey",
            DEFAULT_HOTKEY,
            type=str
        )

        if isinstance(shortcut, str) and shortcut:
            return shortcut

        return DEFAULT_HOTKEY

    def set_hotkey(self, shortcut: str) -> None:
        self.settings.setValue(
            "screen/hotkey",
            shortcut
        )
        self.settings.sync()
