#!/usr/bin/env sh
set -eu

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
MONOREPO=""
if [ -n "${NEXUS_MONOREPO_DIR:-}" ]; then
  if [ -f "$NEXUS_MONOREPO_DIR/docker-compose.yml" ]; then
    MONOREPO="$NEXUS_MONOREPO_DIR"
  fi
fi

if [ -z "$MONOREPO" ] && [ -f "$ROOT_DIR/Maps-backend/docker-compose.yml" ]; then
  MONOREPO="$ROOT_DIR/Maps-backend"
fi
if [ -z "$MONOREPO" ] && [ -f "$ROOT_DIR/maps-monorepo/docker-compose.yml" ]; then
  MONOREPO="$ROOT_DIR/maps-monorepo"
fi
if [ -z "$MONOREPO" ] && [ -f "$ROOT_DIR/Navigate-monorepo/docker-compose.yml" ]; then
  MONOREPO="$ROOT_DIR/Navigate-monorepo"
fi

if [ -z "$MONOREPO" ]; then
  echo "Could not locate monorepo folder containing docker-compose.yml. Set NEXUS_MONOREPO_DIR." >&2
  exit 2
fi
DEGRADED_FLAG="$MONOREPO/.degraded"
HEALTH_URL="${NEXUS_HEALTH_URL:-http://localhost:8080/health}"

compose() {
  (cd "$MONOREPO" && docker compose -f docker-compose.yml -f docker-compose.override.yml "$@")
}

wait_health_200() {
  timeout_s="$1"
  start_ts=$(date +%s)
  while :; do
    if curl -fsS --max-time 2 "$HEALTH_URL" >/dev/null 2>&1; then
      return 0
    fi
    now_ts=$(date +%s)
    if [ $((now_ts - start_ts)) -ge "$timeout_s" ]; then
      return 1
    fi
    sleep 1
  done
}

if [ $# -lt 1 ]; then
  echo "Usage: nexus <start|stop|restart|chaos blackout|chaos restore>" >&2
  exit 2
fi

case "$1" in
  start)
    compose up -d --build
    ;;
  stop)
    compose down
    ;;
  restart)
    compose down
    compose up -d --build
    ;;
  chaos)
    if [ $# -lt 2 ]; then exit 2; fi
    case "$2" in
      blackout)
        : > "$DEGRADED_FLAG"
        compose stop redis
        ;;
      restore)
        rm -f "$DEGRADED_FLAG" || true
        compose start redis
        wait_health_200 30
        ;;
      *)
        exit 2
        ;;
    esac
    ;;
  *)
    exit 2
    ;;
esac
