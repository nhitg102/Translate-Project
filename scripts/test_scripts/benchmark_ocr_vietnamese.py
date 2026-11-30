
import argparse
import statistics
import time
from pathlib import Path

from rapidocr import (
    RapidOCR,
    OCRVersion,
    ModelType,
    LangRec,
)


def run_benchmark(name, image_path, params, runs=5):
    print(f"\n========== {name} ==========")

    engine = RapidOCR(params=params)

    # Warm-up, không tính thời gian khởi tạo model
    engine(str(image_path))

    times = []
    last_result = None

    for i in range(runs):
        start = time.perf_counter()

        result = engine(str(image_path))

        elapsed_ms = (
            time.perf_counter() - start
        ) * 1000

        times.append(elapsed_ms)
        last_result = result

        print(
            f"Lần {i + 1}: "
            f"{elapsed_ms:.2f} ms"
        )

    median_ms = statistics.median(times)

    print(f"\nWarm trung vị: {median_ms:.2f} ms")

    print("\n--- VĂN BẢN NHẬN DIỆN ---")

    texts = getattr(last_result, "txts", None)

    if texts is not None and len(texts) > 0:
        print("\n".join(str(t) for t in texts))
    else:
        print("Không phát hiện văn bản.")

    return median_ms


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image")
    args = parser.parse_args()

    image_path = Path(args.image)

    if not image_path.is_file():
        parser.error("Không tìm thấy ảnh.")

    common = {
        "Det.limit_type": "max",
        "Det.limit_side_len": 960,
        "Global.use_cls": False,
    }

    # Model đang dùng cho chế độ nhanh
    tiny_params = {
        **common,
        "Rec.ocr_version": OCRVersion.PPOCRV6,
        "Rec.model_type": ModelType.TINY,
        "Rec.lang_type": LangRec.CH,
    }

    # Model Latin PP-OCRv5 hỗ trợ tiếng Việt
    latin_params = {
        **common,
        "Rec.ocr_version": OCRVersion.PPOCRV5,
        "Rec.lang_type": LangRec.LATIN,
        "Rec.model_type": ModelType.MOBILE,
    }

    tiny_time = run_benchmark(
        "PP-OCRv6 TINY",
        image_path,
        tiny_params
    )

    latin_time = run_benchmark(
        "PP-OCRv5 LATIN MOBILE",
        image_path,
        latin_params
    )

    print("\n========== SO SÁNH ==========")

    print(f"Tiny: {tiny_time:.2f} ms")
    print(f"Latin: {latin_time:.2f} ms")

    print(
        f"Tỷ lệ thời gian Tiny/Latin: "
        f"{tiny_time / latin_time:.2f}"
    )


if __name__ == "__main__":
    main()
