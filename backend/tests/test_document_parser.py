import unittest
from io import BytesIO
from unittest.mock import patch

from docx import Document
from openpyxl import Workbook
from PIL import Image
from pypdf import PdfWriter
import pytesseract

from app.services.document_parser import DocumentParseError, configure_ocr, parse_document


class ParserTests(unittest.TestCase):
    def test_ocr_uses_path_without_windows_specific_location(self) -> None:
        with patch("app.services.document_parser.OcrSettings") as settings, \
             patch("app.services.document_parser.shutil.which", return_value="/usr/bin/tesseract"), \
             patch("app.services.document_parser.pytesseract.pytesseract.tesseract_cmd", "tesseract"):
            settings.return_value.tesseract_cmd = None
            settings.return_value.ocr_languages = "chi_sim+eng"
            self.assertEqual(configure_ocr.__wrapped__(), "chi_sim+eng")
            self.assertEqual(pytesseract.pytesseract.tesseract_cmd, "/usr/bin/tesseract")

    def test_ocr_missing_executable_reports_deployment_option(self) -> None:
        with patch("app.services.document_parser.OcrSettings") as settings, \
             patch("app.services.document_parser.shutil.which", return_value=None):
            settings.return_value.tesseract_cmd = None
            with self.assertRaisesRegex(DocumentParseError, "Docker"):
                configure_ocr.__wrapped__()

    def test_word_and_excel(self) -> None:
        word = Document()
        word.add_paragraph("菜谱")
        buffer = BytesIO()
        word.save(buffer)
        self.assertIn("菜谱", parse_document("a.docx", buffer.getvalue())[0].text)
        book = Workbook()
        book.active.append(["名称", 3])
        buffer = BytesIO()
        book.save(buffer)
        self.assertIn("名称\t3", parse_document("a.xlsx", buffer.getvalue())[0].text)

    def test_pdf_and_image(self) -> None:
        pdf = PdfWriter()
        pdf.add_blank_page(width=100, height=100)
        buffer = BytesIO()
        pdf.write(buffer)
        self.assertEqual(parse_document("a.pdf", buffer.getvalue())[0].location, "第 1 页")
        buffer = BytesIO()
        Image.new("RGB", (10, 10)).save(buffer, format="PNG")
        with patch("app.services.document_parser.configure_ocr", return_value="chi_sim+eng"), \
             patch("app.services.document_parser.pytesseract.image_to_string", return_value="文字"):
            self.assertEqual(parse_document("a.png", buffer.getvalue())[0].text, "文字")

    def test_unsupported(self) -> None:
        with self.assertRaises(ValueError):
            parse_document("a.zip", b"")

    def test_image_without_text(self) -> None:
        buffer = BytesIO()
        Image.new("RGB", (10, 10)).save(buffer, format="PNG")
        with patch("app.services.document_parser.configure_ocr", return_value="eng"), \
             patch("app.services.document_parser.pytesseract.image_to_string", return_value=" "):
            with self.assertRaises(DocumentParseError):
                parse_document("a.png", buffer.getvalue())
