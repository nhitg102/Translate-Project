"""Floating translation text covering the selected screen region."""

import re

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import (
    QFont, QGuiApplication, QKeySequence, QShortcut, QTextCursor,
    QTextDocument, QTextOption
)
from PySide6.QtWidgets import QFrame, QPlainTextEdit, QSizePolicy, QVBoxLayout, QWidget


class ScreenTranslationPopup(QWidget):
    # Keep text readable without expanding the selected region.
    MIN_FONT_PX = 13
    MAX_FONT_PX = 18
    DOCUMENT_MARGIN = 4

    def __init__(self):
        super().__init__(None)
        self.setObjectName("screenTranslationPopup")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self._anchor = QRect()
        self._dismissed = False

        # One read-only text area, without a header or action buttons.
        self.body = QPlainTextEdit(self)
        self.body.setObjectName("screenResultText")
        self.body.setReadOnly(True)
        self.body.setFrameShape(QFrame.Shape.NoFrame)
        self.body.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.body.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.body.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored
        )
        self.body.setMinimumSize(0, 0)
        self.body.document().setDocumentMargin(self.DOCUMENT_MARGIN)
        self.body.setWordWrapMode(
            QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere
        )
        self.body.setStyleSheet("""
            QPlainTextEdit#screenResultText {
                background-color: #cccccc;
                color: #171717;
                border: none;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.body)

        # Right click dismisses the overlay rather than opening a context menu.
        self.body.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.body.customContextMenuRequested.connect(
            lambda _position: self.dismiss()
        )
        self._escape_shortcut = QShortcut(QKeySequence("Esc"), self)
        self._escape_shortcut.setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )
        self._escape_shortcut.activated.connect(self.dismiss)
        self.body.setToolTip("Esc hoặc chuột phải để đóng; Ctrl+C để sao chép.")

    def display(self, title, text, anchor=None, copyable=False):
        # A new selection begins a new display session. Updates from an
        # already dismissed session must not bring its window back.
        if anchor is not None:
            self._anchor = QRect(anchor)
            self._dismissed = False
        if self._dismissed or self._anchor.isEmpty():
            return

        message = (
            self._continuous_text(str(text))
            if copyable else f"{title}\n{str(text)}"
        )
        self._position_over_anchor()
        self._fit_font(message, copyable)
        self.body.setPlainText(message)
        self.body.moveCursor(QTextCursor.MoveOperation.Start)
        self.body.verticalScrollBar().setValue(0)

        if not self.isVisible():
            self.show()
            self.raise_()
            self.activateWindow()
            self.body.setFocus(Qt.FocusReason.ActiveWindowFocusReason)

    @staticmethod
    def _continuous_text(text: str) -> str:
        # Join OCR line breaks for display only; retain paragraph breaks.
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"[ \t]*\n[ \t]*", "\n", text)
        return re.sub(r"(?<!\n)\n(?!\n)", " ", text).strip()

    def _fit_font(self, message: str, copyable: bool) -> None:
        font = QFont(self.body.font())
        size = 14

        if copyable:
            # Measure in logical pixels using a separate rich-text document.
            # QPlainTextEdit's own document height is not a pixel height.
            measure = QTextDocument()
            measure.setDocumentMargin(self.DOCUMENT_MARGIN)
            option = measure.defaultTextOption()
            option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
            measure.setDefaultTextOption(option)
            measure.setPlainText(message)
            measure.setTextWidth(max(1, self.width() - 4))
            available_height = max(1, self.height() - 4)

            size = self.MIN_FONT_PX
            for candidate in range(self.MAX_FONT_PX, self.MIN_FONT_PX - 1, -1):
                font.setPixelSize(candidate)
                measure.setDefaultFont(font)
                if measure.size().height() <= available_height:
                    size = candidate
                    break

        # When even the minimum font does not fit, the editor scrolls.
        font.setPixelSize(size)
        self.body.setFont(font)
        self.body.document().setDefaultFont(font)

    def _position_over_anchor(self):
        screen = (
            QGuiApplication.screenAt(self._anchor.center())
            or QGuiApplication.primaryScreen()
        )
        if screen is None:
            return

        # The controller already provides global logical coordinates (Qt DPI).
        area = screen.geometry()
        region = self._anchor.intersected(area)
        if not region.isEmpty():
            self.setGeometry(region)

    def dismiss(self):
        self._dismissed = True
        self.hide()

    def closeEvent(self, event):
        self._dismissed = True
        super().closeEvent(event)
