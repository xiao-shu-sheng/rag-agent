import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Protocol
from uuid import UUID

import jwt
from redis import Redis
from redis.exceptions import RedisError

from app.security.errors import CacheUnavailable, InvalidToken

_ALGORITHM = "HS256"


class TokenStore(Protocol):
    def save(self, digest: str, user_id: str, ttl_seconds: int) -> None: ...

    def pop(self, digest: str) -> str | None: ...

    def delete(self, digest: str) -> None: ...


class MemoryTokenStore:
    def __init__(self) -> None:
        self._items: dict[str, tuple[str, float]] = {}

    def save(self, digest: str, user_id: str, ttl_seconds: int) -> None:
        self._items[digest] = (user_id, time_limit(ttl_seconds))

    def pop(self, digest: str) -> str | None:
        item = self._items.pop(digest, None)
        if item is None or item[1] <= datetime.now(timezone.utc).timestamp():
            return None
        return item[0]

    def delete(self, digest: str) -> None:
        self._items.pop(digest, None)


class RedisTokenStore:
    def __init__(self, url: str) -> None:
        self._redis = Redis.from_url(url, decode_responses=True)

    def save(self, digest: str, user_id: str, ttl_seconds: int) -> None:
        try:
            self._redis.set(self._key(digest), user_id, ex=ttl_seconds)
        except RedisError as exc:
            raise CacheUnavailable() from exc

    def pop(self, digest: str) -> str | None:
        try:
            return self._redis.getdel(self._key(digest))
        except RedisError as exc:
            raise CacheUnavailable() from exc

    def delete(self, digest: str) -> None:
        try:
            self._redis.delete(self._key(digest))
        except RedisError as exc:
            raise CacheUnavailable() from exc

    @staticmethod
    def _key(digest: str) -> str:
        return f"auth:refresh:{digest}"


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_access_token(user_id: UUID, secret: str, minutes: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "typ": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=minutes)).timestamp()),
        "jti": secrets.token_hex(8),
    }
    return jwt.encode(payload, secret, algorithm=_ALGORITHM)


def decode_access_token(token: str, secret: str) -> UUID:
    try:
        payload = jwt.decode(token, secret, algorithms=[_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise InvalidToken() from exc
    if payload.get("typ") != "access":
        raise InvalidToken()
    try:
        return UUID(str(payload["sub"]))
    except (KeyError, ValueError) as exc:
        raise InvalidToken() from exc


def issue_token_pair(
    user_id: UUID,
    store: TokenStore,
    secret: str,
    access_minutes: int,
    refresh_days: int,
) -> dict[str, str | int]:
    refresh_token = secrets.token_urlsafe(32)
    store.save(hash_refresh_token(refresh_token), str(user_id), refresh_days * 24 * 60 * 60)
    return {
        "access_token": create_access_token(user_id, secret, access_minutes),
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": access_minutes * 60,
    }


def rotate_refresh_token(
    refresh_token: str,
    store: TokenStore,
    secret: str,
    access_minutes: int,
    refresh_days: int,
) -> dict[str, str | int] | None:
    user_id = store.pop(hash_refresh_token(refresh_token))
    if user_id is None:
        return None
    return issue_token_pair(UUID(user_id), store, secret, access_minutes, refresh_days)


def revoke_refresh_token(refresh_token: str, store: TokenStore) -> None:
    store.delete(hash_refresh_token(refresh_token))


def time_limit(ttl_seconds: int) -> float:
    return datetime.now(timezone.utc).timestamp() + ttl_seconds
