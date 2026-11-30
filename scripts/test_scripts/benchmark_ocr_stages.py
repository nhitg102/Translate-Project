"""Benchmark OCR by selecting a captured screen region with PySide6.

Run from the project root after copying to scripts/benchmark_ocr_stages.py:
    python -m scripts.benchmark_ocr_stages --delay 7 --monitor 1
"""

import argparse
import statistics
import time

import numpy as np
from mss import MSS
from rapidocr import RapidOCR
from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QDialog


class RegionSelector(QDialog):
    """Drag a rectangle over a screenshot, press Enter to confirm."""

    def __init__(self, image):
        super().__init__()
        height, width = image.shape[:2]
        qt_image = QImage(
            image.data,
            width,
            height,
            image.strides[0],
            QImage.Format.Format_BGR888,
        ).copy()
        pixmap = QPixmap.fromImage(qt_image)
        self.preview = pixmap.scaled(
            1280,
            720,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.setWindowTitle("Keo chuot chon vung OCR - Enter: chon | Esc: huy")
        self.setFixedSize(self.preview.size())
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.start = None
        self.selection = QRect()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.preview)
        if not self.selection.isNull():
            painter.fillRect(self.selection, QColor(30, 144, 255, 60))
            painter.setPen(QPen(QColor(30, 144, 255), 2))
            painter.drawRect(self.selection)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.start = event.position().toPoint()
            self.selection = QRect(self.start, self.start)
            self.update()

    def mouseMoveEvent(self, event):
        if self.start is not None:
            self.selection = QRect(
                self.start, event.position().toPoint()
            ).normalized()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.start is not None:
                self.selection = QRect(
                    self.start, event.position().toPoint()
                ).normalized()
                self.update()
                self.start = None

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.selection.width() >= 3 and self.selection.height() >= 3:
                self.accept()
            else:
                print("Hay keo chuot chon vung truoc khi nhan Enter.")
        elif event.key() == Qt.Key.Key_Escape:
            self.reject()
        else:
            super().keyPressEvent(event)


def select_screen_region(delay, monitor_index):
    print("\nChuyen qua Notepad/game/cua so can OCR ngay bay gio!")
    for seconds in range(delay, 0, -1):
        print(f"Chup sau {seconds} giay...", flush=True)
        time.sleep(1)

    with MSS() as sct:
        if not 1 <= monitor_index < len(sct.monitors):
            raise ValueError("Chi so man hinh khong hop le.")
        monitor = sct.monitors[monitor_index]
        screenshot = sct.grab(monitor)
        image = np.asarray(screenshot)[:, :, :3].copy()  # BGR

    app = QApplication.instance() or QApplication([])
    selector = RegionSelector(image)
    print("Keo chuot tren anh chup. Enter: xac nhan, Esc: huy.")
    if selector.exec() != QDialog.DialogCode.Accepted:
        raise SystemExit("Da huy chon vung OCR.")

    rect = selector.selection
    original_height, original_width = image.shape[:2]
    preview_width = selector.preview.width()
    preview_height = selector.preview.height()

    x1 = max(0, round(rect.x() * original_width / preview_width))
    y1 = max(0, round(rect.y() * original_height / preview_height))
    x2 = min(original_width, round((rect.x() + rect.width()) * original_width / preview_width))
    y2 = min(original_height, round((rect.y() + rect.height()) * original_height / preview_height))

    if x2 <= x1 or y2 <= y1:
        raise SystemExit("Vung chon khong hop le.")

    print(
        f"Vung chon: left={monitor['left'] + x1}, "
        f"top={monitor['top'] + y1}, "
        f"width={x2 - x1}, height={y2 - y1}"
    )
    return image[y1:y2, x1:x2].copy()


def benchmark(engine, image, use_cls, runs=3):
    times = []
    last_result = None
    for i in range(runs):
        start = time.perf_counter()
        result = engine(image, use_det=True, use_cls=use_cls, use_rec=True)
        elapsed_ms = (time.perf_counter() - start) * 1000
        times.append(elapsed_ms)
        last_result = result
        print(f"\nLan {i + 1}: {elapsed_ms:.2f} ms")
        stages = getattr(result, "elapse_list", None)
        if stages is not None and len(stages) == 3:
            det, cls, rec = stages
            print(f"  Detection: {float(det or 0) * 1000:.2f} ms")
            print(f"  Classification: {float(cls or 0) * 1000:.2f} ms")
            print(f"  Recognition: {float(rec or 0) * 1000:.2f} ms")

    median = statistics.median(times)
    print(f"\nTrung vi: {median:.2f} ms")
    return median, last_result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--delay", type=int, default=7)
    parser.add_argument("--monitor", type=int, default=1)
    args = parser.parse_args()
    if args.delay < 0:
        parser.error("--delay khong duoc am")

    image = select_screen_region(args.delay, args.monitor)
    print("\nDang nap RapidOCR...")
    engine = RapidOCR(params={"Det.limit_type": "max", "Det.limit_side_len": 960})
    engine(image)  # warm up

    print("\n========== CLS ON ==========")
    time_on, _ = benchmark(engine, image, use_cls=True)
    print("\n========== CLS OFF ==========")
    time_off, result_off = benchmark(engine, image, use_cls=False)

    print("\n========== SO SANH ==========")
    print(f"Cls ON: {time_on:.2f} ms")
    print(f"Cls OFF: {time_off:.2f} ms")
    if time_off > 0:
        print(f"He so toc do: {time_on / time_off:.2f} lan")

    print("\n========== OCR TEXT (CLS OFF) ==========")
    texts = getattr(result_off, "txts", None)
    print("\n".join(str(t) for t in texts) if texts is not None and len(texts) else "Khong co chu")


if __name__ == "__main__":
    main()
