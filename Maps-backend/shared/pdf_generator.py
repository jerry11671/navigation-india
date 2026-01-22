"""
PDF Generator for Financial Silos.

Generates separate PDFs for Rider, Driver, and Master Vault views.
"""

from typing import Dict, Any, Optional
from datetime import datetime
import io

from domain.financial_entities import (
    RiderFinancialSilo, DriverFinancialSilo, MasterVaultRecord
)
from shared.logger import logger


class PDFGenerator:
    """PDF generator for financial documents."""
    
    def __init__(self):
        """Initialize PDF generator."""
        try:
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.lib.units import inch
            from reportlab.pdfgen import canvas
            from reportlab.lib import colors
            self.reportlab_available = True
            self.canvas = canvas
            self.colors = colors
            self.pagesizes = {"letter": letter, "A4": A4}
            self.units = {"inch": inch}
        except ImportError:
            self.reportlab_available = False
            logger.warning("reportlab not available, PDF generation disabled")
    
    def generate_rider_pdf(
        self,
        rider_silo: RiderFinancialSilo,
        ride_details: Dict[str, Any]
    ) -> bytes:
        """
        Generate Rider PDF - Only 'Rider Pay' items + Safety Fee.
        
        Args:
            rider_silo: Rider financial silo
            ride_details: Additional ride details
            
        Returns:
            PDF bytes
        """
        if not self.reportlab_available:
            return self._generate_text_receipt(rider_silo, "RIDER")
        
        buffer = io.BytesIO()
        c = self.canvas.Canvas(buffer, pagesize=self.pagesizes["A4"])
        
        # Header
        c.setFont("Helvetica-Bold", 16)
        c.drawString(100, 750, "Navigate - Ride Receipt")
        c.drawString(100, 730, f"Ride ID: {rider_silo.ride_uuid}")
        c.drawString(100, 710, f"Date: {rider_silo.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Rider Payment Details
        y = 650
        c.setFont("Helvetica-Bold", 12)
        c.drawString(100, y, "Payment Details")
        
        y -= 30
        c.setFont("Helvetica", 10)
        c.drawString(100, y, f"Total Fare: ₹{rider_silo.total_fare:.2f}")
        
        y -= 20
        c.drawString(100, y, f"Safety Fee: ₹{rider_silo.safety_fee:.2f}")
        
        y -= 20
        c.drawString(100, y, f"GST (18%): ₹{rider_silo.gst:.2f}")
        
        y -= 30
        c.setFont("Helvetica-Bold", 12)
        c.drawString(100, y, f"Total Paid: ₹{rider_silo.total_paid:.2f}")
        
        # Footer
        c.setFont("Helvetica", 8)
        c.drawString(100, 50, "This receipt shows only your payment details.")
        c.drawString(100, 35, "Navigate - Your Trusted Ride Partner")
        
        c.save()
        buffer.seek(0)
        return buffer.getvalue()
    
    def generate_driver_pdf(
        self,
        driver_silo: DriverFinancialSilo,
        ride_details: Dict[str, Any]
    ) -> bytes:
        """
        Generate Driver PDF - Only 'Net Earnings'.
        
        Args:
            driver_silo: Driver financial silo
            ride_details: Additional ride details
            
        Returns:
            PDF bytes
        """
        if not self.reportlab_available:
            return self._generate_text_receipt(driver_silo, "DRIVER")
        
        buffer = io.BytesIO()
        c = self.canvas.Canvas(buffer, pagesize=self.pagesizes["A4"])
        
        # Header
        c.setFont("Helvetica-Bold", 16)
        c.drawString(100, 750, "Navigate - Earnings Statement")
        c.drawString(100, 730, f"Ride ID: {driver_silo.ride_uuid}")
        c.drawString(100, 710, f"Date: {driver_silo.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Driver Earnings
        y = 650
        c.setFont("Helvetica-Bold", 12)
        c.drawString(100, y, "Your Earnings")
        
        y -= 30
        c.setFont("Helvetica", 10)
        c.drawString(100, y, f"Net Earnings: ₹{driver_silo.your_earnings:.2f}")
        
        if driver_silo.adjustment_label:
            y -= 20
            c.drawString(100, y, f"Adjustment: {driver_silo.adjustment_label}")
        
        if driver_silo.incentive_message:
            y -= 30
            c.setFont("Helvetica-Bold", 10)
            c.setFillColor(self.colors.green)
            c.drawString(100, y, driver_silo.incentive_message)
            c.setFillColor(self.colors.black)
        
        # Footer
        c.setFont("Helvetica", 8)
        c.drawString(100, 50, "This statement shows only your earnings.")
        c.drawString(100, 35, "Navigate - Your Trusted Partner")
        
        c.save()
        buffer.seek(0)
        return buffer.getvalue()
    
    def generate_master_pdf(
        self,
        master_vault: MasterVaultRecord,
        ride_details: Dict[str, Any]
    ) -> bytes:
        """
        Generate Master PDF - Full reconciliation showing margin gap.
        
        INTERNAL USE ONLY - Navigate Audit Vault
        
        Args:
            master_vault: Master vault record
            ride_details: Additional ride details
            
        Returns:
            PDF bytes
        """
        if not self.reportlab_available:
            return self._generate_text_receipt(master_vault, "MASTER")
        
        buffer = io.BytesIO()
        c = self.canvas.Canvas(buffer, pagesize=self.pagesizes["A4"])
        
        # Header
        c.setFont("Helvetica-Bold", 16)
        c.setFillColor(self.colors.red)
        c.drawString(100, 750, "NAVIGATE INTERNAL AUDIT - MASTER VAULT")
        c.setFillColor(self.colors.black)
        c.drawString(100, 730, f"Ride ID: {master_vault.ride_uuid}")
        c.drawString(100, 710, f"Date: {master_vault.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
        c.drawString(100, 690, f"Audit Signature: {master_vault.audit_signature}")
        
        # Rider Payment (Full)
        y = 650
        c.setFont("Helvetica-Bold", 12)
        c.drawString(100, y, "Rider Payment (All Inclusive)")
        
        y -= 30
        c.setFont("Helvetica", 10)
        c.drawString(100, y, f"Base Fare: ₹{master_vault.base_fare:.2f}")
        y -= 20
        c.drawString(100, y, f"Surge ({master_vault.surge_multiplier}x): ₹{master_vault.surge_amount:.2f}")
        y -= 20
        c.drawString(100, y, f"Safety Fee: ₹{master_vault.safety_fee:.2f}")
        y -= 20
        c.drawString(100, y, f"GST (18%): ₹{master_vault.gst:.2f}")
        y -= 20
        c.setFont("Helvetica-Bold", 10)
        c.drawString(100, y, f"Total Paid by Rider: ₹{master_vault.rider_total_paid:.2f}")
        
        # Driver Earnings (Full)
        y -= 40
        c.setFont("Helvetica-Bold", 12)
        c.drawString(100, y, "Driver Earnings (Net)")
        
        y -= 30
        c.setFont("Helvetica", 10)
        c.drawString(100, y, f"Gross Earnings: ₹{master_vault.driver_gross_earnings:.2f}")
        y -= 20
        c.drawString(100, y, f"Commission ({master_vault.commission_percentage}%): -₹{master_vault.commission_deduction:.2f}")
        y -= 20
        c.setFont("Helvetica-Bold", 10)
        c.drawString(100, y, f"Net Earnings: ₹{master_vault.driver_net_earnings:.2f}")
        
        # Navigate Revenue (Margin)
        y -= 40
        c.setFont("Helvetica-Bold", 12)
        c.setFillColor(self.colors.blue)
        c.drawString(100, y, "Navigate Revenue (Margin)")
        c.setFillColor(self.colors.black)
        
        y -= 30
        c.setFont("Helvetica", 10)
        c.drawString(100, y, f"Commission: ₹{master_vault.navigate_commission:.2f}")
        y -= 20
        c.drawString(100, y, f"Safety Fee: ₹{master_vault.safety_fee:.2f}")
        y -= 20
        c.setFont("Helvetica-Bold", 10)
        c.drawString(100, y, f"Total Revenue: ₹{master_vault.navigate_total_revenue:.2f}")
        y -= 20
        c.setFont("Helvetica-Bold", 12)
        c.setFillColor(self.colors.red)
        c.drawString(100, y, f"Margin Gap: ₹{master_vault.margin_gap:.2f}")
        c.setFillColor(self.colors.black)
        
        # Compliance Snapshot
        y -= 40
        c.setFont("Helvetica-Bold", 12)
        c.drawString(100, y, "Compliance Snapshot (T-0)")
        
        y -= 30
        c.setFont("Helvetica", 10)
        c.drawString(100, y, f"Vehicle Type: {master_vault.vehicle_type.value}")
        y -= 20
        c.drawString(100, y, f"Insurance Status: {master_vault.insurance_status.value}")
        y -= 20
        c.drawString(100, y, f"Health Insurance: {'Valid' if master_vault.health_insurance_valid else 'Invalid'}")
        y -= 20
        c.drawString(100, y, f"Term Insurance: {'Valid' if master_vault.term_insurance_valid else 'Invalid'}")
        
        # Footer
        c.setFont("Helvetica", 8)
        c.setFillColor(self.colors.red)
        c.drawString(100, 50, "CONFIDENTIAL - INTERNAL AUDIT ONLY")
        c.setFillColor(self.colors.black)
        c.drawString(100, 35, f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
        
        c.save()
        buffer.seek(0)
        return buffer.getvalue()
    
    def _generate_text_receipt(self, silo: Any, view_type: str) -> bytes:
        """Generate text-based receipt if PDF library not available."""
        receipt = f"""
========================================
Navigate - {view_type} Receipt
========================================
Ride ID: {silo.ride_uuid}
Date: {silo.created_at.strftime('%Y-%m-%d %H:%M:%S')}

"""
        
        if view_type == "RIDER":
            receipt += f"""
Payment Details:
  Total Fare: ₹{silo.total_fare:.2f}
  Safety Fee: ₹{silo.safety_fee:.2f}
  GST (18%): ₹{silo.gst:.2f}
  -------------------------
  Total Paid: ₹{silo.total_paid:.2f}
"""
        elif view_type == "DRIVER":
            receipt += f"""
Your Earnings:
  Net Earnings: ₹{silo.your_earnings:.2f}
"""
            if silo.incentive_message:
                receipt += f"\n  {silo.incentive_message}\n"
        elif view_type == "MASTER":
            receipt += f"""
Rider Payment (All Inclusive):
  Base Fare: ₹{silo.base_fare:.2f}
  Surge ({silo.surge_multiplier}x): ₹{silo.surge_amount:.2f}
  Safety Fee: ₹{silo.safety_fee:.2f}
  GST (18%): ₹{silo.gst:.2f}
  -------------------------
  Total Paid: ₹{silo.rider_total_paid:.2f}

Driver Earnings (Net):
  Gross Earnings: ₹{silo.driver_gross_earnings:.2f}
  Commission ({silo.commission_percentage}%): -₹{silo.commission_deduction:.2f}
  -------------------------
  Net Earnings: ₹{silo.driver_net_earnings:.2f}

Navigate Revenue (Margin):
  Commission: ₹{silo.navigate_commission:.2f}
  Safety Fee: ₹{silo.safety_fee:.2f}
  -------------------------
  Total Revenue: ₹{silo.navigate_total_revenue:.2f}
  Margin Gap: ₹{silo.margin_gap:.2f}

Compliance Snapshot:
  Vehicle Type: {silo.vehicle_type.value}
  Insurance Status: {silo.insurance_status.value}
  Health Insurance: {'Valid' if silo.health_insurance_valid else 'Invalid'}
  Term Insurance: {'Valid' if silo.term_insurance_valid else 'Invalid'}
"""
        
        receipt += """
========================================
Navigate - Your Trusted Partner
========================================
"""
        
        return receipt.encode('utf-8')

