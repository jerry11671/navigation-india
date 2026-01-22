"""
GST-Compliant Invoicing System for India
Includes CGST, SGST, IGST breakdown per regulations
"""
from pydantic import BaseModel
from typing import Optional, Dict
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.lib import colors
import json
import redis
import uuid


class GSTInvoiceData(BaseModel):
    ride_id: str
    invoice_number: str
    invoice_date: str
    customer_id: str
    customer_name: str
    customer_gstin: Optional[str] = None  # For business customers
    driver_id: str
    driver_name: str
    driver_gstin: Optional[str] = None
    
    # Trip details
    pickup_address: str
    dropoff_address: str
    distance_km: float
    duration_minutes: int
    
    # Financial breakdown
    base_fare: float
    distance_charge: float
    time_charge: float
    platform_fee: float
    total_before_tax: float
    
    # GST breakdown
    cgst_rate: float  # 9% for intra-state
    sgst_rate: float  # 9% for intra-state
    igst_rate: float  # 18% for inter-state
    cgst_amount: float
    sgst_amount: float
    igst_amount: float
    total_gst: float
    
    # Final amounts
    total_amount: float
    round_off: float
    invoice_total: float
    
    # Business info
    state: str  # Customer state
    is_interstate: bool
    
    # SAC code (Service Accounting Code)
    sac_code: str = "996411"  # Taxi service SAC code


