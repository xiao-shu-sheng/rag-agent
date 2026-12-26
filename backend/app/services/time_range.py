from datetime import datetime

from fastapi import HTTPException


def time_bounds(start: datetime | None, end: datetime | None) -> tuple[datetime | None, datetime | None]:
    if start is None and end is None:
        return None, None
    if start is None or end is None or start.tzinfo is None or end.tzinfo is None or end <= start:
        raise HTTPException(400, "请提供有效且包含时区的开始和结束时间")
    return start, end
