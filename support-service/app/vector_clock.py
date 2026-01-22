import re
import threading
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Pattern, Tuple


def _now_ns() -> int:
    return int(time.time_ns())


@dataclass(frozen=True)
class LamportEvent:
    lamport_ts: int
    source: str
    event_id: str
    payload: str
    created_ns: int


class LamportClock:
    def __init__(self, *, initial: int = 0) -> None:
        self._lock = threading.Lock()
        self._t = int(initial)

    def read(self) -> int:
        with self._lock:
            return int(self._t)

    def tick(self) -> int:
        with self._lock:
            self._t = int(self._t) + 1
            return int(self._t)

    def update(self, received_ts: int) -> int:
        r = int(received_ts)
        with self._lock:
            if r > int(self._t):
                self._t = r
            self._t = int(self._t) + 1
            return int(self._t)


@dataclass(frozen=True)
class RegexPatch:
    name: str
    pattern: str
    replacement: str
    flags: int = 0


class InputFilter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._patches: List[Tuple[Pattern[str], str, str]] = []

    def apply(self, text: str) -> str:
        s = str(text or "")
        with self._lock:
            patches = list(self._patches)
        for rx, repl, _name in patches:
            s = rx.sub(repl, s)
        return s

    def install_patch(self, patch: RegexPatch) -> None:
        p = self._validate_patch(patch)
        rx = re.compile(p.pattern, p.flags)
        with self._lock:
            self._patches.insert(0, (rx, p.replacement, p.name))

    @staticmethod
    def _validate_patch(patch: RegexPatch) -> RegexPatch:
        name = (patch.name or "patch").strip()[:64] or "patch"
        pattern = (patch.pattern or "").strip()
        replacement = patch.replacement if patch.replacement is not None else ""
        flags = int(patch.flags)

        if not pattern:
            raise ValueError("Empty regex pattern")
        if len(pattern) > 256:
            raise ValueError("Regex pattern too long")

        for bad in ("(?=", "(?!", "(?<=", "(?<!"):
            if bad in pattern:
                raise ValueError("Unsafe regex construct")

        for bad in (".*.*", "+*", "*+", "++"):
            if bad in pattern:
                raise ValueError("Unsafe regex quantifier")

        return RegexPatch(name=name, pattern=pattern, replacement=replacement, flags=flags)


class VectorSentinel:
    def __init__(self, *, error_threshold: int = 100) -> None:
        self.clock = LamportClock()
        self.filter = InputFilter()
        self._lock = threading.Lock()
        self._error_counts: Dict[str, int] = {}
        self._error_threshold = int(error_threshold)

    def emit(self, *, source: str, event_id: str, payload: str) -> LamportEvent:
        ts = self.clock.tick()
        safe_payload = self.filter.apply(payload)
        return LamportEvent(
            lamport_ts=int(ts),
            source=str(source or ""),
            event_id=str(event_id or ""),
            payload=safe_payload,
            created_ns=_now_ns(),
        )

    def observe_remote(self, *, received_lamport_ts: int) -> int:
        return self.clock.update(received_ts=received_lamport_ts)

    def record_error(self, *, error_signature: str) -> Optional[RegexPatch]:
        sig = (error_signature or "").strip()[:256] or "unknown"
        with self._lock:
            n = int(self._error_counts.get(sig, 0)) + 1
            self._error_counts[sig] = n

            if n != self._error_threshold:
                return None

        patch = self._simulate_llm_hot_patch(sig)
        self.filter.install_patch(patch)
        return patch

    @staticmethod
    def _simulate_llm_hot_patch(sig: str) -> RegexPatch:
        s = (sig or "").lower()

        if "xss" in s or "<script" in s or "html" in s:
            return RegexPatch(
                name="strip_html_tags",
                pattern=r"<[^>]{0,512}>",
                replacement="",
                flags=0,
            )

        if "sql" in s or "injection" in s:
            return RegexPatch(
                name="strip_sql_injection_markers",
                pattern=r"(?i)(union\s+select|drop\s+table|;--|/\*|\*/)",
                replacement="",
                flags=re.IGNORECASE,
            )

        if "json" in s or "parse" in s:
            return RegexPatch(
                name="strip_control_chars",
                pattern=r"[\x00-\x08\x0B\x0C\x0E-\x1F]",
                replacement="",
                flags=0,
            )

        if "unicode" in s or "decode" in s or "utf" in s:
            return RegexPatch(
                name="strip_non_printable",
                pattern=r"[^\x09\x0A\x0D\x20-\x7E]",
                replacement="",
                flags=0,
            )

        return RegexPatch(
            name="strip_null_bytes",
            pattern=r"\x00+",
            replacement="",
            flags=0,
        )
