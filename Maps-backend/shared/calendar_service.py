"""
Calendar Service - Dynamic month-end calculation.

Handles prorated access and correct month-end dates (28/29/30/31 days).
"""

import calendar
from datetime import datetime, timedelta
from typing import Optional


class CalendarService:
    """
    Service for calendar-related calculations.
    
    Handles dynamic month-end calculation for subscription expiry.
    """
    
    @staticmethod
    def get_month_end(date: Optional[datetime] = None) -> datetime:
        """
        Get the last day of the current month.
        
        Correctly handles:
        - February: 28 or 29 days (leap year)
        - April, June, September, November: 30 days
        - January, March, May, July, August, October, December: 31 days
        
        Args:
            date: Reference date (defaults to now)
            
        Returns:
            Datetime at end of month (23:59:59)
        """
        if date is None:
            date = datetime.utcnow()
        
        year = date.year
        month = date.month
        last_day = calendar.monthrange(year, month)[1]
        
        # Create expiry date at end of month (23:59:59)
        expiry_date = datetime(year, month, last_day, 23, 59, 59)
        
        return expiry_date
    
    @staticmethod
    def get_days_in_month(date: Optional[datetime] = None) -> int:
        """
        Get number of days in the current month.
        
        Args:
            date: Reference date (defaults to now)
            
        Returns:
            Number of days in month (28, 29, 30, or 31)
        """
        if date is None:
            date = datetime.utcnow()
        
        year = date.year
        month = date.month
        return calendar.monthrange(year, month)[1]
    
    @staticmethod
    def calculate_prorated_expiry(
        start_date: datetime,
        cancellation_date: Optional[datetime] = None
    ) -> datetime:
        """
        Calculate prorated expiry date.
        
        If user cancels on Jan 15th, they get access until Jan 31st (end of month).
        
        Args:
            start_date: Subscription start date
            cancellation_date: Date of cancellation (defaults to now)
            
        Returns:
            Expiry date at end of month
        """
        if cancellation_date is None:
            cancellation_date = datetime.utcnow()
        
        # Get end of current month
        return CalendarService.get_month_end(cancellation_date)
    
    @staticmethod
    def is_leap_year(year: int) -> bool:
        """
        Check if year is a leap year.
        
        Args:
            year: Year to check
            
        Returns:
            True if leap year
        """
        return calendar.isleap(year)
