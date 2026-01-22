import base64
import hashlib
import os
import secrets
import sys
from pathlib import Path

import psycopg2


def _project_root() -> Path:
    return Path(__file__).resolve().parents[1]


PROJECT_ROOT = _project_root()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import settings  # noqa: E402


EMAIL = os.getenv("ADMIN_EMAIL", "navigate@nav.com")
PASSWORD = os.getenv("ADMIN_PASSWORD", "12345")
ROLE = os.getenv("ADMIN_ROLE", "SUPER_ADMIN")


def _to_sync_url(url: str) -> str:
    if url.startswith("postgresql+asyncpg://"):
        return url.replace("postgresql+asyncpg://", "postgresql://", 1)
    return url


def make_pbkdf2_sha256_hash(password: str, *, iterations: int = 260000) -> str:
    salt = secrets.token_urlsafe(12).replace("$", "").replace("/", "").replace("+", "")[:12]
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
    hashed = base64.b64encode(dk).decode("utf-8").strip()
    return f"pbkdf2_sha256${iterations}${salt}${hashed}"


def _users_table_columns(conn) -> set[str]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'users'
            """
        )
        return {r[0] for r in cur.fetchall()}


def _users_table_exists(conn) -> bool:
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass('public.users')")
        return cur.fetchone()[0] is not None


def main() -> int:
    db_url = os.getenv("DB_URL", settings.DB_URL)
    conn = psycopg2.connect(_to_sync_url(db_url))
    try:
        if not _users_table_exists(conn):
            print("ERROR: public.users table not found in DB. Cannot seed admin.")
            print("- Verify you're pointing at the correct database.")
            print("- Or apply the backend migrations/schema that create the users table.")
            return 1

        columns = _users_table_columns(conn)

        email_col = "email" if "email" in columns else None
        if email_col is None:
            print("ERROR: users table exists but has no 'email' column. Cannot seed admin safely.")
            print(f"Detected columns: {sorted(columns)}")
            return 1

        password_col = None
        for c in ["password", "password_hash", "hashed_password", "password_digest"]:
            if c in columns:
                password_col = c
                break
        if password_col is None:
            print("ERROR: users table exists but no known password column found.")
            print("Looked for: password, password_hash, hashed_password, password_digest")
            print(f"Detected columns: {sorted(columns)}")
            return 1

        with conn.cursor() as cur:
            cur.execute(f"SELECT 1 FROM users WHERE {email_col} = %s LIMIT 1", (EMAIL,))
            if cur.fetchone() is not None:
                print("Admin already exists")
                return 0

            values: dict[str, object] = {
                email_col: EMAIL,
                password_col: make_pbkdf2_sha256_hash(PASSWORD),
            }

            if "role" in columns:
                values["role"] = ROLE
            if "is_active" in columns:
                values["is_active"] = True

            col_names = list(values.keys())
            placeholders = ", ".join(["%s"] * len(col_names))
            col_sql = ", ".join(col_names)

            if "created_at" in columns:
                col_sql = f"{col_sql}, created_at"
                placeholders = f"{placeholders}, NOW()"

            sql = f"INSERT INTO users ({col_sql}) VALUES ({placeholders})"
            cur.execute(sql, [values[c] for c in col_names])

        conn.commit()
        print("Admin Created")
        return 0
    finally:
        try:
            conn.close()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
