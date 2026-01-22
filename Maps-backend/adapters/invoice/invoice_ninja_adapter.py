"""
Invoice Ninja Adapter - Self-hosted invoicing service.

Invoice Ninja provides open-source invoicing with self-hosted deployment.
"""

import httpx
from typing import Dict, List, Any, Optional
from domain.interfaces import IInvoiceService


class InvoiceNinjaAdapter(IInvoiceService):
    """
    Invoice Ninja adapter for invoice management.
    
    Self-hosted Invoice Ninja instance.
    """
    
    def __init__(self, api_url: str, api_token: str):
        """
        Initialize Invoice Ninja adapter.
        
        Args:
            api_url: Invoice Ninja API URL (e.g., "http://invoice-ninja:80/api/v1")
            api_token: API token for authentication
        """
        self.api_url = api_url.rstrip("/")
        self.api_token = api_token
        self.client = httpx.AsyncClient(
            timeout=10.0,
            headers={
                "X-API-TOKEN": api_token,
                "Content-Type": "application/json"
            }
        )
    
    async def create_invoice(
        self,
        customer_id: str,
        items: List[Dict[str, Any]],
        amount: float,
        currency: str = "INR"
    ) -> Dict[str, Any]:
        """
        Create invoice in Invoice Ninja.
        
        Args:
            customer_id: Customer ID
            items: Invoice line items
            amount: Total amount
            currency: Currency code (default: INR)
            
        Returns:
            Invoice data
        """
        try:
            invoice_data = {
                "client_id": customer_id,
                "line_items": items,
                "amount": amount,
                "currency_id": currency,
                "status_id": "1",  # Draft
                "is_amount_discount": False
            }
            
            response = await self.client.post(
                f"{self.api_url}/invoices",
                json=invoice_data
            )
            response.raise_for_status()
            
            result = response.json()
            return {
                "invoice_id": result.get("data", {}).get("id"),
                "invoice_number": result.get("data", {}).get("number"),
                "amount": amount,
                "currency": currency,
                "status": "created",
                "provider": "Invoice Ninja"
            }
            
        except Exception as e:
            raise ConnectionError(f"Invoice Ninja API error: {e}")
    
    async def get_invoice(self, invoice_id: str) -> Optional[Dict[str, Any]]:
        """
        Get invoice by ID.
        
        Args:
            invoice_id: Invoice ID
            
        Returns:
            Invoice data or None if not found
        """
        try:
            response = await self.client.get(f"{self.api_url}/invoices/{invoice_id}")
            
            if response.status_code == 404:
                return None
            
            response.raise_for_status()
            return response.json().get("data")
            
        except Exception:
            return None
    
    def ping(self) -> bool:
        """
        Check if Invoice Ninja is available.
        
        Returns:
            True if available, False otherwise
        """
        try:
            import asyncio
            response = asyncio.run(self.client.get(f"{self.api_url}/ping"))
            return response.status_code == 200
        except:
            return False

