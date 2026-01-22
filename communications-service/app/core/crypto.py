import json
from typing import Any, Optional

from cryptography.fernet import Fernet

from app.core.config import settings

_fernet: Optional[Fernet] = None


def get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        key = (settings.COMMS_FERNET_KEY or "").strip()
        if not key:
            raise ValueError("COMMS_FERNET_KEY not configured")
        _fernet = Fernet(key)
    return _fernet


def encrypt_json(payload: Any) -> bytes:
    data = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return get_fernet().encrypt(data)


def decrypt_json(token: bytes) -> Any:
    data = get_fernet().decrypt(token)
    return json.loads(data.decode("utf-8"))
