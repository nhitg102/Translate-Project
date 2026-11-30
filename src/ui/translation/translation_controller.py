"""Điều phối giao diện dịch -> TaskManager -> Backend Local.

Mọi thao tác với QWidget đều thực hiện trên luồng UI.
Công việc mạng/cache được chạy trong BackgroundWorker.
"""

from PySide6.QtCore import QObject, Slot, Signal

from src.core.translation_manager import TranslationManager
from src.storage.database import close_thread_connection
from src.ui.workers.request_guard import RequestGuard


class TranslationUIController(QObject):
    # Chi phat khi ket qua moi nhat duoc chap nhan va hien thi tren UI.
    translation_completed = Signal(str, str, str, str)

    def __init__(
        self,
        panel,
        task_manager,
        translation_manager=None,
        parent=None,
    ):
        super().__init__(parent)
        self.panel = panel
        self.task_manager = task_manager
        self.manager = (
            translation_manager
            if translation_manager is not None
            else TranslationManager(provider="microsoft")
        )
        self.guard = RequestGuard()

        self.panel.translation_requested.connect(self._start_translation)
        self.panel.context_changed.connect(self._invalidate_request)
        self.task_manager.task_succeeded.connect(self._on_success)
        self.task_manager.task_failed.connect(self._on_error)

    def _current_context(self):
        text = self.panel.input_text.toPlainText()
        source, target = self.panel.language_controller.get_languages()
        return (text, source, target)

    @Slot()
    def _invalidate_request(self):
        # Không thể hủy API đã gửi, nhưng kết quả cũ sẽ không được hiển thị.
        self.guard.invalidate()
        self.panel.translate_button.setEnabled(True)

    @Slot(str, str, str)
    def _start_translation(self, text, source, target):
        context = (text, source, target)
        self.guard.invalidate()
        self.panel.show_loading()

        def task():
            try:
                return self.manager.translate(
                    text,
                    source_language=source,
                    target_language=target,
                )
            finally:
                # Worker là QThread ngắn hạn, tránh giữ kết nối SQLite
                # sau khi thread kết thúc.
                close_thread_connection()

        try:
            task_id = self.task_manager.start_task(task)
        except Exception as error:
            self.panel.show_error(f"Không thể bắt đầu dịch: {error}")
            return

        self.guard.activate(task_id, context)

    @Slot(int, object)
    def _on_success(self, task_id, translated_text):
        context = self._current_context()
        if not self.guard.consume(task_id, context):
            return
        translated_text = str(translated_text)
        self.panel.set_translation_result(translated_text)
        source_text, source_lang, target_lang = context
        self.translation_completed.emit(
            source_text, translated_text, source_lang, target_lang
        )

    @Slot(int, str)
    def _on_error(self, task_id, message):
        if not self.guard.consume(task_id, self._current_context()):
            return
        self.panel.show_error(f"Dịch thất bại: {message}")
