
"""Vietnamese OCR: RapidOCR detection + VietOCR recognition."""

from math import ceil, floor
from pathlib import Path
from os import cpu_count
from threading import Lock
from time import perf_counter

from PIL import Image, ImageOps

from src.ocr.rapid_ocr_engine import OCRLine, OCRResult


class VietnameseOCREngine:
    def __init__(
        self,
        det_limit=256,
        scale=3,
        padding=6,
        invert=False,
    ):
        if det_limit <= 0 or scale <= 0 or padding < 0:
            raise ValueError("Thông số OCR không hợp lệ.")

        self.det_limit = det_limit
        self.scale = scale
        self.padding = padding
        self.invert = invert

        self._detector = None
        self._recognizer = None
        self._lock = Lock()

    def _load_detector(self):
        if self._detector is None:
            from rapidocr import RapidOCR

            self._detector = RapidOCR(
                params={
                    "Det.limit_type": "min",
                    "Det.limit_side_len": self.det_limit,
                }
            )

    def _load_recognizer(self):
        if self._recognizer is None:
            # Cấu hình CPU trước khi tạo model VietOCR.
            # Benchmark thực tế trên máy dev: 4 threads giữ nguyên chính tả.
            import torch
            torch.set_num_threads(min(4, max(1, cpu_count() or 4)))

            from vietocr.tool.config import Cfg
            from vietocr.tool.predictor import Predictor

            config = Cfg.load_config_from_name(
                "vgg_transformer"
            )
            config["device"] = "cpu"
            config["predictor"]["beamsearch"] = False

            self._recognizer = Predictor(config)

    def warmup(self) -> float:
        """Nạp sẵn model để lần OCR đầu không phải đợi khởi tạo.

        Có thể gọi từ tiến trình OCR phụ khi người dùng chọn nguồn tiếng Việt.
        Việc nạp chỉ xảy ra một lần trong vòng đời engine.
        """
        start = perf_counter()
        with self._lock:
            self._load_detector()
            self._load_recognizer()
        return (perf_counter() - start) * 1000.0

    @staticmethod
    def _prepare_image(image):
        if isinstance(image, Image.Image):
            return image.convert("RGB")

        if isinstance(image, (str, Path)):
            path = Path(image).expanduser()

            if not path.is_file():
                raise FileNotFoundError(path)

            with Image.open(path) as source:
                return source.convert("RGB")

        raise TypeError(
            "Ảnh phải là đường dẫn hoặc PIL.Image."
        )

    def _crop_line(self, image, box):
        points = [
            (float(point[0]), float(point[1]))
            for point in box
        ]

        xs = [point[0] for point in points]
        ys = [point[1] for point in points]

        left = max(0, floor(min(xs)) - self.padding)
        top = max(0, floor(min(ys)) - self.padding)
        right = min(
            image.width,
            ceil(max(xs)) + self.padding,
        )
        bottom = min(
            image.height,
            ceil(max(ys)) + self.padding,
        )

        if right <= left or bottom <= top:
            return None

        crop = image.crop((left, top, right, bottom))

        crop = crop.resize(
            (
                crop.width * self.scale,
                crop.height * self.scale,
            ),
            Image.Resampling.LANCZOS,
        )

        if self.invert:
            crop = ImageOps.invert(crop)

        return crop

    def recognize(self, image) -> OCRResult:
        source = self._prepare_image(image)
        start = perf_counter()

        # Tránh nhiều worker sử dụng cùng model đồng thời
        with self._lock:
            self._load_detector()

            det_start = perf_counter()

            detected = self._detector(
                source,
                use_det=True,
                use_cls=False,
                use_rec=False,
            )

            det_ms = (perf_counter() - det_start) * 1000

            print(f"[OCR] Detection: {det_ms:.2f} ms")

            boxes = getattr(detected, "boxes", None)

            if boxes is None or len(boxes) == 0:
                return OCRResult(
                    text="",
                    lines=(),
                    elapsed_ms=(
                        perf_counter() - start
                    ) * 1000,
                )

            # Sắp xếp từ trên xuống dưới.
            # Phù hợp với văn bản một cột.
            sorted_boxes = sorted(
                boxes,
                key=lambda box: (
                    sum(
                        float(point[1])
                        for point in box
                    ) / len(box),
                    min(
                        float(point[0])
                        for point in box
                    ),
                ),
            )

            crops = []
            valid_boxes = []

            for box in sorted_boxes:
                crop = self._crop_line(source, box)

                if crop is not None:
                    crops.append(crop)
                    valid_boxes.append(box)

            if not crops:
                return OCRResult(
                    text="",
                    lines=(),
                    elapsed_ms=(
                        perf_counter() - start
                    ) * 1000,
                )

            self._load_recognizer()

            rec_start = perf_counter()

            texts = self._recognizer.predict_batch(crops)

            rec_ms = (perf_counter() - rec_start) * 1000

            print(f"[OCR] Recognition: {rec_ms:.2f} ms")

            if len(texts) != len(valid_boxes):
                raise RuntimeError(
                    "Số kết quả VietOCR không khớp số vùng chữ."
                )

            lines = []

            for text, box in zip(texts, valid_boxes):
                text = str(text).strip()

                if not text:
                    continue

                points = tuple(
                    (float(p[0]), float(p[1]))
                    for p in box
                )

                lines.append(
                    OCRLine(
                        text=text,
                        confidence=None,
                        box=points,
                    )
                )

        return OCRResult(
            text="\n".join(line.text for line in lines),
            lines=tuple(lines),
            elapsed_ms=(
                perf_counter() - start
            ) * 1000,
        )
