import unittest
from unittest.mock import Mock, patch

from src.core.translation_manager import TranslationManager
from src.core.exceptions import UnsupportedProviderError


class TestTranslatorInterface(unittest.TestCase):

    @patch("src.core.translation_manager.MicrosoftTranslator")
    def test_injected_translator_uses_cache(self, microsoft_class):
        cache = Mock()
        # Lần dịch đầu: miss cả hai lần kiểm tra.
        # Lần tiếp: cache hit.
        cache.get.side_effect = [None, None, "Xin chào"]
        remote = Mock()
        remote.translate.return_value = "Xin chào"

        manager = TranslationManager(
            provider="microsoft",
            cache_manager=cache,
            translator=remote,
        )

        self.assertEqual(manager.translate("Hello"), "Xin chào")
        self.assertEqual(manager.translate("Hello"), "Xin chào")
        remote.translate.assert_called_once_with(
            "Hello", source_language="en", target_language="vi"
        )
        cache.set.assert_called_once_with(
            source_text="Hello",
            translated_text="Xin chào",
            source_lang="en",
            target_lang="vi",
            provider="microsoft",
        )
        microsoft_class.assert_not_called()

    @patch("src.core.translation_manager.MicrosoftTranslator")
    def test_custom_provider_requires_translator(self, microsoft_class):
        with self.assertRaises(UnsupportedProviderError):
            TranslationManager(provider="remote", cache_manager=Mock())
        microsoft_class.assert_not_called()

    @patch("src.core.translation_manager.MicrosoftTranslator")
    def test_custom_provider_can_be_injected(self, microsoft_class):
        cache = Mock()
        cache.get.return_value = None
        remote = Mock()
        remote.translate.return_value = "Xin chào"
        manager = TranslationManager(
            provider="remote",
            cache_manager=cache,
            translator=remote,
        )
        self.assertEqual(manager.translate("Hello"), "Xin chào")
        self.assertEqual(cache.get.call_args.kwargs["provider"], "remote")
        self.assertEqual(cache.set.call_args.kwargs["provider"], "remote")
        microsoft_class.assert_not_called()


if __name__ == "__main__":
    unittest.main()
