
import time
import statistics

from rapidocr import RapidOCR

from src.capture.screen_capture import (
    ScreenCapture,
    ScreenRegion
)


def main():
    region = ScreenRegion(
        left=100,
        top=100,
        width=800,
        height=300
    )

    print("========== OPTIMIZED OCR ==========")

    # Chụp một ảnh cố định để đo OCR
    with ScreenCapture() as capture:
        image = capture.capture(region)

    # Thử loại bỏ việc phóng to ảnh không cần thiết
    ocr = RapidOCR(
        params={
            "Det.limit_type": "max",
            "Det.limit_side_len": 960
        }
    )

    times = []
    last_result = None

    for i in range(6):
        start = time.perf_counter()

        last_result = ocr(image)

        elapsed = (
            time.perf_counter() - start
        ) * 1000

        if i == 0:
            print(f"Cold OCR: {elapsed:.2f} ms")
        else:
            times.append(elapsed)
            print(
                f"Warm OCR {i:02d}: "
                f"{elapsed:.2f} ms"
            )

    print("\n========== SUMMARY ==========")

    average = statistics.mean(times)

    print(f"Warm TB: {average:.2f} ms")
    print(f"Warm trung vi: {statistics.median(times):.2f} ms")

    print("\n========== OCR TEXT ==========")

    if last_result is not None:
        texts = getattr(last_result, "txts", None)

        if texts is not None:
            print("\n".join(str(t) for t in texts))
        else:
            print("Khong phat hien van ban.")

    print("\nSo voi baseline 4776.08 ms:")

    if average > 0:
        print(f"He so cai thien: {4776.08 / average:.2f} lan")


if __name__ == "__main__":
    main()
