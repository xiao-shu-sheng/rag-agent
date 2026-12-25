import unittest
from io import BytesIO
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.voice import router
from app.api.deps import get_current_user
from app.database.models import User
from app.database.postgres import Base, get_db
from app.database.voice import VoiceRecording


class VoiceTests(unittest.TestCase):
    def test_recording_is_saved_and_transcribed(self) -> None:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                               poolclass=StaticPool)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            user = User(username="reader", email="reader@example.com", phone="13800000000",
                        password_hash="test")
            db.add(user)
            db.commit()
            app = FastAPI()
            app.include_router(router)
            app.dependency_overrides[get_db] = lambda: db
            app.dependency_overrides[get_current_user] = lambda: user
            with patch("app.api.voice.transcribe", return_value="你好"), TestClient(app) as client:
                result = client.post("/api/voice/recordings",
                                     files={"file": ("a.webm", BytesIO(b"audio"), "audio/webm")})
                self.assertEqual(result.status_code, 201)
                self.assertEqual(result.json()["text"], "你好")
                recording = db.query(VoiceRecording).one()
                self.assertEqual(recording.content, b"audio")
                self.assertEqual(recording.user_id, user.id)
        engine.dispose()
