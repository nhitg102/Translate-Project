
import argparse
from statistics import median
from PIL import Image
import torch

from src.ocr.vietnamese_ocr_engine import VietnameseOCREngine


IMAGE_PATH = r"C:\Users\Admin\Pictures\ocr_vi_line.png"

EXPECTED = (
    "Ứng dụng dịch màn hình thời gian thực.\n"
    "Người chơi nhận được 150 điểm kinh nghiệm.\n"
    "Hãy nhấn nút Bắt đầu để tiếp tục.\n"
    "Tốc độ xử lý và độ chính xác rất quan trọng."
)


def normalize(text):
    return "\n".join(
        line.strip().rstrip(" .!?…")
        for line in text.splitlines()
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--threads",
        type=int,
        required=True,
    )
    args = parser.parse_args()

    if args.threads < 1:
        parser.error("threads phải lớn hơn 0")

    # Phải thiết lập trước khi chạy model
    torch.set_num_threads(args.threads)

    print("CPU threads:", torch.get_num_threads())

    with Image.open(IMAGE_PATH) as source:
        image = source.convert("RGB")
        image = image.crop((10, 10, 600, 113))

    engine = VietnameseOCREngine(
        det_limit=256,
        scale=3,
        padding=4,
    )

    warm_times = []
    correct = True

    for i in range(5):
        result = engine.recognize(image)

        matched = normalize(result.text) == normalize(EXPECTED)
        correct = correct and matched

        print(
            f"Lần {i + 1}: "
            f"{result.elapsed_ms:.2f} ms | "
            f"Chính tả: {matched}"
        )

        # Bỏ lần đầu vì phải nạp model
        if i > 0:
            warm_times.append(result.elapsed_ms)

    print("\n========== SUMMARY ==========")
    print("Threads:", args.threads)
    print(f"Warm median: {median(warm_times):.2f} ms")
    print("Chính tả tất cả lần:", correct)


if __name__ == "__main__":
    main()
