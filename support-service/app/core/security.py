import base64
import os
from functools import lru_cache

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings


@lru_cache
def _aesgcm() -> AESGCM:
    try:
        key = base64.urlsafe_b64decode(settings.SUPPORT_ENCRYPTION_KEY)
    except Exception as exc:
        raise ValueError("SUPPORT_ENCRYPTION_KEY must be urlsafe-base64") from exc

    if len(key) != 32:
        raise ValueError("SUPPORT_ENCRYPTION_KEY must decode to 32 bytes")

    return AESGCM(key)


def encrypt_text(plaintext: str) -> str:
    aesgcm = _aesgcm()
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)

    nonce_b64 = base64.urlsafe_b64encode(nonce).decode("ascii")
    ciphertext_b64 = base64.urlsafe_b64encode(ciphertext).decode("ascii")

    return f"{nonce_b64}.{ciphertext_b64}"


def decrypt_text(payload: str) -> str:
    aesgcm = _aesgcm()

    try:
        nonce_b64, ciphertext_b64 = payload.split(".", 1)
        nonce = base64.urlsafe_b64decode(nonce_b64)
        ciphertext = base64.urlsafe_b64decode(ciphertext_b64)
    except Exception as exc:
        raise ValueError("Invalid encrypted payload") from exc

    plaintext = aesgcm.decrypt(nonce, ciphertext, None)
    return plaintext.decode("utf-8")
