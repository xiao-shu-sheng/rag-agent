import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.deps import get_code_store, get_token_store
from app.config import Settings
from app.database.postgres import Base, get_db
from app.main import app
from app.security.codes import MemoryCodeStore
from app.security.errors import EmailDeliveryError
from app.security.tokens import MemoryTokenStore


class AuthApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.codes = MemoryCodeStore()
        self.tokens = MemoryTokenStore()
        self.secret = "test-secret-key-with-32-characters-min"
        settings = Settings(
            postgres_uri="sqlite://",
            jwt_secret=self.secret,
            qq_email="sender@qq.com",
            qq_email_auth_code="test-auth-code",
        )
        self.settings_patches = [
            patch("app.api.auth.get_settings", return_value=settings),
            patch("app.api.deps.get_settings", return_value=settings),
        ]
        for settings_patch in self.settings_patches:
            settings_patch.start()
        self.mail_patch = patch("app.api.auth.send_verification_email")
        self.send_email = self.mail_patch.start()

        app.dependency_overrides[get_db] = self._override_db
        app.dependency_overrides[get_code_store] = lambda: self.codes
        app.dependency_overrides[get_token_store] = lambda: self.tokens
        self.client = TestClient(app)
        self.email = "user@example.com"
        self.phone = "13800138000"
        self.password = "secret123"

    def tearDown(self) -> None:
        self.client.close()
        self.mail_patch.stop()
        app.dependency_overrides.clear()
        for settings_patch in self.settings_patches:
            settings_patch.stop()
        self.db.close()
        self.engine.dispose()

    def test_complete_email_and_phone_authentication_flow(self) -> None:
        code_response = self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "register", "email": self.email, "phone": self.phone},
        )
        self.assertEqual(code_response.status_code, 200)
        self.assertEqual(code_response.json()["expires_in"], 300)
        self.assertNotIn("code", code_response.json())
        self.assertEqual(code_response.headers["cache-control"], "no-store")
        self.assertEqual(self.send_email.call_args.args[0], self.email)
        self.assertEqual(self.send_email.call_args.args[2], "register")

        register_response = self.client.post(
            "/api/auth/register",
            json={
                "email": self.email,
                "phone": self.phone,
                "password": self.password,
                "code": self._last_sent_code(),
            },
        )
        self.assertEqual(register_response.status_code, 201)
        self.assertEqual(register_response.json()["email"], self.email)
        self.assertNotIn("password", register_response.json())

        email_tokens = self._login(email=self.email)
        me_response = self.client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {email_tokens['access_token']}"},
        )
        self.assertEqual(me_response.status_code, 200)
        self.assertEqual(me_response.json()["phone"], self.phone)

        refresh_response = self.client.post(
            "/api/auth/refresh",
            json={"refresh_token": email_tokens["refresh_token"]},
        )
        self.assertEqual(refresh_response.status_code, 200)
        rotated_tokens = refresh_response.json()
        self.assertNotEqual(rotated_tokens["refresh_token"], email_tokens["refresh_token"])
        reused_response = self.client.post(
            "/api/auth/refresh",
            json={"refresh_token": email_tokens["refresh_token"]},
        )
        self.assertEqual(reused_response.status_code, 401)

        phone_tokens = self._login(phone=self.phone)
        self.assertIn("access_token", phone_tokens)
        logout_response = self.client.post(
            "/api/auth/logout",
            json={"refresh_token": rotated_tokens["refresh_token"]},
        )
        self.assertEqual(logout_response.status_code, 204)
        logged_out_response = self.client.post(
            "/api/auth/refresh",
            json={"refresh_token": rotated_tokens["refresh_token"]},
        )
        self.assertEqual(logged_out_response.status_code, 401)

    def test_duplicate_contacts_and_invalid_credentials_are_rejected(self) -> None:
        self._register()
        duplicate_email = self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "register", "email": self.email, "phone": "13900139000"},
        )
        self.assertEqual(duplicate_email.status_code, 409)
        duplicate_phone = self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "register", "email": "other@example.com", "phone": self.phone},
        )
        self.assertEqual(duplicate_phone.status_code, 409)
        self.assertEqual(self.send_email.call_count, 1)

        code_response = self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "login", "email": self.email},
        )
        wrong_password = self.client.post(
            "/api/auth/login",
            json={
                "email": self.email,
                "password": "wrong123",
                "code": self._last_sent_code(),
            },
        )
        self.assertEqual(wrong_password.status_code, 401)

    def test_protected_route_requires_valid_access_token(self) -> None:
        missing = self.client.get("/api/auth/me")
        self.assertEqual(missing.status_code, 401)
        malformed = self.client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer not-a-token"},
        )
        self.assertEqual(malformed.status_code, 401)

    def test_registration_validates_contact_and_password_format(self) -> None:
        invalid_email = self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "register", "email": "invalid", "phone": self.phone},
        )
        self.assertEqual(invalid_email.status_code, 422)

        code_response = self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "register", "email": self.email, "phone": self.phone},
        )
        weak_password = self.client.post(
            "/api/auth/register",
            json={
                "email": self.email,
                "phone": self.phone,
                "password": "onlyletters",
                "code": self._last_sent_code(),
            },
        )
        self.assertEqual(weak_password.status_code, 422)

    def test_email_delivery_failure_returns_generic_error(self) -> None:
        self.send_email.side_effect = EmailDeliveryError()
        response = self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "register", "email": self.email, "phone": self.phone},
        )
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["detail"], "验证码邮件发送失败，请稍后重试")

    def _register(self) -> None:
        code_response = self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "register", "email": self.email, "phone": self.phone},
        )
        response = self.client.post(
            "/api/auth/register",
            json={
                "email": self.email,
                "phone": self.phone,
                "password": self.password,
                "code": self._last_sent_code(),
            },
        )
        self.assertEqual(response.status_code, 201)

    def _login(self, email: str | None = None, phone: str | None = None) -> dict:
        code_response = self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "login", "email": email, "phone": phone},
        )
        self.assertEqual(code_response.status_code, 200)
        self.assertNotIn("code", code_response.json())
        self.assertEqual(self.send_email.call_args.args[0], self.email)
        self.assertEqual(self.send_email.call_args.args[2], "login")
        response = self.client.post(
            "/api/auth/login",
            json={
                "email": email,
                "phone": phone,
                "password": self.password,
                "code": self._last_sent_code(),
            },
        )
        self.assertEqual(response.status_code, 200)
        return response.json()

    def _override_db(self):
        yield self.db

    def _last_sent_code(self) -> str:
        return self.send_email.call_args.args[1]


if __name__ == "__main__":
    unittest.main()
