
import argparse
import statistics

from src.capture.screen_capture import (
    ScreenCapture,
    ScreenRegion
)
from src.ocr.rapid_ocr_engine import RapidOCREngine


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--left", type=int, default=100)
    parser.add_argument("--top", type=int, default=100)
    parser.add_argument("--width", type=int, default=800)
    parser.add_argument("--height", type=int, default=300)
    parser.add_argument("--runs", type=int, default=5)

    args = parser.parse_args()

    if args.runs < 1:
        parser.error("--runs phải lớn hơn 0")

    region = ScreenRegion(
        args.left,
        args.top,
        args.width,
        args.height
    )

    print("========== OCR WARM BENCHMARK ==========")

    # Chụp một ảnh để kiểm tra OCR độc lập
    with ScreenCapture() as capture:
        image = capture.capture(region)

    # Chỉ khởi tạo một engine
    ocr = RapidOCREngine()

    print("\n[1] Lần đầu: nạp mô hình + OCR")
    cold_result = ocr.recognize(image)

    print(f"Cold OCR: {cold_result.elapsed_ms:.2f} ms")
    print(f"Văn bản: {cold_result.text!r}")

    print("\n[2] Đo OCR sau khi mô hình đã nạp")

    warm_times = []

    for i in range(args.runs):
        # Gọi trực tiếp để luôn thực hiện OCR.
        # Không sử dụng ScreenOCRProcessor,
        # vì nó có cơ chế bỏ qua ảnh trùng.
        result = ocr.recognize(image)

        warm_times.append(result.elapsed_ms)

        print(
            f"Warm OCR {i + 1:02d}: "
            f"{result.elapsed_ms:.2f} ms"
        )

    print("\n========== SUMMARY ==========")

    print(
        f"Cold OCR: {cold_result.elapsed_ms:.2f} ms"
    )

    print(
        f"Warm trung bình: "
        f"{statistics.mean(warm_times):.2f} ms"
    )

    print(
        f"Warm trung vị: "
        f"{statistics.median(warm_times):.2f} ms"
    )

    print(
        f"Warm nhanh nhất: "
        f"{min(warm_times):.2f} ms"
    )

    print(
        f"Warm chậm nhất: "
        f"{max(warm_times):.2f} ms"
    )


if __name__ == "__main__":
    main()