class GSTInvoiceSystem:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        
        # Platform GST details
        self.company_name = "Navigate Technologies Pvt Ltd"
        self.company_gstin = "29AAACP1234A1Z5"  # Example - replace with actual
        self.company_address = "123 Tech Park, Bangalore, Karnataka - 560001"
        self.company_pan = "AAACP1234A"
        
        # GST rates
        self.gst_rate = 0.18  # 18% GST on ride-hailing services
        self.cgst_rate = 0.09  # 9% CGST (intra-state)
        self.sgst_rate = 0.09  # 9% SGST (intra-state)
        self.igst_rate = 0.18  # 18% IGST (inter-state)
        
        # Invoice counter
        self.invoice_prefix = "NAV/2026-27/"
    
    def _generate_invoice_number(self) -> str:
        """Generate sequential invoice number"""
        counter_key = "invoice_counter:2026-27"
        counter = self.redis.incr(counter_key)
        
        # Format: NAV/2026-27/00001
        return f"{self.invoice_prefix}{counter:05d}"
    
    def _determine_gst_type(self, pickup_state: str, dropoff_state: str) -> tuple:
        """Determine if interstate (IGST) or intra-state (CGST+SGST)"""
        is_interstate = pickup_state.lower() != dropoff_state.lower()
        return is_interstate
    
    def _calculate_gst_breakdown(
        self,
        base_amount: float,
        platform_fee: float,
        is_interstate: bool
    ) -> Dict:
        """Calculate GST components"""
        
        # GST is charged on platform fee only (not on driver earnings)
        taxable_amount = platform_fee
        
        if is_interstate:
            # Inter-state: IGST only
            igst = round(taxable_amount * self.igst_rate, 2)
            return {
                "cgst": 0,
                "sgst": 0,
                "igst": igst,
                "total_gst": igst,
                "is_interstate": True
            }
        else:
            # Intra-state: CGST + SGST
            cgst = round(taxable_amount * self.cgst_rate, 2)
            sgst = round(taxable_amount * self.sgst_rate, 2)
            return {
                "cgst": cgst,
                "sgst": sgst,
                "igst": 0,
                "total_gst": cgst + sgst,
                "is_interstate": False
            }
    
    async def generate_invoice(
        self,
        ride_id: str,
        customer_data: Dict,
        driver_data: Dict,
        ride_details: Dict,
        fare_breakdown: Dict
    ) -> GSTInvoiceData:
        """Generate GST-compliant invoice for a ride"""
        
        # Generate invoice number
        invoice_number = self._generate_invoice_number()
        invoice_date = datetime.utcnow().isoformat()
        
        # Determine GST type
        pickup_state = ride_details.get("pickup_state", "Karnataka")
        dropoff_state = ride_details.get("dropoff_state", "Karnataka")
        is_interstate = self._determine_gst_type(pickup_state, dropoff_state)
        
        # Calculate GST
        base_fare = fare_breakdown["base_fare"]
        distance_charge = fare_breakdown["distance_charge"]
        time_charge = fare_breakdown["time_charge"]
        platform_fee = fare_breakdown["platform_fee"]
        
        total_before_tax = base_fare + distance_charge + time_charge + platform_fee
        
        gst_breakdown = self._calculate_gst_breakdown(
            total_before_tax,
            platform_fee,
            is_interstate
        )
        
        total_amount = total_before_tax + gst_breakdown["total_gst"]
        
        # Round off to nearest rupee
        invoice_total = round(total_amount)
        round_off = invoice_total - total_amount
        
        # Create invoice data
        invoice_data = GSTInvoiceData(
            ride_id=ride_id,
            invoice_number=invoice_number,
            invoice_date=invoice_date,
            customer_id=customer_data["customer_id"],
            customer_name=customer_data["name"],
            customer_gstin=customer_data.get("gstin"),
            driver_id=driver_data["driver_id"],
            driver_name=driver_data["name"],
            driver_gstin=driver_data.get("gstin"),
            pickup_address=ride_details["pickup_address"],
            dropoff_address=ride_details["dropoff_address"],
            distance_km=ride_details["distance_km"],
            duration_minutes=ride_details["duration_minutes"],
            base_fare=base_fare,
            distance_charge=distance_charge,
            time_charge=time_charge,
            platform_fee=platform_fee,
            total_before_tax=total_before_tax,
            cgst_rate=self.cgst_rate * 100,
            sgst_rate=self.sgst_rate * 100,
            igst_rate=self.igst_rate * 100,
            cgst_amount=gst_breakdown["cgst"],
            sgst_amount=gst_breakdown["sgst"],
            igst_amount=gst_breakdown["igst"],
            total_gst=gst_breakdown["total_gst"],
            total_amount=total_amount,
            round_off=round_off,
            invoice_total=invoice_total,
            state=pickup_state,
            is_interstate=is_interstate
        )
        
        # Store invoice
        invoice_key = f"gst_invoice:{ride_id}"
        self.redis.set(invoice_key, invoice_data.json())
        
        # Also store by invoice number
        self.redis.set(f"invoice_number:{invoice_number}", ride_id)
        
        # Add to monthly GST records for reconciliation
        month_key = datetime.utcnow().strftime("%Y-%m")
        self.redis.sadd(f"invoices:month:{month_key}", invoice_number)
        
        return invoice_data
    
    def generate_pdf(self, invoice_data: GSTInvoiceData, output_path: str):
        """Generate PDF invoice"""
        c = canvas.Canvas(output_path, pagesize=A4)
        width, height = A4
        
        # Header
        c.setFont("Helvetica-Bold", 16)
        c.drawString(1*inch, height - 1*inch, "TAX INVOICE")
        
        # Company details
        c.setFont("Helvetica-Bold", 12)
        c.drawString(1*inch, height - 1.5*inch, self.company_name)
        c.setFont("Helvetica", 10)
        c.drawString(1*inch, height - 1.7*inch, self.company_address)
        c.drawString(1*inch, height - 1.9*inch, f"GSTIN: {self.company_gstin}")
        c.drawString(1*inch, height - 2.1*inch, f"PAN: {self.company_pan}")
        
        # Invoice details
        c.drawString(4.5*inch, height - 1.5*inch, f"Invoice No: {invoice_data.invoice_number}")
        c.drawString(4.5*inch, height - 1.7*inch, f"Date: {datetime.fromisoformat(invoice_data.invoice_date).strftime('%d-%b-%Y')}")
        c.drawString(4.5*inch, height - 1.9*inch, f"Ride ID: {invoice_data.ride_id}")
        
        # Customer details
        y = height - 2.8*inch
        c.setFont("Helvetica-Bold", 10)
        c.drawString(1*inch, y, "Bill To:")
        c.setFont("Helvetica", 10)
        c.drawString(1*inch, y - 0.2*inch, invoice_data.customer_name)
        if invoice_data.customer_gstin:
            c.drawString(1*inch, y - 0.4*inch, f"GSTIN: {invoice_data.customer_gstin}")
        
        # Ride details
        y -= 1*inch
        c.setFont("Helvetica-Bold", 10)
        c.drawString(1*inch, y, "Ride Details:")
        c.setFont("Helvetica", 9)
        c.drawString(1*inch, y - 0.2*inch, f"From: {invoice_data.pickup_address}")
        c.drawString(1*inch, y - 0.4*inch, f"To: {invoice_data.dropoff_address}")
        c.drawString(1*inch, y - 0.6*inch, f"Distance: {invoice_data.distance_km} km | Duration: {invoice_data.duration_minutes} mins")
        c.drawString(1*inch, y - 0.8*inch, f"Driver: {invoice_data.driver_name}")
        
        # Fare breakdown table
        y -= 1.5*inch
        c.setFont("Helvetica-Bold", 10)
        c.drawString(1*inch, y, "Particulars")
        c.drawString(4*inch, y, "SAC Code")
        c.drawString(5*inch, y, "Amount (₹)")
        
        c.line(1*inch, y - 0.1*inch, 6.5*inch, y - 0.1*inch)
        
        y -= 0.3*inch
        c.setFont("Helvetica", 9)
        
        # Line items
        items = [
            ("Base Fare", invoice_data.sac_code, f"{invoice_data.base_fare:.2f}"),
            ("Distance Charge", invoice_data.sac_code, f"{invoice_data.distance_charge:.2f}"),
            ("Time Charge", invoice_data.sac_code, f"{invoice_data.time_charge:.2f}"),
            ("Platform Fee", invoice_data.sac_code, f"{invoice_data.platform_fee:.2f}"),
        ]
        
        for item, sac, amount in items:
            c.drawString(1*inch, y, item)
            c.drawString(4*inch, y, sac)
            c.drawRightString(6*inch, y, amount)
            y -= 0.2*inch
        
        c.line(1*inch, y, 6.5*inch, y)
        y -= 0.2*inch
        
        # Subtotal
        c.setFont("Helvetica-Bold", 9)
        c.drawString(4*inch, y, "Subtotal:")
        c.drawRightString(6*inch, y, f"₹{invoice_data.total_before_tax:.2f}")
        y -= 0.3*inch
        
        # GST breakdown
        c.setFont("Helvetica", 9)
        if invoice_data.is_interstate:
            c.drawString(4*inch, y, f"IGST @ {invoice_data.igst_rate}%:")
            c.drawRightString(6*inch, y, f"₹{invoice_data.igst_amount:.2f}")
            y -= 0.2*inch
        else:
            c.drawString(4*inch, y, f"CGST @ {invoice_data.cgst_rate}%:")
            c.drawRightString(6*inch, y, f"₹{invoice_data.cgst_amount:.2f}")
            y -= 0.2*inch
            c.drawString(4*inch, y, f"SGST @ {invoice_data.sgst_rate}%:")
            c.drawRightString(6*inch, y, f"₹{invoice_data.sgst_amount:.2f}")
            y -= 0.2*inch
        
        # Round off
        if abs(invoice_data.round_off) > 0.01:
            c.drawString(4*inch, y, "Round Off:")
            c.drawRightString(6*inch, y, f"₹{invoice_data.round_off:.2f}")
            y -= 0.2*inch
        
        # Total
        c.line(4*inch, y, 6.5*inch, y)
        y -= 0.2*inch
        c.setFont("Helvetica-Bold", 11)
        c.drawString(4*inch, y, "Total Amount:")
        c.drawRightString(6*inch, y, f"₹{invoice_data.invoice_total:.2f}")
        
        # Footer
        c.setFont("Helvetica-Italic", 8)
        c.drawString(1*inch, 1*inch, "This is a computer-generated invoice and does not require a signature.")
        c.drawString(1*inch, 0.8*inch, f"For queries, contact: support@navigate.in | GST on platform fee only")
        
        c.save()
        return output_path
    
    async def get_invoice(self, ride_id: str) -> Optional[GSTInvoiceData]:
        """Retrieve invoice by ride ID"""
        invoice_data = self.redis.get(f"gst_invoice:{ride_id}")
        if invoice_data:
            return GSTInvoiceData.parse_raw(invoice_data)
        return None
    
    async def get_monthly_summary(self, year: int, month: int) -> Dict:
        """Get monthly GST summary for reconciliation"""
        month_key = f"{year}-{month:02d}"
        invoice_numbers = self.redis.smembers(f"invoices:month:{month_key}")
        
        total_sales = 0
        total_cgst = 0
        total_sgst = 0
        total_igst = 0
        interstate_count = 0
        intrastate_count = 0
        
        for invoice_number in invoice_numbers:
            ride_id = self.redis.get(f"invoice_number:{invoice_number}")
            if ride_id:
                invoice = await self.get_invoice(ride_id)
                if invoice:
                    total_sales += invoice.total_before_tax
                    total_cgst += invoice.cgst_amount
                    total_sgst += invoice.sgst_amount
                    total_igst += invoice.igst_amount
                    
                    if invoice.is_interstate:
                        interstate_count += 1
                    else:
                        intrastate_count += 1
        
        return {
            "period": month_key,
            "total_invoices": len(invoice_numbers),
            "interstate_invoices": interstate_count,
            "intrastate_invoices": intrastate_count,
            "total_sales": round(total_sales, 2),
            "cgst_collected": round(total_cgst, 2),
            "sgst_collected": round(total_sgst, 2),
            "igst_collected": round(total_igst, 2),
            "total_gst_collected": round(total_cgst + total_sgst + total_igst, 2)
        }
