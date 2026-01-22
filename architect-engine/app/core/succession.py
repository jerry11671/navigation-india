from __future__ import annotations

import argparse
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.core.lawyer import ConstitutionKeeper
from app.services.forge import Forge


@dataclass(frozen=True)
class SuccessionResult:
    ok: bool
    changed: bool
    heir_id: str
    constitution_path: str


@dataclass(frozen=True)
class ReignStatus:
    ok: bool
    changed: bool
    prime_id: str
    last_sign_of_life_ms: int
    action: str
    promoted_heir_id: Optional[str]
    constitution_path: str


def promote_heir(
    *,
    heir_id: str,
    constitution_path: Optional[str] = None,
    rank: int = 2,
    status: str = "ACTIVE",
) -> SuccessionResult:
    heir_id = heir_id.strip()
    if not heir_id:
        raise ValueError("heir_id required")

    lawyer = ConstitutionKeeper(constitution_path=constitution_path)
    forge = Forge()

    path = lawyer.constitution_path
    raw = path.read_text(encoding="utf-8")
    parsed = ConstitutionKeeper._parse_minimal_yaml(raw)

    constitution = parsed.get("constitution")
    if not isinstance(constitution, dict):
        raise ValueError("constitution root missing")

    dynasty = constitution.get("dynasty")
    if not isinstance(dynasty, dict):
        raise ValueError("dynasty missing")

    prime = dynasty.get("prime")
    if isinstance(prime, dict) and str(prime.get("id") or "") == heir_id:
        raise ValueError("heir_id matches prime")

    council = dynasty.get("council")
    if not isinstance(council, list):
        council = []
        dynasty["council"] = council

    changed = False
    seen = set()
    normalized: List[Dict[str, Any]] = []

    for item in council:
        if not isinstance(item, dict):
            continue
        item_id = str(item.get("id") or "")
        if not item_id or item_id in seen:
            continue
        seen.add(item_id)

        if item_id == heir_id:
            if str(item.get("rank") or "") != str(rank):
                item["rank"] = rank
                changed = True
            if str(item.get("status") or "") != status:
                item["status"] = status
                changed = True

        normalized.append(item)

    if heir_id not in seen:
        normalized.append({"id": heir_id, "rank": rank, "status": status})
        changed = True

    dynasty["council"] = normalized

    new_raw = _replace_dynasty_block(raw=raw, dynasty=dynasty)

    if new_raw == raw:
        return SuccessionResult(
            ok=True,
            changed=False,
            heir_id=heir_id,
            constitution_path=str(path),
        )

    ok = forge.deploy_supreme_code(str(path), new_raw)
    return SuccessionResult(
        ok=bool(ok),
        changed=bool(changed and ok),
        heir_id=heir_id,
        constitution_path=str(path),
    )


def check_reign_status(
    *,
    constitution_path: Optional[str] = None,
    max_silence_days: int = 30,
) -> ReignStatus:
    lawyer = ConstitutionKeeper(constitution_path=constitution_path)
    forge = Forge()

    path = lawyer.constitution_path
    raw = path.read_text(encoding="utf-8")
    parsed = ConstitutionKeeper._parse_minimal_yaml(raw)

    constitution = parsed.get("constitution")
    if not isinstance(constitution, dict):
        return ReignStatus(
            ok=False,
            changed=False,
            prime_id="",
            last_sign_of_life_ms=0,
            action="constitution_missing",
            promoted_heir_id=None,
            constitution_path=str(path),
        )

    dynasty = constitution.get("dynasty")
    if not isinstance(dynasty, dict):
        return ReignStatus(
            ok=False,
            changed=False,
            prime_id="",
            last_sign_of_life_ms=0,
            action="dynasty_missing",
            promoted_heir_id=None,
            constitution_path=str(path),
        )

    prime = dynasty.get("prime")
    prime_id = str(prime.get("id") or "") if isinstance(prime, dict) else ""

    last_raw = constitution.get("last_sign_of_life_ms")
    try:
        last_ms = int(str(last_raw))
    except Exception:
        last_ms = 0

    if last_ms <= 0:
        return ReignStatus(
            ok=True,
            changed=False,
            prime_id=prime_id,
            last_sign_of_life_ms=last_ms,
            action="heartbeat_uninitialized",
            promoted_heir_id=None,
            constitution_path=str(path),
        )

    now_ms = int(time.time() * 1000)
    max_age_ms = int(max(0, int(max_silence_days)) * 24 * 60 * 60 * 1000)

    if now_ms - last_ms <= max_age_ms:
        return ReignStatus(
            ok=True,
            changed=False,
            prime_id=prime_id,
            last_sign_of_life_ms=last_ms,
            action="healthy",
            promoted_heir_id=None,
            constitution_path=str(path),
        )

    council = dynasty.get("council")
    if not isinstance(council, list):
        council = []

    candidates: List[Tuple[int, int, str]] = []
    for idx, member in enumerate(council):
        if not isinstance(member, dict):
            continue
        member_id = str(member.get("id") or "").strip()
        if not member_id:
            continue
        if prime_id and member_id == prime_id:
            continue

        status = str(member.get("status") or "ACTIVE").strip().upper()
        if status and status != "ACTIVE":
            continue

        rank_raw = member.get("rank")
        try:
            rank = int(str(rank_raw))
        except Exception:
            rank = 9999

        candidates.append((rank, idx, member_id))

    if not candidates:
        return ReignStatus(
            ok=True,
            changed=False,
            prime_id=prime_id,
            last_sign_of_life_ms=last_ms,
            action="no_active_heir",
            promoted_heir_id=None,
            constitution_path=str(path),
        )

    candidates.sort()
    heir_id = candidates[0][2]

    old_prime_id = prime_id
    dynasty["prime"] = {"id": heir_id, "rank": 1, "status": "ACTIVE"}

    new_council: List[Dict[str, Any]] = []
    seen: set[str] = set()
    for item in council:
        if not isinstance(item, dict):
            continue
        item_id = str(item.get("id") or "").strip()
        if not item_id:
            continue
        if item_id == heir_id:
            continue
        if item_id in seen:
            continue
        seen.add(item_id)
        new_council.append(item)

    if old_prime_id and old_prime_id != heir_id and old_prime_id not in seen:
        new_council.append({"id": old_prime_id, "rank": 2, "status": "INACTIVE"})

    dynasty["council"] = new_council

    updated_raw = _replace_last_sign_of_life_ms(
        raw=raw, last_sign_of_life_ms=now_ms
    )
    updated_raw = _replace_dynasty_block(raw=updated_raw, dynasty=dynasty)

    if updated_raw == raw:
        return ReignStatus(
            ok=True,
            changed=False,
            prime_id=heir_id,
            last_sign_of_life_ms=now_ms,
            action="succession_noop",
            promoted_heir_id=heir_id,
            constitution_path=str(path),
        )

    ok = forge.deploy_supreme_code(str(path), updated_raw)
    return ReignStatus(
        ok=bool(ok),
        changed=bool(ok),
        prime_id=heir_id if ok else prime_id,
        last_sign_of_life_ms=now_ms if ok else last_ms,
        action="succession_promoted" if ok else "succession_failed",
        promoted_heir_id=heir_id if ok else None,
        constitution_path=str(path),
    )


