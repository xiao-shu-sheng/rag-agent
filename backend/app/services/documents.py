from uuid import UUID
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.documents import Document, DocumentRead


def save_document(
    db: Session, *, source: str, owner_id: UUID | None, name: str,
    media_type: str, content: bytes, source_address: str | None = None,
) -> Document:
    if source not in {"upload", "default"}:
        raise ValueError("未知文档来源")
    if source == "upload" and owner_id is None:
        raise ValueError("上传文档需要用户 ID")
    document = Document(
        source=source, owner_id=owner_id, name=name, media_type=media_type,
        content=content, source_address=source_address,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def record_read(db: Session, user_id: UUID, document_id: UUID) -> DocumentRead:
    record = DocumentRead(user_id=user_id, document_id=document_id)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def list_uploads(db: Session, user_id: UUID, keyword: str = "", status: str = "",
                 start: datetime | None = None, end: datetime | None = None) -> list[Document]:
    query = select(Document).where(
        Document.owner_id == user_id, Document.source == "upload", Document.deleted_at.is_(None),
    )
    if keyword.strip():
        query = query.where(Document.name.icontains(keyword.strip(), autoescape=True))
    if status:
        query = query.where(Document.index_status == status)
    if start is not None and end is not None:
        query = query.where(Document.created_at >= start, Document.created_at < end)
    return list(db.scalars(query.order_by(Document.created_at.desc(), Document.id)))


def list_reads(db: Session, user_id: UUID) -> list[DocumentRead]:
    return list(db.scalars(select(DocumentRead).where(
        DocumentRead.user_id == user_id,
    ).order_by(DocumentRead.read_at.desc(), DocumentRead.id)))
