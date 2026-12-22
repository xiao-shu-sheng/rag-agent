import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Protocol

from redis import Redis
from redis.exceptions import RedisError

from app.security.errors import CacheUnavailable

_CHECK_CODE_SCRIPT = """
local raw = redis.call('GET', KEYS[1])
if not raw then
    return 'missing'
end
local data = cjson.decode(raw)
if data['digest'] ~= ARGV[1] then
    local attempts = tonumber(data['attempts']) + 1
    if attempts >= tonumber(ARGV[2]) then
        redis.call('DEL', KEYS[1])
        return 'locked'
    end
    local ttl = redis.call('TTL', KEYS[1])
    if ttl <= 0 then
        redis.call('DEL', KEYS[1])
        return 'missing'
    end
    data['attempts'] = attempts
    redis.call('SET', KEYS[1], cjson.encode(data), 'EX', ttl)
    return 'mismatch'
end
redis.call('DEL', KEYS[1])
return 'ok'
"""


def digest_code(secret: str, code: str) -> str:
    return hmac.new(secret.encode(), code.strip().encode(), hashlib.sha256).hexdigest()


class CodeStore(Protocol):
    def put(self, key: str, digest: str, ttl_seconds: int) -> None: ...

    def check(self, key: str, digest: str, max_attempts: int = 5) -> str: ...


@dataclass
class _CodeRecord:
    digest: str
    expires_at: float
    attempts: int = 0


class MemoryCodeStore:
    def __init__(self) -> None:
        self._items: dict[str, _CodeRecord] = {}

    def put(self, key: str, digest: str, ttl_seconds: int) -> None:
        self._items[key] = _CodeRecord(digest, time.time() + ttl_seconds)

    def check(self, key: str, digest: str, max_attempts: int = 5) -> str:
        record = self._items.get(key)
        if record is None or record.expires_at <= time.time():
            self._items.pop(key, None)
            return "missing"
        if not hmac.compare_digest(record.digest, digest):
            record.attempts += 1
            if record.attempts >= max_attempts:
                self._items.pop(key, None)
                return "locked"
            return "mismatch"
        self._items.pop(key, None)
        return "ok"


class RedisCodeStore:
    def __init__(self, url: str) -> None:
        self._redis = Redis.from_url(url, decode_responses=True)

    def put(self, key: str, digest: str, ttl_seconds: int) -> None:
        payload = json.dumps({"digest": digest, "attempts": 0})
        try:
            self._redis.set(self._key(key), payload, ex=ttl_seconds)
        except RedisError as exc:
            raise CacheUnavailable() from exc

    def check(self, key: str, digest: str, max_attempts: int = 5) -> str:
        redis_key = self._key(key)
        try:
            return self._redis.eval(_CHECK_CODE_SCRIPT, 1, redis_key, digest, max_attempts)
        except RedisError as exc:
            raise CacheUnavailable() from exc

    @staticmethod
    def _key(key: str) -> str:
        return f"auth:code:{key}"
