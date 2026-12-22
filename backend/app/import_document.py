import argparse
from pathlib import Path

from sqlalchemy import select

from app.database.documents import Document
from app.database.postgres import get_session_factory
from app.services.ingestion import reindex_document
from app.services.documents import save_document
from app.services.vector_store import create_vector_store


def main() -> None:
    parser = argparse.ArgumentParser(description="导入默认文档并建立索引")
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    path = args.path.resolve()
    content = path.read_bytes()
    address = str(path)
    with get_session_factory()() as db:
        document = db.scalar(select(Document).where(
            Document.source == "default", Document.source_address == address,
        ).limit(1))
        if document is None:
            document = save_document(
                db, source="default", owner_id=None, name=path.name,
                media_type="application/octet-stream", content=content, source_address=address,
            )
        count = reindex_document(db, document, create_vector_store())
        print(f"文档 {document.id} 已索引 {count} 个片段")


if __name__ == "__main__":
    main()
