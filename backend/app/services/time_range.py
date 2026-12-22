from datetime import datetime, timezone

from fastapi import HTTPException


def time_bounds(start: datetime | None, end: datetime | None) -> tuple[datetime, datetime]:
    if start is None and end is None:
        now = datetime.now(timezone.utc)
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        from datetime import timedelta
        end = start + timedelta(days=1)
    if start is None or end is None or start.tzinfo is None or end.tzinfo is None or end <= start:
        raise HTTPException(400, "请提供有效且包含时区的开始和结束时间")
    return start, end
