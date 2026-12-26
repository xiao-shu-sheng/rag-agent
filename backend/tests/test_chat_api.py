import unittest
from contextlib import nullcontext
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.documents import Document
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import SecretStr
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.chat import router
from app.api.activity import router as activity_router
from app.api.deps import get_current_user
from app.database.models import User
from app.database.postgres import Base, get_db
from app.services.model_settings import ModelSelection


class ChatApiTests(unittest.TestCase):
    def test_session_lifecycle(self) -> None:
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
            app.include_router(activity_router)
            app.dependency_overrides[get_db] = lambda: db
            app.dependency_overrides[get_current_user] = lambda: user
            saver = InMemorySaver()
            model = MagicMock()
            model.invoke.return_value = AIMessage(content="答案 [1]", usage_metadata={
                "input_tokens": 12, "output_tokens": 5, "total_tokens": 17,
            })
            selection = ModelSelection("openai", "gpt-4o-mini", SecretStr("test-key"))
            docs = [Document(page_content="资料", metadata={"name": "菜谱"})]
            with patch("app.api.chat.checkpoint_store", return_value=nullcontext(saver)), \
                 patch("app.api.chat.create_vector_store"), \
                 patch("app.api.chat.retrieve", return_value=docs), \
                 patch("app.api.chat.create_chat_model", return_value=model), \
                 patch("app.api.chat.resolve_model", return_value=selection), TestClient(app) as client:
                session_response = client.post("/api/chat/sessions", json={"title": "测试"})
                self.assertEqual(session_response.status_code, 201)
                session_id = session_response.json()["id"]
                url = f"/api/chat/sessions/{session_id}"
                self.assertEqual(client.patch(url, json={"title": "新标题"}).json()["title"], "新标题")
                self.assertEqual(client.post(url + "/messages", json={"question": "第一问"}).status_code, 201)
                self.assertEqual(client.post(url + "/messages", json={"question": "第二问"}).status_code, 201)
                messages = client.get(url + "/messages").json()
                self.assertEqual(len(messages), 4)
                self.assertEqual(messages[-1]["sources"][0]["name"], "菜谱")
                stats = client.get("/api/activity/statistics").json()
                self.assertEqual(stats["input_tokens"], 24)
                self.assertEqual(stats["output_tokens"], 10)
                self.assertEqual(stats["models"], [{
                    "provider": "openai", "model": "gpt-4o-mini",
                    "input_tokens": 24, "output_tokens": 10, "total_tokens": 34,
                }])
                with patch("app.api.chat.stream_answer", return_value=iter([
                    ("delta", "流式"), ("delta", "回答"), ("answer", "流式回答"),
                ])):
                    response = client.post(url + "/messages/stream", json={"question": "第三问"})
                self.assertEqual(response.status_code, 200)
                self.assertIn("event: delta", response.text)
                self.assertIn("event: done", response.text)
                self.assertEqual(client.get(url + "/messages").json()[-1]["content"], "流式回答")
                delete_response = client.delete(url)
                self.assertEqual(delete_response.status_code, 204)
                self.assertEqual(delete_response.content, b"")
                self.assertEqual(client.get(url + "/messages").status_code, 404)
                self.assertEqual(len(client.get("/api/chat/session-events").json()), 2)
                self.assertEqual(len(client.get("/api/chat/session-events", params={
                    "keyword": "新标题", "action": "delete",
                }).json()), 1)
                self.assertEqual(client.get("/api/chat/session-events", params={
                    "keyword": "不存在",
                }).json(), [])
        engine.dispose()
