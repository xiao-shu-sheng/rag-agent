from uuid import UUID

from sqlalchemy.orm import Session

from app.database.activity import ModelUsage


def save_usage(db: Session, user_id: UUID, usage) -> None:
    if not isinstance(usage, dict):
        return
    db.add(ModelUsage(user_id=user_id, input_tokens=max(0, int(usage.get("input_tokens") or 0)),
                      output_tokens=max(0, int(usage.get("output_tokens") or 0))))
