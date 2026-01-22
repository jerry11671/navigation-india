import base64
import collections
import hashlib
import hmac
import os
import threading
import time
from dataclasses import dataclass
from typing import Deque, Dict, Optional, Tuple


class ImmuneResponse(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _now_ns() -> int:
    return int(time.time_ns())


def _now_unix() -> int:
    return _now_ns() // 1_000_000_000


def _slot_60s(unix_seconds: int) -> int:
    return int(unix_seconds) // 60


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii")


def _b64d(raw_b64: str) -> bytes:
    return base64.urlsafe_b64decode((raw_b64 or "").encode("ascii"))


def _derive_ephemeral_seed(slot: int) -> bytes:
    seed_key = (os.getenv("KYBER_SEED_KEY") or "").encode("utf-8")
    if not seed_key:
        seed_key = b"kyber_seed_missing"
    msg = str(int(slot)).encode("ascii")
    return hmac.new(seed_key, msg, hashlib.sha256).digest()


class _Kyber512:
    _backend = None
    _backend_err: Optional[Exception] = None

    @classmethod
    def _load(cls):
        if cls._backend is not None or cls._backend_err is not None:
            return
        try:
            from pqcrypto.kem import kyber512  # type: ignore

            cls._backend = kyber512
        except Exception as e:  # pragma: no cover
            cls._backend_err = e

    @classmethod
    def generate_keypair(cls) -> Tuple[bytes, bytes]:
        cls._load()
        if cls._backend is None:
            raise RuntimeError("Kyber-512 backend not available (install pqcrypto)")
        pk, sk = cls._backend.generate_keypair()
        return bytes(pk), bytes(sk)

    @classmethod
    def encapsulate(cls, public_key: bytes) -> Tuple[bytes, bytes]:
        cls._load()
        if cls._backend is None:
            raise RuntimeError("Kyber-512 backend not available (install pqcrypto)")
        ct, ss = cls._backend.encrypt(public_key)
        return bytes(ct), bytes(ss)

    @classmethod
    def decapsulate(cls, ciphertext: bytes, secret_key: bytes) -> bytes:
        cls._load()
        if cls._backend is None:
            raise RuntimeError("Kyber-512 backend not available (install pqcrypto)")
        ss = cls._backend.decrypt(ciphertext, secret_key)
        return bytes(ss)


@dataclass(frozen=True)
class KyberKeySlot:
    slot: int
    public_key: bytes
    secret_key: bytes
    created_ns: int


class EphemeralKyberKeyRing:
    def __init__(self, *, keep_slots: int = 3) -> None:
        self._lock = threading.Lock()
        self._slots: Dict[int, KyberKeySlot] = {}
        self._keep_slots = int(keep_slots)

    def get_public_offer(self, *, now_unix: Optional[int] = None) -> Dict[str, str]:
        if now_unix is None:
            now_unix = _now_unix()
        slot = _slot_60s(int(now_unix))
        k = self._ensure_slot(slot)
        seed = _derive_ephemeral_seed(slot)
        return {
            "slot": str(k.slot),
            "public_key_b64": _b64e(k.public_key),
            "ephemeral_seed_b64": _b64e(seed),
        }

    def decapsulate(self, *, slot: int, ciphertext_b64: str) -> bytes:
        k = self._ensure_slot(int(slot))
        ciphertext = _b64d(ciphertext_b64)
        return _Kyber512.decapsulate(ciphertext, k.secret_key)

    def _ensure_slot(self, slot: int) -> KyberKeySlot:
        s = int(slot)
        with self._lock:
            existing = self._slots.get(s)
            if existing is not None:
                self._gc_locked(current_slot=s)
                return existing
            pk, sk = _Kyber512.generate_keypair()
            created = _now_ns()
            ks = KyberKeySlot(slot=s, public_key=pk, secret_key=sk, created_ns=created)
            self._slots[s] = ks
            self._gc_locked(current_slot=s)
            return ks

    def _gc_locked(self, *, current_slot: int) -> None:
        keep = self._keep_slots
        if keep <= 0:
            keep = 1
        floor = int(current_slot) - (keep - 1)
        for s in list(self._slots.keys()):
            if int(s) < floor:
                del self._slots[s]


class RequestJitterShield:
    def __init__(self, *, max_samples: int = 20) -> None:
        self._lock = threading.Lock()
        self._last_ns: Dict[str, int] = {}
        self._deltas_ms: Dict[str, Deque[int]] = {}
        self._max_samples = int(max_samples)

    def observe(self, *, subject: str, now_ns: Optional[int] = None) -> None:
        if now_ns is None:
            now_ns = _now_ns()
        key = (subject or "").strip() or "anon"

        with self._lock:
            prev = self._last_ns.get(key)
            self._last_ns[key] = int(now_ns)

            if prev is None:
                return

            delta_ns = int(now_ns) - int(prev)
            if delta_ns < 0:
                delta_ns = 0
            delta_ms = delta_ns // 1_000_000

            dq = self._deltas_ms.get(key)
            if dq is None:
                dq = collections.deque(maxlen=self._max_samples)
                self._deltas_ms[key] = dq
            dq.append(int(delta_ms))

            reason = self._detect_bot_locked(dq)
            if reason:
                raise ImmuneResponse(reason)

    @staticmethod
    def _detect_bot_locked(deltas_ms: Deque[int]) -> str:
        if len(deltas_ms) < 8:
            return ""
        vals = list(deltas_ms)
        mn = min(vals)
        mx = max(vals)
        if mx - mn <= 2:
            return "request_jitter:low_variance"

        vals_sorted = sorted(vals)
        median = vals_sorted[len(vals_sorted) // 2]
        if median <= 10:
            return "request_jitter:too_fast"

        quantized = 0
        for v in vals:
            if v % 10 == 0:
                quantized += 1
        if quantized * 100 >= len(vals) * 80:
            return "request_jitter:quantized"

        return ""


class QuantumShield:
    def __init__(self) -> None:
        self.keyring = EphemeralKyberKeyRing()
        self.jitter = RequestJitterShield()

    def offer(self) -> Dict[str, str]:
        return self.keyring.get_public_offer()

    def accept(self, *, slot: int, ciphertext_b64: str) -> bytes:
        return self.keyring.decapsulate(slot=slot, ciphertext_b64=ciphertext_b64)

    def guard_request(self, *, subject: str) -> None:
        self.jitter.observe(subject=subject)
