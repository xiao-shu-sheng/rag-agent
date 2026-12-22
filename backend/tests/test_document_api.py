import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.api.documents import router
from app.database.models import User
from app.database.postgres import Base, get_db
from app.services.documents import save_document


class DocumentApiTests(unittest.TestCase):
    def test_delete_upload(self) -> None:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                               poolclass=StaticPool)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            user = User(id=uuid4(), username="reader", email="reader@example.com",
                        phone="13800000000", password_hash="test")
            db.add(user)
            db.commit()
            document = save_document(db, source="upload", owner_id=user.id, name="a.txt",
                                     media_type="text/plain", content=b"hello")
            app = FastAPI()
            app.include_router(router)
            app.dependency_overrides[get_db] = lambda: db
            app.dependency_overrides[get_current_user] = lambda: user
            with patch("app.api.documents.create_vector_store") as store, TestClient(app) as client:
                response = client.delete(f"/api/documents/{document.id}")
                self.assertEqual(response.status_code, 204)
                self.assertEqual(response.content, b"")
                store.return_value.delete.assert_called_once_with(where={"document_id": str(document.id)})
                self.assertEqual(client.get("/api/documents/uploads").json(), [])
        engine.dispose()

    def test_default_download_records_history(self) -> None:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                               poolclass=StaticPool)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            user = User(id=uuid4(), username="reader", email="reader@example.com",
                        phone="13800000000", password_hash="test")
            db.add(user)
            db.commit()
            document = save_document(db, source="default", owner_id=None, name="a.txt",
                                     media_type="text/plain", content=b"hello")
            app = FastAPI()
            app.include_router(router)
            app.dependency_overrides[get_db] = lambda: db
            app.dependency_overrides[get_current_user] = lambda: user
            with TestClient(app) as client:
                self.assertEqual(client.get("/api/documents/defaults").status_code, 200)
                self.assertEqual(len(client.get("/api/documents/defaults", params={"keyword": "a.txt"}).json()), 1)
                self.assertEqual(client.get("/api/documents/defaults", params={"keyword": "missing"}).json(), [])
                self.assertEqual(client.get(f"/api/documents/{document.id}").content, b"hello")
                self.assertEqual(len(client.get("/api/documents/history").json()), 1)
                self.assertEqual(client.get("/api/documents/history", params={"keyword": "missing"}).json(), [])
        engine.dispose()
