import unittest
from io import BytesIO
from unittest.mock import patch

from docx import Document
from openpyxl import Workbook
from PIL import Image
from pypdf import PdfWriter

from app.services.document_parser import parse_document


class ParserTests(unittest.TestCase):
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
        with patch("app.services.document_parser.pytesseract.image_to_string", return_value="文字"):
            self.assertEqual(parse_document("a.png", buffer.getvalue())[0].text, "文字")

    def test_unsupported(self) -> None:
        with self.assertRaises(ValueError):
            parse_document("a.zip", b"")
