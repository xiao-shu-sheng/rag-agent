from functools import lru_cache
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.models import User
from app.database.postgres import get_db
from app.security.codes import CodeStore, RedisCodeStore
from app.security.errors import AuthError
from app.security.tokens import RedisTokenStore, TokenStore
from app.services.auth import read_current_user

_bearer = HTTPBearer(auto_error=False)


@lru_cache
def get_code_store() -> CodeStore:
    return RedisCodeStore(get_settings().redis_url)


@lru_cache
def get_token_store() -> TokenStore:
    return RedisTokenStore(get_settings().redis_url)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: Session = Depends(get_db),
) -> User:
    authorization = None if credentials is None else f"{credentials.scheme} {credentials.credentials}"
    try:
        return read_current_user(db, authorization, get_settings().jwt_secret)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
