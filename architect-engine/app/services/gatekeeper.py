from __future__ import annotations

import secrets
import smtplib
import time
from email.mime.text import MIMEText
from typing import Optional

import redis

from app.core.config import AppConfig


class Gatekeeper:
    """
    OTP-based verification for constitution edits.
    Stores challenges in Redis with 5-minute TTL.
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        self._redis_client: Optional[redis.Redis] = None

    def _get_redis(self) -> redis.Redis:
        if self._redis_client is None:
            if not self.config.redis_url:
                raise RuntimeError("REDIS_URL not configured")
            self._redis_client = redis.from_url(
                self.config.redis_url, decode_responses=True
            )
        return self._redis_client

    def request_challenge(self, *, admin_id: str, target_path: str) -> str:
        """
        Generate a cryptographically secure OTP, store it in Redis with 5-min TTL,
        and send it to the admin's email. Returns challenge_id.
        """
        otp = secrets.token_urlsafe(32)
        challenge_id = f"gatekeeper:challenge:{admin_id}:{int(time.time())}"

        r = self._get_redis()
        r.setex(
            challenge_id,
            300,
            otp,
        )

        self._send_otp_email(admin_id=admin_id, otp=otp, target_path=target_path)
        return challenge_id

    def verify_challenge(self, *, challenge_id: str, otp: str) -> bool:
        """
        Verify the OTP against the stored challenge. Returns True if valid.
        Deletes the challenge after verification (single-use).
        """
        r = self._get_redis()
        stored_otp = r.get(challenge_id)
        if stored_otp is None:
            return False

        r.delete(challenge_id)
        return secrets.compare_digest(stored_otp, otp)

    def _send_otp_email(self, *, admin_id: str, otp: str, target_path: str) -> None:
        """
        Send OTP via SMTP. If email is not configured, print to console (dev mode).
        """
        if not self.config.admin_email or not self.config.email_smtp_host:
            print(f"⚠️ EMAIL NOT CONFIGURED. OTP for {admin_id}: {otp}")
            print(f"   Target: {target_path}")
            return

        subject = "🔐 Constitution Edit Verification Code"
        body = f"""
ADMIN LEVEL 4 VERIFICATION REQUIRED

Admin ID: {admin_id}
Target: {target_path}

Your one-time verification code is:

{otp}

This code expires in 5 minutes.

If you did not request this, contact security immediately.

---
Navigate Architect Security System
"""

        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = self.config.email_from or "architect@navigate.local"
        msg["To"] = self.config.admin_email

        try:
            with smtplib.SMTP(
                self.config.email_smtp_host, self.config.email_smtp_port
            ) as server:
                server.starttls()
                if self.config.email_smtp_user and self.config.email_smtp_password:
                    server.login(
                        self.config.email_smtp_user, self.config.email_smtp_password
                    )
                server.send_message(msg)
            print(f"✅ OTP sent to {self.config.admin_email}")
        except Exception as e:
            print(f"❌ Failed to send OTP email: {e}")
            print(f"   Fallback OTP for {admin_id}: {otp}")
