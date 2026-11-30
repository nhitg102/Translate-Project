
import argparse
from pathlib import Path
from statistics import median
from time import perf_counter

from PIL import Image
from rapidocr import RapidOCR


def test_detector(name, params, image):
    print(f"\n========== {name} ==========")

    detector = RapidOCR(params=params)

    times = []
    box_counts = []

    for i in range(5):
        start = perf_counter()

        result = detector(
            image,
            use_det=True,
            use_cls=False,
            use_rec=False,
        )

        elapsed = (perf_counter() - start) * 1000

        boxes = getattr(result, "boxes", None)
        count = 0 if boxes is None else len(boxes)

        times.append(elapsed)
        box_counts.append(count)

        print(
            f"Lan {i + 1}: {elapsed:.2f} ms "
            f"| {count} vung chu"
        )

    print(f"Lan dau: {times[0]:.2f} ms")
    print(
        f"Warm median: {median(times[1:]):.2f} ms"
    )
    print(
        f"So vung chu: {box_counts}"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image")
    parser.add_argument(
        "--roi",
        nargs=4,
        type=int,
        metavar=("X1", "Y1", "X2", "Y2"),
    )
    args = parser.parse_args()

    path = Path(args.image)

    if not path.is_file():
        parser.error(f"Khong tim thay anh: {path}")

    image = Image.open(path).convert("RGB")

    if args.roi:
        x1, y1, x2, y2 = args.roi

        if not (
            0 <= x1 < x2 <= image.width
            and 0 <= y1 < y2 <= image.height
        ):
            parser.error("ROI khong hop le")

        image = image.crop((x1, y1, x2, y2))

    print(f"Kich thuoc anh: {image.size}")

    configurations = [
        (
            "MAC DINH",
            {},
        ),
        (
            "MIN 384",
            {
                "Det.limit_type": "min",
                "Det.limit_side_len": 384,
            },
        ),
        (
            "MIN 256",
            {
                "Det.limit_type": "min",
                "Det.limit_side_len": 256,
            },
        ),
    ]

    for name, params in configurations:
        test_detector(name, params, image)


if __name__ == "__main__":
    main()
