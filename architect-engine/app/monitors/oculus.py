from __future__ import annotations

import asyncio
import time
from collections import deque
from dataclasses import dataclass
from typing import Deque, Optional

from app.services.forge import Forge


@dataclass(frozen=True)
class RuntimeEvent:
    timestamp: float
    is_error: bool


class Oculus:
    """
    Watches for Runtime Errors AFTER deployment.
    """

    def __init__(
        self,
        *,
        forge: Optional[Forge] = None,
        error_rate_threshold: float = 0.10,
        window_seconds: int = 60,
        min_events: int = 20,
    ) -> None:
        self.forge = forge or Forge()
        self.error_rate_threshold = error_rate_threshold
        self.window_seconds = window_seconds
        self.min_events = min_events

        self._events: Deque[RuntimeEvent] = deque()
        self._active_module_path: Optional[str] = None
        self._last_deploy_ts: Optional[float] = None

    def register_deploy(self, module_path: str) -> None:
        self._active_module_path = module_path
        self._last_deploy_ts = time.time()
        self._events.clear()

    def ingest_log_line(self, line: str) -> None:
        is_error = (
            "Traceback" in line
            or "ERROR" in line
            or "Exception" in line
            or "CRITICAL" in line
        )
        now = time.time()
        self._events.append(RuntimeEvent(timestamp=now, is_error=is_error))
        self._prune(now)

    async def monitor_runtime(self, log_queue: asyncio.Queue) -> None:
        while True:
            line = await log_queue.get()
            if not isinstance(line, str):
                continue

            self.ingest_log_line(line)

            if self._active_module_path is None or self._last_deploy_ts is None:
                continue

            if len(self._events) < self.min_events:
                continue

            if self._error_rate() > self.error_rate_threshold:
                rolled_back = self.forge.rollback(self._active_module_path)
                if rolled_back:
                    print(
                        "⚠️ ROYAL GUARD INTERVENTION: Rolling back due to critical crash."
                    )

                self._active_module_path = None
                self._last_deploy_ts = None
                self._events.clear()

    def _prune(self, now: float) -> None:
        cutoff = now - float(self.window_seconds)
        while self._events and self._events[0].timestamp < cutoff:
            self._events.popleft()

    def _error_rate(self) -> float:
        if not self._events:
            return 0.0
        errors = sum(1 for e in self._events if e.is_error)
        return errors / float(len(self._events))
