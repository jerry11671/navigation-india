"""
Stripe Payment Adapter - Implements IPaymentProcessor using Stripe SDK.
"""

import os
from typing import Dict, Any, List

try:
    import stripe
except ImportError:  # pragma: no cover
    stripe = None

from domain.interfaces import IPaymentProcessor
from shared.logger import logger


class StripeAdapter(IPaymentProcessor):
    """Stripe implementation of IPaymentProcessor."""
    
    def __init__(self, service_name: str = "unknown"):
        """
        Initialize Stripe adapter.
        
        Args:
            service_name: Name of the service using this adapter
        """
        if stripe is None:
            raise ImportError("Stripe SDK missing. Install 'stripe' to use StripeAdapter.")
        self.service_name = service_name
        self.api_key = os.getenv("STRIPE_SECRET_KEY", "")
        self.webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET", "")
        self._initialize()
        logger.info(f"Initialized [StripeAdapter] for [{service_name}]")
    
    def _initialize(self):
        """Initialize Stripe client."""
        if not self.api_key:
            logger.warning("Stripe API key not configured")
            return
        
        stripe.api_key = self.api_key
        logger.info("Stripe client initialized")
    
    def create_payment_link(
        self,
        amount: float,
        currency: str,
        customer_info: Dict[str, Any],
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create a payment link."""
        try:
            # Create payment intent
            payment_intent = stripe.PaymentIntent.create(
                amount=int(amount * 100),  # Convert to cents
                currency=currency.lower(),
                metadata=metadata
            )
            
            return {
                "order_id": payment_intent.id,
                "payment_link_id": payment_intent.id,
                "payment_link_url": f"https://pay.stripe.com/{payment_intent.id}",
                "amount": amount,
                "status": payment_intent.status
            }
        except Exception as e:
            logger.error(f"Stripe error creating payment link: {e}")
            raise
    
    def void_order(self, order_id: str) -> Dict[str, Any]:
        """Void/cancel an order (cancel payment intent)."""
        try:
            payment_intent = stripe.PaymentIntent.cancel(order_id)
            
            return {
                "order_id": order_id,
                "status": payment_intent.status,
                "voided": payment_intent.status == "canceled"
            }
        except stripe.error.InvalidRequestError as e:
            if "No such payment_intent" in str(e):
                return {
                    "order_id": order_id,
                    "status": "not_found",
                    "voided": True
                }
            raise
        except Exception as e:
            logger.error(f"Stripe error voiding order: {e}")
            raise
    
    def create_route_transfer(
        self,
        payment_id: str,
        transfers: List[Dict[str, Any]],
        idempotency_key: str
    ) -> Dict[str, Any]:
        """Create route transfer for split payments (using Stripe Connect)."""
        try:
            # Create transfers using Stripe Connect
            transfer_results = []
            for transfer in transfers:
                stripe_transfer = stripe.Transfer.create(
                    amount=int(transfer["amount"]),
                    currency=transfer.get("currency", "inr"),
                    destination=transfer["account"],
                    metadata={
                        "payment_id": payment_id,
                        "idempotency_key": idempotency_key
                    }
                )
                transfer_results.append(stripe_transfer)
            
            return {
                "payment_id": payment_id,
                "transfers": transfer_results,
                "idempotency_key": idempotency_key,
                "status": "processed"
            }
        except Exception as e:
            logger.error(f"Stripe error creating route transfer: {e}")
            raise
    
    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        """Verify webhook signature."""
        if not self.webhook_secret:
            logger.warning("Stripe webhook secret not configured")
            return False
        
        try:
            event = stripe.Webhook.construct_event(
                payload,
                signature,
                self.webhook_secret
            )
            return event is not None
        except ValueError as e:
            logger.error(f"Invalid payload: {e}")
            return False
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Invalid signature: {e}")
            return False