def _replace_last_sign_of_life_ms(*, raw: str, last_sign_of_life_ms: int) -> str:
    lines = raw.splitlines()
    out: List[str] = []
    replaced = False

    for line in lines:
        if line.startswith("  last_sign_of_life_ms:"):
            out.append(f"  last_sign_of_life_ms: {int(last_sign_of_life_ms)}")
            replaced = True
            continue
        out.append(line)

    if replaced:
        return "\n".join(out) + "\n"

    inserted: List[str] = []
    done = False
    for line in lines:
        inserted.append(line)
        if not done and line.startswith("  version:"):
            inserted.append(f"  last_sign_of_life_ms: {int(last_sign_of_life_ms)}")
            done = True

    if not done:
        inserted.insert(1, f"  last_sign_of_life_ms: {int(last_sign_of_life_ms)}")

    return "\n".join(inserted) + "\n"


def _replace_dynasty_block(*, raw: str, dynasty: Dict[str, Any]) -> str:
    lines = raw.splitlines()

    start = _find_line_index(lines, "  dynasty:")
    if start is None:
        raise ValueError("dynasty block not found")

    end = _find_next_section_index(lines, start)

    rendered = _render_dynasty_block(dynasty)

    out_lines = lines[:start] + rendered + lines[end:]
    return "\n".join(out_lines) + "\n"


def _find_line_index(lines: List[str], needle: str) -> Optional[int]:
    for idx, line in enumerate(lines):
        if line.rstrip("\r\n") == needle:
            return idx
    return None


def _find_next_section_index(lines: List[str], start: int) -> int:
    i = start + 1
    while i < len(lines):
        stripped = lines[i].lstrip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        indent = len(lines[i]) - len(stripped)
        if indent == 2 and stripped.endswith(":"):
            return i
        i += 1

    return len(lines)


def _render_dynasty_block(dynasty: Dict[str, Any]) -> List[str]:
    structure = dynasty.get("structure", "CO_REGENCY")
    prime = dynasty.get("prime")
    council = dynasty.get("council")

    if not isinstance(prime, dict):
        prime = {}
    if not isinstance(council, list):
        council = []

    out: List[str] = []
    out.append("  dynasty:")
    out.append(f"    structure: {_fmt(structure, quoted=True)}")
    out.append("    prime:")
    out.append(f"      id: {_fmt(prime.get('id', ''), quoted=True)}")
    out.append(f"      rank: {_fmt(prime.get('rank', 1), quoted=False)}")
    out.append(f"      status: {_fmt(prime.get('status', 'ACTIVE'), quoted=True)}")
    out.append("    council:")

    for member in council:
        if not isinstance(member, dict):
            continue
        out.append(f"      - id: {_fmt(member.get('id', ''), quoted=True)}")
        out.append(f"        rank: {_fmt(member.get('rank', 2), quoted=False)}")
        out.append(f"        status: {_fmt(member.get('status', 'ACTIVE'), quoted=True)}")

    return out


def _fmt(value: Any, *, quoted: bool) -> str:
    if value is None:
        value = ""

    if not quoted:
        s = str(value).strip()
        if s.lower() in {"true", "false"}:
            return "True" if s.lower() == "true" else "False"
        try:
            int(s)
            return s
        except Exception:
            return s

    s = str(value)
    s = s.replace("\\", "\\\\").replace('"', "\\\"")
    return f'"{s}"'


def _main() -> int:
    parser = argparse.ArgumentParser(prog="succession")
    parser.add_argument("heir_id")
    parser.add_argument("--constitution-path", default=None)
    args = parser.parse_args()

    result = promote_heir(heir_id=args.heir_id, constitution_path=args.constitution_path)
    if not result.ok:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
