"""Connect Thư's in-panel Document UI to Nhí's document translation service.

Workflow: choose DOCX/PDF/TXT -> translate to a temporary file in background
-> Save As to user's chosen destination. Do NOT save documents in History.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import tempfile
from typing import TypeVar

from PySide6.QtCore import QObject, Qt, Slot, Signal
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QLabel, QMessageBox,
    QPushButton, QStackedWidget, QWidget,
)

from src.document.document_translation_service import (
    DocumentTranslationService, output_suffix, recommended_output,
)
from src.storage.database import close_thread_connection
from ..translation.translation_panel import TranslationPanel

WidgetType = TypeVar('WidgetType', bound=QWidget)


class DocumentTranslationController(QObject):
    progress_changed = Signal(int)

    def __init__(self, panel: TranslationPanel, task_manager, translation_manager, parent=None):
        super().__init__(parent)
        self.widget = panel.widget
        self.language_controller = panel.language_controller
        self.task_manager = task_manager
        self.service = DocumentTranslationService(translation_manager)

        for attr, widget_type, name in (
            ('file_stack', QStackedWidget, 'documentFileStack'),
            ('file_label', QLabel, 'documentFileLabel'),
            ('size_label', QLabel, 'documentSizeLabel'),
            ('choose_button', QPushButton, 'documentChooseButton'),
            ('change_button', QPushButton, 'documentChangeButton'),
            ('clear_button', QPushButton, 'documentClearButton'),
            ('translate_button', QPushButton, 'documentTranslateButton'),
            ('result_label', QLabel, 'documentResultLabel'),
            ('result_size_label', QLabel, 'documentResultSizeLabel'),
            ('status_label', QLabel, 'documentStatusLabel'),
            ('save_button', QPushButton, 'documentSaveButton'),
        ):
            widget = self.widget.findChild(widget_type, name)
            if widget is None:
                raise RuntimeError(f'Thiếu widget Document: {name}')
            setattr(self, attr, widget)

        self.file_label.setTextFormat(Qt.TextFormat.PlainText)
        self.result_label.setTextFormat(Qt.TextFormat.PlainText)
        self.document_path: Path | None = None
        self.result_path: Path | None = None
        self._temp_dir: tempfile.TemporaryDirectory | None = None
        self._active_task: int | None = None
        self._busy = False
        self._closed = False
        self._used_languages: tuple[str,str] | None = None
        self._last_document_dir = Path.home() / 'Documents'
        if not self._last_document_dir.is_dir():
            self._last_document_dir = Path.home()

        self.choose_button.clicked.connect(self.choose_document)
        self.change_button.clicked.connect(self.choose_document)
        self.clear_button.clicked.connect(self.clear_document)
        self.translate_button.clicked.connect(self.translate_document)
        self.save_button.clicked.connect(self.save_document)
        self.task_manager.task_succeeded.connect(self._on_success)
        self.task_manager.task_failed.connect(self._on_failure)
        self.task_manager.task_finished.connect(self._on_finished)
        self.progress_changed.connect(self._on_progress)
        self.clear_document()

    @staticmethod
    def _format_size(size: int) -> str:
        amount = float(size)
        for unit in ('B','KiB','MiB','GiB','TiB'):
            if amount < 1024 or unit == 'TiB':
                return f'{size} B' if unit == 'B' else f'{amount:.1f} {unit}'
            amount /= 1024
        return f'{size} B'

    def _update_buttons(self):
        enabled = not self._closed and not self._busy
        has_file = self.document_path is not None
        self.choose_button.setEnabled(enabled)
        self.change_button.setEnabled(enabled and has_file)
        self.clear_button.setEnabled(enabled and has_file)
        self.translate_button.setEnabled(enabled and has_file)
        self.save_button.setEnabled(enabled and self.result_path is not None)

    def _cleanup_result(self):
        self.result_path = None
        self._used_languages = None
        if self._temp_dir is not None:
            self._temp_dir.cleanup()
            self._temp_dir = None

    def _reset_output(self):
        self.result_label.setText('Chưa có kết quả')
        self.result_size_label.clear()
        self.status_label.setText('Chọn tài liệu và bấm Dịch. Sau đó bấm Lưu để xuất file.')

    @Slot()
    def choose_document(self):
        if self._closed or self._busy:
            return
        picker = QFileDialog(
            self.widget, 'Chọn tài liệu cần dịch', str(self._last_document_dir),
            'Tài liệu (*.docx *.pdf *.txt);;Word (*.docx);;PDF (*.pdf);;Text (*.txt)',
        )
        picker.setOption(QFileDialog.Option.DontUseNativeDialog, True)
        picker.setFileMode(QFileDialog.FileMode.ExistingFile)
        if picker.exec() != QDialog.DialogCode.Accepted:
            return
        selected = picker.selectedFiles()
        if not selected:
            return
        path = Path(selected[0])
        if not path.is_file() or path.suffix.lower() not in ('.docx','.pdf','.txt'):
            QMessageBox.warning(self.widget, 'Không hợp lệ', 'Chỉ hỗ trợ DOCX, PDF và TXT.')
            return
        self._cleanup_result()
        self.document_path = path
        self._last_document_dir = path.parent
        self.file_label.setText(path.name)
        self.size_label.setText(self._format_size(path.stat().st_size))
        self.file_stack.setCurrentIndex(1)
        self._reset_output()
        self._update_buttons()

    @Slot()
    def clear_document(self):
        if self._closed or self._busy:
            return
        self._cleanup_result()
        self.document_path = None
        self.file_label.setText('Chưa chọn tệp')
        self.size_label.clear()
        self.file_stack.setCurrentIndex(0)
        self._reset_output()
        self._update_buttons()

    @Slot()
    def translate_document(self):
        source = self.document_path
        if self._closed or self._busy or source is None:
            return
        if not source.is_file():
            QMessageBox.warning(self.widget, 'Lỗi', 'Không tìm thấy file gốc.')
            return
        languages = self.language_controller.get_languages()
        if languages not in (('en','vi'), ('vi','en')):
            QMessageBox.warning(self.widget, 'Ngôn ngữ', 'Chỉ hỗ trợ Anh ↔ Việt.')
            return
        self._cleanup_result()
        self._temp_dir = tempfile.TemporaryDirectory(prefix='tnt_document_')
        target_path = Path(self._temp_dir.name) / (source.stem + output_suffix(source))
        self._busy = True
        self._used_languages = languages
        self.status_label.setText('Đang dịch tài liệu, có thể mất thời gian với PDF scan...')
        self.result_label.setText('Đang xử lý...')
        self._update_buttons()

        def run():
            try:
                return self.service.translate_file(
                    source_path=source,
                    output_path=target_path,
                    source_language=languages[0],
                    target_language=languages[1],
                    progress=self.progress_changed.emit,
                )
            finally:
                close_thread_connection()

        try:
            self._active_task = self.task_manager.start_task(run)
        except Exception as error:
            self._busy = False
            self._cleanup_result()
            self.status_label.setText(f'Không thể dịch: {error}')
            self._update_buttons()

    @Slot(int)
    def _on_progress(self, blocks):
        if self._busy:
            self.status_label.setText(f'Đang dịch... Đã xử lý {blocks} đoạn.')

    @Slot(int, object)
    def _on_success(self, task_id, result):
        if self._closed or task_id != self._active_task:
            return
        self.result_path = result.output_path
        self.result_label.setText(result.output_path.name)
        self.result_size_label.setText(self._format_size(result.output_path.stat().st_size))
        self.status_label.setText(
            f'Đã dịch {result.translated_blocks} đoạn. Bấm Lưu để chọn nơi lưu file. '
            '(Không ghi vào History)'
        )

    @Slot(int, str)
    def _on_failure(self, task_id, error):
        if self._closed or task_id != self._active_task:
            return
        self.status_label.setText('Dịch thất bại: ' + str(error))
        self.result_label.setText('Dịch thất bại')
        self._cleanup_result()
        QMessageBox.warning(self.widget, 'Lỗi dịch tài liệu', str(error))

    @Slot(int)
    def _on_finished(self, task_id):
        if task_id != self._active_task:
            return
        self._active_task = None
        self._busy = False
        self._update_buttons()

    @Slot()
    def save_document(self):
        if self._busy or self._closed or self.result_path is None or self.document_path is None:
            return
        suffix = output_suffix(self.document_path)
        target = self._used_languages[1] if self._used_languages else 'vi'
        suggested = recommended_output(self.document_path, target)
        selected, _ = QFileDialog.getSaveFileName(
            self.widget, 'Lưu tài liệu đã dịch', str(suggested),
            f'Tài liệu (*{suffix})',
        )
        if not selected:
            return
        destination = Path(selected)
        if destination.suffix.lower() != suffix:
            destination = destination.with_suffix(suffix)
        if destination.resolve() == self.document_path.resolve():
            QMessageBox.warning(self.widget, 'Không thể lưu', 'Không được ghi đè file gốc.')
            return
        if destination.exists():
            response = QMessageBox.question(
                self.widget, 'Xác nhận ghi đè', f'Ghi đè file {destination.name}?',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if response != QMessageBox.StandardButton.Yes:
                return
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.result_path, destination)
            self.status_label.setText(f'Đã lưu: {destination}')
        except OSError as error:
            QMessageBox.warning(self.widget, 'Không thể lưu', str(error))

    def close(self):
        # App quit is coordinated by TaskManager; don't delete the temporary
        # output while a document worker may still be writing to it.
        self._closed = True
        if not self._busy:
            self._cleanup_result()
