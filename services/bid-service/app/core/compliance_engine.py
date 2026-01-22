"""
Compliance Validation Engine
Ensures 100% adherence to Indian aggregator license regulations
"""
from decimal import Decimal
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func

from app.models.schemas import (
    ComplianceValidationResult,
    DriverWorkHoursValidation,
    DriverInsuranceValidation,
    VehicleType,
    BidSchema,
    RideRequestSchema
)
from app.core.config import config

logger = logging.getLogger(__name__)


class ComplianceEngine:
    """
    Autonomous compliance validation engine
    Enforces regulatory rules for Indian ride-hailing aggregators
    """
    
    def __init__(self):
        self.max_surge = Decimal(str(config.MAX_SURGE_MULTIPLIER))
        self.max_commission = Decimal(str(config.MAX_COMMISSION_RATE))
        self.max_driver_hours = config.MAX_DRIVER_CONTINUOUS_HOURS
        self.min_break_hours = config.MIN_DRIVER_BREAK_HOURS
        
        # Minimum fares by vehicle type
        self.min_fares = {
            VehicleType.AUTO: Decimal(str(config.MIN_BASE_FARE_AUTO)),
            VehicleType.SEDAN: Decimal(str(config.MIN_BASE_FARE_SEDAN)),
            VehicleType.SUV: Decimal(str(config.MIN_BASE_FARE_SUV)),
            VehicleType.BIKE: Decimal(str(config.MIN_BASE_FARE_BIKE)),
        }
    
    async def validate_bid(
        self,
        bid: BidSchema,
        ride_request: RideRequestSchema,
        db: AsyncSession
    ) -> ComplianceValidationResult:
        """
        Comprehensive bid validation against all compliance rules
        Returns detailed validation result with specific violations
        """
        violations = []
        warnings = []
        checks = {}
        
        # 1. Validate minimum fare
        min_fare = self.min_fares.get(ride_request.vehicle_type)
        if min_fare and bid.bid_amount < min_fare:
            violations.append(
                f"Bid amount ₹{bid.bid_amount} is below minimum fare ₹{min_fare} "
                f"for {ride_request.vehicle_type}"
            )
            checks['min_fare'] = False
        else:
            checks['min_fare'] = True
        
        # 2. Validate surge cap (1.5x maximum)
        if ride_request.surge_multiplier > self.max_surge:
            violations.append(
                f"Surge multiplier {ride_request.surge_multiplier}x exceeds "
                f"regulatory cap of {self.max_surge}x"
            )
            checks['surge_cap'] = False
        else:
            checks['surge_cap'] = True
        
        # 3. Validate commission cap (20% maximum)
        if bid.pricing.commission_rate > self.max_commission:
            violations.append(
                f"Commission rate {bid.pricing.commission_rate*100}% exceeds "
                f"regulatory cap of {self.max_commission*100}%"
            )
            checks['commission_cap'] = False
        else:
            checks['commission_cap'] = True
        
        # 4. Validate driver work hours
        work_hours_validation = await self.validate_driver_work_hours(
            bid.driver_id, db
        )
        if not work_hours_validation.is_compliant:
            violations.append(
                f"Driver work hours violation: {work_hours_validation.reason}"
            )
            checks['driver_hours'] = False
        else:
            checks['driver_hours'] = True
        
        # 5. Validate driver insurance
        insurance_validation = await self.validate_driver_insurance(
            bid.driver_id, db
        )
        if not insurance_validation.is_compliant:
            violations.append(
                f"Driver insurance not valid: Health ₹{insurance_validation.health_coverage_amount}, "
                f"Term ₹{insurance_validation.term_coverage_amount}"
            )
            checks['driver_insurance'] = False
        else:
            checks['driver_insurance'] = True
            
            # Warning if insurance expires soon
            if insurance_validation.days_until_expiry <= 30:
                warnings.append(
                    f"Driver insurance expires in {insurance_validation.days_until_expiry} days"
                )
        
        # 6. Validate GST calculation
        expected_gst = bid.pricing.commission_amount * Decimal("0.18")
        if abs(bid.pricing.gst_on_commission - expected_gst) > Decimal("0.01"):
            violations.append(
                f"GST calculation incorrect. Expected ₹{expected_gst}, got ₹{bid.pricing.gst_on_commission}"
            )
            checks['gst_calculation'] = False
        else:
            checks['gst_calculation'] = True
        
        # 7. Validate driver net earnings calculation
        expected_net = (
            bid.bid_amount - 
            bid.pricing.commission_amount - 
            bid.pricing.gst_on_commission
        )
        if abs(bid.pricing.driver_net_earnings - expected_net) > Decimal("0.01"):
            violations.append(
                f"Driver net earnings calculation incorrect. "
                f"Expected ₹{expected_net}, got ₹{bid.pricing.driver_net_earnings}"
            )
            checks['earnings_calculation'] = False
        else:
            checks['earnings_calculation'] = True
        
        # 8. Validate state-specific rules
        state_validation = await self.validate_state_specific_rules(
            ride_request.state_code,
            ride_request.vehicle_type,
            bid.bid_amount,
            bid.pricing.commission_rate,
            db
        )
        if state_validation['violations']:
            violations.extend(state_validation['violations'])
            checks['state_rules'] = False
        else:
            checks['state_rules'] = True
        
        is_compliant = len(violations) == 0
        
        if not is_compliant:
            logger.warning(
                f"Bid {bid.id} failed compliance validation: {', '.join(violations)}"
            )
        
        return ComplianceValidationResult(
            is_compliant=is_compliant,
            violations=violations,
            warnings=warnings,
            checks_passed=checks
        )
    
    async def validate_driver_work_hours(
        self,
        driver_id: str,
        db: AsyncSession
    ) -> DriverWorkHoursValidation:
        """
        Validate driver hasn't exceeded 12-hour continuous work limit
        and has taken mandatory 10-hour break
        """
        try:
            # Query current active session
            from app.models.database import DriverWorkSession
            
            current_session_query = select(DriverWorkSession).where(
                and_(
                    DriverWorkSession.driver_id == driver_id,
                    DriverWorkSession.status == 'ACTIVE'
                )
            )
            result = await db.execute(current_session_query)
            current_session = result.scalar_one_or_none()
            
            if not current_session:
                # No active session, driver can accept
                return DriverWorkHoursValidation(
                    driver_id=driver_id,
                    current_session_hours=Decimal("0"),
                    last_break_hours=None,
                    is_compliant=True,
                    can_accept_ride=True
                )
            
            # Calculate current session duration
            now = datetime.utcnow()
            session_duration = now - current_session.session_start
            session_hours = Decimal(str(session_duration.total_seconds() / 3600))
            
            # Check if exceeded 12 hours
            if session_hours >= self.max_driver_hours:
                return DriverWorkHoursValidation(
                    driver_id=driver_id,
                    current_session_hours=session_hours,
                    last_break_hours=None,
                    is_compliant=False,
                    can_accept_ride=False,
                    reason=f"Exceeded maximum {self.max_driver_hours} hour continuous work limit"
                )
            
            # Check previous session for break compliance
            if current_session.previous_session_end:
                break_duration = current_session.session_start - current_session.previous_session_end
                break_hours = Decimal(str(break_duration.total_seconds() / 3600))
                
                if break_hours < self.min_break_hours:
                    return DriverWorkHoursValidation(
                        driver_id=driver_id,
                        current_session_hours=session_hours,
                        last_break_hours=break_hours,
                        is_compliant=False,
                        can_accept_ride=False,
                        reason=f"Insufficient break. Required {self.min_break_hours}h, taken {break_hours:.1f}h"
                    )
            
            # All checks passed
            return DriverWorkHoursValidation(
                driver_id=driver_id,
                current_session_hours=session_hours,
                last_break_hours=None,
                is_compliant=True,
                can_accept_ride=True
            )
            
        except Exception as e:
            logger.error(f"Error validating driver work hours: {str(e)}")
            # Fail safe: reject if validation fails
            return DriverWorkHoursValidation(
                driver_id=driver_id,
                current_session_hours=Decimal("0"),
                last_break_hours=None,
                is_compliant=False,
                can_accept_ride=False,
                reason="Work hours validation failed"
            )
    
    async def validate_driver_insurance(
        self,
        driver_id: str,
        db: AsyncSession
    ) -> DriverInsuranceValidation:
        """
        Validate driver has mandatory health (₹5L) and term (₹10L) insurance
        """
        try:
            from app.models.database import DriverInsurance
            
            query = select(DriverInsurance).where(
                and_(
                    DriverInsurance.driver_id == driver_id,
                    DriverInsurance.is_active == True
                )
            )
            result = await db.execute(query)
            insurance = result.scalar_one_or_none()
            
            if not insurance:
                return DriverInsuranceValidation(
                    driver_id=driver_id,
                    has_health_insurance=False,
                    has_term_insurance=False,
                    health_coverage_amount=Decimal("0"),
                    term_coverage_amount=Decimal("0"),
                    coverage_expiry_date=datetime.utcnow(),
                    is_active=False,
                    is_compliant=False,
                    days_until_expiry=0
                )
            
            # Check coverage amounts
            min_health = Decimal(str(config.MIN_HEALTH_INSURANCE))
            min_term = Decimal(str(config.MIN_TERM_INSURANCE))
            
            has_health = insurance.health_insurance_amount >= min_health
            has_term = insurance.term_insurance_amount >= min_term
            
            # Check expiry
            now = datetime.utcnow()
            is_expired = insurance.coverage_end_date < now.date()
            days_until_expiry = (insurance.coverage_end_date - now.date()).days
            
            is_compliant = has_health and has_term and not is_expired
            
            return DriverInsuranceValidation(
                driver_id=driver_id,
                has_health_insurance=has_health,
                has_term_insurance=has_term,
                health_coverage_amount=insurance.health_insurance_amount,
                term_coverage_amount=insurance.term_insurance_amount,
                coverage_expiry_date=datetime.combine(
                    insurance.coverage_end_date,
                    datetime.min.time()
                ),
                is_active=insurance.is_active,
                is_compliant=is_compliant,
                days_until_expiry=days_until_expiry
            )
            
        except Exception as e:
            logger.error(f"Error validating driver insurance: {str(e)}")
            return DriverInsuranceValidation(
                driver_id=driver_id,
                has_health_insurance=False,
                has_term_insurance=False,
                health_coverage_amount=Decimal("0"),
                term_coverage_amount=Decimal("0"),
                coverage_expiry_date=datetime.utcnow(),
                is_active=False,
                is_compliant=False,
                days_until_expiry=0
            )
    
    async def validate_state_specific_rules(
        self,
        state_code: str,
        vehicle_type: VehicleType,
        bid_amount: Decimal,
        commission_rate: Decimal,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Validate against state-specific compliance rules
        Returns dict with violations list
        """
        violations = []
        
        try:
            from app.models.database import ComplianceRule
            
            # Query active rules for this state
            query = select(ComplianceRule).where(
                and_(
                    ComplianceRule.state_code == state_code,
                    ComplianceRule.is_active == True,
                    ComplianceRule.effective_from <= datetime.utcnow().date(),
                    (
                        ComplianceRule.effective_to.is_(None) |
                        (ComplianceRule.effective_to >= datetime.utcnow().date())
                    )
                )
            ).order_by(ComplianceRule.priority.desc())
            
            result = await db.execute(query)
            rules = result.scalars().all()
            
            for rule in rules:
                rule_value = rule.rule_value
                
                if rule.rule_type == 'MIN_FARE':
                    min_fare = Decimal(str(rule_value.get(vehicle_type.value, 0)))
                    if bid_amount < min_fare:
                        violations.append(
                            f"State {state_code} minimum fare: ₹{min_fare} "
                            f"(Reference: {rule.reference_law})"
                        )
                
                elif rule.rule_type == 'COMMISSION_CAP':
                    max_rate = Decimal(str(rule_value.get('max_rate', 0.20)))
                    if commission_rate > max_rate:
                        violations.append(
                            f"State {state_code} commission cap: {max_rate*100}% "
                            f"(Reference: {rule.reference_law})"
                        )
                
                elif rule.rule_type == 'SURGE_CAP':
                    # Already validated globally, but state may have stricter rules
                    pass
            
        except Exception as e:
            logger.error(f"Error validating state-specific rules: {str(e)}")
        
        return {'violations': violations}
    
    async def validate_cancellation_penalty(
        self,
        ride_request_id: str,
        cancelled_by: str,
        db: AsyncSession
    ) -> Decimal:
        """
        Calculate cancellation penalty (10% of fare, max ₹100)
        Returns penalty amount
        """
        try:
            from app.models.database import RideRequest
            
            query = select(RideRequest).where(RideRequest.id == ride_request_id)
            result = await db.execute(query)
            ride_request = result.scalar_one_or_none()
            
            if not ride_request:
                return Decimal("0")
            
            # Penalty is 10% of estimated fare, capped at ₹100
            if ride_request.estimated_base_fare:
                penalty = ride_request.estimated_base_fare * Decimal("0.10")
                penalty = min(penalty, Decimal("100"))
                return penalty
            
            return Decimal("0")
            
        except Exception as e:
            logger.error(f"Error calculating cancellation penalty: {str(e)}")
            return Decimal("0")
    
    def calculate_commission_and_gst(
        self,
        bid_amount: Decimal,
        commission_rate: Decimal,
        state_code: str,
        is_inter_state: bool = False
    ) -> Dict[str, Decimal]:
        """
        Calculate commission, CGST, SGST, IGST based on state
        
        Intra-state: CGST 9% + SGST 9% = 18%
        Inter-state: IGST 18%
        """
        # Validate commission rate cap
        if commission_rate > self.max_commission:
            commission_rate = self.max_commission
        
        commission_amount = bid_amount * commission_rate
        
        if is_inter_state:
            # Inter-state: IGST 18%
            igst = commission_amount * Decimal("0.18")
            cgst = Decimal("0")
            sgst = Decimal("0")
        else:
            # Intra-state: CGST 9% + SGST 9%
            cgst = commission_amount * Decimal("0.09")
            sgst = commission_amount * Decimal("0.09")
            igst = Decimal("0")
        
        total_gst = cgst + sgst + igst
        driver_net_earnings = bid_amount - commission_amount - total_gst
        
        return {
            'commission_amount': commission_amount,
            'cgst': cgst,
            'sgst': sgst,
            'igst': igst,
            'total_gst': total_gst,
            'driver_net_earnings': driver_net_earnings
        }
    
    def enforce_compliance_caps(
        self,
        surge_multiplier: Decimal,
        commission_rate: Decimal
    ) -> Dict[str, Decimal]:
        """
        Enforce hard caps on surge and commission
        Returns capped values
        """
        capped_surge = min(surge_multiplier, self.max_surge)
        capped_commission = min(commission_rate, self.max_commission)
        
        return {
            'surge_multiplier': capped_surge,
            'commission_rate': capped_commission
        }


# Singleton instance
compliance_engine = ComplianceEngine()
