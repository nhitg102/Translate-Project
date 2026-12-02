"""OCR JSON-lines worker: a single process keeps models and recent OCR results warm.

This subprocess NEVER calls Azure or stores API keys. The parent UI sends image path
and source language; the worker returns recognized text only.
"""
from collections import OrderedDict
from hashlib import blake2b
import json
import os
from pathlib import Path
import sys
from time import perf_counter

from src.ocr.rapid_ocr_engine import RapidOCREngine
from src.ocr.vietnamese_ocr_engine import VietnameseOCREngine

PREFIX = "__OCR_RESULT__"
CACHE_LIMIT = 24


def send(data):
    print(PREFIX + json.dumps(data, ensure_ascii=False), flush=True)


def _cache_key(path: str, language: str) -> tuple[str, str]:
    """Content hash: identical images still hit cache if copied to a new path.

    Stream the image to avoid loading potentially large files fully into RAM.
    """
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy ảnh: {file_path}")
    digest = blake2b(digest_size=16)
    with file_path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            digest.update(block)
    return language, digest.hexdigest()


def warm_model(engine, language):
    """Load weights AND execute an initial inference in a subprocess."""
    started = perf_counter()
    if language == "vi":
        engine.warmup()
        # The first real VietOCR batch still depends on actual line count.
    else:
        # RapidOCR is lazy: actually invoke it on a synthetic text image.
        # Using np.ndarray matches RapidOCR's supported input convention.
        import numpy as np
        from PIL import Image, ImageDraw, ImageFont
        canvas = Image.new("RGB", (640, 110), "white")
        draw = ImageDraw.Draw(canvas)
        try:
            font = ImageFont.truetype("arial.ttf", 42)
        except OSError:
            try:
                font = ImageFont.load_default(size=36)
            except TypeError:
                font = ImageFont.load_default()
        draw.text((20, 15), "Hello World 12345", fill="black", font=font)
        engine.recognize(np.asarray(canvas))
    return (perf_counter() - started) * 1000


def main():
    engines = {}
    cache = OrderedDict()

    def get_engine(language):
        if language not in engines:
            if language == "vi":
                engines[language] = VietnameseOCREngine(
                    det_limit=256, scale=3, padding=4,
                )
            elif language == "en":
                engines[language] = RapidOCREngine(
                    model="tiny", use_cls=False,
                    det_limit_side_len=960,
                )
            else:
                raise ValueError(f"Ngôn ngữ OCR không hỗ trợ: {language}")
        return engines[language]

    for line in sys.stdin:
        request = None
        try:
            if not line.strip():
                continue
            request = json.loads(line)
            language = request.get("source_language", "vi")
            command = request.get("command", "recognize")
            engine = get_engine(language)

            if command == "warmup":
                elapsed = warm_model(engine, language)
                send({
                    "ok": True, "warmup": True,
                    "source_language": language,
                    "elapsed_ms": elapsed, "worker_pid": os.getpid(),
                })
                continue
            if command != "recognize":
                raise ValueError(f"Lệnh OCR không hợp lệ: {command}")

            path = request["image_path"]
            request_id = request.get("request_id")
            started = perf_counter()
            key = _cache_key(path, language)
            if key in cache:
                data = cache[key]
                cache.move_to_end(key)
                send({**data, "cached": True, "request_id": request_id,
                      "elapsed_ms": (perf_counter() - started) * 1000,
                      "worker_pid": os.getpid()})
                continue

            result = engine.recognize(path)
            data = {
                "ok": True,
                "source_language": language,
                "text": result.text,
                "line_count": len(result.lines),
            }
            cache[key] = data
            cache.move_to_end(key)
            if len(cache) > CACHE_LIMIT:
                cache.popitem(last=False)

            send({**data, "cached": False, "request_id": request_id,
                  "elapsed_ms": (perf_counter() - started) * 1000,
                  "worker_pid": os.getpid()})
        except Exception as exc:
            response = {"ok": False, "error": str(exc), "worker_pid": os.getpid()}
            # Important: a failed warmup must be reported as a warmup failure.
            if isinstance(request, dict):
                if request.get("command") == "warmup":
                    response["warmup"] = True
                if "request_id" in request:
                    response["request_id"] = request["request_id"]
            send(response)


if __name__ == "__main__":
    main()
