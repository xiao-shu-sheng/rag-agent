from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_code_store, get_current_user, get_token_store
from app.config import get_settings
from app.database.models import User
from app.database.postgres import get_db
from app.security.codes import CodeStore
from app.security.errors import AuthError
from app.security.tokens import TokenStore
from app.services.auth import (
    normalize_email,
    login_user,
    logout_session,
    refresh_session,
    request_login_code,
    request_register_code,
)
from app.services.mail import send_verification_email

router = APIRouter(prefix="/api/auth", tags=["auth"])


class VerificationCodeRequest(BaseModel):
    purpose: str = Field(pattern="^(register|login)$")
    email: str | None = None
    phone: str | None = None


class LoginRequest(BaseModel):
    email: str | None = None
    phone: str | None = None
    password: str
    code: str


class RefreshRequest(BaseModel):
    refresh_token: str


class CodeResponse(BaseModel):
    message: str
    expires_in: int


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int


def _call(action):
    try:
        return action()
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


@router.post("/verification-codes", response_model=CodeResponse, status_code=201)
def create_verification_code(
    body: VerificationCodeRequest,
    response: Response,
    db: Session = Depends(get_db),
    store: CodeStore = Depends(get_code_store),
) -> CodeResponse:
    _no_store(response)
    settings = get_settings()

    def issue() -> tuple[str, str]:
        if body.purpose == "register":
            if not body.email or not body.phone:
                raise AuthError(422, "注册验证码需要同时提供邮箱和手机号")
            recipient = normalize_email(body.email)
            code = request_register_code(
                db, store, settings.jwt_secret, recipient, body.phone, settings.verification_code_seconds
            )
            return code, recipient
        return request_login_code(
            db, store, settings.jwt_secret, body.email, body.phone, settings.verification_code_seconds
        )

    code, recipient = _call(issue)
    _call(lambda: send_verification_email(recipient, code, body.purpose, settings))
    return CodeResponse(message="验证码已发送，请查收邮件", expires_in=settings.verification_code_seconds)


@router.post("/sessions", response_model=TokenResponse, status_code=201)
def login(
    body: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
    codes: CodeStore = Depends(get_code_store),
    tokens: TokenStore = Depends(get_token_store),
) -> dict[str, str | int]:
    _no_store(response)
    settings = get_settings()
    return _call(
        lambda: login_user(
            db,
            codes,
            tokens,
            settings.jwt_secret,
            body.email,
            body.phone,
            body.password,
            body.code,
            settings.access_token_minutes,
            settings.refresh_token_days,
        )
    )


@router.patch("/sessions/current", response_model=TokenResponse)
def refresh(body: RefreshRequest, response: Response, tokens: TokenStore = Depends(get_token_store)) -> dict[str, str | int]:
    _no_store(response)
    settings = get_settings()
    return _call(
        lambda: refresh_session(
            tokens, settings.jwt_secret, body.refresh_token, settings.access_token_minutes, settings.refresh_token_days
        )
    )


@router.delete("/sessions/current", status_code=204)
def logout(
    body: RefreshRequest,
    _user: User = Depends(get_current_user),
    tokens: TokenStore = Depends(get_token_store),
) -> None:
    _call(lambda: logout_session(tokens, body.refresh_token))
