from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.documents import Document
from app.services.documents import save_document


def import_markdown(db: Session, path: Path, source_address: str) -> Document:
    """Import a local Markdown file once per source address."""
    if path.suffix.lower() != ".md":
        raise ValueError("仅支持 Markdown 文件")
    content = path.read_bytes()
    content.decode("utf-8")
    existing = db.scalar(select(Document).where(
        Document.source == "default", Document.source_address == source_address,
    ).limit(1))
    if existing is not None:
        return existing
    return save_document(
        db, source="default", owner_id=None, name=path.name,
        media_type="text/markdown", content=content, source_address=source_address,
    )
