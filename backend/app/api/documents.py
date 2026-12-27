from typing import Literal
from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.documents import Document, DocumentRead
from app.database.models import User
from app.database.postgres import get_db
from app.services.documents import list_reads, list_uploads, record_read
from app.services.ingestion import IndexingError, ingest_document, reindex_document
from app.services.vector_store import create_vector_store
from app.services.time_range import time_bounds
from app.services.datetime_format import format_timestamp
from app.services.document_parser import parse_document
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["documents"])
reads_router = APIRouter(prefix="/api/document-reads", tags=["document-reads"])


def document_info(document: Document) -> dict[str, str | int]:
    return {"id": str(document.id), "name": document.name, "source": document.source,
            "created_at": format_timestamp(document.created_at), "index_status": document.index_status,
            "chunk_count": document.chunk_count}


@router.get("")
def documents(source: Literal["upload", "default"] = "upload", keyword: str = Query("", max_length=200), status: str = Query("", max_length=20),
             start: datetime | None = None, end: datetime | None = None,
             user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    start, end = time_bounds(start, end)
    if source == "upload":
        return [document_info(item) for item in list_uploads(db, user.id, keyword, status, start, end)]
    query = select(Document).where(Document.source == "default", Document.deleted_at.is_(None))
    if start is not None and end is not None:
        query = query.where(Document.created_at >= start, Document.created_at < end)
    if keyword.strip():
        query = query.where(Document.name.icontains(keyword.strip(), autoescape=True))
    if status:
        query = query.where(Document.index_status == status)
    documents = db.scalars(query.order_by(Document.created_at.desc(), Document.id))
    return [document_info(item) for item in documents]


@reads_router.get("")
def history(keyword: str = Query("", max_length=200), start: datetime | None = None,
            end: datetime | None = None, user: User = Depends(get_current_user),
            db: Session = Depends(get_db)):
    start, end = time_bounds(start, end)
    query = (select(DocumentRead, Document.name, Document.deleted_at)
                      .join(Document, Document.id == DocumentRead.document_id)
                      .where(DocumentRead.user_id == user.id))
    if start is not None and end is not None:
        query = query.where(DocumentRead.read_at >= start, DocumentRead.read_at < end)
    if keyword.strip():
        query = query.where(Document.name.icontains(keyword.strip(), autoescape=True))
    rows = db.execute(query.order_by(DocumentRead.read_at.desc(), DocumentRead.id))
    return [{"document_id": str(item.document_id), "name": name,
             "deleted": deleted_at is not None, "read_at": format_timestamp(item.read_at)}
            for item, name, deleted_at in rows]


@router.post("", status_code=201)
def upload(file: UploadFile = File(...), user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    from pathlib import Path

    name = Path(file.filename or "").name
    if Path(name).suffix.lower() not in {
        ".md", ".txt", ".pdf", ".doc", ".docx", ".xls", ".xlsx",
        ".png", ".jpg", ".jpeg", ".webp",
    }:
        raise HTTPException(400, "不支持的文件格式")
    content = file.file.read(20 * 1024 * 1024 + 1)
    if not content or len(content) > 20 * 1024 * 1024:
        raise HTTPException(400, "文件为空或超过 20 MB")
    try:
        document, count = ingest_document(
            db, create_vector_store(), source="upload", owner_id=user.id,
            name=name, media_type=file.content_type or "application/octet-stream", content=content,
        )
    except IndexingError as exc:
        raise HTTPException(422, {"message": exc.reason,
                                  "document_id": str(exc.document_id)}) from exc
    return {**document_info(document), "chunks": count}


@router.put("/{document_id}/index")
def retry(document_id: UUID, user: User = Depends(get_current_user),
          db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if document is None or document.deleted_at or document.source != "upload" or document.owner_id != user.id:
        raise HTTPException(404, "文档不存在")
    try:
        reindex_document(db, document, create_vector_store())
    except IndexingError as exc:
        raise HTTPException(422, exc.reason) from exc
    return document_info(document)


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: UUID, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)) -> None:
    document = db.get(Document, document_id)
    if document is None or document.deleted_at or document.source != "upload" or document.owner_id != user.id:
        raise HTTPException(404, "文档不存在")
    try:
        create_vector_store().delete(where={"document_id": str(document.id)})
    except Exception as exc:
        raise HTTPException(503, "删除索引失败，请重试") from exc
    document.deleted_at = datetime.now(timezone.utc)
    db.commit()


def accessible_document(document_id: UUID, user: User, db: Session) -> Document:
    document = db.get(Document, document_id)
    if document is None or document.deleted_at or (document.source != "default" and document.owner_id != user.id):
        raise HTTPException(404, "文档不存在")
    return document


@router.get("/{document_id}/preview")
def preview_document(document_id: UUID, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    document = accessible_document(document_id, user, db)
    suffix = Path(document.name).suffix.lower()
    media_types = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg",
                   ".jpeg": "image/jpeg", ".webp": "image/webp"}
    if suffix in media_types:
        record_read(db, user.id, document.id)
        return Response(content=document.content, media_type=media_types[suffix],
                        headers={"Cache-Control": "no-store"})
    try:
        parts = parse_document(document.name, document.content)
    except Exception as exc:
        logger.exception("Document preview failed: document_id=%s", document.id)
        raise HTTPException(422, "文档无法预览，请下载查看") from exc
    record_read(db, user.id, document.id)
    return {"parts": [{"location": part.location, "text": part.text} for part in parts]}


@router.get("/{document_id}")
def read_document(document_id: UUID, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    document = accessible_document(document_id, user, db)
    record_read(db, user.id, document.id)
    return Response(content=document.content, media_type="application/octet-stream")
