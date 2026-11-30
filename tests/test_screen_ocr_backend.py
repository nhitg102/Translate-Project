import unittest
from unittest.mock import Mock
from types import SimpleNamespace

import numpy as np

from src.capture.screen_capture import ScreenCapture, ScreenRegion
from src.ocr.rapid_ocr_engine import OCRResult, OCRLine
from src.services.screen_ocr_processor import ScreenOCRProcessor


class TestScreenCapture(unittest.TestCase):
    def test_invalid_region(self):
        with self.assertRaises(ValueError):
            ScreenRegion(0, 0, 0, 100)
        with self.assertRaises(ValueError):
            ScreenRegion(0, 0, 10, -1)

    def test_capture_before_open(self):
        with self.assertRaises(RuntimeError):
            ScreenCapture(mss_factory=Mock()).capture(ScreenRegion(0, 0, 2, 2))

    def test_bgra_to_bgr_and_reuse_mss(self):
        raw = np.array([[[2, 3, 4, 255], [6, 7, 8, 255]]], dtype=np.uint8)
        client = Mock()
        client.grab.return_value = raw
        factory = Mock(return_value=client)
        with ScreenCapture(mss_factory=factory) as capture:
            img = capture.capture(ScreenRegion(50, 20, 2, 1))
            capture.capture(ScreenRegion(50, 20, 2, 1))
        self.assertEqual(img.shape, (1, 2, 3))
        self.assertEqual(img[0, 0].tolist(), [2, 3, 4])
        factory.assert_called_once()
        self.assertEqual(client.grab.call_count, 2)
        client.close.assert_called_once()


class TestScreenOCRProcessor(unittest.TestCase):
    def test_same_pixels_only_one_ocr_and_stable_text(self):
        ocr = Mock()
        ocr.recognize.return_value = OCRResult("Hello", (OCRLine("Hello"),), 7.0)
        processor = ScreenOCRProcessor(ocr_engine=ocr)
        frame = np.zeros((4, 5, 3), dtype=np.uint8)
        first = processor.process_frame(frame)
        second = processor.process_frame(frame.copy())
        third = processor.process_frame(frame.copy())
        self.assertIsNone(first.stable_text)
        self.assertEqual(second.stable_text, "Hello")
        self.assertIsNone(third.stable_text)
        self.assertTrue(second.reused_ocr)
        self.assertEqual(second.ocr_elapsed_ms, 0)
        ocr.recognize.assert_called_once()

    def test_changed_pixels_trigger_ocr_but_text_still_filtered(self):
        ocr = Mock()
        ocr.recognize.side_effect = [
            OCRResult("Hello", (), 1.0),
            OCRResult("Hell0", (), 2.0),
            OCRResult("Hello", (), 3.0),
        ]
        processor = ScreenOCRProcessor(ocr_engine=ocr)
        frames = [np.full((2, 2, 3), n, dtype=np.uint8) for n in (1, 2, 3)]
        output = [processor.process_frame(frame).stable_text for frame in frames]
        self.assertEqual(output, [None, None, None])
        self.assertEqual(ocr.recognize.call_count, 3)

    def test_pipeline_calls_translation_only_after_stability(self):
        from src.services.ocr_translation_pipeline import OCRTranslationPipeline
        manager = Mock()
        manager.translate.return_value = "Xin chào"
        pipeline = OCRTranslationPipeline(manager)
        ocr = Mock()
        ocr.recognize.return_value = OCRResult("Hello", (), 2.0)
        processor = ScreenOCRProcessor(ocr_engine=ocr, pipeline=pipeline)
        frame = np.zeros((2, 2, 3), dtype=np.uint8)
        self.assertIsNone(processor.process_frame(frame).translated_text)
        self.assertEqual(processor.process_frame(frame).translated_text, "Xin chào")
        self.assertIsNone(processor.process_frame(frame).translated_text)
        manager.translate.assert_called_once_with("Hello")

    def test_reset_enables_reemit(self):
        ocr = Mock()
        ocr.recognize.return_value = OCRResult("Hello", (), 1.0)
        processor = ScreenOCRProcessor(ocr_engine=ocr)
        frame = np.zeros((2, 2, 3), dtype=np.uint8)
        processor.process_frame(frame)
        self.assertEqual(processor.process_frame(frame).stable_text, "Hello")
        processor.reset()
        self.assertIsNone(processor.process_frame(frame).stable_text)
        self.assertEqual(processor.process_frame(frame).stable_text, "Hello")

    def test_invalid_frame(self):
        processor = ScreenOCRProcessor(ocr_engine=Mock())
        with self.assertRaises(ValueError):
            processor.process_frame(np.zeros((3, 4), dtype=np.uint8))
        with self.assertRaises(ValueError):
            processor.process_frame(np.zeros((3, 4, 3), dtype=np.float64))


if __name__ == "__main__":
    unittest.main()
