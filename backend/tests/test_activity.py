import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from pydantic import SecretStr
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.activity import router
from app.api.deps import get_current_user
from app.database.activity import ActivityEvent, ModelUsage
from app.database.models import User
from app.database.postgres import Base, get_db
from app.services.model_settings import ModelSelection


class ActivityTests(unittest.TestCase):
    def test_statistics_aggregates_only_current_user(self) -> None:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                               poolclass=StaticPool)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            user = User(id=uuid4(), username="reader", email="reader@example.com",
                        phone="13800000000", password_hash="test")
            other = User(id=uuid4(), username="other", email="other@example.com",
                         phone="13900000000", password_hash="test")
            db.add_all([user, other])
            db.commit()
            app = FastAPI()
            app.include_router(router)
            app.dependency_overrides[get_db] = lambda: db
            app.dependency_overrides[get_current_user] = lambda: user
            with TestClient(app) as client:
                empty = client.get("/api/activity/statistics")
                self.assertEqual(empty.status_code, 200)
                self.assertEqual(empty.json(), {"pages": [], "input_tokens": 0, "output_tokens": 0, "models": []})

                db.add_all([
                    ActivityEvent(user_id=user.id, page="/chat", action="page_duration", duration_ms=60000),
                    ActivityEvent(user_id=user.id, page="/chat", action="page_duration", duration_ms=120000),
                    ActivityEvent(user_id=user.id, page="/documents/uploads", action="page_duration",
                                  duration_ms=30000),
                    ActivityEvent(user_id=user.id, page="/activity", action="page_duration", duration_ms=None),
                    ActivityEvent(user_id=user.id, page="/chat", action="chat", duration_ms=None),
                    ActivityEvent(user_id=other.id, page="/chat", action="page_duration", duration_ms=999000),
                    ModelUsage(user_id=user.id, input_tokens=12, output_tokens=5),
                    ModelUsage(user_id=user.id, input_tokens=8, output_tokens=7),
                    ModelUsage(user_id=user.id, provider="openai", model="gpt-4o-mini",
                               input_tokens=4, output_tokens=6),
                    ModelUsage(user_id=other.id, input_tokens=100, output_tokens=100),
                ])
                db.commit()
                response = client.get("/api/activity/statistics")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {
                    "pages": [
                        {"page": "/chat", "duration_ms": 180000},
                        {"page": "/documents/uploads", "duration_ms": 30000},
                        {"page": "/activity", "duration_ms": 0},
                    ],
                    "input_tokens": 24,
                    "output_tokens": 18,
                    "models": [
                        {"provider": "deepseek", "model": "deepseek-chat", "input_tokens": 20,
                         "output_tokens": 12, "total_tokens": 32},
                        {"provider": "openai", "model": "gpt-4o-mini", "input_tokens": 4,
                         "output_tokens": 6, "total_tokens": 10},
                    ],
                })
        engine.dispose()

    def test_record_and_report(self) -> None:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                               poolclass=StaticPool)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            user = User(id=uuid4(), username="reader", email="reader@example.com",
                        phone="13800000000", password_hash="test")
            db.add(user)
            db.commit()
            app = FastAPI()
            app.include_router(router)
            app.dependency_overrides[get_db] = lambda: db
            app.dependency_overrides[get_current_user] = lambda: user
            model = MagicMock()
            model.invoke.return_value = AIMessage(content="分析结果", usage_metadata={
                "input_tokens": 3, "output_tokens": 2, "total_tokens": 5,
            })
            selection = ModelSelection("gemini", "gemini-2.5-flash", SecretStr("test-key"))
            with patch("app.api.activity.create_chat_model", return_value=model), \
                 patch("app.api.activity.resolve_model", return_value=selection), TestClient(app) as client:
                self.assertEqual(client.post("/api/activity/events", json={
                    "page": "/chat", "action": "chat",
                    "browser_fingerprint": "a" * 64,
                    "os": "Windows", "device": "desktop",
                }).status_code, 201)
                self.assertEqual(db.query(ActivityEvent).filter_by(action="chat").one().browser_fingerprint, "a" * 64)
                event = db.query(ActivityEvent).filter_by(action="chat").one()
                self.assertEqual((event.os, event.device), ("Windows", "desktop"))
                self.assertEqual(client.post("/api/activity/events", json={
                    "page": "/chat", "action": "chat", "browser_fingerprint": "invalid",
                }).status_code, 422)
                self.assertEqual(client.post("/api/activity/events", json={
                    "page": "/chat", "action": "page_duration", "duration_ms": 1200,
                }).status_code, 201)
                stats = client.get("/api/activity/statistics").json()
                self.assertEqual(stats["pages"], [{"page": "/chat", "duration_ms": 1200}])
                now = datetime.now(timezone.utc)
                old = client.get("/api/activity/statistics", params={
                    "start": (now - timedelta(days=3)).isoformat(),
                    "end": (now - timedelta(days=2)).isoformat(),
                }).json()
                self.assertEqual(old["pages"], [])
                self.assertEqual(client.get("/api/activity/statistics", params={
                    "start": now.isoformat(),
                }).status_code, 400)
                response = client.post("/api/activity/reports", json={
                    "start": (now - timedelta(days=1)).isoformat(),
                    "end": (now + timedelta(days=1)).isoformat(),
                })
                self.assertEqual(response.status_code, 200)
                self.assertIn("分析结果", response.text)
                usage = db.query(ModelUsage).one()
                self.assertEqual((usage.provider, usage.model), ("gemini", "gemini-2.5-flash"))
                self.assertEqual((usage.input_tokens, usage.output_tokens), (3, 2))
                db.add(ActivityEvent(user_id=user.id, page="/old", action="page_duration",
                                     duration_ms=500, created_at=now - timedelta(days=10)))
                db.add(ModelUsage(user_id=user.id, input_tokens=7, output_tokens=3,
                                  created_at=now - timedelta(days=10)))
                db.commit()
                all_time = client.get("/api/activity/statistics").json()
                self.assertIn({"page": "/old", "duration_ms": 500}, all_time["pages"])
                self.assertEqual(all_time["input_tokens"], 10)
        engine.dispose()

    def test_record_stores_client_ip_and_location(self) -> None:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                               poolclass=StaticPool)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            user = User(id=uuid4(), username="reader", email="reader@example.com",
                        phone="13800000000", password_hash="test")
            db.add(user)
            db.commit()
            app = FastAPI()
            app.include_router(router)
            app.dependency_overrides[get_db] = lambda: db
            app.dependency_overrides[get_current_user] = lambda: user
            with TestClient(app) as client:
                resp = client.post("/api/activity/events", json={
                    "page": "/chat", "action": "page_view",
                    "latitude": 39.9042, "longitude": 116.4074,
                }, headers={"x-forwarded-for": "203.0.113.5, 10.0.0.1"})
                self.assertEqual(resp.status_code, 201)
                event = db.query(ActivityEvent).filter_by(action="page_view").one()
                self.assertEqual(event.client_ip, "203.0.113.5")
                self.assertEqual(float(event.latitude), 39.9042)
                self.assertEqual(float(event.longitude), 116.4074)
        engine.dispose()
