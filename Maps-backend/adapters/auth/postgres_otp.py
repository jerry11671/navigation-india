"""
PostgreSQL OTP Service.

Self-hosted OTP verification using PostgreSQL.
"""

import asyncio
import random
import asyncpg
from typing import Optional
from datetime import datetime, timedelta
from domain.interfaces import IOTPService


class PostgresOTPService(IOTPService):
    """
    PostgreSQL-based OTP service.
    
    Stores OTP codes in PostgreSQL with expiry.
    """
    
    def __init__(self, database_url: str):
        """
        Initialize PostgreSQL OTP service.
        
        Args:
            database_url: PostgreSQL connection URL
        """
        self.database_url = database_url
        self.pool: Optional[asyncpg.Pool] = None
    
    async def _get_pool(self) -> asyncpg.Pool:
        """Get or create connection pool."""
        if self.pool is None:
            self.pool = await asyncpg.create_pool(self.database_url)
        return self.pool
    
    def send_otp(self, phone: str) -> str:
        """
        Send OTP and return code (for testing).
        
        In production, this would send SMS via Twilio/AWS SNS.
        
        Args:
            phone: Phone number
            
        Returns:
            OTP code (for testing)
        """
        code = f"{random.randint(100000, 999999)}"
        
        # Store in database
        asyncio.run(self._store_otp(phone, code))
        
        # In production: Send SMS via Twilio/AWS SNS
        # For now, return code for testing
        return code
    
    async def _store_otp(self, phone: str, code: str):
        """Store OTP in database."""
        pool = await self._get_pool()
        expires_at = datetime.utcnow() + timedelta(minutes=5)
        
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO otp_codes (phone, code, expires_at, created_at)
                VALUES ($1, $2, $3, $4)
                ON CONFLICT (phone) DO UPDATE SET
                    code = EXCLUDED.code,
                    expires_at = EXCLUDED.expires_at,
                    created_at = EXCLUDED.created_at
                """,
                phone, code, expires_at, datetime.utcnow()
            )
    
    def verify_otp(self, phone: str, code: str) -> bool:
        """
        Verify OTP code.
        
        Args:
            phone: Phone number
            code: OTP code
            
        Returns:
            True if valid, False otherwise
        """
        return asyncio.run(self._verify_otp_async(phone, code))
    
    async def _verify_otp_async(self, phone: str, code: str) -> bool:
        """Verify OTP asynchronously."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT code FROM otp_codes
                WHERE phone = $1 AND expires_at > NOW() AND verified = false
                ORDER BY created_at DESC LIMIT 1
                """,
                phone
            )
            
            if row and row["code"] == code:
                # Mark as verified
                await conn.execute(
                    "UPDATE otp_codes SET verified = true WHERE phone = $1",
                    phone
                )
                return True
            
            return False

