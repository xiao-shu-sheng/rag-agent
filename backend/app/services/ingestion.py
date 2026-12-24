from uuid import UUID
import logging

from langchain_chroma import Chroma
from sqlalchemy.orm import Session

from app.database.documents import Document
from app.services.document_index import index_document
from app.services.document_parser import DocumentParseError
from app.services.documents import save_document

logger = logging.getLogger(__name__)


class IndexingError(RuntimeError):
    def __init__(self, document_id: UUID, reason: str = "索引失败，请检查解析和向量服务") -> None:
        self.document_id = document_id
        self.reason = reason
        super().__init__(f"文档已保存，索引失败：{document_id}")


def ingest_document(
    db: Session, store: Chroma, *, source: str, owner_id: UUID | None,
    name: str, media_type: str, content: bytes, source_address: str | None = None,
) -> tuple[Document, int]:
    document = save_document(
        db, source=source, owner_id=owner_id, name=name, media_type=media_type,
        content=content, source_address=source_address,
    )
    count = reindex_document(db, document, store)
    return document, count


def reindex_document(db: Session, document: Document, store: Chroma) -> int:
    document.index_status = "processing"
    db.commit()
    try:
        count = index_document(document, store)
    except Exception as exc:
        logger.exception("Document indexing failed: document_id=%s", document.id)
        document.index_status = "failed"
        db.commit()
        reason = str(exc) if isinstance(exc, DocumentParseError) else "索引失败，请检查解析和向量服务"
        raise IndexingError(document.id, reason) from exc
    document.index_status = "ready"
    document.chunk_count = count
    db.commit()
    return count
