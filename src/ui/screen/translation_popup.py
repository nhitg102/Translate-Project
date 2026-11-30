"""Non-modal floating OCR/translation result anchored at selected region."""

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
)


class ScreenTranslationPopup(QWidget):
    def __init__(self):
        super().__init__(None)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumWidth(330)
        self.setMaximumWidth(560)
        self._anchor = QRect()
        self._text = ""

        frame = QFrame(self)
        frame.setObjectName("popupFrame")
        frame.setStyleSheet("""
            QFrame#popupFrame { background: #202734; color: white;
                 border: 1px solid #5a6e85; border-radius: 12px; }
            QLabel { color: #f0f4f8; border: none; }
            QPushButton { background: #33445b; color: white; border: none;
                          padding: 6px 10px; border-radius: 6px; }
            QPushButton:hover { background: #446284; }
        """)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(frame)
        layout = QVBoxLayout(frame)
        header = QHBoxLayout()
        self.heading = QLabel("Đang xử lý...")
        self.copy_button = QPushButton("Sao chép")
        self.copy_button.setEnabled(False)
        self.copy_button.clicked.connect(lambda: QApplication.clipboard().setText(self._text))
        close_button = QPushButton("✕")
        close_button.clicked.connect(self.hide)
        header.addWidget(self.heading, 1)
        header.addWidget(self.copy_button)
        header.addWidget(close_button)
        layout.addLayout(header)
        self.body = QLabel("Đang chuẩn bị ảnh...")
        self.body.setTextFormat(Qt.TextFormat.PlainText)
        self.body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.body.setWordWrap(True)
        self.body.setMaximumHeight(300)
        layout.addWidget(self.body)

    def display(self, title, text, anchor=None, copyable=False):
        if anchor is not None:
            self._anchor = QRect(anchor)
        self._text = text if copyable else ""
        self.heading.setText(title)
        self.body.setText(text)
        self.copy_button.setEnabled(copyable and bool(text))
        self.adjustSize()
        self.resize(max(330, min(520, self.sizeHint().width())), self.sizeHint().height())
        self._position_near_anchor()
        self.show()
        self.raise_()

    def _position_near_anchor(self):
        screen = QGuiApplication.screenAt(self._anchor.center()) or QGuiApplication.primaryScreen()
        if screen is None:
            return
        area = screen.availableGeometry()
        x = min(max(self._anchor.left(), area.left()), max(area.left(), area.right() - self.width() + 1))
        # Neu vung duoi khong du thi hien phia tren vung da chon.
        y = self._anchor.bottom() + 8
        if y + self.height() > area.bottom() + 1:
            y = self._anchor.top() - self.height() - 8
        y = min(max(y, area.top()), max(area.top(), area.bottom() - self.height() + 1))
        self.move(QPoint(x, y))
