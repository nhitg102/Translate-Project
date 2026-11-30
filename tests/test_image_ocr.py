import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from src.ocr.rapid_ocr_engine import RapidOCREngine, OCRLine, OCRResult
from src.services.image_translation_service import ImageTranslationService


class TestImageOCR(unittest.TestCase):
    def test_confidence_and_coordinates(self):
        mock_engine = Mock(return_value=SimpleNamespace(
            txts=(" Hello ", "n0ise", "World"),
            scores=(0.99, 0.10, 0.85),
            boxes=(
                ((0, 0), (10, 0), (10, 5), (0, 5)),
                ((0, 6), (10, 6), (10, 10), (0, 10)),
                ((0, 11), (10, 11), (10, 15), (0, 15)),
            ),
        ))
        ocr = RapidOCREngine(confidence_threshold=0.55, engine=mock_engine)
        output = ocr.recognize(b"fake-image")
        self.assertEqual(output.text, "Hello\nWorld")
        self.assertEqual(len(output.lines), 2)
        self.assertEqual(output.lines[0].confidence, 0.99)
        self.assertEqual(output.lines[0].box[0], (0.0, 0.0))
        mock_engine.assert_called_once_with(b"fake-image")

    def test_empty_result(self):
        ocr = RapidOCREngine(engine=Mock(return_value=SimpleNamespace(
            txts=None, scores=None, boxes=None
        )))
        output = ocr.recognize(b"fake-image")
        self.assertEqual(output.text, "")
        self.assertEqual(output.lines, ())

    def test_missing_scores_accepted_without_inventing_confidence(self):
        ocr = RapidOCREngine(engine=Mock(return_value=SimpleNamespace(
            txts=("Hello",), scores=None, boxes=None
        )))
        result = ocr.recognize(b"fake-image")
        self.assertEqual(result.lines[0].confidence, None)

    def test_empty_image_argument(self):
        with self.assertRaises(ValueError):
            RapidOCREngine(engine=Mock()).recognize(None)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError):
                RapidOCREngine(engine=Mock()).recognize(Path(d) / "absent.png")

    def test_unsupported_file_extension(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "data.txt"
            path.write_text("Hi", encoding="utf-8")
            with self.assertRaises(ValueError):
                RapidOCREngine(engine=Mock()).recognize(path)

    def test_reuses_engine(self):
        engine = Mock(return_value=SimpleNamespace(txts=("Hello",), scores=(0.99,), boxes=None))
        ocr = RapidOCREngine(engine=engine)
        ocr.recognize(b"image1")
        ocr.recognize(b"image2")
        self.assertEqual(engine.call_count, 2)

    def test_static_image_translation(self):
        ocr = OCRResult("Hello\nWorld", (OCRLine("Hello"), OCRLine("World")), 10.0)
        engine = Mock(recognize=Mock(return_value=ocr))
        manager = Mock()
        manager.translate.return_value = "Xin chào\nThế giới"
        service = ImageTranslationService(ocr_engine=engine, translation_manager=manager)
        result = service.translate_image("photo.png", "en", "vi")
        self.assertEqual(result.translated_text, "Xin chào\nThế giới")
        manager.translate.assert_called_once_with(
            "Hello\nWorld", source_language="en", target_language="vi"
        )

    def test_blank_ocr_does_not_call_api(self):
        empty = OCRResult("", (), 1.0)
        manager = Mock()
        service = ImageTranslationService(
            ocr_engine=Mock(recognize=Mock(return_value=empty)),
            translation_manager=manager
        )
        result = service.translate_image("blank.png")
        self.assertIsNone(result.translated_text)
        manager.translate.assert_not_called()

    def test_ocr_only_does_not_call_translator(self):
        manager = Mock()
        expected = OCRResult("Hello", (OCRLine("Hello"),), 5.0)
        service = ImageTranslationService(
            ocr_engine=Mock(recognize=Mock(return_value=expected)),
            translation_manager=manager
        )
        self.assertEqual(service.recognize_image("photo.png"), expected)
        manager.translate.assert_not_called()

    def test_invalid_threshold(self):
        with self.assertRaises(ValueError):
            RapidOCREngine(confidence_threshold=1.5)


if __name__ == "__main__":
    unittest.main()
