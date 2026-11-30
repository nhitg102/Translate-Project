
import argparse
import statistics
import time
from pathlib import Path

from PIL import Image
from vietocr.tool.config import Cfg
from vietocr.tool.predictor import Predictor


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image")
    args = parser.parse_args()
    image_path = Path(args.image).expanduser().resolve()

    if not image_path.is_file():
        parser.error(f"Không tìm thấy ảnh: {image_path}")

    # Ưu tiên chất lượng trước
    config = Cfg.load_config_from_name(
        "vgg_transformer"
    )

    config["device"] = "cpu"
    config["predictor"]["beamsearch"] =  False

    print("Dang nap VietOCR...")

    start = time.perf_counter()
    predictor = Predictor(config)

    print(
        f"Nap model: "
        f"{(time.perf_counter() - start) * 1000:.2f} ms"
    )

    # Ảnh đầu vào chỉ chứa một dòng chữ
    image = Image.open(image_path).convert("RGB")

    print("\n========== VIETOCR ==========")

    times = []

    for i in range(5):
        start = time.perf_counter()

        text = predictor.predict(image)

        elapsed = (
            time.perf_counter() - start
        ) * 1000

        times.append(elapsed)

        print(f"Lan {i + 1}: {elapsed:.2f} ms")
        print(f"Nhan dien: {text}")

    print("\n========== SUMMARY ==========")
    print(
        f"Trung vi: {statistics.median(times):.2f} ms"
    )


if __name__ == "__main__":
    main()
