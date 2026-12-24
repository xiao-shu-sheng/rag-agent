from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from functools import lru_cache
import shutil
import subprocess
import tempfile

from docx import Document as WordDocument
from openpyxl import load_workbook
from PIL import Image
from pypdf import PdfReader
import pytesseract
from pydantic_settings import BaseSettings, SettingsConfigDict


@dataclass(frozen=True)
class TextPart:
    location: str
    text: str


class DocumentParseError(ValueError):
    pass


class OcrSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    tesseract_cmd: str | None = None
    ocr_languages: str = "chi_sim+eng"


@lru_cache
def configure_ocr() -> str:
    settings = OcrSettings()
    command = settings.tesseract_cmd or shutil.which("tesseract")
    if not command:
        raise DocumentParseError("未找到 Tesseract，请使用 Docker 部署或配置 TESSERACT_CMD")
    pytesseract.pytesseract.tesseract_cmd = command
    return settings.ocr_languages


def parse_document(name: str, content: bytes) -> list[TextPart]:
    """Extract text with page or sheet labels for later retrieval."""
    suffix = Path(name).suffix.lower()
    stream = BytesIO(content)
    if suffix in {".doc", ".xls"}:
        target = "docx" if suffix == ".doc" else "xlsx"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / ("input" + suffix)
            source.write_bytes(content)
            subprocess.run(
                ["soffice", "-env:UserInstallation=" + (root / "profile").as_uri(),
                 "--headless", "--convert-to", target, "--outdir", str(root), str(source)],
                check=True, timeout=60, capture_output=True,
            )
            converted = root / ("input." + target)
            if not converted.exists():
                raise ValueError("LibreOffice 未能转换文档")
            return parse_document(converted.name, converted.read_bytes())
    if suffix in {".md", ".txt"}:
        return [TextPart("正文", content.decode("utf-8-sig"))]
    if suffix == ".pdf":
        reader = PdfReader(stream)
        return [TextPart(f"第 {i} 页", page.extract_text() or "")
                for i, page in enumerate(reader.pages, 1)]
    if suffix == ".docx":
        document = WordDocument(stream)
        paragraphs = [p.text for p in document.paragraphs]
        for table in document.tables:
            paragraphs.extend("\t".join(cell.text for cell in row.cells) for row in table.rows)
        return [TextPart("正文", "\n".join(paragraphs))]
    if suffix == ".xlsx":
        workbook = load_workbook(stream, read_only=True, data_only=True)
        try:
            return [
                TextPart(sheet.title, "\n".join(
                    "\t".join("" if value is None else str(value) for value in row)
                    for row in sheet.iter_rows(values_only=True)
                ))
                for sheet in workbook.worksheets
            ]
        finally:
            workbook.close()
    if suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        languages = configure_ocr()
        with Image.open(stream) as image:
            try:
                text = pytesseract.image_to_string(image, lang=languages)
            except pytesseract.TesseractNotFoundError as exc:
                raise DocumentParseError("Tesseract 路径无效，请检查 TESSERACT_CMD") from exc
            except pytesseract.TesseractError as exc:
                raise DocumentParseError("OCR 失败，请检查 Tesseract 语言包及图片格式") from exc
        if not text.strip():
            raise DocumentParseError("图片中未识别到文字，请上传包含清晰文字的图片")
        return [TextPart("图片", text)]
    raise ValueError(f"暂不支持的文件格式：{suffix}")
