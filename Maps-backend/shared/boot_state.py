from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class BootState:
    service: str
    is_ready: bool = False
    degraded_reasons: List[str] = field(default_factory=list)
    fatal_error: Optional[str] = None

    def mark_ready(self) -> None:
        self.is_ready = True

    def mark_not_ready(self) -> None:
        self.is_ready = False

    def degrade(self, reason: str) -> None:
        if reason and reason not in self.degraded_reasons:
            self.degraded_reasons.append(reason)

    def fatal(self, message: str) -> None:
        self.fatal_error = message or "fatal"
        self.is_ready = False

    def require_env(self, names: List[str]) -> None:
        missing: List[str] = []
        for name in names:
            val = os.getenv(name)
            if val is None or str(val).strip() == "":
                missing.append(name)

        if missing:
            msg = f"FATAL: {self.service} missing required environment variables: {', '.join(missing)}"
            print(msg, file=sys.stderr)
            self.fatal(msg)
            raise SystemExit(1)

    def health_payload(self) -> Dict[str, Any]:
        status: str
        if self.fatal_error:
            status = "unhealthy"
        elif not self.is_ready:
            status = "starting"
        elif self.degraded_reasons:
            status = "degraded"
        else:
            status = "healthy"

        return {
            "service": self.service,
            "status": status,
            "is_ready": self.is_ready,
            "degraded_reasons": list(self.degraded_reasons),
            "fatal_error": self.fatal_error,
        }
