import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.api.model_settings import router
from app.database.model_settings import UserModelCredential
from app.database.models import User
from app.database.postgres import Base, get_db
from app.services.model_settings import resolve_model


class ModelSettingsApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.user = User(
            id=uuid4(), username="reader", email="reader@example.com",
            phone="13800000000", password_hash="test",
        )
        self.other = User(
            id=uuid4(), username="other", email="other@example.com",
            phone="13900000000", password_hash="test",
        )
        self.db.add_all([self.user, self.other])
        self.db.commit()
        self.current_user = self.user
        self.app = FastAPI()
        self.app.include_router(router)
        self.app.dependency_overrides[get_db] = lambda: self.db
        self.app.dependency_overrides[get_current_user] = lambda: self.current_user
        self.settings_patch = patch(
            "app.services.model_settings.get_settings",
            return_value=SimpleNamespace(jwt_secret="test-secret-key-with-32-characters-min"),
        )
        self.chat_settings_patch = patch(
            "app.services.model_settings.ChatSettings",
            return_value=SimpleNamespace(
                deepseek_model="deepseek-chat", deepseek_api_key=SecretStr("project-deepseek-key")
            ),
        )
        self.settings_patch.start()
        self.chat_settings_patch.start()
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.client.close()
        self.chat_settings_patch.stop()
        self.settings_patch.stop()
        self.db.close()
        self.engine.dispose()

    def test_default_fallback_and_user_credentials_are_isolated(self) -> None:
        default = self.client.get("/api/users/me/model-settings")
        self.assertEqual(default.status_code, 200)
        self.assertEqual(default.json()["provider"], "deepseek")
        self.assertEqual(default.json()["model"], "deepseek-chat")
        self.assertTrue(default.json()["is_default"])
        self.assertEqual(default.json()["credential_source"], "project")
        self.assertEqual({item["id"] for item in default.json()["providers"]}, {"deepseek", "openai", "gemini"})

        api_key = "sk-openai-test-12345678"
        updated = self.client.put("/api/users/me/model-settings", json={
            "provider": "openai", "model": "gpt-4o-mini", "api_key": api_key,
        })
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["provider"], "openai")
        self.assertFalse(updated.json()["is_default"])
        self.assertEqual(updated.json()["credential_source"], "user")
        self.assertTrue(updated.json()["credentials"]["openai"]["has_api_key"])
        self.assertNotIn(api_key, json.dumps(updated.json()))
        credential = self.db.get(UserModelCredential, (self.user.id, "openai"))
        self.assertNotIn(api_key, credential.encrypted_api_key)
        selection = resolve_model(self.db, self.user.id)
        self.assertEqual(selection.api_key.get_secret_value(), api_key)

        self.current_user = self.other
        other = self.client.get("/api/users/me/model-settings")
        self.assertEqual(other.json()["provider"], "deepseek")
        self.assertFalse(other.json()["credentials"]["openai"]["has_api_key"])
        self.assertEqual(resolve_model(self.db, self.other.id).api_key.get_secret_value(), "project-deepseek-key")

    def test_updating_without_a_key_preserves_it_and_clear_removes_it(self) -> None:
        api_key = "sk-openai-test-abcdefgh"
        self.client.put("/api/users/me/model-settings", json={
            "provider": "openai", "model": "gpt-4o-mini", "api_key": api_key,
        })
        changed = self.client.put("/api/users/me/model-settings", json={
            "provider": "openai", "model": "gpt-4o",
        })
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(changed.json()["model"], "gpt-4o")
        self.assertEqual(resolve_model(self.db, self.user.id).api_key.get_secret_value(), api_key)

        cleared = self.client.delete("/api/users/me/model-settings/credentials/openai")
        self.assertEqual(cleared.status_code, 204)
        current = self.client.get("/api/users/me/model-settings").json()
        self.assertEqual(current["model"], "gpt-4o")
        self.assertFalse(current["credentials"]["openai"]["has_api_key"])
        self.assertEqual(current["credential_source"], "missing")
        self.assertIsNone(resolve_model(self.db, self.user.id).api_key)

    def test_reset_restores_default_without_deleting_credentials(self) -> None:
        self.client.put("/api/users/me/model-settings", json={
            "provider": "gemini", "model": "gemini-2.5-flash", "api_key": "gemini-test-key-123456",
        })
        removed = self.client.delete("/api/users/me/model-settings")
        self.assertEqual(removed.status_code, 204)
        current = self.client.get("/api/users/me/model-settings").json()
        self.assertEqual(current["provider"], "deepseek")
        self.assertTrue(current["is_default"])
        self.assertTrue(current["credentials"]["gemini"]["has_api_key"])

        self.client.put("/api/users/me/model-settings", json={
            "provider": "deepseek", "model": "deepseek-reasoner",
        })
        selection = resolve_model(self.db, self.user.id)
        self.assertEqual(selection.model, "deepseek-reasoner")
        self.assertEqual(selection.api_key.get_secret_value(), "project-deepseek-key")

    def test_default_uses_project_key_even_when_a_user_deepseek_key_exists(self) -> None:
        self.client.put("/api/users/me/model-settings", json={
            "provider": "deepseek", "model": "deepseek-chat", "api_key": "user-deepseek-key-123456",
        })
        self.client.delete("/api/users/me/model-settings")
        current = self.client.get("/api/users/me/model-settings").json()
        self.assertEqual(current["credential_source"], "project")
        selection = resolve_model(self.db, self.user.id)
        self.assertTrue(selection.is_default)
        self.assertEqual(selection.api_key.get_secret_value(), "project-deepseek-key")
        self.client.delete("/api/users/me/model-settings/credentials/deepseek")
        self.assertTrue(self.client.get("/api/users/me/model-settings").json()["is_default"])

    def test_invalid_provider_model_and_credential_actions_are_rejected(self) -> None:
        invalid_provider = self.client.put("/api/users/me/model-settings", json={
            "provider": "unknown", "model": "gpt-4o",
        })
        self.assertEqual(invalid_provider.status_code, 422)
        invalid_model = self.client.put("/api/users/me/model-settings", json={
            "provider": "openai", "model": "deepseek-chat",
        })
        self.assertEqual(invalid_model.status_code, 422)
        short_key = self.client.put("/api/users/me/model-settings", json={
            "provider": "openai", "model": "gpt-4o", "api_key": "short",
        })
        self.assertEqual(short_key.status_code, 422)
        self.assertNotIn("short", short_key.text)
        self.assertEqual(
            self.client.delete("/api/users/me/model-settings/credentials/unknown").status_code,
            422,
        )


if __name__ == "__main__":
    unittest.main()
