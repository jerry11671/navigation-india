import os
from pathlib import Path
from urllib.parse import urlparse


def _normalize_dsn(dsn: str) -> str:
    dsn = str(dsn or "").strip()
    if not dsn:
        return ""

    if dsn.startswith("postgresql+asyncpg://"):
        dsn = dsn.replace("postgresql+asyncpg://", "postgresql://", 1)
    return dsn


def _load_env_file(path: Path) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except Exception:
        return

    for line in text.splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#"):
            continue
        if "=" not in raw:
            continue
        key, value = raw.split("=", 1)
        k = key.strip()
        if not k:
            continue
        if k in os.environ:
            continue
        os.environ[k] = value.strip()


def _env_first(*keys: str, default: str = "") -> str:
    for key in keys:
        value = os.getenv(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return default


def _build_dsn_from_parts(*, host: str, port: str, user: str, password: str, database: str) -> str:
    auth = user
    if password:
        auth = f"{user}:{password}"
    return f"postgresql://{auth}@{host}:{port}/{database}"


def _candidate_dsns() -> list[str]:
    dsns: list[str] = []

    env_dsn = _normalize_dsn(os.getenv("DATABASE_URL"))
    if env_dsn:
        dsns.append(env_dsn)

    host = _env_first("PGHOST", "POSTGRES_HOST", default="localhost")
    port = _env_first("PGPORT", "POSTGRES_PORT", default="5432")
    user = _env_first("PGUSER", "POSTGRES_USER", default="")
    password = _env_first("PGPASSWORD", "POSTGRES_PASSWORD", default="")
    database = _env_first("PGDATABASE", "POSTGRES_DB", default="")

    if user and database:
        dsns.append(
            _build_dsn_from_parts(
                host=host,
                port=port,
                user=user,
                password=password,
                database=database,
            )
        )

    dsns.append(
        _build_dsn_from_parts(
            host="localhost",
            port="5432",
            user="navigate",
            password="navigate",
            database="navigate",
        )
    )

    dsns.append(
        _build_dsn_from_parts(
            host="localhost",
            port="5432",
            user="admin",
            password="admin_password",
            database="project_atlas",
        )
    )

    seen: set[str] = set()
    unique: list[str] = []
    for dsn in dsns:
        if dsn not in seen:
            unique.append(dsn)
            seen.add(dsn)
    return unique


def _try_connect(dsn: str):
    import psycopg2

    return psycopg2.connect(dsn)


def _connect_with_fallback(dsn: str):
    parsed = urlparse(dsn)
    host = parsed.hostname or ""

    try:
        return _try_connect(dsn)
    except Exception:
        if host in {"postgres", "navigate-postgres"}:
            fallback = dsn.replace(f"@{host}:", "@localhost:")
            return _try_connect(fallback)
        raise


def _looks_like_maps_backend_db(conn) -> bool:
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.wallets')")
            row = cur.fetchone()
            return bool(row and row[0])
    except Exception:
        return False


def main() -> int:
    base_dir = Path(__file__).resolve().parents[1]

    for env_path in (base_dir / ".env", base_dir.parent / ".env"):
        if env_path.exists():
            _load_env_file(env_path)

    sql_path = base_dir / "infra" / "growth_budget_and_payout_ledger.sql"
    if not sql_path.exists():
        print(f"SQL file not found: {sql_path}")
        return 2

    sql_text = sql_path.read_text(encoding="utf-8")
    if not sql_text.strip():
        print(f"SQL file is empty: {sql_path}")
        return 2

    conn = None
    last_exc: Exception | None = None
    for dsn in _candidate_dsns():
        try:
            candidate = _connect_with_fallback(dsn)
        except Exception as exc:
            last_exc = exc
            continue

        if not _looks_like_maps_backend_db(candidate):
            try:
                candidate.close()
            except Exception:
                pass
            continue

        try:
            candidate.rollback()
        except Exception:
            pass

        conn = candidate
        break

    if conn is None:
        detail = str(last_exc) if last_exc else "unknown error"
        print(f"Failed to connect to Maps-backend Postgres: {detail}")
        return 1

    try:
        conn.autocommit = False
        with conn.cursor() as cur:
            cur.execute(sql_text)
        conn.commit()
        print("✅ METABOLISM SCHEMA APPLIED")
        return 0
    except Exception as exc:
        try:
            conn.rollback()
        except Exception:
            pass
        print(f"Migration failed: {exc}")
        return 1
    finally:
        try:
            conn.close()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
