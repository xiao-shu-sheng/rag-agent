from dataclasses import dataclass
from uuid import UUID

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.model_settings import UserModelCredential, UserModelPreference
from app.security.credentials import (
    CredentialDecryptionError,
    api_key_hint,
    decrypt_api_key,
    encrypt_api_key,
)

MODEL_CATALOG = {
    "deepseek": {
        "label": "DeepSeek",
        "models": {
            "deepseek-chat": "DeepSeek Chat",
            "deepseek-reasoner": "DeepSeek Reasoner",
        },
    },
    "openai": {
        "label": "OpenAI",
        "models": {
            "gpt-4o-mini": "GPT-4o mini",
            "gpt-4o": "GPT-4o",
        },
    },
    "gemini": {
        "label": "Gemini",
        "models": {
            "gemini-2.5-flash": "Gemini 2.5 Flash",
            "gemini-2.5-pro": "Gemini 2.5 Pro",
        },
    },
}


class ChatSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    deepseek_api_key: SecretStr | None = None
    deepseek_model: str = "deepseek-chat"


class ModelConfigurationError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


@dataclass(frozen=True)
class ModelSelection:
    provider: str
    model: str
    api_key: SecretStr | None
    is_default: bool = False


def read_model_settings(db: Session, user_id: UUID) -> dict[str, object]:
    defaults = ChatSettings()
    preference = db.get(UserModelPreference, user_id)
    provider = preference.provider if preference else "deepseek"
    model = preference.model if preference else defaults.deepseek_model
    credentials = {
        item.provider: item
        for item in db.scalars(select(UserModelCredential).where(UserModelCredential.user_id == user_id))
    }
    project_key = _secret_value(defaults.deepseek_api_key)
    if preference is None:
        credential_source = "project" if project_key else "missing"
    elif provider in credentials:
        credential_source = "user"
    elif provider == "deepseek" and project_key:
        credential_source = "project"
    else:
        credential_source = "missing"
    return {
        "provider": provider,
        "model": model,
        "is_default": preference is None,
        "project_default_available": bool(project_key),
        "credential_source": credential_source,
        "credentials": {
            name: {
                "has_api_key": name in credentials,
                "key_hint": credentials[name].key_hint if name in credentials else None,
            }
            for name in MODEL_CATALOG
        },
        "providers": _provider_options(provider, model),
    }


def save_model_settings(
    db: Session,
    user_id: UUID,
    provider: str,
    model: str,
    api_key: str | None,
) -> dict[str, object]:
    _validate_model(provider, model)
    if api_key is not None:
        api_key = api_key.strip()
        if not 8 <= len(api_key) <= 512 or any(char.isspace() for char in api_key):
            raise ModelConfigurationError(422, "API Key 需为 8 到 512 个非空白字符")

    preference = db.get(UserModelPreference, user_id)
    if preference is None:
        preference = UserModelPreference(user_id=user_id, provider=provider, model=model)
        db.add(preference)
    else:
        preference.provider = provider
        preference.model = model

    credential = db.get(UserModelCredential, (user_id, provider))
    if api_key is not None:
        encrypted = encrypt_api_key(api_key, get_settings().jwt_secret)
        hint = api_key_hint(api_key)
        if credential is None:
            db.add(UserModelCredential(
                user_id=user_id,
                provider=provider,
                encrypted_api_key=encrypted,
                key_hint=hint,
            ))
        else:
            credential.encrypted_api_key = encrypted
            credential.key_hint = hint
    db.commit()
    return read_model_settings(db, user_id)


def reset_model_settings(db: Session, user_id: UUID) -> None:
    preference = db.get(UserModelPreference, user_id)
    if preference is not None:
        db.delete(preference)
        db.commit()


def delete_model_credential(db: Session, user_id: UUID, provider: str) -> None:
    if provider not in MODEL_CATALOG:
        raise ModelConfigurationError(422, "不支持的模型提供商")
    credential = db.get(UserModelCredential, (user_id, provider))
    if credential is not None:
        db.delete(credential)
        db.commit()


def resolve_model(db: Session, user_id: UUID) -> ModelSelection:
    defaults = ChatSettings()
    preference = db.get(UserModelPreference, user_id)
    if preference is None:
        return ModelSelection(
            provider="deepseek",
            model=defaults.deepseek_model,
            api_key=defaults.deepseek_api_key,
            is_default=True,
        )
    provider = preference.provider
    model = preference.model
    credential = db.get(UserModelCredential, (user_id, provider))
    if credential is not None:
        try:
            api_key = SecretStr(decrypt_api_key(credential.encrypted_api_key, get_settings().jwt_secret))
        except CredentialDecryptionError as exc:
            raise ModelConfigurationError(400, "已保存的 API Key 无法读取，请在模型设置中重新配置") from exc
    elif provider == "deepseek":
        api_key = defaults.deepseek_api_key
    else:
        api_key = None
    return ModelSelection(provider=provider, model=model, api_key=api_key, is_default=False)


def _validate_model(provider: str, model: str) -> None:
    provider_config = MODEL_CATALOG.get(provider)
    if provider_config is None:
        raise ModelConfigurationError(422, "不支持的模型提供商")
    if model not in provider_config["models"]:
        raise ModelConfigurationError(422, "所选模型不属于该提供商")


def _provider_options(selected_provider: str, selected_model: str) -> list[dict[str, object]]:
    options = []
    for provider, config in MODEL_CATALOG.items():
        models = dict(config["models"])
        if provider == selected_provider and selected_model not in models:
            models[selected_model] = selected_model
        options.append({
            "id": provider,
            "label": config["label"],
            "models": [{"id": model, "label": label} for model, label in models.items()],
        })
    return options


def _secret_value(value: SecretStr | None) -> str:
    return value.get_secret_value().strip() if value is not None else ""
