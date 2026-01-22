import argparse
import asyncio
import base64
import hashlib
import os
import secrets
import sys
from typing import Any

import asyncpg


EMAIL = os.getenv("DEV_EMAIL", "dev@nav.com")
PASSWORD = os.getenv("DEV_PASSWORD", "pass123")
ROLE = os.getenv("DEV_ROLE", "SUPER_ADMIN")


def _to_asyncpg_url(url: str) -> str:
    if url.startswith("postgresql+asyncpg://"):
        return url.replace("postgresql+asyncpg://", "postgresql://", 1)
    return url


def make_pbkdf2_sha256_hash(password: str, *, iterations: int = 260000) -> str:
    salt = secrets.token_urlsafe(12).replace("$", "").replace("/", "").replace("+", "")[:12]
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
    hashed = base64.b64encode(dk).decode("utf-8").strip()
    return f"pbkdf2_sha256${iterations}${salt}${hashed}"


async def _users_table_exists(conn: asyncpg.Connection) -> bool:
    row = await conn.fetchrow("SELECT to_regclass('public.users') AS reg")
    return bool(row and row.get("reg"))


async def _users_table_columns(conn: asyncpg.Connection) -> set[str]:
    rows = await conn.fetch(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'users'
        """
    )
    return {str(r["column_name"]) for r in rows}


async def _ensure_users_table(conn: asyncpg.Connection) -> None:
    await conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id BIGSERIAL PRIMARY KEY,
            email VARCHAR(255) UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role VARCHAR(32) NOT NULL DEFAULT 'ADMIN',
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    )


async def _seed_user(
    *,
    db_url: str,
    email: str,
    password: str,
    role: str,
    ensure_table: bool,
    update_existing: bool,
) -> int:
    url = _to_asyncpg_url(db_url)

    try:
        conn = await asyncpg.connect(url)
    except Exception as exc:
        print(f"ERROR: failed to connect to DB: {exc}", file=sys.stderr)
        return 2

    try:
        async with conn.transaction():
            if ensure_table:
                await _ensure_users_table(conn)

            if not await _users_table_exists(conn):
                print("ERROR: public.users table not found in DB. Cannot seed auth user.", file=sys.stderr)
                print("- Provide --ensure-table to create it, or point at the correct database.", file=sys.stderr)
                return 1

            columns = await _users_table_columns(conn)

            email_col = "email" if "email" in columns else None
            if email_col is None:
                print("ERROR: users table exists but has no 'email' column.", file=sys.stderr)
                print(f"Detected columns: {sorted(columns)}", file=sys.stderr)
                return 1

            password_col = None
            for c in ["password", "password_hash", "hashed_password", "password_digest"]:
                if c in columns:
                    password_col = c
                    break
            if password_col is None:
                print("ERROR: users table exists but no known password column found.", file=sys.stderr)
                print("Looked for: password, password_hash, hashed_password, password_digest", file=sys.stderr)
                print(f"Detected columns: {sorted(columns)}", file=sys.stderr)
                return 1

            normalized_email = (email or "").strip().lower()
            if not normalized_email:
                print("ERROR: email is required", file=sys.stderr)
                return 2

            existing = await conn.fetchrow(
                f"SELECT id FROM users WHERE lower({email_col}) = lower($1) LIMIT 1",
                normalized_email,
            )

            if existing is not None and not update_existing:
                print("User already exists")
                return 0

            values: dict[str, Any] = {
                email_col: normalized_email,
                password_col: make_pbkdf2_sha256_hash(password),
            }

            if "role" in columns:
                values["role"] = role
            if "is_active" in columns:
                values["is_active"] = True

            if existing is not None:
                set_parts: list[str] = []
                args: list[Any] = []
                idx = 1
                for col_name, value in values.items():
                    set_parts.append(f"{col_name} = ${idx}")
                    args.append(value)
                    idx += 1

                args.append(existing["id"])
                sql = f"UPDATE users SET {', '.join(set_parts)} WHERE id = ${idx}"
                await conn.execute(sql, *args)
                print("User updated")
                return 0

            col_names = list(values.keys())
            placeholders = [f"${i}" for i in range(1, len(col_names) + 1)]
            args = [values[c] for c in col_names]

            col_sql = ", ".join(col_names)
            placeholders_sql = ", ".join(placeholders)

            if "created_at" in columns:
                col_sql = f"{col_sql}, created_at"
                placeholders_sql = f"{placeholders_sql}, NOW()"

            sql = f"INSERT INTO users ({col_sql}) VALUES ({placeholders_sql})"
            await conn.execute(sql, *args)

            print("User created")
            return 0
    finally:
        await conn.close()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Seed dev auth user into the negotiator-engine users table")
    parser.add_argument(
        "--db-url",
        default=os.getenv("AUTH_DB_URL", ""),
        help="Database URL (or set AUTH_DB_URL).",
    )
    parser.add_argument("--email", default=EMAIL, help="User email")
    parser.add_argument("--password", default=PASSWORD, help="User password")
    parser.add_argument("--role", default=ROLE, help="User role (must be ADMIN or SUPER_ADMIN to login)")
    parser.add_argument(
        "--ensure-table",
        action="store_true",
        help="Create public.users table if missing (negotiator-engine schema)",
    )
    parser.add_argument(
        "--update-existing",
        action="store_true",
        help="If user exists, update password/role/is_active instead of exiting.",
    )

    args = parser.parse_args(argv)

    db_url = (args.db_url or "").strip()
    if not db_url:
        print("ERROR: missing DB URL. Provide --db-url or set AUTH_DB_URL", file=sys.stderr)
        return 2

    try:
        return asyncio.run(
            _seed_user(
                db_url=db_url,
                email=args.email,
                password=args.password,
                role=args.role,
                ensure_table=bool(args.ensure_table),
                update_existing=bool(args.update_existing),
            )
        )
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
