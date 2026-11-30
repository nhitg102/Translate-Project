"""Local OCR with RapidOCR. Does not call Microsoft Translator or Azure.

Heavy OCR models are loaded only on the first recognition request.
The same engine instance is serialized with a lock (safe baseline for workers).
"""
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from threading import Lock
from time import perf_counter
from typing import Any


SUPPORTED_IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".bmp", ".webp"})
MAX_IMAGE_FILE_BYTES = 25 * 1024 * 1024


@dataclass(frozen=True)
class OCRLine:
    text: str
    confidence: float | None = None
    # Polygon coordinates RELATIVE TO THE IMAGE (not screen).
    box: tuple[tuple[float, float], ...] | None = None


@dataclass(frozen=True)
class OCRResult:
    text: str
    lines: tuple[OCRLine, ...]
    elapsed_ms: float


class RapidOCREngine:
    def __init__(
        self,
        confidence_threshold: float = 0.55,
        engine: Any = None,
        model: str = "small",
        use_cls: bool = True,
        det_limit_side_len: int = 960
    ):
        if (
            not isfinite(confidence_threshold)
            or not 0.0 <= confidence_threshold <= 1.0
        ):
            raise ValueError(
                "confidence_threshold phải từ 0 đến 1."
            )

        if model not in ("tiny", "small"):
            raise ValueError(
                "Model OCR phải là 'tiny' hoặc 'small'."
            )

        if not isinstance(use_cls, bool):
            raise ValueError("use_cls phải là True hoặc False.")

        if det_limit_side_len <= 0:
            raise ValueError(
                "det_limit_side_len phải lớn hơn 0."
            )

        self.confidence_threshold = confidence_threshold
        self.model = model
        self.use_cls = use_cls
        self.det_limit_side_len = det_limit_side_len

        self._engine = engine
        self._lock = Lock()

    @staticmethod
    def _prepare_input(image: Any) -> Any:
        if image is None:
            raise ValueError("Ảnh OCR không được là None.")
        if isinstance(image, (str, Path)):
            path = Path(image).expanduser()
            if not path.is_file():
                raise FileNotFoundError(f"Không tìm thấy ảnh: {path}")
            if path.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
                raise ValueError("Định dạng ảnh chưa hỗ trợ: " + path.suffix)
            if path.stat().st_size > MAX_IMAGE_FILE_BYTES:
                raise ValueError("Ảnh vượt quá giới hạn 25 MB.")
            return str(path)
        # NumPy arrays / image bytes are forwarded without unnecessary copies.
        return image

    @staticmethod
    def _read_box(boxes: Any, index: int):
        if boxes is None:
            return None
        try:
            points = tuple(
                (float(point[0]), float(point[1]))
                for point in boxes[index]
            )
            return points if len(points) == 4 else None
        except (IndexError, TypeError, ValueError):
            return None

    def recognize(self, image: Any) -> OCRResult:
        source = self._prepare_input(image)
        start = perf_counter()

        # RapidOCR initialization and inference are serialized for a shared
        # instance. Higher throughput can later use separate worker instances.
        with self._lock:
            if self._engine is None:
                try:
                    from rapidocr import RapidOCR, ModelType
                except ImportError as exc:
                    raise RuntimeError(
                        "Thiếu RapidOCR. Chạy: python -m pip install -r requirements-ocr.txt"
                    ) from exc
                self._engine = RapidOCR(
                    params={
                        "Det.limit_type": "max",
                        "Det.limit_side_len": self.det_limit_side_len,
                        "Rec.model_type": (
                            ModelType.TINY
                            if self.model == "tiny"
                            else ModelType.SMALL
                        ),
                        "Global.use_cls": self.use_cls,
                    }
                )
            raw = self._engine(source)

        elapsed_ms = (perf_counter() - start) * 1000.0
        texts = getattr(raw, "txts", None) if raw is not None else None
        scores = getattr(raw, "scores", None) if raw is not None else None
        boxes = getattr(raw, "boxes", None) if raw is not None else None
        if texts is None:
            return OCRResult(text="", lines=(), elapsed_ms=elapsed_ms)

        lines = []
        for index, item in enumerate(texts):
            text = str(item).strip()
            if not text:
                continue
            confidence = None
            if scores is not None and index < len(scores):
                confidence = float(scores[index])
                if not isfinite(confidence) or confidence < self.confidence_threshold:
                    continue
            lines.append(
                OCRLine(
                    text=text,
                    confidence=confidence,
                    box=self._read_box(boxes, index),
                )
            )

        return OCRResult(
            text="\n".join(line.text for line in lines),
            lines=tuple(lines),
            elapsed_ms=elapsed_ms,
        )
