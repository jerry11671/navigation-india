import json
from datetime import datetime
from typing import Any, Dict, Optional

import psycopg2
from psycopg2.extras import RealDictCursor
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.context import shadow_mode_var

def _to_sync_url(url: str) -> str:
    if url.startswith("postgresql+asyncpg://"):
        return url.replace("postgresql+asyncpg://", "postgresql://", 1)
    return url


def _active_db_url() -> str:
    return settings.SHADOW_DB_URL if shadow_mode_var.get() else settings.DB_URL


def _connect() -> psycopg2.extensions.connection:
    return psycopg2.connect(_to_sync_url(_active_db_url()))


def _connect_url(url: str) -> psycopg2.extensions.connection:
    return psycopg2.connect(_to_sync_url(url))


def init_schema() -> None:
    for url in [settings.DB_URL, settings.SHADOW_DB_URL]:
        conn = _connect_url(url)
        conn.autocommit = True
        try:
            with conn.cursor() as cur:
                cur.execute(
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

                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS vehicle_matrix (
                        code VARCHAR(64) PRIMARY KEY,
                        model VARCHAR(32) NOT NULL,
                        pricing_model VARCHAR(32),
                        base_fare NUMERIC(12,2),
                        per_km_rate NUMERIC(12,2),
                        per_minute_rate NUMERIC(12,2),
                        gst_percent NUMERIC(6,2) NOT NULL,
                        min_shift_hours NUMERIC(6,2),
                        negotiation_radius_meters INTEGER DEFAULT 500,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        CONSTRAINT chk_vehicle_model CHECK (model IN ('HOURLY','DISTANCE'))
                    );
                    """
                )

                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS vehicles (
                        id BIGSERIAL PRIMARY KEY,
                        driver_id VARCHAR(128) NOT NULL,
                        plate_number VARCHAR(32) NOT NULL,
                        vehicle_type VARCHAR(64) NOT NULL DEFAULT 'auto',
                        manufacture_year INTEGER,
                        seating_capacity INTEGER,
                        luggage_capacity INTEGER,
                        current_odometer NUMERIC(12,2),
                        cleanliness_score NUMERIC(6,2),
                        rc_owner_name VARCHAR(255),
                        rc_payload JSONB,
                        dl_holder_name VARCHAR(255),
                        dl_payload JSONB,
                        verified_at TIMESTAMP,
                        edit_locked BOOLEAN NOT NULL DEFAULT FALSE,
                        source VARCHAR(64) NOT NULL DEFAULT 'MANUAL',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                )

                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS bureaucrat_alerts (
                        id BIGSERIAL PRIMARY KEY,
                        alert_type VARCHAR(64) NOT NULL,
                        driver_id VARCHAR(128),
                        vehicle_id BIGINT,
                        payload JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        resolved_at TIMESTAMP
                    );
                    """
                )

                cur.execute("ALTER TABLE bureaucrat_alerts ADD COLUMN IF NOT EXISTS alert_type VARCHAR(64);")
                cur.execute("ALTER TABLE bureaucrat_alerts ADD COLUMN IF NOT EXISTS driver_id VARCHAR(128);")
                cur.execute("ALTER TABLE bureaucrat_alerts ADD COLUMN IF NOT EXISTS vehicle_id BIGINT;")
                cur.execute("ALTER TABLE bureaucrat_alerts ADD COLUMN IF NOT EXISTS payload JSONB;")
                cur.execute("ALTER TABLE bureaucrat_alerts ADD COLUMN IF NOT EXISTS resolved_at TIMESTAMP;")

                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS driver_id VARCHAR(128);")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS plate_number VARCHAR(32);")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS vehicle_type VARCHAR(64) NOT NULL DEFAULT 'auto';")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS manufacture_year INTEGER;")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS seating_capacity INTEGER;")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS luggage_capacity INTEGER;")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS current_odometer NUMERIC(12,2);")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS cleanliness_score NUMERIC(6,2);")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS rc_owner_name VARCHAR(255);")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS rc_payload JSONB;")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS dl_holder_name VARCHAR(255);")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS dl_payload JSONB;")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS verified_at TIMESTAMP;")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS edit_locked BOOLEAN NOT NULL DEFAULT FALSE;")
                cur.execute("ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS source VARCHAR(64) NOT NULL DEFAULT 'MANUAL';")

                cur.execute("ALTER TABLE vehicle_matrix ADD COLUMN IF NOT EXISTS pricing_model VARCHAR(32);")
                cur.execute("ALTER TABLE vehicle_matrix ADD COLUMN IF NOT EXISTS base_fare NUMERIC(12,2);")
                cur.execute("ALTER TABLE vehicle_matrix ADD COLUMN IF NOT EXISTS per_km_rate NUMERIC(12,2);")
                cur.execute("ALTER TABLE vehicle_matrix ADD COLUMN IF NOT EXISTS per_minute_rate NUMERIC(12,2);")
                cur.execute("ALTER TABLE vehicle_matrix ADD COLUMN IF NOT EXISTS negotiation_radius_meters INTEGER DEFAULT 500;")

                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS market_signals (
                        key VARCHAR(128) PRIMARY KEY,
                        value JSONB NOT NULL,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                )

                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS market_metrics (
                        city_id VARCHAR(64) NOT NULL,
                        vehicle_type VARCHAR(64) NOT NULL,
                        market_share_percent NUMERIC(6,2) NOT NULL,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (city_id, vehicle_type)
                    );
                    """
                )

                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS nexus_logs (
                        trace_id VARCHAR(64) PRIMARY KEY,
                        inputs JSONB NOT NULL,
                        agent_votes JSONB NOT NULL,
                        final_decision JSONB NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                )

                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS sentinel_logs (
                        id BIGSERIAL PRIMARY KEY,
                        user_id VARCHAR(128) NOT NULL,
                        violation_type VARCHAR(128) NOT NULL,
                        evidence_json JSONB NOT NULL,
                        action_taken VARCHAR(256) NOT NULL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                )

                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS daily_route_manifest (
                        id BIGSERIAL PRIMARY KEY,
                        driver_id VARCHAR(128) NOT NULL,
                        valid_from TIMESTAMP NOT NULL,
                        valid_until TIMESTAMP NOT NULL,
                        stops_hash VARCHAR(128) NOT NULL,
                        stops JSONB NOT NULL,
                        is_active BOOLEAN NOT NULL DEFAULT TRUE,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                )

                cur.execute("ALTER TABLE daily_route_manifest ADD COLUMN IF NOT EXISTS valid_from TIMESTAMP;")
                cur.execute("ALTER TABLE daily_route_manifest ADD COLUMN IF NOT EXISTS valid_until TIMESTAMP;")
                cur.execute("ALTER TABLE daily_route_manifest ADD COLUMN IF NOT EXISTS stops_hash VARCHAR(128);")
                cur.execute("ALTER TABLE daily_route_manifest ADD COLUMN IF NOT EXISTS stops JSONB;")
                cur.execute("ALTER TABLE daily_route_manifest ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;")
                cur.execute("ALTER TABLE daily_route_manifest ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;")

                cur.execute(
                    """
                    CREATE OR REPLACE FUNCTION set_updated_at()
                    RETURNS TRIGGER AS $$
                    BEGIN
                        NEW.updated_at = CURRENT_TIMESTAMP;
                        RETURN NEW;
                    END;
                    $$ LANGUAGE plpgsql;
                    """
                )

                for table in ["vehicle_matrix", "vehicles", "market_signals", "market_metrics", "daily_route_manifest"]:
                    cur.execute(f"DROP TRIGGER IF EXISTS tr_{table}_set_updated_at ON {table};")
                    cur.execute(
                        f"""
                        CREATE TRIGGER tr_{table}_set_updated_at
                        BEFORE UPDATE ON {table}
                        FOR EACH ROW
                        EXECUTE FUNCTION set_updated_at();
                        """
                    )

                cur.execute(
                    """
                    CREATE OR REPLACE FUNCTION enforce_vehicle_edit_lock()
                    RETURNS TRIGGER AS $$
                    BEGIN
                        IF (OLD.edit_locked = TRUE) OR (OLD.source = 'DIGILOCKER_VERIFIED') THEN
                            IF (to_jsonb(NEW) - 'current_odometer' - 'cleanliness_score' - 'updated_at')
                               IS DISTINCT FROM
                               (to_jsonb(OLD) - 'current_odometer' - 'cleanliness_score' - 'updated_at') THEN
                                RAISE EXCEPTION 'vehicle record is locked';
                            END IF;
                        END IF;
                        RETURN NEW;
                    END;
                    $$ LANGUAGE plpgsql;
                    """
                )

                cur.execute("DROP TRIGGER IF EXISTS tr_vehicles_enforce_lock ON vehicles;")
                cur.execute(
                    """
                    CREATE TRIGGER tr_vehicles_enforce_lock
                    BEFORE UPDATE ON vehicles
                    FOR EACH ROW
                    EXECUTE FUNCTION enforce_vehicle_edit_lock();
                    """
                )

                cur.execute(
                    """
                    CREATE UNIQUE INDEX IF NOT EXISTS idx_vehicles_plate_number
                    ON vehicles (plate_number);
                    """
                )

                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_vehicles_driver_id
                    ON vehicles (driver_id);
                    """
                )

                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_vehicles_created_at
                    ON vehicles (created_at);
                    """
                )

                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_bureaucrat_alerts_created_at
                    ON bureaucrat_alerts (created_at);
                    """
                )

                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_bureaucrat_alerts_type_created_at
                    ON bureaucrat_alerts (alert_type, created_at);
                    """
                )

                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_bureaucrat_alerts_unresolved
                    ON bureaucrat_alerts (alert_type)
                    WHERE resolved_at IS NULL;
                    """
                )

                cur.execute(
                    """
                    CREATE UNIQUE INDEX IF NOT EXISTS idx_daily_manifest_driver_hash_active
                    ON daily_route_manifest (driver_id, stops_hash)
                    WHERE is_active = TRUE;
                    """
                )

                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_daily_manifest_driver_active
                    ON daily_route_manifest (driver_id)
                    WHERE is_active = TRUE;
                    """
                )

                cur.execute(
                    """
                    INSERT INTO vehicle_matrix (code, model, gst_percent, min_shift_hours)
                    VALUES
                        ('auto', 'DISTANCE', 5.00, NULL),
                        ('jcb', 'HOURLY', 18.00, 1.00),
                        ('mini_bus', 'DISTANCE', 5.00, NULL),
                        ('bus_ac', 'DISTANCE', 5.00, NULL)
                    ON CONFLICT (code) DO NOTHING;
                    """
                )

                cur.execute(
                    """
                    UPDATE vehicle_matrix
                    SET
                        pricing_model = COALESCE(pricing_model, CASE WHEN model = 'HOURLY' THEN 'HOURLY' ELSE 'DISTANCE_TIME' END),
                        base_fare = COALESCE(base_fare, CASE WHEN code = 'jcb' THEN 200.00 ELSE 30.00 END),
                        per_km_rate = COALESCE(per_km_rate, CASE WHEN code = 'auto' THEN 12.00 ELSE 0.00 END),
                        per_minute_rate = COALESCE(per_minute_rate, CASE WHEN code = 'jcb' THEN 5.00 ELSE 1.50 END),
                        negotiation_radius_meters = COALESCE(negotiation_radius_meters, 500)
                    """
                )
        finally:
            conn.close()


def fetch_signal(key: str) -> Optional[Dict[str, Any]]:
    conn = _connect()
    conn.autocommit = True
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT value FROM market_signals WHERE key = %s", (key,))
            row = cur.fetchone()
            if not row:
                return None
            return row.get("value")
    finally:
        conn.close()


async def fetch_market_signal_async(db: AsyncSession, key: str) -> Optional[Dict[str, Any]]:
    result = await db.execute(
        text("SELECT value, updated_at FROM market_signals WHERE key = :key"),
        {"key": key},
    )
    row = result.first()
    if not row:
        return None
    value, updated_at = row
    return {"value": value, "updated_at": updated_at}


async def fetch_market_metric_async(db: AsyncSession, city_id: str, vehicle_type: str) -> Optional[Dict[str, Any]]:
    result = await db.execute(
        text(
            """
            SELECT market_share_percent, updated_at
            FROM market_metrics
            WHERE city_id = :city_id AND vehicle_type = :vehicle_type
            """
        ),
        {"city_id": city_id, "vehicle_type": vehicle_type},
    )
    row = result.first()
    if not row:
        return None
    share, updated_at = row
    return {"market_share_percent": float(share), "updated_at": updated_at}


async def fetch_vehicle_matrix_async(db: AsyncSession, code: str) -> Optional[Dict[str, Any]]:
    result = await db.execute(
        text(
            """
            SELECT code, model, pricing_model, base_fare, per_km_rate, per_minute_rate, gst_percent, min_shift_hours, negotiation_radius_meters
            FROM vehicle_matrix
            WHERE code = :code
            """
        ),
        {"code": code},
    )
    row = result.mappings().first()
    return dict(row) if row else None


async def upsert_log_async(
    db: AsyncSession,
    trace_id: str,
    inputs: Dict[str, Any],
    agent_votes: Dict[str, Any],
    final_decision: Dict[str, Any],
) -> None:
    await db.execute(
        text(
            """
            INSERT INTO nexus_logs (trace_id, inputs, agent_votes, final_decision)
            VALUES (:trace_id, :inputs::jsonb, :agent_votes::jsonb, :final_decision::jsonb)
            ON CONFLICT (trace_id) DO UPDATE SET
                inputs = EXCLUDED.inputs,
                agent_votes = EXCLUDED.agent_votes,
                final_decision = EXCLUDED.final_decision
            """
        ),
        {
            "trace_id": trace_id,
            "inputs": json.dumps(inputs),
            "agent_votes": json.dumps(agent_votes),
            "final_decision": json.dumps(final_decision),
        },
    )
    await db.commit()


def is_stale(updated_at: Optional[datetime], *, stale_minutes: int) -> bool:
    if updated_at is None:
        return True
    try:
        age_seconds = (datetime.utcnow() - updated_at.replace(tzinfo=None)).total_seconds()
        return age_seconds > (stale_minutes * 60)
    except Exception:
        return True


def upsert_log(trace_id: str, inputs: Dict[str, Any], agent_votes: Dict[str, Any], final_decision: Dict[str, Any]) -> None:
    conn = _connect()
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO nexus_logs (trace_id, inputs, agent_votes, final_decision)
                VALUES (%s, %s::jsonb, %s::jsonb, %s::jsonb)
                ON CONFLICT (trace_id) DO UPDATE SET
                    inputs = EXCLUDED.inputs,
                    agent_votes = EXCLUDED.agent_votes,
                    final_decision = EXCLUDED.final_decision
                """,
                (
                    trace_id,
                    json.dumps(inputs),
                    json.dumps(agent_votes),
                    json.dumps(final_decision),
                ),
            )
    finally:
        conn.close()


def get_vehicle_matrix(code: str) -> Optional[Dict[str, Any]]:
    conn = _connect()
    conn.autocommit = True
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT code, model, pricing_model, base_fare, per_km_rate, per_minute_rate, gst_percent, min_shift_hours, negotiation_radius_meters
                FROM vehicle_matrix
                WHERE code = %s
                """,
                (code,),
            )
            row = cur.fetchone()
            return dict(row) if row else None
    finally:
        conn.close()
