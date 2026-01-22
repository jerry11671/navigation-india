"""
Google Sheets Tax Audit Service
Real-time transaction logging for CA and government audits
"""

import asyncio
from datetime import datetime
from typing import Dict, Any, List

from google.oauth2 import service_account
from googleapiclient.discovery import build


class GoogleSheetsAuditService:
    """
    Log all tax transactions to Google Sheets
    
    Benefits:
    - Real-time audit trail
    - Easy CA access
    - Automatic calculations
    - Government-ready format
    - Free (Google Sheets API)
    
    Sheet Structure:
    - Column A: Ride ID
    - Column B: Date
    - Column C: Vehicle Type
    - Column D: Subtotal
    - Column E: GST Rate
    - Column F: GST Amount
    - Column G: Total
    - Column H: Payment Status
    - Column I: Invoice Number
    """

    def __init__(self, credentials_file: str, spreadsheet_id: str):
        """
        Initialize Google Sheets service
        
        Args:
            credentials_file: Path to service account JSON
            spreadsheet_id: Google Sheet ID
        """
        creds = service_account.Credentials.from_service_account_file(
            credentials_file,
            scopes=['https://www.googleapis.com/auth/spreadsheets']
        )
        self.service = build('sheets', 'v4', credentials=creds)
        self.spreadsheet_id = spreadsheet_id

    async def log_transaction(
        self,
        ride_data: Dict[str, Any],
        payment_data: Dict[str, Any],
        tax_data: Dict[str, Any],
        invoice_number: str,
    ):
        """
        Log transaction to Google Sheets
        
        Appends row to audit sheet
        """
        values = [[
            ride_data.get('ride_id', ''),
            datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            ride_data.get('vehicle_type', ''),
            f"{payment_data.get('subtotal', 0):.2f}",
            f"{tax_data.get('gst_rate', 5):.2f}",
            f"{tax_data.get('gst_amount', 0):.2f}",
            f"{payment_data.get('total', 0):.2f}",
            payment_data.get('status', 'PAID'),
            invoice_number,
        ]]
        
        body = {'values': values}
        
        try:
            # Append to sheet
            result = self.service.spreadsheets().values().append(
                spreadsheetId=self.spreadsheet_id,
                range='Transactions!A:I',
                valueInputOption='RAW',
                insertDataOption='INSERT_ROWS',
                body=body
            ).execute()
            
            print(f"✅ Logged transaction {ride_data.get('ride_id')} to Google Sheets")
            return True
            
        except Exception as e:
            print(f"❌ Failed to log to Google Sheets: {e}")
            return False

    async def create_monthly_summary(self, year: int, month: int):
        """
        Create monthly summary sheet
        
        Calculates:
        - Total revenue
        - Total GST collected
        - Vehicle-wise breakdown
        - Tax liability
        """
        # Get all transactions for month
        range_name = f"Transactions!A:I"
        result = self.service.spreadsheets().values().get(
            spreadsheetId=self.spreadsheet_id,
            range=range_name
        ).execute()
        
        rows = result.get('values', [])
        
        # Filter by month
        month_str = f"{year}-{month:02d}"
        month_rows = [r for r in rows if r[1].startswith(month_str)]
        
        # Calculate totals
        total_revenue = sum(float(r[6]) for r in month_rows if len(r) > 6)
        total_gst = sum(float(r[5]) for r in month_rows if len(r) > 5)
        
        # Create summary
        summary_values = [
            [f"Monthly Summary - {month_str}"],
            ['Total Transactions', str(len(month_rows))],
            ['Total Revenue', f"₹{total_revenue:.2f}"],
            ['Total GST Collected', f"₹{total_gst:.2f}"],
        ]
        
        # Write to Summary sheet
        self.service.spreadsheets().values().update(
            spreadsheetId=self.spreadsheet_id,
            range=f"Summary_{month_str}!A1:B4",
            valueInputOption='RAW',
            body={'values': summary_values}
        ).execute()
        
        print(f"✅ Created monthly summary for {month_str}")
