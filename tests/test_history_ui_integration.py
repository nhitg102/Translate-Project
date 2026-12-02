"""UI integration tests for independent History/Favorites panels (no Azure)."""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

try:
    from PySide6.QtWidgets import QApplication
    from src.ui.translation.translation_panel import TranslationPanel
    from src.ui.translation.translation_controller import TranslationUIController
    from src.ui.history.history_panel import HistoryPanel
    from src.ui.favorites.favorites_panel import FavoritesPanel
    from src.ui.history.history_ui_controller import HistoryUIController
    from src.ui.workers.task_manager import TaskManager
    from src.storage.history_repository import HistoryRepository
except ImportError:
    QApplication = None


@unittest.skipIf(QApplication is None, 'PySide6 not installed for UI tests')
class TestHistoryUIIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = HistoryRepository(Path(self.tmp.name) / 'history.db')
        self.translation = TranslationPanel()
        self.history = HistoryPanel()
        self.favorites = FavoritesPanel()
        self.tasks = TaskManager()
        self.manager = Mock()
        self.manager.translate.return_value = 'Xin chào'
        self.tc = TranslationUIController(self.translation, self.tasks, translation_manager=self.manager)
        self.hc = HistoryUIController(
            panel=self.history, translation_controller=self.tc,
            task_manager=self.tasks, history_repository=self.repo,
            favorites_panel=self.favorites,
        )

    def wait_until(self, predicate, timeout=4.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            QApplication.processEvents()
            if predicate():
                return True
            time.sleep(0.005)
        return predicate()

    def tearDown(self):
        self.wait_until(lambda: self.tasks.active_count == 0)
        for panel in (self.translation, self.history, self.favorites):
            panel.widget.close()
            panel.widget.deleteLater()
        QApplication.processEvents()
        self.tmp.cleanup()

    def test_translation_saved(self):
        self.translation.input_text.setPlainText('Hello')
        self.translation.translate_button.click()
        self.assertTrue(self.wait_until(lambda: len(self.repo.list_recent()) == 1))
        self.assertTrue(self.wait_until(lambda: len(self.history.cards) == 1))
        self.assertEqual(self.history.cards[0].translated_text, 'Xin chào')

    def test_favorites_survives_history_delete(self):
        item = self.repo.save('Good morning', 'Chào buổi sáng')
        self.hc.reload_history()
        card = self.history.cards[0]
        card.favorite_button.setChecked(True)
        self.assertTrue(self.repo.get_by_id(item.id).is_favorite)
        self.assertEqual(len(self.favorites.cards), 1)
        self.history.cards[0].delete_button.click()
        self.assertTrue(self.repo.get_by_id(item.id).is_deleted)
        self.assertEqual(len(self.history.cards), 0)
        self.assertEqual(len(self.favorites.cards), 1)
        self.favorites.cards[0].favorite_button.setChecked(False)
        self.assertIsNone(self.repo.get_by_id(item.id))
        self.assertEqual(len(self.favorites.cards), 0)

    def test_favorites_persist_beyond_100(self):
        first = self.repo.save('A', 'a')
        self.repo.set_favorite(first.id, True)
        for n in range(120):
            self.repo.save(f'text-{n}', f'trans-{n}')
        self.hc.reload_favorites()
        self.assertEqual([c.history_id for c in self.favorites.cards], [first.id])

    def test_stale_text_result_not_saved(self):
        def slow(*args, **kwargs):
            time.sleep(0.08)
            return 'Xin chào'
        self.manager.translate.side_effect = slow
        self.translation.input_text.setPlainText('Hello')
        self.translation.translate_button.click()
        self.translation.input_text.setPlainText('World')
        self.assertTrue(self.wait_until(lambda: self.tasks.active_count == 0))
        self.assertEqual(self.repo.list_recent(), [])

if __name__ == '__main__':
    unittest.main()
