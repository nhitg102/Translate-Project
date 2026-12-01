"""Thử capture + OCR màn hình trên Windows; mặc định KHÔNG gọi Azure.

Ví dụ:
  python -m scripts.diagnostics.test_screen_ocr --left 100 --top 100 --width 800 --height 300
  python -m scripts.diagnostics.test_screen_ocr --left 100 --top 100 --width 800 --height 300 --translate
"""
import argparse
import time

from src.capture.screen_capture import ScreenCapture, ScreenRegion
from src.services.screen_ocr_processor import ScreenOCRProcessor


def main():
    parser = argparse.ArgumentParser(description="Test OCR vùng màn hình (Local)")
    parser.add_argument("--left", type=int, default=100)
    parser.add_argument("--top", type=int, default=100)
    parser.add_argument("--width", type=int, default=800)
    parser.add_argument("--height", type=int, default=300)
    parser.add_argument("--frames", type=int, default=12)
    parser.add_argument("--interval", type=float, default=0.5,
                        help="Khoảng cách giữa 2 lần quét, tính bằng giây")
    parser.add_argument("--translate", action="store_true",
                        help="Dịch thật, có thể gọi Azure khi cache miss")
    args = parser.parse_args()
    if args.frames < 1 or args.interval < 0:
        parser.error("--frames >= 1 và --interval >= 0")

    region = ScreenRegion(args.left, args.top, args.width, args.height)
    pipeline = None
    if args.translate:
        from src.core.translation_manager import TranslationManager
        from src.services.ocr_translation_pipeline import OCRTranslationPipeline
        pipeline = OCRTranslationPipeline(
            TranslationManager(provider="microsoft"),
        )

    processor = ScreenOCRProcessor(pipeline=pipeline)
    print("========== SCREEN OCR TEST ==========")
    print(f"Vùng: {region} | Frames: {args.frames}")
    print("Chế độ:", "OCR + TRANSLATE (có thể gọi Azure)" if args.translate else "OCR local")
    total_capture_ms = total_ocr_ms = 0.0
    num_ocr = num_reused = 0

    # Giữ MSS trong suốt phiên thử; lần sau sẽ đưa vòng lặp này vào QThread.
    with ScreenCapture() as capture:
        try:
            for idx in range(1, args.frames + 1):
                started = time.perf_counter()
                image = capture.capture(region)
                capture_ms = (time.perf_counter() - started) * 1000.0
                total_capture_ms += capture_ms
                try:
                    result = processor.process_frame(image)
                except Exception as exc:
                    print(f"Khung {idx}: lỗi xử lý: {type(exc).__name__}: {exc}")
                    # Pipeline tự đặt trạng thái retry cho lỗi dịch.
                    continue

                total_ocr_ms += result.ocr_elapsed_ms
                num_reused += int(result.reused_ocr)
                num_ocr += int(not result.reused_ocr)
                print(
                    f"Frame {idx:02d} | capture {capture_ms:.2f} ms | "
                    f"OCR {result.ocr_elapsed_ms:.2f} ms | "
                    f"reuse={result.reused_ocr}"
                )
                if result.stable_text is not None:
                    print("  Text mới:", repr(result.stable_text))
                    if args.translate:
                        print("  Bản dịch:", repr(result.translated_text))
                        print(f"  Dịch: {result.translation_elapsed_ms:.2f} ms")
                if idx < args.frames:
                    time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\nĐã dừng bởi người dùng.")

    print("========== SUMMARY ==========")
    print(f"OCR thực hiện: {num_ocr} lần | reuse ảnh: {num_reused} lần")
    if num_ocr + num_reused:
        print(f"Capture TB: {total_capture_ms / (num_ocr + num_reused):.2f} ms")
    if num_ocr:
        print(f"OCR TB (gồm lần nạp model đầu tiên): {total_ocr_ms / num_ocr:.2f} ms")


if __name__ == "__main__":
    main()
