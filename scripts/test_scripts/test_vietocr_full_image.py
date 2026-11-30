
import argparse
from math import floor, ceil
from pathlib import Path
from time import perf_counter

from PIL import Image, ImageOps
from rapidocr import RapidOCR
from vietocr.tool.config import Cfg
from vietocr.tool.predictor import Predictor


def crop_text_line(image, box, padding=4, scale=3):
    xs = [float(point[0]) for point in box]
    ys = [float(point[1]) for point in box]

    left = max(0, floor(min(xs)) - padding)
    top = max(0, floor(min(ys)) - padding)
    right = min(image.width, ceil(max(xs)) + padding)
    bottom = min(image.height, ceil(max(ys)) + padding)

    crop = image.crop((left, top, right, bottom))

    return crop.resize(
        (crop.width * scale, crop.height * scale),
        Image.Resampling.LANCZOS,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image")
    parser.add_argument(
        "--roi", nargs=4, type=int,
        metavar=("X1", "Y1", "X2", "Y2")
    )
    parser.add_argument(
        "--invert", action="store_true"
    )
    args = parser.parse_args()

    path = Path(args.image).expanduser()

    if not path.is_file():
        parser.error(f"Không tìm thấy ảnh: {path}")

    image = Image.open(path).convert("RGB")

    if args.roi:
        x1, y1, x2, y2 = args.roi
        if not (
            0 <= x1 < x2 <= image.width
            and 0 <= y1 < y2 <= image.height
        ):
            parser.error("Vùng ROI không hợp lệ")
        image = image.crop((x1, y1, x2, y2))

    print("Đang phát hiện dòng chữ...")

    detector = RapidOCR()

    start = perf_counter()
    detected = detector(
        image,
        use_det=True,
        use_cls=False,
        use_rec=False,
    )
    detection_ms = (perf_counter() - start) * 1000

    boxes = getattr(detected, "boxes", None)

    if boxes is None or len(boxes) == 0:
        print("Không tìm thấy dòng chữ nào.")
        return

    # Sắp xếp trên xuống dưới, trái sang phải.
    # Phù hợp với vùng văn bản một cột đang thử.
    boxes = sorted(
        boxes,
        key=lambda b: (
            min(float(p[1]) for p in b),
            min(float(p[0]) for p in b),
        ),
    )

    crops = [
        crop_text_line(image, box)
        for box in boxes
    ]

    if args.invert:
        crops = [
            ImageOps.invert(crop)
            for crop in crops
        ]

    print(f"Phát hiện: {len(crops)} vùng chữ")
    print("Đang nạp VietOCR...")

    config = Cfg.load_config_from_name(
        "vgg_transformer"
    )
    config["device"] = "cpu"
    config["predictor"]["beamsearch"] = False

    predictor = Predictor(config)

    start = perf_counter()
    texts = predictor.predict_batch(crops)
    recognition_ms = (perf_counter() - start) * 1000

    print("\n========== KẾT QUẢ ==========")

    for i, text in enumerate(texts, 1):
        print(f"Dòng {i}: {text}")

    print("\n========== VĂN BẢN ==========")
    print("\n".join(texts))

    print("\n========== HIỆU NĂNG ==========")
    print(f"Detection: {detection_ms:.2f} ms")
    print(f"Recognition: {recognition_ms:.2f} ms")
    print(
        f"Tổng OCR: "
        f"{detection_ms + recognition_ms:.2f} ms"
    )


if __name__ == "__main__":
    main()
