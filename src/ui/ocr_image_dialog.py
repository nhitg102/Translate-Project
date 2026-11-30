
import json
from pathlib import Path

from PySide6.QtCore import Qt, QProcess, QThread, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from src.core.translation_manager import TranslationManager


ROOT = Path(__file__).resolve().parents[2]
VIETOCR_PYTHON = (
    ROOT / ".venv-vietocr" / "Scripts" / "python.exe"
)
PREFIX = "__OCR_RESULT__"


class TranslateJob(QThread):
    succeeded = Signal(str)
    failed = Signal(str)

    def __init__(self, text, source_language, target_language):
        super().__init__()
        self.text = text
        self.source_language = source_language
        self.target_language = target_language

    def run(self):
        try:
            manager = TranslationManager(provider="microsoft")
            translated = manager.translate(
                self.text,
                source_language=self.source_language,
                target_language=self.target_language,
            )
            self.succeeded.emit(str(translated))
        except Exception as exc:
            self.failed.emit(str(exc))


class OCRImageDialog(QDialog):
    def __init__(self, parent=None, language_getter=None):
        super().__init__(parent)

        # Lay chieu dich truc tiep tu LanguageController cua UI chinh.
        self.language_getter = language_getter or (lambda: ("en", "vi"))
        self._request_direction = None
        self._recognized_source = None
        self._translation_direction = None

        self.setWindowTitle("Nhận diện và dịch ảnh")
        self.resize(850, 700)

        self.image_path = None
        self._last_image_dir = str(Path.home() / "Pictures")
        if not Path(self._last_image_dir).is_dir():
            self._last_image_dir = str(Path.home())
        self.ocr_busy = False
        self.pending_request = None
        self.translation_job = None

        # Tiến trình VietOCR chạy độc lập với PySide6
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(ROOT))
        self.process.setProcessChannelMode(
            QProcess.ProcessChannelMode.MergedChannels
        )

        self.process.started.connect(self.send_pending)
        self.process.readyReadStandardOutput.connect(
            self.read_process_output
        )
        self.process.errorOccurred.connect(
            self.on_process_error
        )
        self.process.finished.connect(
            self.on_process_finished
        )

        layout = QVBoxLayout(self)

        top = QHBoxLayout()

        self.choose_button = QPushButton("Chọn ảnh")
        self.ocr_button = QPushButton("Nhận diện ảnh")
        self.ocr_button.setEnabled(False)

        top.addWidget(self.choose_button)
        top.addWidget(self.ocr_button)
        layout.addLayout(top)

        self.file_label = QLabel("Chưa chọn ảnh")
        layout.addWidget(self.file_label)

        self.preview = QLabel("Ảnh xem trước")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumHeight(150)
        layout.addWidget(self.preview)

        layout.addWidget(QLabel("Văn bản nhận diện:"))
        self.ocr_text = QPlainTextEdit()
        self.ocr_text.setPlaceholderText(
            "Kết quả OCR sẽ xuất hiện ở đây..."
        )
        layout.addWidget(self.ocr_text)

        self.translate_button = QPushButton("Dịch theo chiều đã chọn")
        self.translate_button.setEnabled(False)
        layout.addWidget(self.translate_button)

        layout.addWidget(QLabel("Bản dịch:"))
        self.translation_text = QPlainTextEdit()
        self.translation_text.setReadOnly(True)
        layout.addWidget(self.translation_text)

        self.status_label = QLabel("Sẵn sàng")
        layout.addWidget(self.status_label)

        self.choose_button.clicked.connect(self.choose_image)
        self.ocr_button.clicked.connect(self.start_ocr)
        self.translate_button.clicked.connect(
            self.translate_recognized_text
        )
        self.ocr_text.textChanged.connect(
            self.update_translate_button
        )
        self._update_direction_labels()

    def _update_direction_labels(self):
        source, target = self.language_getter()
        names = {"en": "Anh", "vi": "Việt"}
        self.ocr_button.setText(
            f"Nhận diện tiếng {names.get(source, source)}"
        )
        self.translate_button.setText(
            f"Dịch sang tiếng {names.get(target, target)}"
        )

    def on_language_changed(self, source, target):
        """Goi tu LanguageController khi nguoi dung dao chieu dich."""
        self._update_direction_labels()
        self._recognized_source = None
        self.ocr_text.clear()
        self.translation_text.clear()
        self.status_label.setText("Đã đổi chiều dịch, hãy OCR lại ảnh")

    def choose_image(self):
        """Mo file picker chon anh. Chay trong main UI thread."""
        if self.ocr_busy:
            return

        # DontUseNativeDialog giup tranh loi hop thoai Windows khong hien / sau UI.
        picker = QFileDialog(
            self,
            "Chọn ảnh cần nhận diện",
            self._last_image_dir,
            "Ảnh (*.png *.jpg *.jpeg *.bmp *.webp);;Tất cả tệp (*)",
        )
        picker.setOption(QFileDialog.Option.DontUseNativeDialog, True)
        picker.setFileMode(QFileDialog.FileMode.ExistingFile)
        picker.setAcceptMode(QFileDialog.AcceptMode.AcceptOpen)

        if picker.exec() != QDialog.DialogCode.Accepted:
            return

        selected = picker.selectedFiles()
        if not selected:
            return
        path = selected[0]

        pixmap = QPixmap(path)
        if pixmap.isNull():
            QMessageBox.warning(
                self, "Ảnh không hợp lệ", "Không thể mở ảnh đã chọn."
            )
            return

        self._last_image_dir = str(Path(path).parent)
        self.image_path = path
        self.file_label.setText(path)
        self.preview.setPixmap(
            pixmap.scaled(
                760,
                180,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

        self._recognized_source = None
        self.ocr_text.clear()
        self.translation_text.clear()
        self.ocr_button.setEnabled(True)
        self.status_label.setText("Đã chọn ảnh")

    def start_ocr(self):
        if self.ocr_busy or not self.image_path:
            return

        source, target = self.language_getter()
        if (source, target) not in (("en", "vi"), ("vi", "en")):
            QMessageBox.warning(self, "Ngôn ngữ", "Chỉ hỗ trợ Anh ↔ Việt.")
            return

        if not VIETOCR_PYTHON.is_file():
            QMessageBox.critical(
                self,
                "Thiếu môi trường VietOCR",
                f"Không tìm thấy:\n{VIETOCR_PYTHON}",
            )
            return

        self._request_direction = (source, target)
        self._recognized_source = None
        self.ocr_text.clear()
        self.translation_text.clear()
        self.ocr_busy = True
        self.ocr_button.setEnabled(False)
        self.choose_button.setEnabled(False)
        self.status_label.setText("Đang nhận diện ảnh...")

        request = {
            "image_path": self.image_path,
            "source_language": source,
        }
        self.pending_request = (
            json.dumps(request, ensure_ascii=False) + "\n"
        ).encode("utf-8")

        if self.process.state() == QProcess.ProcessState.Running:
            self.send_pending()
        elif self.process.state() == QProcess.ProcessState.NotRunning:
            self.process.start(
                str(VIETOCR_PYTHON),
                [
                    "-X", "utf8",
                    "-u",
                    "-m", "src.services.vietocr_worker",
                ],
            )

    def send_pending(self):
        if self.pending_request is not None:
            self.process.write(self.pending_request)
            self.pending_request = None

    def read_process_output(self):
        while self.process.canReadLine():
            line = bytes(self.process.readLine()).decode(
                "utf-8", errors="replace"
            ).strip()

            # Bỏ qua thông báo model, thư viện và warning
            if not line.startswith(PREFIX):
                continue

            try:
                result = json.loads(line[len(PREFIX):])
            except json.JSONDecodeError:
                continue

            self.ocr_busy = False
            self.choose_button.setEnabled(True)
            self.ocr_button.setEnabled(self.image_path is not None)

            # Neu doi ngôn ngu trong luc OCR, khong hien thi ket qua cu.
            if self._request_direction != self.language_getter():
                self.status_label.setText("Đã đổi chiều dịch, hãy OCR lại")
                continue

            if not result.get("ok"):
                self.status_label.setText("OCR thất bại")
                QMessageBox.warning(
                    self,
                    "Lỗi VietOCR",
                    result.get("error", "Không rõ nguyên nhân"),
                )
                continue

            self._recognized_source = self._request_direction[0]
            self.ocr_text.setPlainText(result["text"])
            self.status_label.setText(
                f"Đã nhận diện {result['line_count']} dòng "
                f"trong {result['elapsed_ms'] / 1000:.2f} giây"
            )

    def on_process_error(self, *_):
        if self.ocr_busy:
            self.ocr_busy = False
            self.choose_button.setEnabled(True)
            self.ocr_button.setEnabled(True)
            self.status_label.setText(
                "Không khởi động được OCR"
            )

    def on_process_finished(self, *_):
        if self.ocr_busy:
            self.ocr_busy = False
            self.choose_button.setEnabled(True)
            self.ocr_button.setEnabled(True)
            self.status_label.setText(
                "Tiến trình OCR đã dừng"
            )

    def update_translate_button(self):
        running = (
            self.translation_job is not None
            and self.translation_job.isRunning()
        )
        source, _ = self.language_getter()
        self.translate_button.setEnabled(
            bool(self.ocr_text.toPlainText().strip())
            and self._recognized_source == source
            and not running
        )

    def translate_recognized_text(self):
        text = self.ocr_text.toPlainText().strip()
        if not text:
            return

        source, target = self.language_getter()
        if self._recognized_source != source:
            QMessageBox.warning(
                self, "Ngôn ngữ", "Chiều dịch đã đổi, hãy OCR lại ảnh."
            )
            return

        self.translate_button.setEnabled(False)
        self.status_label.setText("Đang dịch...")
        self._translation_direction = (source, target)
        self.translation_job = TranslateJob(text, source, target)
        self.translation_job.succeeded.connect(
            self.on_translation_success
        )
        self.translation_job.failed.connect(
            self.on_translation_error
        )
        self.translation_job.finished.connect(
            self.update_translate_button
        )
        self.translation_job.start()

    def on_translation_success(self, text):
        if self._translation_direction != self.language_getter():
            self.status_label.setText("Đã đổi chiều dịch, bỏ qua kết quả cũ")
            return
        self.translation_text.setPlainText(text)
        self.status_label.setText("Dịch hoàn tất")

    def on_translation_error(self, error):
        self.status_label.setText("Dịch thất bại")
        QMessageBox.warning(self, "Lỗi dịch", error)
