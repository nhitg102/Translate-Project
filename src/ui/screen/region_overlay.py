"""Screen-wide gray selection overlay. Captures before showing overlay."""

from pathlib import Path

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QWidget


class ScreenRegionOverlay(QWidget):
    selected = Signal(object, QRect)  # cropped QPixmap, selected desktop QRect
    cancelled = Signal()

    def __init__(self):
        super().__init__(None)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setMouseTracking(True)
        self._background = None
        self._origin = None
        self._current = None
        self._dragging = False

    def begin(self):
        # Chon man hinh tai vi tri con tro. V1: chon vung tren mot monitor.
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        if screen is None:
            raise RuntimeError("Không tìm thấy màn hình để chụp.")
        # Chup truoc khi hien overlay => khong chup mau xam/khung keo.
        self._background = screen.grabWindow(0)
        if self._background.isNull():
            raise RuntimeError("Không chụp được ảnh màn hình. Hãy thử chạy lại.")
        self.setGeometry(screen.geometry())
        self._origin = self._current = None
        self._dragging = False
        self.show()
        self.raise_()
        self.activateWindow()
        self.setFocus(Qt.FocusReason.ActiveWindowFocusReason)

    def _rect(self):
        if self._origin is None or self._current is None:
            return QRect()
        return QRect(self._origin, self._current).normalized()

    def paintEvent(self, event):
        if self._background is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap(self.rect(), self._background)
        painter.fillRect(self.rect(), QColor(10, 15, 20, 165))
        selection = self._rect().intersected(self.rect())
        if selection.width() >= 2 and selection.height() >= 2:
            # Ve lai nen sang ben trong vung chon.
            painter.save()
            painter.setClipRect(selection)
            painter.drawPixmap(self.rect(), self._background)
            painter.restore()
            painter.setPen(QPen(QColor("#45bbff"), 2))
            painter.drawRect(selection.adjusted(0, 0, -1, -1))
        else:
            painter.setPen(QColor("white"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Kéo chuột để chọn vùng cần dịch — Esc để hủy")
        painter.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._origin = event.position().toPoint()
            self._current = self._origin
            self._dragging = True
            self.update()
        elif event.button() == Qt.MouseButton.RightButton:
            self._cancel()

    def mouseMoveEvent(self, event):
        if self._dragging:
            self._current = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or not self._dragging:
            return
        self._dragging = False
        self._current = event.position().toPoint()
        selection = self._rect().intersected(self.rect())
        if selection.width() < 12 or selection.height() < 12:
            self._cancel()
            return
        # QScreen.grabWindow() co the cho anh voi devicePixelRatio > 1.
        # Quy doi toa do Qt logical thanh pixel that de khong cat sai o DPI 125/150%.
        x_ratio = self._background.width() / max(1, self.width())
        y_ratio = self._background.height() / max(1, self.height())
        pixel_rect = QRect(
            round(selection.x() * x_ratio),
            round(selection.y() * y_ratio),
            max(1, round(selection.width() * x_ratio)),
            max(1, round(selection.height() * y_ratio)),
        ).intersected(QRect(0, 0, self._background.width(), self._background.height()))
        cropped = self._background.copy(pixel_rect)
        cropped.setDevicePixelRatio(1.0)
        # Global position dung toa do Qt. Floating result cung dung Qt logical.
        global_rect = QRect(self.geometry().topLeft() + selection.topLeft(), selection.size())
        self.hide()
        self.selected.emit(cropped, global_rect)
        self.deleteLater()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self._cancel()
        else:
            super().keyPressEvent(event)

    def _cancel(self):
        self.hide()
        self.cancelled.emit()
        self.deleteLater()
