"""Recognize an image locally, then optionally translate its text.

Static images deliberately bypass OCRTextStabilizer: there are no successive
frames to stabilize. TranslationManager handles cache and Microsoft Translator.
"""
from dataclasses import dataclass
from time import perf_counter
from typing import Any

from src.ocr.rapid_ocr_engine import OCRResult, RapidOCREngine


@dataclass(frozen=True)
class ImageTranslationResult:
    ocr: OCRResult
    translated_text: str | None
    translation_elapsed_ms: float


class ImageTranslationService:
    def __init__(self, ocr_engine=None, translation_manager=None):
        self.ocr_engine = ocr_engine if ocr_engine is not None else RapidOCREngine()
        self.translation_manager = translation_manager

    def recognize_image(self, image: Any) -> OCRResult:
        return self.ocr_engine.recognize(image)

    def translate_image(
        self,
        image: Any,
        source_language: str = "en",
        target_language: str = "vi",
    ) -> ImageTranslationResult:
        ocr = self.recognize_image(image)
        if not ocr.text.strip():
            # No recognized text: no API call and no empty cache entry.
            return ImageTranslationResult(ocr=ocr, translated_text=None, translation_elapsed_ms=0.0)

        if self.translation_manager is None:
            # Delay initialization: OCR-only usage never needs an Azure key.
            from src.core.translation_manager import TranslationManager
            self.translation_manager = TranslationManager(provider="microsoft")

        start = perf_counter()
        translated_text = self.translation_manager.translate(
            ocr.text,
            source_language=source_language,
            target_language=target_language,
        )
        elapsed_ms = (perf_counter() - start) * 1000.0
        return ImageTranslationResult(
            ocr=ocr,
            translated_text=translated_text,
            translation_elapsed_ms=elapsed_ms,
        )
