"""History and separate FavoritesPanel share one SQLite repository.

Deleting a History item only hides it when favorited; Favorites remains.
Document output is deliberately NOT written to History.
"""
from datetime import datetime, timezone
import logging

from PySide6.QtCore import QObject, Slot
from PySide6.QtWidgets import QMessageBox

from src.storage.history_repository import HistoryEntry, HistoryRepository
from src.storage.database import close_thread_connection

logger = logging.getLogger(__name__)


class HistoryUIController(QObject):
    def __init__(
        self, panel, translation_controller, task_manager,
        history_repository=None, parent=None, favorites_panel=None,
    ):
        super().__init__(parent)
        self.panel = panel
        self.favorites_panel = favorites_panel
        self.task_manager = task_manager
        self.repo = history_repository if history_repository is not None else HistoryRepository()
        self._save_task_ids: set[int] = set()

        translation_controller.translation_completed.connect(self._save_translation)
        self.task_manager.task_succeeded.connect(self._on_task_succeeded)
        self.task_manager.task_failed.connect(self._on_task_failed)
        self.panel.list_controller.favorite_changed.connect(self._set_favorite)
        self.panel.list_controller.delete_requested.connect(self._delete_history)
        if self.favorites_panel is not None:
            self.favorites_panel.list_controller.favorite_changed.connect(self._set_favorite)
            self.favorites_panel.list_controller.delete_requested.connect(self._delete_favorite)
        self.reload_history()
        self.reload_favorites()

    @staticmethod
    def _display_time(value: str) -> str:
        try:
            timestamp = datetime.fromisoformat(value)
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            return timestamp.astimezone().strftime('%d/%m/%Y %H:%M')
        except (ValueError, TypeError):
            return str(value)

    @staticmethod
    def _clear(panel):
        controller = panel.list_controller
        for card in list(controller.cards):
            controller._remove_card(card)

    def _add_entry(self, panel, entry: HistoryEntry):
        card = panel.add_card(
            direction=f'{entry.source_lang.upper()} → {entry.target_lang.upper()}',
            source_text=entry.source_text,
            translated_text=entry.translated_text,
            date_text=self._display_time(entry.created_at),
            is_favorite=entry.is_favorite,
        )
        card.history_id = entry.id
        return card

    def reload_history(self):
        self._clear(self.panel)
        for entry in reversed(self.repo.list_recent(limit=100)):
            self._add_entry(self.panel, entry)

    def reload_favorites(self):
        if self.favorites_panel is None:
            return
        self._clear(self.favorites_panel)
        for entry in reversed(self.repo.list_favorites()):
            self._add_entry(self.favorites_panel, entry)

    @Slot(str, str, str, str)
    def _save_translation(self, text, translated, source, target):
        if not text.strip() or not translated.strip():
            return

        def save_task():
            try:
                return self.repo.save(
                    source_text=text, translated_text=translated,
                    source_lang=source, target_lang=target,
                    provider='microsoft',
                )
            finally:
                close_thread_connection()

        try:
            task_id = self.task_manager.start_task(save_task)
            self._save_task_ids.add(task_id)
        except Exception:
            logger.exception('Cannot start History save')
            QMessageBox.warning(self.panel.widget, 'Lỗi lịch sử', 'Không thể lưu lịch sử dịch.')

    @Slot(int, object)
    def _on_task_succeeded(self, task_id, result):
        if task_id not in self._save_task_ids:
            return
        self._save_task_ids.remove(task_id)
        if isinstance(result, HistoryEntry):
            self.reload_history()

    @Slot(int, str)
    def _on_task_failed(self, task_id, error):
        if task_id not in self._save_task_ids:
            return
        self._save_task_ids.remove(task_id)
        logger.error('History save failed: %s', error)
        QMessageBox.warning(self.panel.widget, 'Lỗi lịch sử', f'Không lưu được lịch sử: {error}')

    @Slot(object, bool)
    def _set_favorite(self, card, checked):
        entry_id = getattr(card, 'history_id', None)
        if entry_id is None:
            return
        try:
            if not self.repo.set_favorite(entry_id, checked):
                raise RuntimeError('Không tìm thấy mục dịch.')
        except Exception:
            logger.exception('Set favorite failed: %s', entry_id)
            card.favorite_button.blockSignals(True)
            card.favorite_button.setChecked(not checked)
            card.is_favorite = not checked
            card.favorite_button.blockSignals(False)
            QMessageBox.warning(self.panel.widget, 'Lỗi yêu thích', 'Không cập nhật được mục yêu thích.')
            return
        # Keep separate panels consistent, even if card was unstarred in Favorites.
        self.reload_history()
        self.reload_favorites()

    @Slot(object)
    def _delete_history(self, card):
        entry_id = getattr(card, 'history_id', None)
        if entry_id is None:
            return
        try:
            if not self.repo.delete(entry_id):
                raise RuntimeError('Không tìm thấy mục lịch sử.')
        except Exception:
            logger.exception('Delete History failed: %s', entry_id)
            QMessageBox.warning(self.panel.widget, 'Lỗi lịch sử', 'Không xóa được mục lịch sử.')
            return
        self.reload_history()
        self.reload_favorites()

    @Slot(object)
    def _delete_favorite(self, card):
        # Currently the FavoritesPanel hides the delete button, but this
        # handler is safe if the panel later enables permanent deletion.
        entry_id = getattr(card, 'history_id', None)
        if entry_id is None:
            return
        response = QMessageBox.question(
            self.favorites_panel.widget, 'Xóa vĩnh viễn?',
            'Xóa vĩnh viễn bản dịch khỏi cả Lịch sử và Yêu thích?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if response != QMessageBox.StandardButton.Yes:
            return
        try:
            if not self.repo.delete_permanently(entry_id):
                raise RuntimeError('Không tìm thấy bản dịch.')
        except Exception:
            logger.exception('Delete Favorite failed: %s', entry_id)
            QMessageBox.warning(self.favorites_panel.widget, 'Lỗi', 'Không xóa được bản dịch.')
            return
        self.reload_history()
        self.reload_favorites()
