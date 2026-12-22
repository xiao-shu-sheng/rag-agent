import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database.models import User
from app.database.postgres import Base
from app.services.documents import list_reads, list_uploads, record_read, save_document


class DocumentTests(unittest.TestCase):
    def test_sources_and_history(self) -> None:
        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            user = User(
                username="reader@example.com",
                email="reader@example.com",
                phone="13800000003",
                password_hash="test",
            )
            db.add(user)
            db.commit()
            upload = save_document(db, source="upload", owner_id=user.id, name="a.md",
                                   media_type="text/markdown", content=b"hello")
            default = save_document(db, source="default", owner_id=None, name="b.md",
                                    media_type="text/markdown", content=b"world",
                                    source_address="output/b.md")
            record_read(db, user.id, default.id)
            self.assertEqual([d.id for d in list_uploads(db, user.id)], [upload.id])
            self.assertEqual([r.document_id for r in list_reads(db, user.id)], [default.id])
        engine.dispose()
