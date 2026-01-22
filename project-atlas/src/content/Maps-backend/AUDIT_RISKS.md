# Audit Risks / Loopholes / Unhandled Cases

This is a developer-facing risk register for the Titanium engine integration and related connectivity.

## Security risks

### Dev auth bypass (Treasurer)

- **What**: `ALLOW_DEV_AUTH_BYPASS` makes `get_current_admin_or_dev()` accept requests without JWT.
- **Where**: `agents/treasurer/main.py`
- **Risk**: If enabled in production, admin endpoints are effectively unauthenticated.
- **Mitigation**: Ensure prod deployment sets `ALLOW_DEV_AUTH_BYPASS=false` (default in `docker-compose.yml`).

### Frontend route bypass (Admin panel)

- **What**: `REACT_APP_ALLOW_DEV_AUTH_BYPASS` bypasses `ProtectedRoute`.
- **Where**: `admin-panel-new/src/components/ProtectedRoute.jsx`
- **Risk**: If enabled in production builds, admin UI access control is disabled.
- **Mitigation**: Keep it **unset/false** in production builds.

### CORS allowlist

- **What**: Treasurer CORS is enabled when `TREASURER_CORS_ORIGINS` is set.
- **Where**: `agents/treasurer/main.py`
- **Risk**: Overly broad origins/headers can increase attack surface.
- **Mitigation**: Use a tight origin allowlist in prod (or keep direct Treasurer access internal-only).

## Data / consistency risks

### Manual migration application

- **What**: `infra/fare_migration_unified.sql` must be executed.
- **Risk**: Runtime errors if tables are missing (e.g. `/subscriptions/plans` fails).
- **Mitigation**: Add explicit deploy/runbooks and CI checks.

### Best-effort cache invalidation

- **What**: Fare rule cache invalidation in Redis is best-effort.
- **Where**: `agents/treasurer/main.py` (after `/fares` upsert)
- **Risk**: Stale fare rules for up to TTL.
- **Mitigation**: Use stronger invalidation or versioned cache keys.

## Error handling / observability gaps

### Broad exception handling

- **What**: Several Titanium endpoints catch `Exception` and return `detail=str(e)`.
- **Risk**:
  - inconsistent status codes (400 vs 500)
  - potential leakage of internal details
- **Where**: `agents/treasurer/main.py`

### Missing standardized error codes

- **What**: Some services document standard error codes; Titanium endpoints currently return plain strings.
- **Risk**: Harder client-side handling + unstable contracts.

## Domain correctness gaps

### Two subscription systems

- **What**:
  - `agents/subscription` manages feature entitlements.
  - Treasurer `subscription_plans` manages payout/waivers/discounts.
- **Risk**: Confusion and mismatched user experiences if not unified.
- **Mitigation**: Decide one authoritative source or define synchronization rules.

### Float in API payloads

- **What**: Treasury endpoints accept/return floats; internal uses `Decimal`.
- **Risk**: precision/rounding surprises at integration boundaries.
- **Mitigation**: consider integer paise or string decimals for API.

## Operational risks

### Direct Treasurer exposure

- **What**: Treasurer is reachable on host port `8002`.
- **Risk**: Bypasses Gateway security/rate limiting.
- **Mitigation**: In production, place Treasurer behind internal network or route via Gateway.

