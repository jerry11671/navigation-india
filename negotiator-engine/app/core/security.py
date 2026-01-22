import base64
import hashlib
import secrets


def verify_password(stored_hash: str, password: str) -> bool:
    stored_hash = (stored_hash or "").strip()
    if not stored_hash:
        return False

    if stored_hash.startswith("pbkdf2_sha256$"):
        parts = stored_hash.split("$")
        if len(parts) != 4:
            return False

        _algo, iterations_raw, salt, expected_b64 = parts
        try:
            iterations = int(iterations_raw)
        except Exception:
            return False

        dk = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            iterations,
        )
        actual_b64 = base64.b64encode(dk).decode("utf-8").strip()
        return secrets.compare_digest(actual_b64, expected_b64)

    return secrets.compare_digest(stored_hash, password)


def safe_user_dict(row: dict) -> dict:
    out = dict(row or {})
    out.pop("password", None)
    out.pop("password_hash", None)
    out.pop("hashed_password", None)
    out.pop("password_digest", None)
    return out
