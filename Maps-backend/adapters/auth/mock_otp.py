"""
Mock OTP Service for testing.
"""

from typing import Dict
from domain.interfaces import IOTPService


class MockOTPService(IOTPService):
    """In-memory mock OTP service for testing."""
    
    def __init__(self):
        """Initialize mock OTP service."""
        self.otp_store: Dict[str, str] = {}
    
    def send_otp(self, phone: str) -> str:
        """Send OTP (returns code for testing)."""
        import random
        code = f"{random.randint(100000, 999999)}"
        self.otp_store[phone] = code
        return code
    
    def verify_otp(self, phone: str, code: str) -> bool:
        """Verify OTP."""
        return self.otp_store.get(phone) == code

