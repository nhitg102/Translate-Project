"""Chụp vùng màn hình với một MSS instance tái sử dụng trong phiên capture."""
from dataclasses import dataclass
from typing import Any
import numpy as np


@dataclass(frozen=True)
class ScreenRegion:
    left: int
    top: int
    width: int
    height: int

    def __post_init__(self):
        if not all(isinstance(value, int) and not isinstance(value, bool)
                   for value in (self.left, self.top, self.width, self.height)):
            raise ValueError("Tọa độ và kích thước vùng chụp phải là số nguyên.")
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Chiều rộng và chiều cao phải lớn hơn 0.")

    def to_dict(self):
        return {
            "left": self.left,
            "top": self.top,
            "width": self.width,
            "height": self.height,
        }


class ScreenCapture:
    def __init__(self, mss_factory=None):
        # Dependency injection cho unit test: không cần màn hình thật.
        self._factory = mss_factory
        self._sct: Any = None

    def __enter__(self):
        if self._sct is not None:
            raise RuntimeError("Phiên capture đã được mở.")
        if self._factory is None:
            try:
                from mss import MSS
            except ImportError as exc:
                raise RuntimeError(
                    "Thiếu MSS. Chạy: python -m pip install -r requirements-screen.txt"
                ) from exc
            factory = MSS
        else:
            factory = self._factory
        self._sct = factory()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if self._sct is not None:
            try:
                self._sct.close()
            finally:
                self._sct = None

    def capture(self, region: ScreenRegion) -> np.ndarray:
        if self._sct is None:
            raise RuntimeError("Cần dùng ScreenCapture trong khối with.")
        if not isinstance(region, ScreenRegion):
            raise TypeError("region phải là ScreenRegion.")

        screenshot = self._sct.grab(region.to_dict())
        # MSS công bố NumPy array interface: H x W x 4, BGRA uint8.
        pixels = np.asarray(screenshot)
        if (pixels.dtype != np.uint8 or pixels.ndim != 3
                or pixels.shape != (region.height, region.width, 4)):
            raise ValueError("Dữ liệu ảnh trả về từ MSS không hợp lệ.")
        # Bỏ alpha và copy sang BGR liền mạch cho RapidOCR.
        return pixels[:, :, :3].copy()
