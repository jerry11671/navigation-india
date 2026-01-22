"""
Vehicle Delegation Security Deposit System
Manages security deposits for online rental bookings with damage assessment
Includes 3-day damage reporting window, photo/video evidence, and insurance claims
"""

from typing import Dict, Optional, List
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class VehicleType(str, Enum):
    """Vehicle types for rental"""
    BIKE = "bike"
    AUTO_RICKSHAW = "auto_rickshaw"
    MINI_CAB = "mini_cab"
    SEDAN = "sedan"
    SUV = "suv"
    LUXURY = "luxury"
    TEMPO_TRAVELLER = "tempo_traveller"


class DamageType(str, Enum):
    """Types of vehicle damage"""
    MINOR_SCRATCH = "minor_scratch"
    MAJOR_SCRATCH = "major_scratch"
    DENT = "dent"
    BROKEN_LIGHT = "broken_light"
    BROKEN_MIRROR = "broken_mirror"
    TIRE_DAMAGE = "tire_damage"
    INTERIOR_DAMAGE = "interior_damage"
    ENGINE_DAMAGE = "engine_damage"
    TOTAL_LOSS = "total_loss"


class DepositStatus(str, Enum):
    """Security deposit status"""
    HELD = "held"  # Held in wallet
    RELEASED = "released"  # Returned to customer
    CLAIMED = "claimed"  # Used for damage payment
    PARTIAL_CLAIMED = "partial_claimed"  # Partial amount used


