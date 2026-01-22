"""
Batch Invoice Writer for Treasurer Agent.

Batches invoice writes every 500ms or 100 records to reduce I/O pressure.
"""

import asyncio
from typing import List, Dict, Any
from datetime import datetime

from shared.batch_processor import BatchProcessor
from shared.logger import logger


class InvoiceBatchWriter:
    """
    Batch writer for invoices.
    
    Batches invoice writes to reduce I/O during peak traffic (100k+ users).
    """
    
    def __init__(self, invoice_service, repo, logger_instance):
        """
        Initialize invoice batch writer.
        
        Args:
            invoice_service: Invoice service adapter
            repo: Repository adapter
            logger_instance: Logger instance
        """
        self.invoice_service = invoice_service
        self.repo = repo
        self.logger = logger_instance
        
        # Create batch processor
        self.batch_processor = BatchProcessor(
            batch_size=100,
            batch_interval_ms=500.0,
            write_function=self._write_invoices_batch,
            logger_instance=logger_instance
        )
    
    async def add_invoice(self, invoice_data: Dict[str, Any]) -> None:
        """
        Add invoice to batch queue.
        
        Args:
            invoice_data: Invoice data to write
        """
        await self.batch_processor.add_item(invoice_data)
    
    async def _write_invoices_batch(self, invoices: List[Dict[str, Any]]) -> None:
        """
        Write batch of invoices.
        
        Args:
            invoices: List of invoice data
        """
        self.logger.info(f"Writing batch of {len(invoices)} invoices")
        
        for invoice_data in invoices:
            try:
                # Create invoice via service
                await self.invoice_service.create_invoice(
                    customer_id=invoice_data.get("customer_id", ""),
                    items=invoice_data.get("items", []),
                    amount=invoice_data.get("amount", 0),
                    currency=invoice_data.get("currency", "INR")
                )
                
                # Store invoice reference in repository
                invoice_id = invoice_data.get("invoice_id")
                if invoice_id:
                    self.repo.set_key(
                        f"invoice:{invoice_id}",
                        {
                            "created_at": datetime.utcnow().isoformat(),
                            "status": "created"
                        },
                        ttl=86400 * 365  # Keep for 1 year
                    )
                
            except Exception as e:
                self.logger.error(f"Failed to write invoice in batch: {e}")
                # Move to retry queue
                self.repo.queue_push("failed_invoices", invoice_data)
    
    def start(self):
        """Start batch processing."""
        self.batch_processor.start()
    
    async def stop(self):
        """Stop batch processing and flush remaining."""
        await self.batch_processor.stop()

