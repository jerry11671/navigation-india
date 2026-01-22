import logging
import os
from typing import Any, Dict, Optional

import httpx

logger = logging.getLogger("DigiLockerClient")


class DigiLockerClient:
    def __init__(self, *, base_url: Optional[str] = None, timeout_s: float = 10.0):
        self.base_url = (base_url or os.getenv("DIGILOCKER_BASE_URL") or "").strip()
        self.timeout_s = float(timeout_s)

        self.fetch_path = (os.getenv("DIGILOCKER_FETCH_PATH") or "/fetch").strip() or "/fetch"

        self.client_id = (os.getenv("DIGILOCKER_CLIENT_ID") or "").strip()
        self.client_secret = (os.getenv("DIGILOCKER_CLIENT_SECRET") or "").strip()

    async def fetch_documents(self, auth_code: str) -> Dict[str, Any]:
        auth_code = (auth_code or "").strip()
        if not auth_code:
            return {"status": "FAILED", "missing": ["dl", "rc"], "error": "AUTH_CODE_REQUIRED"}

        if not self.base_url:
            return {"status": "FAILED", "missing": ["dl", "rc"], "error": "DIGILOCKER_NOT_CONFIGURED"}

        url = f"{self.base_url.rstrip('/')}{self.fetch_path}"
        headers: Dict[str, str] = {}
        if self.client_id:
            headers["X-Client-Id"] = self.client_id
        if self.client_secret:
            headers["X-Client-Secret"] = self.client_secret

        payload = {"auth_code": auth_code}

        try:
            async with httpx.AsyncClient(timeout=self.timeout_s) as client:
                resp = await client.post(url, json=payload, headers=headers)
        except Exception as exc:
            logger.error(f"digilocker fetch failed: {exc}")
            return {"status": "FAILED", "missing": ["dl", "rc"], "error": "DIGILOCKER_UNAVAILABLE"}

        if resp.status_code != 200:
            return {
                "status": "FAILED",
                "missing": ["dl", "rc"],
                "error": "DIGILOCKER_BAD_RESPONSE",
                "details": {"status_code": resp.status_code},
            }

        try:
            data = resp.json()
        except Exception:
            return {"status": "FAILED", "missing": ["dl", "rc"], "error": "DIGILOCKER_INVALID_JSON"}

        if not isinstance(data, dict):
            return {"status": "FAILED", "missing": ["dl", "rc"], "error": "DIGILOCKER_INVALID_PAYLOAD"}

        documents = data.get("documents")
        if not isinstance(documents, dict):
            documents = {}

        dl = documents.get("dl")
        rc = documents.get("rc")

        missing = []
        if not isinstance(dl, dict) or not dl:
            missing.append("dl")
        if not isinstance(rc, dict) or not rc:
            missing.append("rc")

        if missing:
            return {"status": "FAILED", "missing": missing, "error": "MISSING_DOCS"}

        return {"status": "SUCCESS", "documents": {"dl": dl, "rc": rc}}
