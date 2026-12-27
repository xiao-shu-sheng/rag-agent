from uuid import UUID
from datetime import datetime
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.models import ChatMessage, ChatSession, SessionEvent, User
from app.database.checkpoint import checkpoint_store
from app.database.postgres import get_db
from app.database.voice import VoiceRecording
from app.services.llm import create_chat_model
from app.services.model_settings import ModelConfigurationError, resolve_model
from app.services.rag import answer_question, retrieve, stream_answer
from app.services.sessions import create_session, delete_session, list_events, list_messages, list_sessions, rename_session
from app.services.vector_store import create_vector_store
from app.services.usage import save_usage
from app.services.web_search import WebSearchError, search_web
from app.services.time_range import time_bounds
from app.services.datetime_format import format_timestamp

router = APIRouter(prefix="/api/chat", tags=["chat"])


class NewSession(BaseModel):
    title: str = Field(default="新会话", min_length=1, max_length=200)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    web_search: bool = False
    voice_recording_id: UUID | None = None


class SessionTitle(BaseModel):
    title: str = Field(min_length=1, max_length=200)


def session_info(session: ChatSession):
    return {"id": str(session.id), "title": session.title, "created_at": format_timestamp(session.created_at)}


def find_session(db: Session, user_id: UUID, session_id: UUID) -> ChatSession:
    session = db.get(ChatSession, session_id)
    if session is None or session.user_id != user_id or session.deleted_at is not None:
        raise HTTPException(404, "会话不存在")
    return session


def validate_voice(db: Session, user_id: UUID, recording_id: UUID | None) -> None:
    if recording_id is None:
        return
    recording = db.get(VoiceRecording, recording_id)
    if recording is None or recording.user_id != user_id:
        raise HTTPException(404, "录音不存在")
    if not recording.transcript:
        raise HTTPException(422, "录音尚未完成转写")


@router.post("/sessions", status_code=201)
def new_session(body: NewSession, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    return session_info(create_session(db, user.id, body.title))


@router.get("/sessions")
def sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [session_info(item) for item in list_sessions(db, user.id)]


@router.get("/session-events")
def events(keyword: str = Query("", max_length=200), action: str = Query("", max_length=20),
           start: datetime | None = None, end: datetime | None = None,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    start, end = time_bounds(start, end)
    return [{"session_id": str(item.session_id), "title": item.title, "action": item.action,
             "created_at": format_timestamp(item.created_at)} for item in list_events(db, user.id, keyword, action, start, end)]


@router.delete("/sessions/{session_id}", status_code=204)
def remove_session(session_id: UUID, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)) -> None:
    if not delete_session(db, user.id, session_id):
        raise HTTPException(404, "会话不存在")


@router.patch("/sessions/{session_id}")
def update_title(session_id: UUID, body: SessionTitle, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    session = rename_session(db, user.id, session_id, body.title)
    if session is None:
        raise HTTPException(404, "会话不存在")
    return session_info(session)


@router.get("/sessions/{session_id}/messages")
def messages(session_id: UUID, user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    find_session(db, user.id, session_id)
    return [{"role": m.role, "content": m.content, "created_at": format_timestamp(m.created_at),
             "sources": m.sources or [], "voice_recording_id": m.voice_recording_id}
            for m in list_messages(db, user.id, session_id)]


@router.post("/sessions/{session_id}/messages", status_code=201)
def ask(session_id: UUID, body: Question, user: User = Depends(get_current_user),
        db: Session = Depends(get_db)):
    session = db.scalar(select(ChatSession).where(
        ChatSession.id == session_id, ChatSession.user_id == user.id,
        ChatSession.deleted_at.is_(None),
    ).with_for_update())
    if session is None:
        raise HTTPException(404, "会话不存在")
    validate_voice(db, user.id, body.voice_recording_id)
    previous = list_messages(db, user.id, session_id)
    history = [(HumanMessage if m.role == "user" else AIMessage)(content=m.content) for m in previous]
    try:
        selection = resolve_model(db, user.id)
        model = create_chat_model(selection)
        docs = retrieve(create_vector_store(), body.question, user.id)
        if body.web_search:
            docs.extend(search_web(body.question))
        with checkpoint_store() as saver:
            answer = answer_question(model, body.question, history, docs,
                                     checkpointer=saver, thread_id=str(session_id),
                                     on_usage=lambda usage: save_usage(
                                         db, user.id, usage, provider=selection.provider, model=selection.model
                                     ))
    except ModelConfigurationError as exc:
        raise HTTPException(exc.status_code, exc.detail) from exc
    except WebSearchError as exc:
        raise HTTPException(503, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(503, "检索或模型服务暂不可用") from exc
    db.add_all([
        ChatMessage(session_id=session_id, role="user", content=body.question,
                    voice_recording_id=body.voice_recording_id),
        ChatMessage(session_id=session_id, role="assistant", content=answer,
                    sources=[doc.metadata for doc in docs]),
    ])
    db.commit()
    return {"answer": answer, "sources": [doc.metadata for doc in docs]}


def sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/sessions/{session_id}/messages/stream")
def ask_stream(session_id: UUID, body: Question, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    session = db.scalar(select(ChatSession).where(
        ChatSession.id == session_id, ChatSession.user_id == user.id,
        ChatSession.deleted_at.is_(None),
    ).with_for_update())
    if session is None:
        raise HTTPException(404, "会话不存在")
    validate_voice(db, user.id, body.voice_recording_id)
    previous = list_messages(db, user.id, session_id)
    history = [(HumanMessage if m.role == "user" else AIMessage)(content=m.content) for m in previous]

    def generate():
        committed = False
        try:
            selection = resolve_model(db, user.id)
            model = create_chat_model(selection)
            docs = retrieve(create_vector_store(), body.question, user.id)
            if body.web_search:
                docs.extend(search_web(body.question))
            sources = [doc.metadata for doc in docs]
            yield sse("sources", {"sources": sources})
            answer = None
            with checkpoint_store() as saver:
                for kind, text in stream_answer(
                    model, body.question, history, docs, checkpointer=saver,
                    thread_id=str(session_id), on_usage=lambda usage: save_usage(
                        db, user.id, usage, provider=selection.provider, model=selection.model
                    ),
                ):
                    if kind == "delta":
                        yield sse("delta", {"text": text})
                    elif kind == "answer":
                        answer = text
            if answer is None:
                raise RuntimeError("模型未返回完整回答")
            db.add_all([
                ChatMessage(session_id=session_id, role="user", content=body.question,
                            voice_recording_id=body.voice_recording_id),
                ChatMessage(session_id=session_id, role="assistant", content=answer, sources=sources),
            ])
            db.commit()
            committed = True
            yield sse("done", {"answer": answer, "sources": sources})
        except WebSearchError as exc:
            yield sse("error", {"message": str(exc)})
        except ModelConfigurationError as exc:
            yield sse("error", {"message": exc.detail})
        except Exception:
            yield sse("error", {"message": "问答失败，请检查检索或模型服务"})
        finally:
            if not committed:
                db.rollback()

    return StreamingResponse(generate(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
