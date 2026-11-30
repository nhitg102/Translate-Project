
from PIL import Image
from src.ocr.vietnamese_ocr_engine import VietnameseOCREngine


import unicodedata

def normalize_for_test(text):
    return "\n".join(
        unicodedata.normalize("NFC", line)
        .strip()
        .rstrip(" .!?…")
        for line in text.splitlines()
    )

IMAGE_PATH = r"C:\Users\Admin\Pictures\ocr_vi_line.png"

EXPECTED = (
    "Ứng dụng dịch màn hình thời gian thực.\n"
    "Người chơi nhận được 150 điểm kinh nghiệm.\n"
    "Hãy nhấn nút Bắt đầu để tiếp tục.\n"
    "Tốc độ xử lý và độ chính xác rất quan trọng."
)


def main():
    with Image.open(IMAGE_PATH) as source:
        image = source.convert("RGB")
        image = image.crop((10, 10, 600, 113))

    engine = VietnameseOCREngine(
        det_limit=256,
        scale=3,
        padding=4,
    )
    for i in range(2):
        result = engine.recognize(image)

        print(f"\n========== LẦN {i + 1} ==========")
        print(result.text)
        print(f"\nThời gian: {result.elapsed_ms:.2f} ms")
        print(f"Số dòng: {len(result.lines)}")
        print(
                "Khớp chính tả:",
                normalize_for_test(result.text)
                == normalize_for_test(EXPECTED)
            )


if __name__ == "__main__":
    main()
