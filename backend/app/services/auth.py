import re
import secrets
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.models import User
from app.security.codes import CodeStore, digest_code
from app.security.errors import AuthError, InvalidToken
from app.security.passwords import hash_password, verify_password
from app.security.tokens import (
    TokenStore,
    decode_access_token,
    issue_token_pair,
    revoke_refresh_token,
    rotate_refresh_token,
)

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE = re.compile(r"^1[3-9]\d{9}$")


def request_register_code(
    db: Session,
    store: CodeStore,
    secret: str,
    email: str,
    phone: str,
    ttl_seconds: int,
) -> str:
    email = normalize_email(email)
    phone = normalize_phone(phone)
    if find_user_by_email(db, email) is not None:
        raise AuthError(409, "邮箱已注册")
    if find_user_by_phone(db, phone) is not None:
        raise AuthError(409, "手机号已注册")
    return _issue_code(store, secret, f"register:{email}:{phone}", ttl_seconds)


def register_user(
    db: Session,
    store: CodeStore,
    secret: str,
    email: str,
    phone: str,
    password: str,
    code: str,
) -> User:
    email = normalize_email(email)
    phone = normalize_phone(phone)
    password = normalize_password(password)
    _consume_code(store, secret, f"register:{email}:{phone}", code)
    if find_user_by_email(db, email) is not None:
        raise AuthError(409, "邮箱已注册")
    if find_user_by_phone(db, phone) is not None:
        raise AuthError(409, "手机号已注册")
    user = User(username=email, email=email, phone=phone, password_hash=hash_password(password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AuthError(409, "邮箱或手机号已注册") from exc
    db.refresh(user)
    return user


def request_login_code(
    db: Session,
    store: CodeStore,
    secret: str,
    email: str | None,
    phone: str | None,
    ttl_seconds: int,
) -> tuple[str, str]:
    kind, account = login_account(email, phone)
    user = find_account(db, kind, account)
    if user is None:
        raise AuthError(404, "账号不存在")
    code = _issue_code(store, secret, f"login:{kind}:{account}", ttl_seconds)
    return code, user.email


def request_reset_password_code(
    db: Session,
    store: CodeStore,
    secret: str,
    email: str | None,
    phone: str | None,
    ttl_seconds: int,
) -> tuple[str | None, str | None]:
    kind, account = login_account(email, phone)
    user = find_account(db, kind, account)
    if user is None:
        return None, None
    code = _issue_code(store, secret, f"reset_password:{kind}:{account}", ttl_seconds)
    return code, user.email


def reset_password(
    db: Session,
    store: CodeStore,
    secret: str,
    email: str | None,
    phone: str | None,
    new_password: str,
    code: str,
) -> None:
    kind, account = login_account(email, phone)
    new_password = normalize_password(new_password)
    _consume_code(store, secret, f"reset_password:{kind}:{account}", code)
    user = find_account(db, kind, account)
    if user is None:
        raise AuthError(400, "验证码错误或已过期")
    user.password_hash = hash_password(new_password)
    db.commit()


def login_user(
    db: Session,
    codes: CodeStore,
    tokens: TokenStore,
    secret: str,
    email: str | None,
    phone: str | None,
    password: str,
    code: str,
    access_minutes: int,
    refresh_days: int,
) -> dict[str, str | int]:
    kind, account = login_account(email, phone)
    _consume_code(codes, secret, f"login:{kind}:{account}", code)
    user = find_account(db, kind, account)
    if user is None or not verify_password(password, user.password_hash):
        raise AuthError(401, "账号或密码错误")
    return issue_token_pair(user.id, tokens, secret, access_minutes, refresh_days)


def refresh_session(
    store: TokenStore,
    secret: str,
    refresh_token: str,
    access_minutes: int,
    refresh_days: int,
) -> dict[str, str | int]:
    pair = rotate_refresh_token(refresh_token, store, secret, access_minutes, refresh_days)
    if pair is None:
        raise AuthError(401, "刷新令牌无效或已过期")
    return pair


def logout_session(store: TokenStore, refresh_token: str) -> None:
    revoke_refresh_token(refresh_token, store)


def read_current_user(db: Session, authorization: str | None, secret: str) -> User:
    if not authorization:
        raise AuthError(401, "未登录")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise AuthError(401, "未登录")
    try:
        user_id = decode_access_token(token.strip(), secret)
    except InvalidToken as exc:
        raise AuthError(401, exc.detail) from exc
    user = db.get(User, user_id)
    if user is None:
        raise AuthError(401, "用户不存在")
    return user


def normalize_email(value: str) -> str:
    email = value.strip().lower()
    if len(email) > 254 or _EMAIL.fullmatch(email) is None:
        raise AuthError(422, "邮箱格式不正确")
    return email


def normalize_phone(value: str) -> str:
    phone = re.sub(r"[\s-]", "", value.strip())
    if _PHONE.fullmatch(phone) is None:
        raise AuthError(422, "手机号格式不正确")
    return phone


def normalize_password(value: str) -> str:
    if not 8 <= len(value) <= 128 or re.search(r"[A-Za-z]", value) is None or re.search(r"\d", value) is None:
        raise AuthError(422, "密码长度需为 8 到 128 位，并同时包含字母和数字")
    return value


def login_account(email: str | None, phone: str | None) -> tuple[str, str]:
    has_email = email is not None and email.strip() != ""
    has_phone = phone is not None and phone.strip() != ""
    if has_email == has_phone:
        raise AuthError(422, "请填写邮箱或手机号中的一项")
    if has_email:
        return "email", normalize_email(email or "")
    return "phone", normalize_phone(phone or "")


def find_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def find_user_by_phone(db: Session, phone: str) -> User | None:
    return db.scalar(select(User).where(User.phone == phone))


def find_account(db: Session, kind: str, account: str) -> User | None:
    if kind == "email":
        return find_user_by_email(db, account)
    return find_user_by_phone(db, account)


def public_user(user: User) -> dict[str, object]:
    return {
        "id": user.id,
        "email": user.email,
        "phone": user.phone,
        "nickname": user.nickname,
        "hobbies": user.hobbies,
        "birth_date": user.birth_date,
        "bio": user.bio,
        "has_avatar": user.avatar_media_type is not None,
    }


def _issue_code(store: CodeStore, secret: str, key: str, ttl_seconds: int) -> str:
    code = f"{secrets.randbelow(1_000_000):06d}"
    store.put(key, digest_code(secret, code), ttl_seconds)
    return code


def _consume_code(store: CodeStore, secret: str, key: str, code: str) -> None:
    if store.check(key, digest_code(secret, code)) != "ok":
        raise AuthError(400, "验证码错误或已过期")
