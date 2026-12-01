
from pathlib import Path
from time import perf_counter

from PIL import Image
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
    config = Cfg.load_config_from_name(
        "vgg_transformer"
    )
    config["device"] = "cpu"
    config["predictor"]["beamsearch"] = False

    image_paths = [
        IMAGE_DIR / f"line_{i:02d}_3x.png"
        for i in range(1, 5)
    ]

    # Kiểm tra ảnh trước khi nạp model
    for path in image_paths:
        if not path.is_file():
            raise FileNotFoundError(
                f"Không tìm thấy: {path}"
            )

    print("Đang nạp VietOCR...")
    predictor = Predictor(config)

    for index, path in enumerate(image_paths):
        image = Image.open(path).convert("RGB")

        start = perf_counter()
        text = predictor.predict(image)
        elapsed = (perf_counter() - start) * 1000

        print(f"\n========== DÒNG {index + 1} ==========")
        print("Gốc:", EXPECTED[index])
        print("OCR:", text)
        print(f"Thời gian: {elapsed:.2f} ms")

        if text == EXPECTED[index]:
            print("Kết quả: KHỚP HOÀN TOÀN")
        else:
            print("Kết quả: CÓ KHÁC BIỆT")


if __name__ == "__main__":
    main()
