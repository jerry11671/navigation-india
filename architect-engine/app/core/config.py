from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class AppConfig:
    architect_admin4_key: Optional[str]
    architect_admin4_credentials: str
    architect_duress_token: Optional[str]
    suggestion_patch_target: str

    codex_api_url: Optional[str]
    codex_api_token: Optional[str]

    zoho_tax_api: str
    zoho_oauth_token: Optional[str]

    tax_poll_interval_seconds: int
    approval_nag_interval_seconds: int

    redis_url: Optional[str]

    email_from: Optional[str]
    email_smtp_host: Optional[str]
    email_smtp_port: int
    email_smtp_user: Optional[str]
    email_smtp_password: Optional[str]
    admin_email: Optional[str]

    # LLM Inference (Model-agnostic)
    llm_api_key: Optional[str]
    llm_base_url: str
    llm_model: str
    llm_provider: str

    @staticmethod
    def from_env() -> "AppConfig":
        return AppConfig(
            architect_admin4_key=(os.getenv("ARCHITECT_ADMIN4_KEY", "").strip() or None),
            architect_admin4_credentials=os.getenv(
                "ARCHITECT_ADMIN4_CREDENTIALS", ""
            ).strip(),
            architect_duress_token=(
                os.getenv("ARCHITECT_DURESS_TOKEN", "").strip() or None
            ),
            suggestion_patch_target=os.getenv(
                "SUGGESTION_PATCH_TARGET",
                "architect-engine/app/services/suggestions_applied.py",
            ).strip(),
            codex_api_url=(os.getenv("CODEX_API_URL", "").strip() or None),
            codex_api_token=(os.getenv("CODEX_API_TOKEN", "").strip() or None),
            zoho_tax_api=os.getenv("ZOHO_TAX_API", "").strip(),
            zoho_oauth_token=(os.getenv("ZOHO_OAUTH_TOKEN", "").strip() or None),
            tax_poll_interval_seconds=int(os.getenv("TAX_POLL_INTERVAL_SECONDS", "86400")),
            approval_nag_interval_seconds=int(
                os.getenv("APPROVAL_NAG_INTERVAL_SECONDS", "60")
            ),
            redis_url=(os.getenv("REDIS_URL", "").strip() or None),
            email_from=(os.getenv("EMAIL_FROM", "").strip() or None),
            email_smtp_host=(os.getenv("EMAIL_SMTP_HOST", "").strip() or None),
            email_smtp_port=int(os.getenv("EMAIL_SMTP_PORT", "587")),
            email_smtp_user=(os.getenv("EMAIL_SMTP_USER", "").strip() or None),
            email_smtp_password=(os.getenv("EMAIL_SMTP_PASSWORD", "").strip() or None),
            admin_email=(os.getenv("ADMIN_EMAIL", "").strip() or None),
            llm_api_key=(os.getenv("LLM_API_KEY", "").strip() or None),
            llm_base_url=os.getenv("LLM_BASE_URL", "https://api.x.ai/v1").strip(),
            llm_model=os.getenv("LLM_MODEL", "grok-2").strip(),
            llm_provider=os.getenv("LLM_PROVIDER", "xai").strip(),
        )
