"""
Zoho Books Adapter (renamed from zoho_adapter.py).

Proprietary Zoho Books implementation (kept for backward compatibility).
"""

import httpx
from typing import Dict, List, Any, Optional
from domain.interfaces import IInvoiceService


class ZohoBooksAdapter(IInvoiceService):
    """
    Zoho Books adapter for invoice management.
    
    Proprietary Zoho Books service.
    """
    
    def __init__(
        self,
        org_id: str,
        client_id: str,
        client_secret: str,
        refresh_token: str
    ):
        """
        Initialize Zoho Books adapter.
        
        Args:
            org_id: Zoho organization ID
            client_id: OAuth client ID
            client_secret: OAuth client secret
            refresh_token: OAuth refresh token
        """
        self.org_id = org_id
        self.client_id = client_id
        self.client_secret = client_secret
        self.refresh_token = refresh_token
        self.access_token: Optional[str] = None
        self.client = httpx.AsyncClient(timeout=10.0)
    
    async def _get_access_token(self) -> str:
        """Get or refresh access token."""
        if self.access_token:
            return self.access_token
        
        response = await self.client.post(
            "https://accounts.zoho.com/oauth/v2/token",
            data={
                "refresh_token": self.refresh_token,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "grant_type": "refresh_token"
            }
        )
        response.raise_for_status()
        
        token_data = response.json()
        self.access_token = token_data["access_token"]
        return self.access_token
    
    async def create_invoice(
        self,
        customer_id: str,
        items: List[Dict[str, Any]],
        amount: float,
        currency: str = "INR"
    ) -> Dict[str, Any]:
        """Create invoice in Zoho Books."""
        token = await self._get_access_token()
        
        invoice_data = {
            "customer_id": customer_id,
            "line_items": items,
            "currency_code": currency
        }
        
        response = await self.client.post(
            f"https://books.zoho.com/api/v3/invoices",
            headers={
                "Authorization": f"Zoho-oauthtoken {token}",
                "X-com-zoho-books-organizationid": self.org_id
            },
            json=invoice_data
        )
        response.raise_for_status()
        
        result = response.json()
        return {
            "invoice_id": result.get("invoice", {}).get("invoice_id"),
            "invoice_number": result.get("invoice", {}).get("invoice_number"),
            "amount": amount,
            "currency": currency,
            "status": "created",
            "provider": "Zoho Books"
        }
    
    async def get_invoice(self, invoice_id: str) -> Optional[Dict[str, Any]]:
        """Get invoice by ID."""
        try:
            token = await self._get_access_token()
            
            response = await self.client.get(
                f"https://books.zoho.com/api/v3/invoices/{invoice_id}",
                headers={
                    "Authorization": f"Zoho-oauthtoken {token}",
                    "X-com-zoho-books-organizationid": self.org_id
                }
            )
            
            if response.status_code == 404:
                return None
            
            response.raise_for_status()
            return response.json().get("invoice")
            
        except Exception:
            return None
    
    def ping(self) -> bool:
        """Check if Zoho Books is available."""
        try:
            import asyncio
            token = asyncio.run(self._get_access_token())
            return bool(token)
        except:
            return False