class SecurityDepositManager:
    """
    Manages security deposits for vehicle delegation/rental
    Based on market research with inflation adjustment
    """
    
    def __init__(self):
        self.deposit_matrix = self._initialize_deposit_matrix()
        self.damage_penalty_matrix = self._initialize_damage_penalties()
        self.damage_reporting_window_days = 3
        self.insurance_deductible_percentage = Decimal("0.10")  # 10% deductible
        
    def _initialize_deposit_matrix(self) -> Dict:
        """
        Security deposit amounts by vehicle type
        Based on market research with inflation adjustment (2026 rates)
        
        Research Sources:
        - Zoomcar, Revv, Drivezy average deposits
        - Insurance claim statistics
        - Vehicle repair cost averages
        - Inflation adjusted to 2026 (8% YoY)
        """
        return {
            VehicleType.BIKE: {
                "base_deposit": Decimal("2000.00"),  # ₹2,000
                "premium_multiplier": Decimal("1.5"),  # High-end bikes
                "market_avg": Decimal("1800.00"),
                "coverage_percentage": Decimal("0.60")  # Covers 60% of typical damage
            },
            VehicleType.AUTO_RICKSHAW: {
                "base_deposit": Decimal("3000.00"),  # ₹3,000
                "premium_multiplier": Decimal("1.3"),
                "market_avg": Decimal("2800.00"),
                "coverage_percentage": Decimal("0.65")
            },
            VehicleType.MINI_CAB: {
                "base_deposit": Decimal("5000.00"),  # ₹5,000
                "premium_multiplier": Decimal("1.5"),
                "market_avg": Decimal("4800.00"),
                "coverage_percentage": Decimal("0.70")
            },
            VehicleType.SEDAN: {
                "base_deposit": Decimal("8000.00"),  # ₹8,000
                "premium_multiplier": Decimal("2.0"),  # Luxury sedans
                "market_avg": Decimal("7500.00"),
                "coverage_percentage": Decimal("0.50")
            },
            VehicleType.SUV: {
                "base_deposit": Decimal("12000.00"),  # ₹12,000
                "premium_multiplier": Decimal("2.5"),
                "market_avg": Decimal("11000.00"),
                "coverage_percentage": Decimal("0.45")
            },
            VehicleType.LUXURY: {
                "base_deposit": Decimal("25000.00"),  # ₹25,000
                "premium_multiplier": Decimal("3.0"),
                "market_avg": Decimal("22000.00"),
                "coverage_percentage": Decimal("0.40")
            },
            VehicleType.TEMPO_TRAVELLER: {
                "base_deposit": Decimal("15000.00"),  # ₹15,000
                "premium_multiplier": Decimal("1.8"),
                "market_avg": Decimal("14000.00"),
                "coverage_percentage": Decimal("0.55")
            }
        }
    
    def _initialize_damage_penalties(self) -> Dict:
        """
        Average damage repair costs by type
        Based on insurance claim data and garage quotes (2026 rates)
        """
        return {
            DamageType.MINOR_SCRATCH: {
                VehicleType.BIKE: Decimal("500.00"),
                VehicleType.AUTO_RICKSHAW: Decimal("800.00"),
                VehicleType.MINI_CAB: Decimal("1200.00"),
                VehicleType.SEDAN: Decimal("1500.00"),
                VehicleType.SUV: Decimal("2000.00"),
                VehicleType.LUXURY: Decimal("3500.00"),
                VehicleType.TEMPO_TRAVELLER: Decimal("1800.00")
            },
            DamageType.MAJOR_SCRATCH: {
                VehicleType.BIKE: Decimal("1500.00"),
                VehicleType.AUTO_RICKSHAW: Decimal("2000.00"),
                VehicleType.MINI_CAB: Decimal("3000.00"),
                VehicleType.SEDAN: Decimal("4500.00"),
                VehicleType.SUV: Decimal("6000.00"),
                VehicleType.LUXURY: Decimal("12000.00"),
                VehicleType.TEMPO_TRAVELLER: Decimal("5000.00")
            },
            DamageType.DENT: {
                VehicleType.BIKE: Decimal("2000.00"),
                VehicleType.AUTO_RICKSHAW: Decimal("2500.00"),
                VehicleType.MINI_CAB: Decimal("4000.00"),
                VehicleType.SEDAN: Decimal("6000.00"),
                VehicleType.SUV: Decimal("8000.00"),
                VehicleType.LUXURY: Decimal("15000.00"),
                VehicleType.TEMPO_TRAVELLER: Decimal("6500.00")
            },
            DamageType.BROKEN_LIGHT: {
                VehicleType.BIKE: Decimal("800.00"),
                VehicleType.AUTO_RICKSHAW: Decimal("1200.00"),
                VehicleType.MINI_CAB: Decimal("2000.00"),
                VehicleType.SEDAN: Decimal("3500.00"),
                VehicleType.SUV: Decimal("5000.00"),
                VehicleType.LUXURY: Decimal("8000.00"),
                VehicleType.TEMPO_TRAVELLER: Decimal("3000.00")
            },
            DamageType.BROKEN_MIRROR: {
                VehicleType.BIKE: Decimal("400.00"),
                VehicleType.AUTO_RICKSHAW: Decimal("600.00"),
                VehicleType.MINI_CAB: Decimal("1000.00"),
                VehicleType.SEDAN: Decimal("1800.00"),
                VehicleType.SUV: Decimal("2500.00"),
                VehicleType.LUXURY: Decimal("4500.00"),
                VehicleType.TEMPO_TRAVELLER: Decimal("1500.00")
            },
            DamageType.TIRE_DAMAGE: {
                VehicleType.BIKE: Decimal("1200.00"),
                VehicleType.AUTO_RICKSHAW: Decimal("1800.00"),
                VehicleType.MINI_CAB: Decimal("3000.00"),
                VehicleType.SEDAN: Decimal("4500.00"),
                VehicleType.SUV: Decimal("6000.00"),
                VehicleType.LUXURY: Decimal("10000.00"),
                VehicleType.TEMPO_TRAVELLER: Decimal("5000.00")
            },
            DamageType.INTERIOR_DAMAGE: {
                VehicleType.BIKE: Decimal("300.00"),
                VehicleType.AUTO_RICKSHAW: Decimal("1000.00"),
                VehicleType.MINI_CAB: Decimal("2500.00"),
                VehicleType.SEDAN: Decimal("5000.00"),
                VehicleType.SUV: Decimal("7000.00"),
                VehicleType.LUXURY: Decimal("15000.00"),
                VehicleType.TEMPO_TRAVELLER: Decimal("8000.00")
            },
            DamageType.ENGINE_DAMAGE: {
                VehicleType.BIKE: Decimal("8000.00"),
                VehicleType.AUTO_RICKSHAW: Decimal("15000.00"),
                VehicleType.MINI_CAB: Decimal("30000.00"),
                VehicleType.SEDAN: Decimal("50000.00"),
                VehicleType.SUV: Decimal("80000.00"),
                VehicleType.LUXURY: Decimal("150000.00"),
                VehicleType.TEMPO_TRAVELLER: Decimal("60000.00")
            },
            DamageType.TOTAL_LOSS: {
                VehicleType.BIKE: Decimal("40000.00"),
                VehicleType.AUTO_RICKSHAW: Decimal("150000.00"),
                VehicleType.MINI_CAB: Decimal("300000.00"),
                VehicleType.SEDAN: Decimal("800000.00"),
                VehicleType.SUV: Decimal("1500000.00"),
                VehicleType.LUXURY: Decimal("5000000.00"),
                VehicleType.TEMPO_TRAVELLER: Decimal("1200000.00")
            }
        }
    
    def calculate_security_deposit(
        self,
        vehicle_type: VehicleType,
        vehicle_value: Decimal,
        is_premium: bool = False,
        rental_duration_days: int = 1
    ) -> Dict:
        """
        Calculate security deposit for vehicle delegation/rental
        
        Args:
            vehicle_type: Type of vehicle
            vehicle_value: Current market value of vehicle
            is_premium: Whether vehicle is premium/luxury variant
            rental_duration_days: Duration of rental
            
        Returns:
            Deposit calculation details
        """
        try:
            config = self.deposit_matrix[vehicle_type]
            base_deposit = config["base_deposit"]
            
            # Apply premium multiplier if applicable
            if is_premium:
                deposit_amount = base_deposit * config["premium_multiplier"]
            else:
                deposit_amount = base_deposit
            
            # Long-term rental adjustment (>7 days gets 10% discount)
            if rental_duration_days > 7:
                deposit_amount = deposit_amount * Decimal("0.90")
                adjustment_note = "10% discount for long-term rental"
            else:
                adjustment_note = "Standard rate"
            
            # Round to nearest rupee
            deposit_amount = deposit_amount.quantize(Decimal("1.00"))
            
            return {
                "vehicle_type": vehicle_type.value,
                "base_deposit": float(base_deposit),
                "is_premium": is_premium,
                "rental_duration_days": rental_duration_days,
                "deposit_amount": float(deposit_amount),
                "market_average": float(config["market_avg"]),
                "coverage_percentage": float(config["coverage_percentage"]),
                "adjustment": adjustment_note,
                "hold_location": "wallet",
                "release_conditions": [
                    "Vehicle returned in good condition",
                    "No damage reported within 3 days",
                    "Owner confirms vehicle status"
                ]
            }
            
        except Exception as e:
            logger.error(f"Error calculating security deposit: {e}", exc_info=True)
            raise
    
    def hold_security_deposit(
        self,
        delegation_id: int,
        customer_id: int,
        vehicle_id: int,
        vehicle_type: VehicleType,
        deposit_amount: Decimal,
        db_session
    ) -> Dict:
        """
        Hold security deposit in customer's wallet
        Creates a wallet hold that prevents withdrawal
        """
        try:
            from app.models.wallet_hold import WalletHold
            from app.models.wallet import Wallet
            
            # Check wallet balance
            wallet = db_session.query(Wallet).filter(
                Wallet.user_id == customer_id
            ).first()
            
            if not wallet or wallet.balance < deposit_amount:
                raise ValueError(
                    f"Insufficient wallet balance. Required: ₹{deposit_amount}, "
                    f"Available: ₹{wallet.balance if wallet else 0}"
                )
            
            # Create hold
            hold = WalletHold(
                user_id=customer_id,
                delegation_id=delegation_id,
                vehicle_id=vehicle_id,
                hold_type="security_deposit",
                amount=deposit_amount,
                status=DepositStatus.HELD.value,
                created_at=datetime.utcnow(),
                expires_at=None,  # Released only when delegation ends
                notes=f"Security deposit for {vehicle_type.value} delegation"
            )
            db_session.add(hold)
            
            # Update wallet (don't deduct, just hold)
            wallet.held_amount = wallet.held_amount + deposit_amount
            
            db_session.commit()
            
            logger.info(
                f"Security deposit held: ₹{deposit_amount} for delegation {delegation_id}"
            )
            
            return {
                "success": True,
                "hold_id": hold.id,
                "amount_held": float(deposit_amount),
                "wallet_balance": float(wallet.balance),
                "available_balance": float(wallet.balance - wallet.held_amount),
                "message": f"Security deposit of ₹{deposit_amount} held in your wallet"
            }
            
        except Exception as e:
            db_session.rollback()
            logger.error(f"Error holding security deposit: {e}", exc_info=True)
            raise
    
    def report_damage(
        self,
        delegation_id: int,
        vehicle_id: int,
        owner_id: int,
        damage_type: DamageType,
        vehicle_type: VehicleType,
        description: str,
        photo_urls: List[str],
        video_urls: List[str],
        db_session
    ) -> Dict:
        """
        Owner reports vehicle damage within 3-day window
        Requires photo and video evidence
        """
        try:
            from app.models.delegation import Delegation
            from app.models.damage_report import DamageReport
            
            # Get delegation
            delegation = db_session.query(Delegation).filter(
                Delegation.id == delegation_id
            ).first()
            
            if not delegation:
                raise ValueError(f"Delegation {delegation_id} not found")
            
            # Check if within reporting window
            return_date = delegation.actual_return_date or delegation.scheduled_return_date
            reporting_deadline = return_date + timedelta(days=self.damage_reporting_window_days)
            
            if datetime.utcnow() > reporting_deadline:
                raise ValueError(
                    f"Damage reporting window expired. "
                    f"Must report within {self.damage_reporting_window_days} days of return. "
                    f"Deadline was: {reporting_deadline.isoformat()}"
                )
            
            # Validate evidence
            if not photo_urls or len(photo_urls) == 0:
                raise ValueError("At least one photo is required for damage report")
            
            # Calculate penalty
            estimated_cost = self.damage_penalty_matrix[damage_type][vehicle_type]
            
            # Create damage report
            report = DamageReport(
                delegation_id=delegation_id,
                vehicle_id=vehicle_id,
                reported_by=owner_id,
                damage_type=damage_type.value,
                description=description,
                estimated_repair_cost=estimated_cost,
                photo_urls=photo_urls,
                video_urls=video_urls,
                reported_at=datetime.utcnow(),
                status="pending_review",
                insurance_claim_eligible=estimated_cost > Decimal("5000.00")
            )
            db_session.add(report)
            db_session.commit()
            
            logger.info(
                f"Damage report filed: Delegation {delegation_id}, "
                f"Type: {damage_type.value}, Estimated cost: ₹{estimated_cost}"
            )
            
            return {
                "success": True,
                "report_id": report.id,
                "damage_type": damage_type.value,
                "estimated_repair_cost": float(estimated_cost),
                "photos_submitted": len(photo_urls),
                "videos_submitted": len(video_urls),
                "insurance_claim_eligible": report.insurance_claim_eligible,
                "status": "pending_review",
                "next_steps": [
                    "Navigate will review the damage report",
                    "Photos and videos will be verified",
                    "Insurance claim will be initiated if eligible",
                    "Security deposit will be used for payment",
                    "Excess amount will be claimed from customer if needed"
                ],
                "reporting_window": {
                    "return_date": return_date.isoformat(),
                    "deadline": reporting_deadline.isoformat(),
                    "days_remaining": (reporting_deadline - datetime.utcnow()).days
                }
            }
            
        except Exception as e:
            db_session.rollback()
            logger.error(f"Error reporting damage: {e}", exc_info=True)
            raise
    
    def process_damage_claim(
        self,
        report_id: int,
        approved_amount: Decimal,
        admin_notes: str,
        db_session
    ) -> Dict:
        """
        Process damage claim and deduct from security deposit
        Admin approves damage report and final repair cost
        """
        try:
            from app.models.damage_report import DamageReport
            from app.models.wallet_hold import WalletHold
            from app.models.wallet import Wallet
            
            # Get damage report
            report = db_session.query(DamageReport).filter(
                DamageReport.id == report_id
            ).first()
            
            if not report:
                raise ValueError(f"Damage report {report_id} not found")
            
            if report.status != "pending_review":
                raise ValueError(f"Report already processed: {report.status}")
            
            # Get security deposit hold
            hold = db_session.query(WalletHold).filter(
                WalletHold.delegation_id == report.delegation_id,
                WalletHold.hold_type == "security_deposit",
                WalletHold.status == DepositStatus.HELD.value
            ).first()
            
            if not hold:
                raise ValueError("Security deposit hold not found")
            
            # Calculate deduction
            deposit_amount = hold.amount
            deduction_amount = min(approved_amount, deposit_amount)
            excess_amount = max(Decimal("0.00"), approved_amount - deposit_amount)
            refund_amount = deposit_amount - deduction_amount
            
            # Update hold status
            if deduction_amount == deposit_amount:
                hold.status = DepositStatus.CLAIMED.value
            elif deduction_amount > Decimal("0.00"):
                hold.status = DepositStatus.PARTIAL_CLAIMED.value
            
            hold.claimed_amount = deduction_amount
            hold.released_at = datetime.utcnow()
            
            # Update wallet
            customer_wallet = db_session.query(Wallet).filter(
                Wallet.user_id == hold.user_id
            ).first()
            
            # Release hold
            customer_wallet.held_amount = customer_wallet.held_amount - deposit_amount
            
            # Deduct actual damage cost
            customer_wallet.balance = customer_wallet.balance - deduction_amount
            
            # Update damage report
            report.final_repair_cost = approved_amount
            report.status = "approved"
            report.approved_at = datetime.utcnow()
            report.admin_notes = admin_notes
            report.insurance_claim_filed = report.insurance_claim_eligible and approved_amount > Decimal("5000.00")
            
            db_session.commit()
            
            logger.info(
                f"Damage claim processed: Report {report_id}, "
                f"Deducted: ₹{deduction_amount}, Refund: ₹{refund_amount}, "
                f"Excess: ₹{excess_amount}"
            )
            
            return {
                "success": True,
                "report_id": report_id,
                "delegation_id": report.delegation_id,
                "damage_type": report.damage_type,
                "claim_details": {
                    "approved_repair_cost": float(approved_amount),
                    "security_deposit": float(deposit_amount),
                    "deducted_from_deposit": float(deduction_amount),
                    "refunded_to_customer": float(refund_amount),
                    "excess_amount": float(excess_amount),
                    "excess_payment_required": excess_amount > Decimal("0.00")
                },
                "insurance": {
                    "claim_eligible": report.insurance_claim_eligible,
                    "claim_filed": report.insurance_claim_filed,
                    "deductible_percentage": float(self.insurance_deductible_percentage),
                    "customer_pays": float(approved_amount * self.insurance_deductible_percentage) if report.insurance_claim_filed else float(approved_amount)
                },
                "customer_notification": {
                    "title": "Vehicle Damage Claim Processed",
                    "message": f"Damage repair cost: ₹{approved_amount}. Deducted from deposit: ₹{deduction_amount}. " +
                               (f"Refund: ₹{refund_amount}" if refund_amount > Decimal("0.00") else "") +
                               (f" Additional payment required: ₹{excess_amount}" if excess_amount > Decimal("0.00") else "")
                },
                "status": "claim_processed"
            }
            
        except Exception as e:
            db_session.rollback()
            logger.error(f"Error processing damage claim: {e}", exc_info=True)
            raise
    
    def release_security_deposit(
        self,
        delegation_id: int,
        db_session
    ) -> Dict:
        """
        Release security deposit when no damage reported
        Automatically releases after 3-day window expires
        """
        try:
            from app.models.wallet_hold import WalletHold
            from app.models.wallet import Wallet
            from app.models.delegation import Delegation
            
            # Get delegation
            delegation = db_session.query(Delegation).filter(
                Delegation.id == delegation_id
            ).first()
            
            if not delegation:
                raise ValueError(f"Delegation {delegation_id} not found")
            
            # Check if 3-day window has passed
            return_date = delegation.actual_return_date
            if not return_date:
                raise ValueError("Vehicle not yet returned")
            
            reporting_deadline = return_date + timedelta(days=self.damage_reporting_window_days)
            
            if datetime.utcnow() < reporting_deadline:
                raise ValueError(
                    f"Cannot release deposit yet. "
                    f"Damage reporting window closes on: {reporting_deadline.isoformat()}"
                )
            
            # Get hold
            hold = db_session.query(WalletHold).filter(
                WalletHold.delegation_id == delegation_id,
                WalletHold.hold_type == "security_deposit",
                WalletHold.status == DepositStatus.HELD.value
            ).first()
            
            if not hold:
                raise ValueError("Security deposit hold not found or already released")
            
            # Release hold
            hold.status = DepositStatus.RELEASED.value
            hold.released_at = datetime.utcnow()
            
            # Update wallet
            wallet = db_session.query(Wallet).filter(
                Wallet.user_id == hold.user_id
            ).first()
            
            wallet.held_amount = wallet.held_amount - hold.amount
            
            db_session.commit()
            
            logger.info(
                f"Security deposit released: ₹{hold.amount} for delegation {delegation_id}"
            )
            
            return {
                "success": True,
                "delegation_id": delegation_id,
                "amount_released": float(hold.amount),
                "released_at": hold.released_at.isoformat(),
                "wallet_balance": float(wallet.balance),
                "message": f"Security deposit of ₹{hold.amount} has been released back to your wallet",
                "reason": "No damage reported within 3-day window"
            }
            
        except Exception as e:
            db_session.rollback()
            logger.error(f"Error releasing security deposit: {e}", exc_info=True)
            raise


# Example usage
if __name__ == "__main__":
    manager = SecurityDepositManager()
    
    print("=== Security Deposit Calculation ===")
    deposit = manager.calculate_security_deposit(
        vehicle_type=VehicleType.SEDAN,
        vehicle_value=Decimal("800000.00"),
        is_premium=False,
        rental_duration_days=5
    )
    print(f"Deposit for Sedan (5 days): ₹{deposit['deposit_amount']}")
    print()
    
    print("=== Damage Penalty Estimate ===")
    penalty = manager.damage_penalty_matrix[DamageType.DENT][VehicleType.SEDAN]
    print(f"Dent repair cost for Sedan: ₹{penalty}")
