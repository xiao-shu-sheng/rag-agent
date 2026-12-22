from datetime import date
from io import BytesIO

from PIL import Image, UnidentifiedImageError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.models import User
from app.security.errors import AuthError
from app.security.passwords import hash_password, verify_password
from app.services.auth import (
    find_user_by_email,
    find_user_by_phone,
    normalize_email,
    normalize_password,
    normalize_phone,
)

_AVATAR_MEDIA_TYPES = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}


def update_profile(
    db: Session,
    user: User,
    *,
    email: str,
    phone: str,
    nickname: str | None,
    hobbies: str | None,
    birth_date: date | None,
    bio: str | None,
) -> User:
    email = normalize_email(email)
    phone = normalize_phone(phone)
    email_owner = find_user_by_email(db, email)
    if email_owner is not None and email_owner.id != user.id:
        raise AuthError(409, "邮箱已被其他账号使用")
    phone_owner = find_user_by_phone(db, phone)
    if phone_owner is not None and phone_owner.id != user.id:
        raise AuthError(409, "手机号已被其他账号使用")
    if birth_date is not None and birth_date > date.today():
        raise AuthError(422, "出生日期不能晚于今天")

    user.username = email
    user.email = email
    user.phone = phone
    user.nickname = _optional_text(nickname, 50, "昵称")
    user.hobbies = _optional_text(hobbies, 500, "爱好")
    user.birth_date = birth_date
    user.bio = _optional_text(bio, 1000, "个人介绍")
    _commit_profile(db)
    db.refresh(user)
    return user


def update_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    if not verify_password(current_password, user.password_hash):
        raise AuthError(400, "当前密码不正确")
    user.password_hash = hash_password(normalize_password(new_password))
    db.commit()


def update_avatar(db: Session, user: User, content: bytes) -> User:
    media_type = _detect_avatar_media_type(content)
    user.avatar_content = content
    user.avatar_media_type = media_type
    db.commit()
    return user


def delete_avatar(db: Session, user: User) -> None:
    user.avatar_content = None
    user.avatar_media_type = None
    db.commit()


def _optional_text(value: str | None, max_length: int, label: str) -> str | None:
    text = (value or "").strip()
    if len(text) > max_length:
        raise AuthError(422, f"{label}不能超过 {max_length} 个字符")
    return text or None


def _detect_avatar_media_type(content: bytes) -> str:
    try:
        with Image.open(BytesIO(content)) as image:
            media_type = _AVATAR_MEDIA_TYPES.get(image.format or "")
            if media_type is None:
                raise AuthError(422, "头像仅支持 JPEG、PNG 或 WebP 图片")
            if image.width > 4096 or image.height > 4096:
                raise AuthError(422, "头像图片尺寸不能超过 4096 × 4096")
            image.verify()
            return media_type
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise AuthError(422, "头像文件不是有效的图片") from exc


def _commit_profile(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AuthError(409, "邮箱或手机号已被其他账号使用") from exc
