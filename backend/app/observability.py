import json
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from time import perf_counter

from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("rag.requests")
SAFE_FIELDS = {"status", "source", "index_status", "chunk_count", "chunks",
               "deleted", "action", "created_at", "read_at"}


def configure_logging() -> None:
    if logger.handlers:
        return
    directory = Path(__file__).resolve().parents[1] / "logs"
    directory.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    for handler in (logging.StreamHandler(), RotatingFileHandler(
        directory / "api.log", maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8",
    )):
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    project_logger = logging.getLogger("app")
    project_logger.setLevel(logging.INFO)
    for handler in logger.handlers:
        project_logger.addHandler(handler)
    project_logger.propagate = False


def response_summary(value):
    if isinstance(value, list):
        return {"count": len(value), "sample": [response_summary(item) for item in value[:3]]}
    if isinstance(value, dict):
        return {key: item[:100] if isinstance(item, str) else response_summary(item)
                for key, item in value.items() if key in SAFE_FIELDS}
    return value if isinstance(value, (bool, int)) else None


class RequestLoggingMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        start = perf_counter()
        status = 500
        json_response = False
        body = bytearray()
        truncated = False

        async def capture(message: Message) -> None:
            nonlocal status, json_response, truncated
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = dict(message.get("headers", []))
                json_response = b"application/json" in headers.get(b"content-type", b"")
            elif message["type"] == "http.response.body" and json_response:
                chunk = message.get("body", b"")
                if len(body) + len(chunk) <= 16384 and not truncated:
                    body.extend(chunk)
                else:
                    truncated = True
                    body.clear()
            await send(message)

        try:
            await self.app(scope, receive, capture)
        except Exception as exc:
            logger.error("request_failed exception_type=%s", type(exc).__name__)
            raise
        finally:
            summary = None
            if json_response and not truncated:
                try:
                    summary = response_summary(json.loads(body))
                except (ValueError, UnicodeDecodeError):
                    pass
            route = getattr(scope.get("route"), "path", "<unmatched>")
            logger.info("method=%s route=%s status=%s duration_ms=%.1f response=%s",
                        scope["method"], route, status, (perf_counter() - start) * 1000,
                        json.dumps(summary, ensure_ascii=False) if summary is not None else "-")
