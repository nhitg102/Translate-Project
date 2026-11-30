"""Kiểm thử tích hợp PySide6 với Backend giả; KHÔNG gọi Azure thật."""

import os
import time
import unittest
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtWidgets import QApplication
    from src.ui.translation.translation_panel import TranslationPanel
    from src.ui.translation.translation_controller import TranslationUIController
    from src.ui.workers.task_manager import TaskManager
except ImportError:
    QApplication = None


@unittest.skipIf(QApplication is None, "Máy kiểm thử chưa cài PySide6")
class TestUITranslationIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.panel = TranslationPanel()
        self.tasks = TaskManager()
        self.manager = Mock()
        self.controller = TranslationUIController(
            self.panel,
            self.tasks,
            translation_manager=self.manager,
        )

    def tearDown(self):
        self._wait_until(lambda: self.tasks.active_count == 0, timeout=3.0)
        self.panel.widget.close()
        self.panel.widget.deleteLater()
        QApplication.processEvents()

    def _wait_until(self, condition, timeout=3.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            QApplication.processEvents()
            if condition():
                return True
            time.sleep(0.005)
        return condition()

    def test_text_is_translated_without_blocking_ui(self):
        self.manager.translate.return_value = "Xin chào"
        self.panel.input_text.setPlainText("Hello")
        self.panel.translate_button.click()

        self.assertTrue(self._wait_until(
            lambda: self.panel.result_text.toPlainText() == "Xin chào"
        ))
        self.manager.translate.assert_called_once_with(
            "Hello", source_language="en", target_language="vi"
        )
        self.assertTrue(self.panel.translate_button.isEnabled())

    def test_stale_translation_is_not_shown_after_edit(self):
        def slow_translate(*args, **kwargs):
            time.sleep(0.12)
            return "Xin chào"

        self.manager.translate.side_effect = slow_translate
        self.panel.input_text.setPlainText("Hello")
        self.panel.translate_button.click()
        self.panel.input_text.setPlainText("World")

        self.assertTrue(self._wait_until(lambda: self.tasks.active_count == 0))
        self.assertNotEqual(self.panel.result_text.toPlainText(), "Xin chào")
        self.assertTrue(self.panel.translate_button.isEnabled())

    def test_error_is_shown_and_button_reenabled(self):
        self.manager.translate.side_effect = RuntimeError("API unavailable")
        self.panel.input_text.setPlainText("Hello")
        self.panel.translate_button.click()

        self.assertTrue(self._wait_until(
            lambda: "API unavailable" in self.panel.result_text.toPlainText()
        ))
        self.assertTrue(self.panel.translate_button.isEnabled())


if __name__ == "__main__":
    unittest.main()
