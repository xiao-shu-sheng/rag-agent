from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.api.auth import router as auth_router
from app.api.activity import router as activity_router
from app.api.documents import router as documents_router, reads_router
from app.api.chat import router as chat_router
from app.api.model_settings import router as model_settings_router
from app.api.users import router as users_router
from app.api.voice import router as voice_router
from app.database.postgres import close_database, get_db
from app.observability import RequestLoggingMiddleware, configure_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    try:
        yield
    finally:
        close_database()


app = FastAPI(title="RAG Agent", lifespan=lifespan)
app.add_middleware(RequestLoggingMiddleware)
app.include_router(auth_router)
app.include_router(activity_router)
app.include_router(model_settings_router)
app.include_router(users_router)
app.include_router(voice_router)
app.include_router(documents_router)
app.include_router(reads_router)
app.include_router(chat_router)


@app.exception_handler(OperationalError)
async def database_unavailable(request: Request, exc: OperationalError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "数据库暂不可用，请检查数据库服务后重试"})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    inspector = inspect(db.connection())
    required = {
        "activity_events": {"user_id", "page", "action", "created_at", "duration_ms", "browser_fingerprint", "os", "device", "client_ip", "latitude", "longitude"},
        "model_usage": {"provider", "model", "input_tokens", "output_tokens"},
        "user_model_preferences": {"user_id", "provider", "model"},
        "user_model_credentials": {"user_id", "provider", "encrypted_api_key", "key_hint"},
        "users": {"nickname", "hobbies", "birth_date", "bio", "avatar_content", "avatar_media_type"},
        "documents": {"index_status", "chunk_count", "deleted_at"},
        "voice_recordings": {"user_id", "content", "transcript", "media_type"},
        "document_reads": {"document_id"},
        "chat_sessions": {"deleted_at"},
        "chat_messages": {"sources", "voice_recording_id"},
        "session_events": {"action"},
    }
    tables = set(inspector.get_table_names())
    for table, columns in required.items():
        if table not in tables or not columns <= {c["name"] for c in inspector.get_columns(table)}:
            raise HTTPException(503, "业务数据库迁移尚未完成，请检查迁移记录")
    return {"status": "ready"}
