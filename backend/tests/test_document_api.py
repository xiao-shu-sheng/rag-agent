import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.api.documents import router, reads_router
from app.database.models import User
from app.database.postgres import Base, get_db
from app.services.documents import save_document


class DocumentApiTests(unittest.TestCase):
    def test_preview_upload_and_other_user(self) -> None:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                               poolclass=StaticPool)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            user = User(id=uuid4(), username="reader", email="reader@example.com",
                        phone="13800000000", password_hash="test")
            other = User(id=uuid4(), username="other", email="other@example.com",
                         phone="13800000001", password_hash="test")
            db.add_all([user, other])
            db.commit()
            document = save_document(db, source="upload", owner_id=user.id, name="a.txt",
                                     media_type="text/plain", content=b"hello")
            image = save_document(db, source="upload", owner_id=user.id, name="a.png",
                                  media_type="image/png", content=b"image")
            app = FastAPI()
            app.include_router(router)
            app.include_router(reads_router)
            app.dependency_overrides[get_db] = lambda: db
            app.dependency_overrides[get_current_user] = lambda: user
            with TestClient(app) as client:
                response = client.get(f"/api/documents/{document.id}/preview")
                self.assertEqual(response.json()["parts"][0]["text"], "hello")
                response = client.get(f"/api/documents/{image.id}/preview")
                self.assertEqual(response.headers["content-type"], "image/png")
                self.assertEqual(response.content, b"image")
                app.dependency_overrides[get_current_user] = lambda: other
                self.assertEqual(client.get(f"/api/documents/{document.id}/preview").status_code, 404)
        engine.dispose()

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
            app.include_router(reads_router)
            app.dependency_overrides[get_db] = lambda: db
            app.dependency_overrides[get_current_user] = lambda: user
            with patch("app.api.documents.create_vector_store") as store, TestClient(app) as client:
                response = client.delete(f"/api/documents/{document.id}")
                self.assertEqual(response.status_code, 204)
                self.assertEqual(response.content, b"")
                store.return_value.delete.assert_called_once_with(where={"document_id": str(document.id)})
                self.assertEqual(client.get("/api/documents").json(), [])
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
            app.include_router(reads_router)
            app.dependency_overrides[get_db] = lambda: db
            app.dependency_overrides[get_current_user] = lambda: user
            with TestClient(app) as client:
                self.assertEqual(client.get("/api/documents?source=default").status_code, 200)
                self.assertEqual(len(client.get("/api/documents", params={"source": "default", "keyword": "a.txt"}).json()), 1)
                self.assertEqual(client.get("/api/documents", params={"source": "default", "keyword": "missing"}).json(), [])
                self.assertEqual(client.get(f"/api/documents/{document.id}").content, b"hello")
                self.assertEqual(len(client.get("/api/document-reads").json()), 1)
                self.assertEqual(client.get("/api/document-reads", params={"keyword": "missing"}).json(), [])
        engine.dispose()
