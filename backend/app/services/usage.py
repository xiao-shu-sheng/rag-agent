from uuid import UUID

from sqlalchemy.orm import Session

from app.database.activity import ModelUsage


def save_usage(db: Session, user_id: UUID, usage, *, provider: str, model: str) -> None:
    if not isinstance(usage, dict):
        return
    db.add(ModelUsage(
        user_id=user_id,
        provider=provider,
        model=model,
        input_tokens=max(0, int(usage.get("input_tokens") or 0)),
        output_tokens=max(0, int(usage.get("output_tokens") or 0)),
    ))
