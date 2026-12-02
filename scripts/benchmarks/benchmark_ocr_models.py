"""Compare RapidOCR PP-OCRv6 small and tiny recognition models on one ROI.

Copy this file to Translate-Project/scripts/benchmark_ocr_models.py.
Requires scripts/benchmark_ocr_stages.py with select_screen_region(delay, monitor_index).
Run: python -m scripts.benchmarks.benchmark_ocr_models --delay 7 --runs 3
"""
import argparse
import statistics
import time

from rapidocr import ModelType, RapidOCR
from scripts.benchmarks.benchmark_ocr_stages import select_screen_region


def evaluate(label, model_type, image, runs):
    print(f"\n========== {label} ==========")
    engine = RapidOCR(params={
        "Det.limit_type": "max",
        "Det.limit_side_len": 960,
        "Rec.model_type": model_type,
    })

    # First call loads the model; exclude it from warm performance.
    print("Warm-up: dang nap model (co the tai model moi trong lan dau)...", flush=True)
    start = time.perf_counter()
    engine(image, use_det=True, use_cls=False, use_rec=True)
    print(f"Warm-up: {(time.perf_counter() - start) * 1000:.2f} ms")

    times = []
    rec_times = []
    last_result = None
    for i in range(1, runs + 1):
        start = time.perf_counter()
        result = engine(image, use_det=True, use_cls=False, use_rec=True)
        elapsed = (time.perf_counter() - start) * 1000
        times.append(elapsed)
        last_result = result
        stages = getattr(result, "elapse_list", None)
        if stages is not None and len(stages) == 3:
            det, cls, rec = stages
            rec_ms = float(rec or 0) * 1000
            rec_times.append(rec_ms)
            print(f"Lan {i:02}: Tong={elapsed:.2f} ms | Det={float(det or 0)*1000:.2f} ms | Rec={rec_ms:.2f} ms")
        else:
            print(f"Lan {i:02}: Tong={elapsed:.2f} ms")

    median = statistics.median(times)
    print(f"Warm trung vi: {median:.2f} ms")
    if rec_times:
        print(f"Recognition trung vi: {statistics.median(rec_times):.2f} ms")

    print("\n--- VAN BAN NHAN DIEN ---")
    texts = getattr(last_result, "txts", None) if last_result is not None else None
    if texts is not None and len(texts):
        for line in texts:
            print(line)
    else:
        print("Khong phat hien chu")
    return median


def main():
    parser = argparse.ArgumentParser(description="Benchmark RapidOCR v6 Small vs Tiny, same screenshot")
    parser.add_argument("--delay", type=int, default=7)
    parser.add_argument("--monitor", type=int, default=1)
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()
    if args.delay < 0 or args.runs < 1:
        parser.error("delay >= 0 va runs >= 1")

    image = select_screen_region(args.delay, args.monitor)
    print(f"Vung OCR duoc chon: {image.shape[1]} x {image.shape[0]} pixels")
    print("Cung mot anh, tat Classification, chi doi model Recognition")

    small = evaluate("PP-OCRv6 REC SMALL", ModelType.SMALL, image, args.runs)
    tiny = evaluate("PP-OCRv6 REC TINY", ModelType.TINY, image, args.runs)
    print("\n========== KET QUA ==========")
    print(f"Small: {small:.2f} ms | Tiny: {tiny:.2f} ms")
    if tiny > 0:
        print(f"Tiny nhanh hon Small: {small / tiny:.2f} lan")
    print("Hay so sanh VAN BAN NHAN DIEN; nhanh hon nhung sai chu thi chua dat.")


if __name__ == "__main__":
    main()
