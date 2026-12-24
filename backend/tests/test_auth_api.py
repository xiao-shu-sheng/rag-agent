import unittest
from datetime import date, timedelta
from io import BytesIO
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.deps import get_code_store, get_token_store
from app.config import Settings
from app.database.models import User
from app.database.postgres import Base, get_db
from app.main import app
from app.security.codes import MemoryCodeStore
from app.security.errors import EmailDeliveryError
from app.security.passwords import hash_password, verify_password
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
            patch("app.api.users.get_settings", return_value=settings),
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
        self.assertEqual(code_response.status_code, 201)
        self.assertEqual(code_response.json()["expires_in"], 300)
        self.assertNotIn("code", code_response.json())
        self.assertEqual(code_response.headers["cache-control"], "no-store")
        self.assertEqual(self.send_email.call_args.args[0], self.email)
        self.assertEqual(self.send_email.call_args.args[2], "register")

        register_response = self.client.post(
            "/api/users",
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
            "/api/users/me",
            headers={"Authorization": f"Bearer {email_tokens['access_token']}"},
        )
        self.assertEqual(me_response.status_code, 200)
        self.assertEqual(me_response.json()["phone"], self.phone)

        refresh_response = self.client.patch(
            "/api/auth/sessions/current",
            json={"refresh_token": email_tokens["refresh_token"]},
        )
        self.assertEqual(refresh_response.status_code, 200)
        rotated_tokens = refresh_response.json()
        self.assertNotEqual(rotated_tokens["refresh_token"], email_tokens["refresh_token"])
        reused_response = self.client.patch(
            "/api/auth/sessions/current",
            json={"refresh_token": email_tokens["refresh_token"]},
        )
        self.assertEqual(reused_response.status_code, 401)

        phone_tokens = self._login(phone=self.phone)
        self.assertIn("access_token", phone_tokens)
        logout_response = self.client.request(
            "DELETE",
            "/api/auth/sessions/current",
            json={"refresh_token": rotated_tokens["refresh_token"]},
            headers={"Authorization": f"Bearer {rotated_tokens['access_token']}"},
        )
        self.assertEqual(logout_response.status_code, 204)
        self.assertEqual(logout_response.content, b"")
        logged_out_response = self.client.patch(
            "/api/auth/sessions/current",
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
            "/api/auth/sessions",
            json={
                "email": self.email,
                "password": "wrong123",
                "code": self._last_sent_code(),
            },
        )
        self.assertEqual(wrong_password.status_code, 401)

    def test_protected_route_requires_valid_access_token(self) -> None:
        missing = self.client.get("/api/users/me")
        self.assertEqual(missing.status_code, 401)
        malformed = self.client.get(
            "/api/users/me",
            headers={"Authorization": "Bearer not-a-token"},
        )
        self.assertEqual(malformed.status_code, 401)

    def test_every_business_route_rejects_missing_access_token(self) -> None:
        session_id = uuid4()
        document_id = uuid4()
        requests = [
            ("GET", "/api/users/me", {}),
            ("PUT", "/api/users/me", {"json": self._profile_payload()}),
            (
                "PUT",
                "/api/users/me/password",
                {"json": {"current_password": "secret123", "new_password": "newsecret123"}},
            ),
            ("PUT", "/api/users/me/avatar", {"files": {"avatar": ("a.png", b"avatar", "image/png")}}),
            ("GET", "/api/users/me/avatar", {}),
            ("DELETE", "/api/users/me/avatar", {}),
            ("GET", "/api/users/me/model-settings", {}),
            (
                "PUT",
                "/api/users/me/model-settings",
                {"json": {"provider": "deepseek", "model": "deepseek-chat"}},
            ),
            ("DELETE", "/api/users/me/model-settings", {}),
            ("DELETE", "/api/users/me/model-settings/credentials/openai", {}),
            ("POST", "/api/chat/sessions", {"json": {"title": "未登录会话"}}),
            ("GET", "/api/chat/sessions", {}),
            ("GET", "/api/chat/events", {}),
            ("DELETE", f"/api/chat/sessions/{session_id}", {}),
            ("PATCH", f"/api/chat/sessions/{session_id}", {"json": {"title": "新标题"}}),
            ("GET", f"/api/chat/sessions/{session_id}/messages", {}),
            ("POST", f"/api/chat/sessions/{session_id}/messages", {"json": {"question": "问题"}}),
            ("GET", "/api/documents/defaults", {}),
            ("GET", "/api/documents/uploads", {}),
            ("GET", "/api/documents/history", {}),
            ("POST", "/api/activity/events", {"json": {"page": "/chat", "action": "page_view"}}),
            ("GET", "/api/activity/statistics", {}),
            (
                "POST",
                "/api/activity/reports",
                {"json": {"start": "2026-01-01T00:00:00Z", "end": "2026-01-02T00:00:00Z"}},
            ),
            ("POST", "/api/documents", {"files": {"file": ("a.txt", b"hello", "text/plain")}}),
            ("PUT", f"/api/documents/{document_id}/index", {}),
            ("DELETE", f"/api/documents/{document_id}", {}),
            ("GET", f"/api/documents/{document_id}", {}),
            (
                "DELETE",
                "/api/auth/sessions/current",
                {"json": {"refresh_token": "refresh-token"}},
            ),
        ]
        with patch("app.api.documents.create_vector_store"):
            for method, path, kwargs in requests:
                with self.subTest(method=method, path=path):
                    response = self.client.request(method, path, **kwargs)
                    self.assertEqual(response.status_code, 401)
                    self.assertEqual(response.json(), {"detail": "未登录"})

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
            "/api/users",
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

    def test_profile_fields_can_be_updated(self) -> None:
        self._register()
        tokens = self._login(email=self.email)
        response = self.client.put(
            "/api/users/me",
            headers=self._auth_headers(tokens),
            json={
                "email": " New.User@Example.com ",
                "phone": "139-0013-9000",
                "nickname": "  小菜  ",
                "hobbies": " 阅读、烹饪、旅行 ",
                "birth_date": "1995-06-18",
                "bio": "  喜欢探索新知识。 ",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "id": response.json()["id"],
                "email": "new.user@example.com",
                "phone": "13900139000",
                "nickname": "小菜",
                "hobbies": "阅读、烹饪、旅行",
                "birth_date": "1995-06-18",
                "bio": "喜欢探索新知识。",
                "has_avatar": False,
            },
        )
        self.assertNotIn("password", response.json())
        self.assertNotIn("avatar_content", response.json())
        user = self.db.get(User, UUID(response.json()["id"]))
        self.assertEqual(user.username, "new.user@example.com")

        future = self.client.put(
            "/api/users/me",
            headers=self._auth_headers(tokens),
            json={
                **self._profile_payload(),
                "email": "new.user@example.com",
                "phone": "13900139000",
                "birth_date": str(date.today() + timedelta(days=1)),
            },
        )
        self.assertEqual(future.status_code, 422)

    def test_profile_rejects_duplicate_contacts(self) -> None:
        self._register()
        tokens = self._login(email=self.email)
        self.db.add(
            User(
                username="other@example.com",
                email="other@example.com",
                phone="13900139000",
                password_hash=hash_password("other123"),
            )
        )
        self.db.commit()
        duplicate_email = self.client.put(
            "/api/users/me",
            headers=self._auth_headers(tokens),
            json={**self._profile_payload(), "email": "other@example.com"},
        )
        self.assertEqual(duplicate_email.status_code, 409)
        duplicate_phone = self.client.put(
            "/api/users/me",
            headers=self._auth_headers(tokens),
            json={**self._profile_payload(), "phone": "13900139000"},
        )
        self.assertEqual(duplicate_phone.status_code, 409)

    def test_password_change_requires_current_password(self) -> None:
        self._register()
        tokens = self._login(email=self.email)
        wrong_current = self.client.put(
            "/api/users/me/password",
            headers=self._auth_headers(tokens),
            json={"current_password": "wrong123", "new_password": "newsecret123"},
        )
        self.assertEqual(wrong_current.status_code, 400)
        weak_password = self.client.put(
            "/api/users/me/password",
            headers=self._auth_headers(tokens),
            json={"current_password": self.password, "new_password": "onlyletters"},
        )
        self.assertEqual(weak_password.status_code, 422)
        changed = self.client.put(
            "/api/users/me/password",
            headers=self._auth_headers(tokens),
            json={"current_password": self.password, "new_password": "newsecret123"},
        )
        self.assertEqual(changed.status_code, 204)
        self.assertEqual(changed.content, b"")
        user = self.db.scalar(select(User).where(User.email == self.email))
        self.assertTrue(verify_password("newsecret123", user.password_hash))
        self.password = "newsecret123"
        self.assertIn("access_token", self._login(email=self.email))

    def test_password_reset_supports_email_and_phone(self) -> None:
        self._register()
        for account_type, new_password in (("email", "newsecret123"), ("phone", "another123")):
            with self.subTest(account_type=account_type):
                code_response = self.client.post(
                    "/api/auth/verification-codes",
                    json={"purpose": "reset_password", account_type: getattr(self, account_type)},
                )
                self.assertEqual(code_response.status_code, 201)
                self.assertEqual(code_response.headers["cache-control"], "no-store")
                self.assertNotIn("code", code_response.json())
                self.assertEqual(self.send_email.call_args.args[0], self.email)
                self.assertEqual(self.send_email.call_args.args[2], "reset_password")
                code = self._last_sent_code()

                weak_password = self.client.post(
                    "/api/auth/password-resets",
                    json={account_type: getattr(self, account_type), "new_password": "onlyletters", "code": code},
                )
                self.assertEqual(weak_password.status_code, 422)

                payload = {account_type: getattr(self, account_type), "new_password": new_password, "code": code}
                reset_response = self.client.post("/api/auth/password-resets", json=payload)
                self.assertEqual(reset_response.status_code, 204)
                self.assertEqual(reset_response.content, b"")
                self.assertEqual(reset_response.headers["cache-control"], "no-store")
                self.assertEqual(self.client.post("/api/auth/password-resets", json=payload).status_code, 400)

                user = self.db.scalar(select(User).where(User.email == self.email))
                self.assertTrue(verify_password(new_password, user.password_hash))
                self.password = new_password
                self.assertIn("access_token", self._login(**{account_type: getattr(self, account_type)}))

    def test_password_reset_code_request_does_not_reveal_unknown_accounts(self) -> None:
        self._register()
        known = self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "reset_password", "email": self.email},
        )
        sent_count = self.send_email.call_count
        unknown_email = self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "reset_password", "email": "missing@example.com"},
        )
        unknown_phone = self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "reset_password", "phone": "13900139000"},
        )

        self.assertEqual(known.status_code, 201)
        self.assertEqual(unknown_email.status_code, 201)
        self.assertEqual(unknown_phone.status_code, 201)
        self.assertEqual(known.json(), unknown_email.json())
        self.assertEqual(known.json(), unknown_phone.json())
        self.assertEqual(known.json()["message"], "如果账号存在，验证码已发送至绑定邮箱")
        self.assertEqual(self.send_email.call_count, sent_count)
        unknown_reset = self.client.post(
            "/api/auth/password-resets",
            json={"email": "missing@example.com", "new_password": "newsecret123", "code": self._last_sent_code()},
        )
        self.assertEqual(unknown_reset.status_code, 400)

    def test_password_reset_rejects_a_login_code(self) -> None:
        self._register()
        self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "login", "email": self.email},
        )
        response = self.client.post(
            "/api/auth/password-resets",
            json={"email": self.email, "new_password": "newsecret123", "code": self._last_sent_code()},
        )
        self.assertEqual(response.status_code, 400)
        user = self.db.scalar(select(User).where(User.email == self.email))
        self.assertTrue(verify_password(self.password, user.password_hash))

    def test_avatar_upload_read_and_delete(self) -> None:
        self._register()
        tokens = self._login(email=self.email)
        headers = self._auth_headers(tokens)
        invalid = self.client.put(
            "/api/users/me/avatar",
            headers=headers,
            files={"avatar": ("avatar.txt", b"not-an-image", "text/plain")},
        )
        self.assertEqual(invalid.status_code, 422)
        oversized = self.client.put(
            "/api/users/me/avatar",
            headers=headers,
            files={"avatar": ("avatar.png", b"x" * (2 * 1024 * 1024 + 1), "image/png")},
        )
        self.assertEqual(oversized.status_code, 413)

        image = BytesIO()
        Image.new("RGB", (8, 8), "green").save(image, format="PNG")
        content = image.getvalue()
        uploaded = self.client.put(
            "/api/users/me/avatar",
            headers=headers,
            files={"avatar": ("avatar.png", content, "image/png")},
        )
        self.assertEqual(uploaded.status_code, 200)
        self.assertTrue(uploaded.json()["has_avatar"])
        downloaded = self.client.get("/api/users/me/avatar", headers=headers)
        self.assertEqual(downloaded.status_code, 200)
        self.assertEqual(downloaded.content, content)
        self.assertEqual(downloaded.headers["content-type"], "image/png")
        self.assertEqual(downloaded.headers["cache-control"], "private, no-store")
        removed = self.client.delete("/api/users/me/avatar", headers=headers)
        self.assertEqual(removed.status_code, 204)
        self.assertEqual(self.client.get("/api/users/me/avatar", headers=headers).status_code, 404)

    def _register(self) -> None:
        code_response = self.client.post(
            "/api/auth/verification-codes",
            json={"purpose": "register", "email": self.email, "phone": self.phone},
        )
        self.assertEqual(code_response.status_code, 201)
        response = self.client.post(
            "/api/users",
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
        self.assertEqual(code_response.status_code, 201)
        self.assertNotIn("code", code_response.json())
        self.assertEqual(self.send_email.call_args.args[0], self.email)
        self.assertEqual(self.send_email.call_args.args[2], "login")
        response = self.client.post(
            "/api/auth/sessions",
            json={
                "email": email,
                "phone": phone,
                "password": self.password,
                "code": self._last_sent_code(),
            },
        )
        self.assertEqual(response.status_code, 201)
        return response.json()

    def _profile_payload(self) -> dict:
        return {
            "email": self.email,
            "phone": self.phone,
            "nickname": None,
            "hobbies": None,
            "birth_date": None,
            "bio": None,
        }

    @staticmethod
    def _auth_headers(tokens: dict) -> dict[str, str]:
        return {"Authorization": f"Bearer {tokens['access_token']}"}

    def _override_db(self):
        yield self.db

    def _last_sent_code(self) -> str:
        return self.send_email.call_args.args[1]


if __name__ == "__main__":
    unittest.main()
