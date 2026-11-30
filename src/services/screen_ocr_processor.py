"""Xử lý từng khung hình màn hình: bỏ qua ảnh giống hệt, OCR, ổn định chữ.

Khi có pipeline: dịch bằng OCRTranslationPipeline đã có (giữ retry + cache).
Khi không có pipeline: chỉ nhận diện chữ, KHÔNG gọi Azure.
"""
from dataclasses import dataclass
from time import perf_counter

import numpy as np

from src.ocr.rapid_ocr_engine import RapidOCREngine
from src.ocr.text_stabilizer import OCRTextStabilizer


@dataclass(frozen=True)
class ScreenFrameResult:
    source_text: str
    stable_text: str | None
    translated_text: str | None
    ocr_elapsed_ms: float
    translation_elapsed_ms: float
    reused_ocr: bool


class ScreenOCRProcessor:
    def __init__(
        self,
        ocr_engine=None,
        pipeline=None,
        stable_frames: int = 2,
    ):
        self.ocr_engine = ocr_engine if ocr_engine is not None else RapidOCREngine()
        self.pipeline = pipeline
        self.stabilizer = (
            None if pipeline is not None
            else OCRTextStabilizer(stable_frames=stable_frames)
        )
        self._previous_frame = None
        self._previous_ocr = None

    def process_frame(self, frame: np.ndarray) -> ScreenFrameResult:
        if not isinstance(frame, np.ndarray) or frame.ndim != 3 or frame.shape[2] != 3:
            raise ValueError("Ảnh đầu vào phải là NumPy BGR H x W x 3.")
        if frame.size == 0 or frame.dtype != np.uint8:
            raise ValueError("Ảnh đầu vào phải có pixels uint8 và không rỗng.")

        same_pixels = (
            self._previous_frame is not None
            and np.array_equal(self._previous_frame, frame)
        )
        if same_pixels:
            ocr = self._previous_ocr
            ocr_ms = 0.0
        else:
            ocr = self.ocr_engine.recognize(frame)
            ocr_ms = ocr.elapsed_ms
            self._previous_frame = frame.copy()
            self._previous_ocr = ocr

        translated = None
        stable_text = None
        translation_ms = 0.0
        if self.pipeline is not None:
            started = perf_counter()
            # Pipeline đã tích hợp Stabilizer, Cache, retry và Translator.
            result = self.pipeline.process_frame(ocr.text)
            translation_ms = (perf_counter() - started) * 1000.0
            if result is not None:
                stable_text = result.source_text
                translated = result.translated_text
        else:
            stable_text = self.stabilizer.update(ocr.text)

        return ScreenFrameResult(
            source_text=ocr.text,
            stable_text=stable_text,
            translated_text=translated,
            ocr_elapsed_ms=ocr_ms,
            translation_elapsed_ms=translation_ms,
            reused_ocr=same_pixels,
        )

    def reset(self):
        self._previous_frame = None
        self._previous_ocr = None
        if self.pipeline is not None:
            self.pipeline.reset()
        else:
            self.stabilizer.reset()
