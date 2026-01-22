from __future__ import annotations

from pathlib import Path
import time
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel

from app.brain.evaluator import Evaluator
from app.brain.founder_persona import FounderPersona
from app.core.config import AppConfig
from app.core.succession import ReignStatus, check_reign_status
from app.core.succession import _replace_last_sign_of_life_ms
from app.core.lawyer import ConstitutionKeeper
from app.services.forge import Forge
from app.services.gatekeeper import Gatekeeper

router = APIRouter(prefix="/v1/god", tags=["god_mode"])


class AdminContext(BaseModel):
    admin_id: str


def _allowed_keys(config: AppConfig) -> List[str]:
    keys: List[str] = []
    if config.architect_admin4_key:
        keys.append(config.architect_admin4_key)

    for token in (config.architect_admin4_credentials or "").split(","):
        t = token.strip()
        if t:
            keys.append(t)

    return keys


def _workspace_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _enforce_within_workspace(module_path: str) -> Path:
    p = Path(module_path)
    if not p.is_absolute():
        p = _workspace_root() / p

    resolved = p.resolve()
    try:
        resolved.relative_to(_workspace_root())
    except Exception as e:
        raise HTTPException(status_code=400, detail="module_path outside workspace") from e

    return resolved


def require_admin4(
    x_architect_key: str = Header("", alias="X-Architect-Key"),
    x_architect_admin_id: str = Header("", alias="X-Architect-Admin-Id"),
) -> AdminContext:
    config = AppConfig.from_env()

    allowed = _allowed_keys(config)
    if not allowed:
        raise HTTPException(status_code=503, detail="Architect auth not configured")
    if x_architect_key not in allowed:
        raise HTTPException(status_code=401, detail="Invalid Architect key")

    lawyer = ConstitutionKeeper()
    if not lawyer.is_dynasty_member(x_architect_admin_id):
        raise HTTPException(status_code=403, detail="Not a dynasty member")

    return AdminContext(admin_id=x_architect_admin_id)


class GodCommandRequest(BaseModel):
    module_path: str
    new_code: str


@router.post("/command")
def god_command(
    payload: GodCommandRequest,
    ctx: AdminContext = Depends(require_admin4),
    x_otp: str = Header("", alias="X-OTP"),
    x_challenge_id: str = Header("", alias="X-Challenge-Id"),
) -> Dict[str, Any]:
    target = _enforce_within_workspace(payload.module_path)

    lawyer = ConstitutionKeeper()
    is_constitution = False
    try:
        is_constitution = target.resolve() == lawyer.constitution_path.resolve()
    except Exception:
        is_constitution = target.absolute() == lawyer.constitution_path.absolute()

    if is_constitution:
        if not x_otp or not x_challenge_id:
            gatekeeper = Gatekeeper()
            challenge_id = gatekeeper.request_challenge(
                admin_id=ctx.admin_id, target_path=str(target)
            )
            return {
                "ok": False,
                "status": "challenge_required",
                "challenge_id": challenge_id,
                "message": "Constitution edit requires OTP verification. Check your email.",
            }

        gatekeeper = Gatekeeper()
        if not gatekeeper.verify_challenge(challenge_id=x_challenge_id, otp=x_otp):
            raise HTTPException(status_code=403, detail="Invalid or expired OTP")

    forge = Forge()
    ok = forge.deploy_supreme_code(str(target), payload.new_code)
    if not ok:
        raise HTTPException(status_code=400, detail="Deploy failed")

    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "module_path": str(target),
    }


class GodSuggestionRequest(BaseModel):
    module_path: Optional[str] = None
    suggestion: str
    candidate_code: Optional[str] = None
    baseline_metrics: Optional[Dict[str, Any]] = None


class GodInteractRequest(BaseModel):
    message: str
    context: str = "admin"
    mood: str = "NEUTRAL"


@router.post("/suggestion")
async def god_suggestion(
    payload: GodSuggestionRequest,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    module_path = payload.module_path or AppConfig.from_env().suggestion_patch_target
    target = _enforce_within_workspace(module_path)

    evaluator = Evaluator()
    return await evaluator.evaluate_and_maybe_deploy(
        admin_id=ctx.admin_id,
        module_path=str(target),
        suggestion=payload.suggestion,
        candidate_code=payload.candidate_code,
        baseline_metrics=payload.baseline_metrics,
    )


@router.post("/interact")
async def god_interact(
    payload: GodInteractRequest,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Interact with the Architect as a close friend and co-founder.
    
    Returns conversational text, not JSON dumps.
    """
    persona = FounderPersona()
    
    # Parse the user's message and generate appropriate response data
    # This is a simplified version - in production, you'd have more sophisticated parsing
    raw_data = {
        "type": "general_query",
        "summary": payload.message,
        "admin_id": ctx.admin_id,
    }
    
    # Get conversational response
    response_text = await persona.speak(
        raw_data=raw_data,
        admin_mood=payload.mood,
        context=payload.context,
    )
    
    # Format for chat interface
    chat_message = persona.format_for_chat(message=response_text)
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "message": response_text,
        "chat_format": chat_message,
    }


