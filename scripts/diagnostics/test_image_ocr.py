"""OCR image test. Only --translate makes a translation request to Azure.

Usage:
  python -m scripts.diagnostics.test_image_ocr "C:\\path\\to\\image.png"
  python -m scripts.diagnostics.test_image_ocr "C:\\path\\to\\image.png" --translate
"""
import argparse

from src.services.image_translation_service import ImageTranslationService


def main():
    parser = argparse.ArgumentParser(description="Thử OCR ảnh (Local, CPU)")
    parser.add_argument("image", help="Đường dẫn file PNG/JPG/JPEG/BMP/WEBP")
    parser.add_argument(
        "--translate", action="store_true",
        help="Dịch bằng TranslationManager (có thể gọi Azure nếu cache miss)",
    )
    parser.add_argument("--source", default="en", help="Ngôn ngữ nguồn, mặc định en")
    parser.add_argument("--target", default="vi", help="Ngôn ngữ đích, mặc định vi")
    args = parser.parse_args()

    service = ImageTranslationService()
    if not args.translate:
        result = service.recognize_image(args.image)
        print("========== LOCAL OCR ==========")
        print("Văn bản:\n" + (result.text or "(không phát hiện chữ)"))
        print(f"Số dòng: {len(result.lines)}")
        print(f"Thời gian OCR (gồm khởi tạo lần đầu): {result.elapsed_ms:.2f} ms")
        return

    result = service.translate_image(
        args.image,
        source_language=args.source,
        target_language=args.target,
    )
    print("========== OCR + TRANSLATION ==========")
    print("Gốc:\n" + (result.ocr.text or "(không phát hiện chữ)"))
    print("Bản dịch:\n" + (result.translated_text or "(không có)"))
    print(f"OCR: {result.ocr.elapsed_ms:.2f} ms")
    print(f"Dịch (bao gồm cache/API): {result.translation_elapsed_ms:.2f} ms")


if __name__ == "__main__":
    main()
