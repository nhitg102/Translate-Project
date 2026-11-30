"""Test History UI -> SQLite (khong goi Azure)."""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtWidgets import QApplication
    from src.ui.translation.translation_panel import TranslationPanel
    from src.ui.translation.translation_controller import TranslationUIController
    from src.ui.history.history_panel import HistoryPanel
    from src.ui.history.history_ui_controller import HistoryUIController
    from src.ui.workers.task_manager import TaskManager
    from src.storage.history_repository import HistoryRepository
except ImportError:
    QApplication = None


@unittest.skipIf(QApplication is None, "Can PySide6 de kiem thu UI")
class TestHistoryUIIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "history.db"
        self.repo = HistoryRepository(self.db_path)
        self.translation = TranslationPanel()
        self.history = HistoryPanel()
        self.tasks = TaskManager()
        self.manager = Mock()
        self.manager.translate.return_value = "Xin chào"
        self.tc = TranslationUIController(
            self.translation, self.tasks, translation_manager=self.manager
        )
        self.hc = HistoryUIController(
            self.history, self.tc, self.tasks, history_repository=self.repo
        )

    def wait_until(self, condition, timeout=4.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            QApplication.processEvents()
            if condition():
                return True
            time.sleep(0.005)
        return condition()

    def tearDown(self):
        self.wait_until(lambda: self.tasks.active_count == 0)
        self.translation.widget.close()
        self.history.widget.close()
        self.translation.widget.deleteLater()
        self.history.widget.deleteLater()
        QApplication.processEvents()
        self.tmp.cleanup()

    def test_translation_is_saved_shown_and_reloaded(self):
        self.translation.input_text.setPlainText("Hello")
        self.translation.translate_button.click()
        self.assertTrue(self.wait_until(lambda: len(self.repo.list_recent()) == 1))
        self.assertTrue(self.wait_until(lambda: len(self.history.cards) == 1))
        self.assertEqual(self.history.cards[0].translated_text, "Xin chào")
        reopened = HistoryRepository(self.db_path)
        self.assertEqual(reopened.list_recent()[0].source_text, "Hello")

    def test_favorite_and_delete_persist(self):
        entry = self.repo.save("A", "a", "en", "vi")
        self.hc._add_entry(entry)
        card = self.history.cards[0]
        card.favorite_button.setChecked(True)
        self.assertTrue(self.repo.get_by_id(entry.id).is_favorite)
        card.delete_button.click()
        self.assertIsNone(self.repo.get_by_id(entry.id))
        self.assertEqual(len(self.history.cards), 0)

    def test_stale_result_not_saved(self):
        def translate(*args, **kwargs):
            time.sleep(0.08)
            return "Xin chào"
        self.manager.translate.side_effect = translate
        self.translation.input_text.setPlainText("Hello")
        self.translation.translate_button.click()
        self.translation.input_text.setPlainText("World")
        self.assertTrue(self.wait_until(lambda: self.tasks.active_count == 0))
        self.assertEqual(self.repo.list_recent(), [])


if __name__ == "__main__":
    unittest.main()
