from datetime import datetime, timedelta
from collections import Counter

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.activity import ActivityEvent, ModelUsage
from app.database.models import User
from app.database.postgres import get_db
from app.services.llm import create_chat_model
from app.services.model_settings import ModelConfigurationError, resolve_model
from app.services.usage import save_usage
from app.services.time_range import time_bounds
from app.services.datetime_format import format_timestamp

router = APIRouter(prefix="/api/activity", tags=["activity"])


class EventInput(BaseModel):
    page: str = Field(min_length=1, max_length=100, pattern=r"^/[a-zA-Z0-9/_-]*$")
    action: str = Field(pattern=r"^(page_view|page_enter|page_leave|page_duration|button_click|search|reset|upload|download|delete|chat|create)$")
    duration_ms: int | None = Field(default=None, ge=0, le=300000)
    browser_fingerprint: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    os: str | None = Field(default=None, pattern=r"^(Windows|macOS|Linux|Android|iOS|Unknown)$")
    device: str | None = Field(default=None, pattern=r"^(desktop|mobile|tablet|Unknown)$")
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class Period(BaseModel):
    start: datetime
    end: datetime


class PageStatistics(BaseModel):
    page: str
    duration_ms: int


class ModelStatistics(BaseModel):
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int


def _client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    ip = forwarded.split(",")[0].strip() if forwarded else request.headers.get("x-real-ip")
    if not ip:
        ip = request.client.host if request.client else None
    if not ip:
        return None
    if ip.startswith("::ffff:"):
        ip = ip[7:]
    return ip or None


class StatisticsResponse(BaseModel):
    pages: list[PageStatistics]
    input_tokens: int
    output_tokens: int
    models: list[ModelStatistics]


def period_events(db: Session, user_id, period: Period) -> list[ActivityEvent]:
    if period.start.tzinfo is None or period.end.tzinfo is None:
        raise HTTPException(400, "时间需包含时区")
    if not timedelta(0) < period.end - period.start <= timedelta(days=90):
        raise HTTPException(400, "时间范围必须为 90 天以内")
    return list(db.scalars(select(ActivityEvent).where(
        ActivityEvent.user_id == user_id, ActivityEvent.created_at >= period.start,
        ActivityEvent.created_at < period.end,
    ).order_by(ActivityEvent.created_at)))


@router.post("/events", status_code=201)
def record(body: EventInput, request: Request, user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    db.add(ActivityEvent(user_id=user.id, page=body.page, action=body.action,
                         browser_fingerprint=body.browser_fingerprint,
                         os=body.os, device=body.device,
                         duration_ms=body.duration_ms if body.action == "page_duration" else None,
                         client_ip=_client_ip(request),
                         latitude=body.latitude, longitude=body.longitude))
    db.commit()
    return {"recorded": True}


@router.get("/statistics", response_model=StatisticsResponse)
def statistics(start: datetime | None = None, end: datetime | None = None,
               user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, object]:
    start, end = time_bounds(start, end)
    total_duration = func.sum(ActivityEvent.duration_ms)
    page_filters = [ActivityEvent.user_id == user.id, ActivityEvent.action == "page_duration"]
    usage_filters = [ModelUsage.user_id == user.id]
    if start is not None and end is not None:
        page_filters.extend([ActivityEvent.created_at >= start, ActivityEvent.created_at < end])
        usage_filters.extend([ModelUsage.created_at >= start, ModelUsage.created_at < end])
    pages = db.execute(select(ActivityEvent.page, total_duration)
                       .where(*page_filters)
                       .group_by(ActivityEvent.page)
                       .order_by(total_duration.desc().nulls_last(), ActivityEvent.page))
    tokens = db.execute(select(func.sum(ModelUsage.input_tokens), func.sum(ModelUsage.output_tokens))
                        .where(*usage_filters)).one()
    model_rows = db.execute(
        select(
            ModelUsage.provider,
            ModelUsage.model,
            func.sum(ModelUsage.input_tokens),
            func.sum(ModelUsage.output_tokens),
        )
        .where(*usage_filters)
        .group_by(ModelUsage.provider, ModelUsage.model)
        .order_by(
            (func.sum(ModelUsage.input_tokens) + func.sum(ModelUsage.output_tokens)).desc(),
            ModelUsage.provider,
            ModelUsage.model,
        )
    )
    return {
        "pages": [{"page": page, "duration_ms": int(duration or 0)} for page, duration in pages],
        "input_tokens": int(tokens[0] or 0),
        "output_tokens": int(tokens[1] or 0),
        "models": [
            {
                "provider": provider,
                "model": model,
                "input_tokens": int(input_tokens or 0),
                "output_tokens": int(output_tokens or 0),
                "total_tokens": int((input_tokens or 0) + (output_tokens or 0)),
            }
            for provider, model, input_tokens, output_tokens in model_rows
        ],
    }


@router.post("/reports")
def report(body: Period, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    events = period_events(db, user.id, body)
    if not events:
        raise HTTPException(422, "所选时间段没有操作记录")
    counts = Counter((event.page, event.action) for event in events)
    statistics = "\n".join(f"{page} {action}: {count}" for (page, action), count in counts.items())
    from langchain_core.messages import HumanMessage, SystemMessage
    try:
        selection = resolve_model(db, user.id)
        result = create_chat_model(selection).invoke([
            SystemMessage(content="根据用户应用操作的汇总统计，用中文分析使用习惯。说明样本限制，给出简洁建议。"),
            HumanMessage(content=statistics),
        ])
        save_usage(
            db, user.id, getattr(result, "usage_metadata", None),
            provider=selection.provider, model=selection.model,
        )
        db.commit()
    except ModelConfigurationError as exc:
        raise HTTPException(exc.status_code, exc.detail) from exc
    except Exception as exc:
        raise HTTPException(503, "报告模型服务暂不可用") from exc
    text = f"操作习惯分析报告\n时间：{format_timestamp(body.start)} 至 {format_timestamp(body.end)}\n总操作：{len(events)}\n\n{result.content}"
    return PlainTextResponse(text, headers={"Content-Disposition": 'attachment; filename="activity-report.txt"'})
