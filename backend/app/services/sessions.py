from uuid import UUID
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import ChatMessage, ChatSession, SessionEvent


def create_session(db: Session, user_id: UUID, title: str = "新会话") -> ChatSession:
    session = ChatSession(user_id=user_id, title=title)
    db.add(session)
    db.flush()
    db.add(SessionEvent(user_id=user_id, session_id=session.id, title=title, action="create"))
    db.commit()
    db.refresh(session)
    return session


def list_sessions(db: Session, user_id: UUID) -> list[ChatSession]:
    statement = (
        select(ChatSession)
        .where(ChatSession.user_id == user_id, ChatSession.deleted_at.is_(None))
        .order_by(ChatSession.created_at.desc(), ChatSession.id)
    )
    return list(db.scalars(statement))


def delete_session(db: Session, user_id: UUID, session_id: UUID) -> bool:
    session = db.scalar(select(ChatSession).where(
        ChatSession.id == session_id, ChatSession.user_id == user_id,
        ChatSession.deleted_at.is_(None),
    ).with_for_update())
    if session is None:
        return False
    session.deleted_at = datetime.now(timezone.utc)
    db.add(SessionEvent(user_id=user_id, session_id=session.id, title=session.title, action="delete"))
    db.commit()
    return True


def list_events(db: Session, user_id: UUID, keyword: str = "", action: str = "",
                start: datetime | None = None, end: datetime | None = None) -> list[SessionEvent]:
    query = select(SessionEvent).where(SessionEvent.user_id == user_id)
    if keyword.strip():
        query = query.where(SessionEvent.title.icontains(keyword.strip(), autoescape=True))
    if action:
        query = query.where(SessionEvent.action == action)
    if start is not None and end is not None:
        query = query.where(SessionEvent.created_at >= start, SessionEvent.created_at < end)
    return list(db.scalars(query.order_by(SessionEvent.created_at.desc(), SessionEvent.id)))


def rename_session(db: Session, user_id: UUID, session_id: UUID, title: str) -> ChatSession | None:
    session = db.scalar(select(ChatSession).where(
        ChatSession.id == session_id, ChatSession.user_id == user_id,
        ChatSession.deleted_at.is_(None),
    ).with_for_update())
    if session is None:
        return None
    session.title = title
    db.commit()
    db.refresh(session)
    return session


def list_messages(db: Session, user_id: UUID, session_id: UUID) -> list[ChatMessage]:
    statement = (
        select(ChatMessage)
        .join(ChatSession, ChatMessage.session_id == ChatSession.id)
        .where(ChatSession.user_id == user_id, ChatSession.id == session_id,
               ChatSession.deleted_at.is_(None))
        .order_by(ChatMessage.created_at, ChatMessage.id)
    )
    return list(db.scalars(statement))
