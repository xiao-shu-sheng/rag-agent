import unittest
from unittest.mock import MagicMock, patch

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import app.database.models
from app.database.postgres import Base
from app.database.documents import Document
from app.services.ingestion import IndexingError, ingest_document, reindex_document


class IngestionTests(unittest.TestCase):
    def test_failed_index_keeps_document(self) -> None:
        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        with Session(engine) as db, patch(
            "app.services.ingestion.index_document", side_effect=ValueError("empty"),
        ):
            with self.assertRaises(IndexingError) as caught:
                ingest_document(db, MagicMock(), source="default", owner_id=None,
                                name="a.txt", media_type="text/plain", content=b"hello")
            self.assertIsNotNone(caught.exception.document_id)
            document = db.get(Document, caught.exception.document_id)
            self.assertEqual(document.index_status, "failed")
        engine.dispose()

    def test_retry_marks_ready(self) -> None:
        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        with Session(engine) as db, patch("app.services.ingestion.index_document", return_value=3):
            document = Document(source="default", name="a.txt", media_type="text/plain", content=b"text")
            db.add(document)
            db.commit()
            self.assertEqual(reindex_document(db, document, MagicMock()), 3)
            self.assertEqual(document.index_status, "ready")
            self.assertEqual(document.chunk_count, 3)
        engine.dispose()
