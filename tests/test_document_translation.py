import tempfile
import unittest
from pathlib import Path

from src.document.document_translation_service import (
    DocumentTranslationService, _split_chunks, recommended_output
)


class FakeManager:
    def __init__(self):
        self.calls = []

    def translate(self, text, source_language, target_language):
        self.calls.append((text, source_language, target_language))
        return f"[{target_language}]{text}"


class TestDocumentTranslation(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manager = FakeManager()
        self.service = DocumentTranslationService(self.manager)

    def test_chunk_limit(self):
        chunks = _split_chunks("Hello world. " * 1000)
        self.assertTrue(chunks)
        self.assertTrue(all(len(c) <= 2800 for c in chunks))

    def test_txt(self):
        original = self.root / "source.txt"
        original.write_text("Hello world!\n\nThis is a test.", encoding="utf8")
        result = self.service.translate_file(
            original, self.root / "target.txt", "en", "vi"
        )
        text = result.output_path.read_text(encoding="utf-8-sig")
        self.assertIn("[vi]Hello world!", text)
        self.assertIn("[vi]This is a test.", text)
        self.assertEqual(result.translated_blocks, 2)

    def test_docx_paragraph_table_header(self):
        from docx import Document
        original = self.root / "source.docx"
        doc = Document()
        p = doc.add_paragraph(style="Heading 1")
        p.add_run("Welcome ").bold = True
        p.add_run("everyone")
        table = doc.add_table(rows=1, cols=1)
        table.cell(0, 0).text = "Student name"
        doc.sections[0].header.paragraphs[0].text = "Header information"
        doc.save(original)
        result = self.service.translate_file(
            original, self.root / "target.docx", "en", "vi"
        )
        new = Document(result.output_path)
        self.assertEqual(new.paragraphs[0].style.name, "Heading 1")
        self.assertEqual(new.paragraphs[0].text, "[vi]Welcome everyone")
        self.assertEqual(new.tables[0].cell(0, 0).text, "[vi]Student name")
        self.assertEqual(new.sections[0].header.paragraphs[0].text,
                         "[vi]Header information")

    def test_does_not_overwrite_source(self):
        path = self.root / "input.txt"
        path.write_text("Hi", encoding="utf8")
        with self.assertRaises(ValueError):
            self.service.translate_file(path, path, "en", "vi")

    def test_same_language_disallowed(self):
        path = self.root / "input.txt"
        path.write_text("Hi", encoding="utf8")
        with self.assertRaises(ValueError):
            self.service.translate_file(path, self.root / "out.txt", "en", "en")

    def test_pdf_empty_needs_ocr(self):
        from pypdf import PdfWriter
        path = self.root / "scan.pdf"
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        with path.open("wb") as out:
            writer.write(out)
        # PDF scan is supported, but an empty page without recognizable text
        # must fail safely without creating an output document. Mock OCR so
        # this test never starts a real model or requires the worker venv.
        service = DocumentTranslationService(
            self.manager, pdf_scan_ocr=lambda *_: ""
        )
        with self.assertRaisesRegex(ValueError, "OCR"):
            service.translate_file(path, self.root / "result.docx", "en", "vi")
        self.assertFalse((self.root / "result.docx").exists())

    def test_pdf_text_to_docx(self):
        try:
            from reportlab.pdfgen import canvas
        except ImportError:
            self.skipTest("reportlab không có trong môi trường kiểm thử")
        original = self.root / "sample.pdf"
        c = canvas.Canvas(str(original))
        c.drawString(50, 750, "Hello English PDF")
        c.showPage()
        c.save()
        result = self.service.translate_file(
            original, self.root / "translated.docx", "en", "vi"
        )
        from docx import Document
        content = "\n".join(p.text for p in Document(result.output_path).paragraphs)
        self.assertIn("[vi]Hello English PDF", content)


if __name__ == "__main__":
    unittest.main()
