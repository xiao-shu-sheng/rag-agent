import unittest
from contextlib import nullcontext
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.documents import Document
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.chat import router
from app.api.deps import get_current_user
from app.database.models import User
from app.database.postgres import Base, get_db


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
            app.dependency_overrides[get_db] = lambda: db
            app.dependency_overrides[get_current_user] = lambda: user
            saver = InMemorySaver()
            model = MagicMock()
            model.invoke.return_value = AIMessage(content="答案 [1]")
            docs = [Document(page_content="资料", metadata={"name": "菜谱"})]
            with patch("app.api.chat.checkpoint_store", return_value=nullcontext(saver)), \
                 patch("app.api.chat.create_vector_store"), \
                 patch("app.api.chat.retrieve", return_value=docs), \
                 patch("app.api.chat.create_chat_model", return_value=model), TestClient(app) as client:
                session_id = client.post("/api/chat/sessions", json={"title": "测试"}).json()["id"]
                url = f"/api/chat/sessions/{session_id}"
                self.assertEqual(client.patch(url, json={"title": "新标题"}).json()["title"], "新标题")
                self.assertEqual(client.post(url + "/ask", json={"question": "第一问"}).status_code, 200)
                self.assertEqual(client.post(url + "/ask", json={"question": "第二问"}).status_code, 200)
                messages = client.get(url + "/messages").json()
                self.assertEqual(len(messages), 4)
                self.assertEqual(messages[-1]["sources"][0]["name"], "菜谱")
                self.assertEqual(client.delete(url).status_code, 200)
                self.assertEqual(client.get(url + "/messages").status_code, 404)
                self.assertEqual(len(client.get("/api/chat/events").json()), 2)
                self.assertEqual(len(client.get("/api/chat/events", params={
                    "keyword": "新标题", "action": "delete",
                }).json()), 1)
                self.assertEqual(client.get("/api/chat/events", params={
                    "keyword": "不存在",
                }).json(), [])
        engine.dispose()
