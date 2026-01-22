from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, Optional

import httpx

from app.core.config import AppConfig
from app.core.lawyer import ConstitutionKeeper
from app.services.forge import Forge


@dataclass
class ApprovalRequest:
    approval_id: str
    tax_type: str
    old_rate: float
    new_rate: float
    detected_at: float
    approved: bool


class TaxOculus:
    def __init__(
        self,
        *,
        config: Optional[AppConfig] = None,
        state_path: Optional[Path] = None,
        approvals_path: Optional[Path] = None,
    ) -> None:
        self.config = config or AppConfig.from_env()
        self.forge = Forge()
        self.lawyer = ConstitutionKeeper()

        base_dir = Path(__file__).resolve().parents[2]
        self._state_path = state_path or base_dir / "tax_state.json"
        self._approvals_path = approvals_path or base_dir / "tax_approvals.json"

        self.current_gst_rate = 0.05
        self.current_tds_rate = 0.01

        self._load_state()

    async def run_forever(self) -> None:
        while True:
            await self.poll_regulator_once()
            await asyncio.sleep(max(1, int(self.config.tax_poll_interval_seconds)))

    async def poll_regulator_once(self) -> None:
        if not self.config.zoho_tax_api:
            print("TaxOculus: ZOHO_TAX_API not set; skipping poll.")
            return
        if not self.config.zoho_oauth_token:
            print("TaxOculus: ZOHO_OAUTH_TOKEN not set; skipping poll.")
            return

        headers = {"Authorization": f"Zoho-oauthtoken {self.config.zoho_oauth_token}"}

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(self.config.zoho_tax_api, headers=headers)
                resp.raise_for_status()
                data = resp.json()
        except Exception as e:
            print(f"Tax Oracle Unreachable: {e}")
            return

        official_gst = self._extract_rate(data, preferred_names=("Transport GST", "GST"))
        official_tds = self._extract_rate(
            data, preferred_names=("Section 194O", "194O", "TDS")
        )

        if official_gst is not None and official_gst != self.current_gst_rate:
            await self._trigger_evolution("GST", self.current_gst_rate, official_gst)

        if official_tds is not None and official_tds != self.current_tds_rate:
            await self._trigger_evolution("TDS", self.current_tds_rate, official_tds)

    async def _trigger_evolution(self, tax_type: str, old_rate: float, new_rate: float) -> None:
        print(
            f"REGULATORY SHIFT DETECTED: {tax_type} moving from {old_rate:.4f} to {new_rate:.4f}"
        )

        variance = abs(float(new_rate) - float(old_rate))
        approval_id: Optional[str] = None
        if variance > 0.02:
            approval_id = self._upsert_approval_request(
                tax_type=tax_type, old_rate=old_rate, new_rate=new_rate
            )
            await self._nag_until_approved(approval_id)

        if approval_id is not None and not self._is_approved(approval_id):
            return

        if tax_type == "GST":
            ok = self._deploy_gst_change(new_rate)
            if ok:
                self.current_gst_rate = float(new_rate)
                self._save_state()
            return

        if tax_type == "TDS":
            approval_id = self._upsert_approval_request(
                tax_type=tax_type, old_rate=old_rate, new_rate=new_rate
            )
            await self._nag_until_approved(approval_id)
            return

    def _deploy_gst_change(self, new_rate: float) -> bool:
        repo_root = Path(__file__).resolve().parents[3]
        target = repo_root / "Maps-backend" / "agents" / "treasurer" / "services" / "tax_engine.py"

        if not target.exists():
            print(f"TaxOculus: target not found: {target}")
            return False

        code = target.read_text(encoding="utf-8")
        factor = self._factor_from_rate(new_rate)

        needle_prefix = 'base_fare = effective_price / Decimal("'
        if needle_prefix not in code:
            print("TaxOculus: GST divisor pattern not found; manual update required.")
            return False

        new_code = self._replace_first_gst_divisor(code, new_factor=factor)
        return self.forge.deploy_supreme_code(str(target), new_code)

    def _replace_first_gst_divisor(self, code: str, *, new_factor: str) -> str:
        token = 'base_fare = effective_price / Decimal("'
        start = code.find(token)
        if start < 0:
            raise ValueError("GST divisor anchor not found")

        after = start + len(token)
        end = code.find('")', after)
        if end < 0:
            raise ValueError("GST divisor end not found")

        return code[:after] + new_factor + code[end:]

    def _factor_from_rate(self, rate: float) -> str:
        factor = (Decimal("1") + Decimal(str(rate))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        return str(factor)

    def _extract_rate(self, data: Any, *, preferred_names: tuple[str, ...]) -> Optional[float]:
        candidates = self._find_tax_candidates(data)
        if not candidates:
            return None

        normalized_names = {n.strip().lower() for n in preferred_names if n.strip()}

        for item in candidates:
            name = str(item.get("tax_name") or item.get("name") or "").strip().lower()
            if name and name in normalized_names:
                rate = item.get("tax_percentage")
                if rate is None:
                    rate = item.get("percentage")
                if rate is None:
                    continue
                return self._normalize_rate(rate)

        for item in candidates:
            rate = item.get("tax_percentage")
            if rate is None:
                rate = item.get("percentage")
            if rate is None:
                continue
            return self._normalize_rate(rate)

        return None

    def _find_tax_candidates(self, data: Any) -> list[Dict[str, Any]]:
        out: list[Dict[str, Any]] = []

        def walk(node: Any) -> None:
            if isinstance(node, dict):
                if "taxes" in node and isinstance(node.get("taxes"), list):
                    for x in node.get("taxes") or []:
                        if isinstance(x, dict):
                            out.append(x)
                for v in node.values():
                    walk(v)
                return

            if isinstance(node, list):
                for v in node:
                    walk(v)

        walk(data)
        return out

    def _normalize_rate(self, value: Any) -> float:
        try:
            r = float(value)
        except Exception:
            return 0.0
        if r > 1.0:
            r = r / 100.0
        return float(r)

    def _upsert_approval_request(self, *, tax_type: str, old_rate: float, new_rate: float) -> str:
        approval_id = f"{tax_type}:{int(time.time())}"
        existing = self._load_approvals()

        for req in existing.values():
            if (
                req.tax_type == tax_type
                and abs(req.new_rate - float(new_rate)) < 1e-9
                and not req.approved
            ):
                return req.approval_id

        req = ApprovalRequest(
            approval_id=approval_id,
            tax_type=tax_type,
            old_rate=float(old_rate),
            new_rate=float(new_rate),
            detected_at=time.time(),
            approved=False,
        )
        existing[req.approval_id] = req
        self._save_approvals(existing)
        return req.approval_id

    async def _nag_until_approved(self, approval_id: str) -> None:
        while not self._is_approved(approval_id):
            req = self._load_approvals().get(approval_id)
            if req is None:
                return

            print(
                f"APPROVAL REQUIRED (ADMIN_LEVEL_4): {req.tax_type} {req.old_rate:.4f} -> {req.new_rate:.4f} | "
                f"Approve by setting approved=true for id={req.approval_id} in {self._approvals_path}"
            )
            await asyncio.sleep(max(1, int(self.config.approval_nag_interval_seconds)))

    def _is_approved(self, approval_id: str) -> bool:
        req = self._load_approvals().get(approval_id)
        return bool(req and req.approved)

    def _load_state(self) -> None:
        try:
            data = json.loads(self._state_path.read_text(encoding="utf-8"))
        except Exception:
            return

        try:
            gst = float(data.get("current_gst_rate"))
            tds = float(data.get("current_tds_rate"))
        except Exception:
            return

        self.current_gst_rate = gst
        self.current_tds_rate = tds

    def _save_state(self) -> None:
        payload = {
            "current_gst_rate": float(self.current_gst_rate),
            "current_tds_rate": float(self.current_tds_rate),
            "updated_at": time.time(),
        }
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        self._state_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _load_approvals(self) -> Dict[str, ApprovalRequest]:
        try:
            raw = json.loads(self._approvals_path.read_text(encoding="utf-8"))
        except Exception:
            return {}

        if not isinstance(raw, dict):
            return {}

        out: Dict[str, ApprovalRequest] = {}
        for k, v in raw.items():
            if not isinstance(v, dict):
                continue
            try:
                out[str(k)] = ApprovalRequest(
                    approval_id=str(v.get("approval_id") or k),
                    tax_type=str(v.get("tax_type") or ""),
                    old_rate=float(v.get("old_rate") or 0.0),
                    new_rate=float(v.get("new_rate") or 0.0),
                    detected_at=float(v.get("detected_at") or 0.0),
                    approved=bool(v.get("approved") or False),
                )
            except Exception:
                continue

        return out

    def _save_approvals(self, approvals: Dict[str, ApprovalRequest]) -> None:
        payload: Dict[str, Any] = {}
        for k, req in approvals.items():
            payload[str(k)] = {
                "approval_id": req.approval_id,
                "tax_type": req.tax_type,
                "old_rate": req.old_rate,
                "new_rate": req.new_rate,
                "detected_at": req.detected_at,
                "approved": req.approved,
            }

        self._approvals_path.parent.mkdir(parents=True, exist_ok=True)
        self._approvals_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
