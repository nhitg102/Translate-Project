"""Worker OCR doc JSON line tren stdin; tra ket qua duoi PREFIX.

Chay bang .venv-vietocr. Model Anh (RapidOCR Tiny) va Viet
(VietOCR batch) duoc nap lazy, dung lai trong suot phien UI.
"""
import json
import sys

from src.ocr.rapid_ocr_engine import RapidOCREngine
from src.ocr.vietnamese_ocr_engine import VietnameseOCREngine

PREFIX = "__OCR_RESULT__"


def send(data):
    print(PREFIX + json.dumps(data, ensure_ascii=False), flush=True)


def main():
    engines = {}
    for line in sys.stdin:
        try:
            if not line.strip():
                continue
            request = json.loads(line)
            path = request["image_path"]
            language = request.get("source_language", "vi")
            if language == "vi":
                if "vi" not in engines:
                    engines["vi"] = VietnameseOCREngine(
                        det_limit=256, scale=3, padding=4,
                    )
            elif language == "en":
                if "en" not in engines:
                    engines["en"] = RapidOCREngine(
                        model="tiny", use_cls=False,
                        det_limit_side_len=960,
                    )
            else:
                raise ValueError(f"Ngôn ngữ OCR không hỗ trợ: {language}")

            result = engines[language].recognize(path)
            send({
                "ok": True,
                "source_language": language,
                "text": result.text,
                "line_count": len(result.lines),
                "elapsed_ms": result.elapsed_ms,
            })
        except Exception as exc:
            send({"ok": False, "error": str(exc)})


if __name__ == "__main__":
    main()
