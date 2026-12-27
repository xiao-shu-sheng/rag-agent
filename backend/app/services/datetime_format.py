from datetime import datetime, timezone

DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def format_timestamp(value: datetime, tz: timezone | None = None) -> str:
    """格式化为客户端展示用的 'YYYY-MM-DD HH:MM:SS'，默认使用本地时区。"""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(tz).strftime(DATETIME_FORMAT)
