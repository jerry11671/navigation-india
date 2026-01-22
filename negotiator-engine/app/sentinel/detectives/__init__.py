from __future__ import annotations

from typing import Any, Dict, List

from app.sentinel.detectives.collusion import detect_collusion
from app.sentinel.detectives.dividend_farming import detect_dividend_farming
from app.sentinel.detectives.speed_force import detect_speed_force


def run_all_detectives(*, user_id: str, event: Dict[str, Any], history: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []

    findings.extend(detect_collusion(user_id=user_id, event=event, history=history))
    findings.extend(detect_speed_force(user_id=user_id, event=event, history=history))
    findings.extend(detect_dividend_farming(user_id=user_id, event=event, history=history))

    return findings
