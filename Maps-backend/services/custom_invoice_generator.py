"""
Custom PDF Invoice Generator
GST-compliant invoice generation without Zoho Books
"""

from io import BytesIO
from datetime import datetime
from decimal import Decimal
from typing import Dict, Any

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle


class CustomInvoiceGenerator:
    """
    Generate GST-compliant PDF invoices
    
    Features:
    - Professional layout
    - GST breakdown
    - Company branding
    - Tax compliance
    - Digital signature ready
    """

    def __init__(self, company_details: Dict[str, str]):
        self.company_name = company_details.get("name", "Navigate Technologies Pvt Ltd")
        self.company_address = company_details.get("address", "Mumbai, Maharashtra")
        self.company_gstin = company_details.get("gstin", "27XXXXX1234X1ZX")
        self.company_pan = company_details.get("pan", "XXXXX1234X")

    def generate_invoice(
        self,
        invoice_number: str,
        ride_data: Dict[str, Any],
        payment_data: Dict[str, Any],
        tax_data: Dict[str, Any],
    ) -> bytes:
        """
        Generate GST-compliant invoice PDF
        
        Returns: PDF bytes
        """
        buffer = BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        
        # Header
        pdf.setFont("Helvetica-Bold", 20)
        pdf.drawString(1*inch, height - 1*inch, self.company_name)
        
        pdf.setFont("Helvetica", 10)
        pdf.drawString(1*inch, height - 1.3*inch, self.company_address)
        pdf.drawString(1*inch, height - 1.5*inch, f"GSTIN: {self.company_gstin}")
        pdf.drawString(1*inch, height - 1.7*inch, f"PAN: {self.company_pan}")
        
        # Invoice title
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(1*inch, height - 2.3*inch, "TAX INVOICE")
        
        # Invoice details
        pdf.setFont("Helvetica", 10)
        pdf.drawString(1*inch, height - 2.7*inch, f"Invoice Number: {invoice_number}")
        pdf.drawString(1*inch, height - 2.9*inch, f"Date: {datetime.now().strftime('%d-%b-%Y')}")
        pdf.drawString(1*inch, height - 3.1*inch, f"Ride ID: {ride_data.get('ride_id', 'N/A')}")
        
        # Customer details
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(1*inch, height - 3.7*inch, "Bill To:")
        pdf.setFont("Helvetica", 10)
        pdf.drawString(1*inch, height - 3.9*inch, f"Customer ID: {ride_data.get('rider_id', 'N/A')}")
        
        # Ride details
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(1*inch, height - 4.5*inch, "Ride Details:")
        pdf.setFont("Helvetica", 10)
        pdf.drawString(1*inch, height - 4.7*inch, f"From: {ride_data.get('origin', 'N/A')}")
        pdf.drawString(1*inch, height - 4.9*inch, f"To: {ride_data.get('destination', 'N/A')}")
        pdf.drawString(1*inch, height - 5.1*inch, f"Distance: {ride_data.get('distance', 0)} km")
        pdf.drawString(1*inch, height - 5.3*inch, f"Vehicle Type: {ride_data.get('vehicle_type', 'Auto')}")
        
        # Amount breakdown table
        y_position = height - 6.0*inch
        
        data = [
            ['Description', 'Amount (₹)'],
            ['Base Fare', f"{payment_data.get('base_fare', 0):.2f}"],
            ['Distance Charge', f"{payment_data.get('distance_charge', 0):.2f}"],
            ['Time Charge', f"{payment_data.get('time_charge', 0):.2f}"],
            ['Subtotal', f"{payment_data.get('subtotal', 0):.2f}"],
            [f"GST @ {tax_data.get('gst_rate', 5)}%", f"{tax_data.get('gst_amount', 0):.2f}"],
            ['Total Amount', f"{payment_data.get('total', 0):.2f}"],
        ]
        
        # Create table
        table = Table(data, colWidths=[3*inch, 1.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, -1), (-1, -1), colors.beige),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        
        table.wrapOn(pdf, width, height)
        table.drawOn(pdf, 1*inch, y_position - 2*inch)
        
        # Footer
        pdf.setFont("Helvetica", 8)
        pdf.drawString(1*inch, 1*inch, "This is a computer-generated invoice and does not require a signature.")
        pdf.drawString(1*inch, 0.8*inch, "For queries, contact: support@navigate.com")
        
        pdf.save()
        
        return buffer.getvalue()
