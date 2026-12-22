from collections.abc import Callable
from datetime import date
from typing import Annotated, TypeVar
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_code_store, get_current_user
from app.config import get_settings
from app.database.models import User
from app.database.postgres import get_db
from app.security.codes import CodeStore
from app.security.errors import AuthError
from app.services.auth import public_user, register_user
from app.services.users import delete_avatar, update_avatar, update_password, update_profile

router = APIRouter(prefix="/api/users", tags=["users"])
_MAX_AVATAR_BYTES = 2 * 1024 * 1024
T = TypeVar("T")


class RegisterRequest(BaseModel):
    email: str
    phone: str
    password: str
    code: str


class UserResponse(BaseModel):
    id: UUID
    email: str
    phone: str
    nickname: str | None
    hobbies: str | None
    birth_date: date | None
    bio: str | None
    has_avatar: bool


class ProfileUpdateRequest(BaseModel):
    email: str
    phone: str
    nickname: str | None = Field(default=None, max_length=50)
    hobbies: str | None = Field(default=None, max_length=500)
    birth_date: date | None = None
    bio: str | None = Field(default=None, max_length=1000)


class PasswordUpdateRequest(BaseModel):
    current_password: str
    new_password: str


def _call(action: Callable[[], T]) -> T:
    try:
        return action()
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.post("", response_model=UserResponse, status_code=201)
def register(
    body: RegisterRequest,
    db: Session = Depends(get_db),
    store: CodeStore = Depends(get_code_store),
) -> dict[str, object]:
    settings = get_settings()
    user = _call(
        lambda: register_user(db, store, settings.jwt_secret, body.email, body.phone, body.password, body.code)
    )
    return public_user(user)


@router.get("/me", response_model=UserResponse)
def me(user: Annotated[User, Depends(get_current_user)]) -> dict[str, object]:
    return public_user(user)


@router.put("/me", response_model=UserResponse)
def update_current_user(
    body: ProfileUpdateRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
) -> dict[str, object]:
    updated = _call(
        lambda: update_profile(db, user, **body.model_dump())
    )
    return public_user(updated)


@router.put("/me/password", status_code=204)
def update_current_password(
    body: PasswordUpdateRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
) -> None:
    _call(lambda: update_password(db, user, body.current_password, body.new_password))


@router.put("/me/avatar", response_model=UserResponse)
def upload_current_avatar(
    user: Annotated[User, Depends(get_current_user)],
    avatar: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    content = avatar.file.read(_MAX_AVATAR_BYTES + 1)
    if not content:
        raise HTTPException(422, "请选择头像图片")
    if len(content) > _MAX_AVATAR_BYTES:
        raise HTTPException(413, "头像文件不能超过 2 MB")
    updated = _call(lambda: update_avatar(db, user, content))
    return public_user(updated)


@router.get("/me/avatar")
def read_current_avatar(user: Annotated[User, Depends(get_current_user)]) -> Response:
    if user.avatar_content is None or user.avatar_media_type is None:
        raise HTTPException(404, "尚未设置头像")
    return Response(
        content=user.avatar_content,
        media_type=user.avatar_media_type,
        headers={"Cache-Control": "private, no-store"},
    )


@router.delete("/me/avatar", status_code=204)
def remove_current_avatar(
    user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
) -> None:
    delete_avatar(db, user)
