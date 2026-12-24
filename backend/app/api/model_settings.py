from collections.abc import Callable
from typing import Literal, TypeVar

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.models import User
from app.database.postgres import get_db
from app.services.model_settings import (
    ModelConfigurationError,
    delete_model_credential,
    read_model_settings,
    reset_model_settings,
    save_model_settings,
)

router = APIRouter(prefix="/api/users/me/model-settings", tags=["model-settings"])
T = TypeVar("T")


class ModelOption(BaseModel):
    id: str
    label: str


class ProviderOption(BaseModel):
    id: str
    label: str
    models: list[ModelOption]


class CredentialStatus(BaseModel):
    has_api_key: bool
    key_hint: str | None


class ModelSettingsResponse(BaseModel):
    provider: str
    model: str
    is_default: bool
    project_default_available: bool
    credential_source: Literal["user", "project", "missing"]
    credentials: dict[str, CredentialStatus]
    providers: list[ProviderOption]


class ModelSettingsUpdate(BaseModel):
    provider: str
    model: str = Field(min_length=1, max_length=100)
    api_key: str | None = None


def _call(action: Callable[[], T]) -> T:
    try:
        return action()
    except ModelConfigurationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.get("", response_model=ModelSettingsResponse)
def get_model_settings(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict[str, object]:
    return read_model_settings(db, user.id)


@router.put("", response_model=ModelSettingsResponse)
def update_model_settings(
    body: ModelSettingsUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return _call(lambda: save_model_settings(
        db, user.id, body.provider, body.model, body.api_key
    ))


@router.delete("", status_code=204)
def delete_model_settings(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> None:
    reset_model_settings(db, user.id)


@router.delete("/credentials/{provider}", status_code=204)
def remove_model_credential(
    provider: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    _call(lambda: delete_model_credential(db, user.id, provider))
