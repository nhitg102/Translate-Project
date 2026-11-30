
from pathlib import Path
from time import perf_counter
from statistics import median

from PIL import Image, ImageOps
from vietocr.tool.config import Cfg
from vietocr.tool.predictor import Predictor


IMAGE_DIR = Path(r"C:\Users\Admin\Pictures")

EXPECTED = [
    "Ứng dụng dịch màn hình thời gian thực.",
    "Người chơi nhận được 150 điểm kinh nghiệm.",
    "Hãy nhấn nút Bắt đầu để tiếp tục.",
    "Tốc độ xử lý và độ chính xác rất quan trọng."
]


def main():
    paths = [
        IMAGE_DIR / f"line_{i:02d}_3x.png"
        for i in range(1, 5)
    ]

    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)

    images = [
        ImageOps.invert(
            Image.open(path).convert("RGB")
        )
        for path in paths
    ]

    config = Cfg.load_config_from_name("vgg_transformer")
    config["device"] = "cpu"
    config["predictor"]["beamsearch"] = False

    predictor = Predictor(config)

    if not hasattr(predictor, "predict_batch"):
        print("Ban VietOCR nay chua ho tro predict_batch.")
        return

    # Warm-up
    predictor.predict(images[0])
    predictor.predict_batch(images)

    seq_times = []
    batch_times = []

    for _ in range(3):
        start = perf_counter()
        sequential = [
            predictor.predict(img) for img in images
        ]
        seq_times.append(
            (perf_counter() - start) * 1000
        )

        start = perf_counter()
        batched = predictor.predict_batch(images)
        batch_times.append(
            (perf_counter() - start) * 1000
        )

    print("\n========== PERFORMANCE ==========")
    print(f"Sequential: {median(seq_times):.2f} ms")
    print(f"Batch:      {median(batch_times):.2f} ms")

    print("\n========== ACCURACY ==========")
    for i, (expected, seq, batch) in enumerate(
        zip(EXPECTED, sequential, batched), start=1
    ):
        print(f"\nDong {i}")
        print("Goc:  ", expected)
        print("Tung dong:", seq)
        print("Batch:    ", batch)
        print("Batch khop hoan toan:", batch == expected)
        print("Batch giong sequential:", batch == seq)


if __name__ == "__main__":
    main()
