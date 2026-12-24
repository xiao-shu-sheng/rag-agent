import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database.models import User
from app.database.postgres import Base
from app.main import app
from app.security.codes import MemoryCodeStore
from app.security.errors import AuthError, InvalidToken
from app.security.passwords import verify_password
from app.security.tokens import MemoryTokenStore, create_access_token, decode_access_token
from app.services.auth import (
    login_user,
    logout_session,
    read_current_user,
    refresh_session,
    register_user,
    request_login_code,
    request_register_code,
)


class AuthServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.codes = MemoryCodeStore()
        self.tokens = MemoryTokenStore()
        self.secret = "test-secret-key-with-32-characters-min"
        self.email = "user@example.com"
        self.phone = "13800138000"
        self.password = "secret123"

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()

    def test_register_login_and_refresh(self) -> None:
        register_code = request_register_code(self.db, self.codes, self.secret, self.email, self.phone, 300)
        user = register_user(
            self.db, self.codes, self.secret, " User@Example.com ", "138-0013-8000", self.password, register_code
        )
        self.assertNotEqual(user.password_hash, self.password)
        self.assertTrue(user.password_hash.startswith("$argon2"))
        self.assertTrue(verify_password(self.password, user.password_hash))
        self.assertEqual(user.email, self.email)
        self.assertEqual(user.phone, self.phone)

        email_code, email_recipient = request_login_code(
            self.db, self.codes, self.secret, self.email, None, 300
        )
        self.assertEqual(email_recipient, user.email)
        email_tokens = login_user(
            self.db, self.codes, self.tokens, self.secret, self.email, None, self.password, email_code, 15, 7
        )
        current = read_current_user(self.db, f"Bearer {email_tokens['access_token']}", self.secret)
        self.assertEqual(current.id, user.id)

        phone_code, phone_recipient = request_login_code(self.db, self.codes, self.secret, None, self.phone, 300)
        self.assertEqual(phone_recipient, user.email)
        phone_tokens = login_user(
            self.db, self.codes, self.tokens, self.secret, None, self.phone, self.password, phone_code, 15, 7
        )
        rotated = refresh_session(self.tokens, self.secret, str(phone_tokens["refresh_token"]), 15, 7)
        self.assertNotEqual(rotated["refresh_token"], phone_tokens["refresh_token"])
        with self.assertRaises(AuthError) as reused:
            refresh_session(self.tokens, self.secret, str(phone_tokens["refresh_token"]), 15, 7)
        self.assertEqual(reused.exception.status_code, 401)
        logout_session(self.tokens, str(rotated["refresh_token"]))
        with self.assertRaises(AuthError):
            refresh_session(self.tokens, self.secret, str(rotated["refresh_token"]), 15, 7)

    def test_duplicate_email_and_phone_are_rejected(self) -> None:
        code = request_register_code(self.db, self.codes, self.secret, self.email, self.phone, 300)
        register_user(self.db, self.codes, self.secret, self.email, self.phone, self.password, code)
        with self.assertRaises(AuthError) as email_error:
            request_register_code(self.db, self.codes, self.secret, self.email, "13900139000", 300)
        self.assertEqual(email_error.exception.status_code, 409)
        with self.assertRaises(AuthError) as phone_error:
            request_register_code(self.db, self.codes, self.secret, "other@example.com", self.phone, 300)
        self.assertEqual(phone_error.exception.status_code, 409)

    def test_code_is_single_use_and_expires(self) -> None:
        code = request_register_code(self.db, self.codes, self.secret, self.email, self.phone, 300)
        register_user(self.db, self.codes, self.secret, self.email, self.phone, self.password, code)
        self.db.delete(self.db.get(User, self._only_user_id()))
        self.db.commit()
        with self.assertRaises(AuthError):
            register_user(self.db, self.codes, self.secret, self.email, self.phone, self.password, code)

        expired = request_register_code(self.db, self.codes, self.secret, self.email, self.phone, -1)
        with self.assertRaises(AuthError) as expired_error:
            register_user(self.db, self.codes, self.secret, self.email, self.phone, self.password, expired)
        self.assertEqual(expired_error.exception.detail, "验证码错误或已过期")

    def test_wrong_code_locks_after_five_attempts(self) -> None:
        code = request_register_code(self.db, self.codes, self.secret, self.email, self.phone, 300)
        for _ in range(5):
            with self.assertRaises(AuthError):
                register_user(self.db, self.codes, self.secret, self.email, self.phone, self.password, "000000")
        with self.assertRaises(AuthError):
            register_user(self.db, self.codes, self.secret, self.email, self.phone, self.password, code)

    def test_login_rejects_wrong_password_and_expired_access_token(self) -> None:
        code = request_register_code(self.db, self.codes, self.secret, self.email, self.phone, 300)
        user = register_user(self.db, self.codes, self.secret, self.email, self.phone, self.password, code)
        login_code, recipient = request_login_code(self.db, self.codes, self.secret, self.email, None, 300)
        self.assertEqual(recipient, user.email)
        with self.assertRaises(AuthError) as password_error:
            login_user(
                self.db, self.codes, self.tokens, self.secret, self.email, None, "wrong123", login_code, 15, 7
            )
        self.assertEqual(password_error.exception.status_code, 401)
        expired = create_access_token(user.id, self.secret, -1)
        with self.assertRaises(InvalidToken):
            decode_access_token(expired, self.secret)

    def test_login_requires_one_account(self) -> None:
        with self.assertRaises(AuthError) as error:
            request_login_code(self.db, self.codes, self.secret, self.email, self.phone, 300)
        self.assertEqual(error.exception.status_code, 422)

    def test_auth_routes_registered(self) -> None:
        paths = set(_route_paths(app.routes))
        self.assertTrue(
            {
                "/api/auth/verification-codes",
                "/api/auth/sessions",
                "/api/auth/sessions/current",
                "/api/auth/password-resets",
                "/api/users",
                "/api/users/me",
            }
            <= paths
        )
        self.assertFalse(
            {
                "/api/auth/register",
                "/api/auth/login",
                "/api/auth/refresh",
                "/api/auth/logout",
                "/api/auth/me",
            }
            & paths
        )

    def _only_user_id(self):
        return self.db.query(User).one().id


def _route_paths(routes) -> list[str]:
    paths: list[str] = []
    for route in routes:
        path = getattr(route, "path", None)
        if path:
            paths.append(path)
        original = getattr(route, "original_router", None)
        if original is not None:
            paths.extend(_route_paths(original.routes))
    return paths
