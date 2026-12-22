from uuid import UUID

from langchain_chroma import Chroma
from sqlalchemy.orm import Session

from app.database.documents import Document
from app.services.document_index import index_document
from app.services.documents import save_document


class IndexingError(RuntimeError):
    def __init__(self, document_id: UUID) -> None:
        self.document_id = document_id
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
        document.index_status = "failed"
        db.commit()
        raise IndexingError(document.id) from exc
    document.index_status = "ready"
    document.chunk_count = count
    db.commit()
    return count
