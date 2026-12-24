import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken


class CredentialDecryptionError(Exception):
    pass


def encrypt_api_key(api_key: str, secret: str) -> str:
    return _cipher(secret).encrypt(api_key.encode()).decode()


def decrypt_api_key(ciphertext: str, secret: str) -> str:
    try:
        return _cipher(secret).decrypt(ciphertext.encode()).decode()
    except (InvalidToken, UnicodeDecodeError) as exc:
        raise CredentialDecryptionError("API Key 凭据无法解密") from exc


def api_key_hint(api_key: str) -> str:
    return f"••••{api_key[-4:]}"


def _cipher(secret: str) -> Fernet:
    digest = hashlib.sha256(f"model-credentials:{secret}".encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))
