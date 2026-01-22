"""
Gold Premium Membership Engine
Multi-vehicle owner membership with dynamic pricing
₹250/vehicle for 6 months, ₹2,500/vehicle expedite, ₹25/vehicle renewal
"""
from decimal import Decimal
from typing import Optional, Dict, Any, List
import logging
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, update

logger = logging.getLogger(__name__)


class GoldMembershipEngine:
    """
    Gold Premium Membership management
    
    Pricing:
    - Base: ₹250 per vehicle for 6 months
    - Expedite: ₹2,500 per vehicle for same-day approval
    - Renewal: ₹25 per vehicle for 6-month extension
    - Auto-approval: 15 days if not expedited
    
    Requirements:
    - Minimum 2 vehicles to apply
    - Owner can only have 1 active membership
    - Vehicles must be verified
    
    Commission:
    - Configurable per owner (default 0%)
    - Charged only on owner's earnings, not delegated drivers
    """
    
    async def get_pricing_config(self, db: AsyncSession) -> Dict[str, Any]:
        """Get current pricing configuration"""
        from app.models.database import GoldMembershipPricingConfig
        
        query = select(GoldMembershipPricingConfig).where(
            GoldMembershipPricingConfig.is_active == True
        ).order_by(GoldMembershipPricingConfig.effective_from.desc())
        
        result = await db.execute(query)
        config = result.scalar_one_or_none()
        
        if not config:
            # Create default config
            config = GoldMembershipPricingConfig(
                base_price_per_vehicle=Decimal("250.00"),
                expedite_fee_per_vehicle=Decimal("2500.00"),
                renewal_fee_per_vehicle=Decimal("25.00"),
                membership_duration_months=6,
                auto_approve_days=15,
                default_owner_commission_rate=Decimal("0.0000"),
                min_vehicles_required=2,
                is_active=True
            )
            db.add(config)
            await db.commit()
            await db.refresh(config)
        
        return {
            "base_price_per_vehicle": float(config.base_price_per_vehicle),
            "expedite_fee_per_vehicle": float(config.expedite_fee_per_vehicle),
            "renewal_fee_per_vehicle": float(config.renewal_fee_per_vehicle),
            "membership_duration_months": config.membership_duration_months,
            "auto_approve_days": config.auto_approve_days,
            "min_vehicles_required": config.min_vehicles_required
        }
    
    async def apply_for_membership(
        self,
        owner_id: str,
        vehicle_ids: List[str],
        is_expedited: bool,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Apply for Gold Premium membership
        
        EC-001: Validates minimum 2 vehicles
        EC-003: Requires full payment upfront
        CRITICAL: Validates DigiLocker fitness certificate for ALL vehicles
                  Even expedited applications (₹2,500/vehicle) must pass fitness validation
        """
        from app.models.database import (
            GoldPremiumMembership, Vehicle, GoldMembershipPricingConfig
        )
        from app.core.digilocker_validator import get_digilocker_validator
        
        # Get pricing config
        pricing_config = await self.get_pricing_config(db)
        
        # EC-001: Check minimum vehicles
        if len(vehicle_ids) < pricing_config['min_vehicles_required']:
            raise ValueError(
                f"Minimum {pricing_config['min_vehicles_required']} vehicles required for Gold Premium membership"
            )
        
        # Check if owner already has active membership
        existing_query = select(GoldPremiumMembership).where(
            and_(
                GoldPremiumMembership.owner_id == owner_id,
                GoldPremiumMembership.status.in_(['PENDING_PAYMENT', 'PENDING_APPROVAL', 'ACTIVE'])
            )
        )
        existing_result = await db.execute(existing_query)
        existing = existing_result.scalar_one_or_none()
        
        if existing:
            raise ValueError(f"You already have an {existing.status} membership application")
        
        # Validate vehicles
        vehicles_query = select(Vehicle).where(
            and_(
                Vehicle.id.in_([v for v in vehicle_ids]),
                Vehicle.owner_id == owner_id
            )
        )
        vehicles_result = await db.execute(vehicles_query)
        vehicles = vehicles_result.scalars().all()
        
        if len(vehicles) != len(vehicle_ids):
            raise ValueError("Some vehicles not found or you don't own them")
        
        # Check vehicle verification status
        unverified = [v for v in vehicles if v.status != 'ACTIVE']
        if unverified:
            raise ValueError(
                f"{len(unverified)} vehicles are not verified. All vehicles must be verified to apply."
            )
        
        # CRITICAL: DigiLocker Fitness Validation for ALL vehicles
        # This check CANNOT be bypassed even for expedited applications
        digilocker = get_digilocker_validator()
        fitness_failures = []
        
        for vehicle in vehicles:
            # Check if vehicle has DigiLocker consent and valid fitness
            metadata = vehicle.metadata or {}
            if "documents" not in metadata or "fitness_certificate" not in metadata["documents"]:
                fitness_failures.append({
                    "vehicle_id": str(vehicle.id),
                    "registration": vehicle.registration_number,
                    "error": "No fitness certificate found. Please upload via DigiLocker."
                })
                continue
            
            fitness_doc = metadata["documents"]["fitness_certificate"]
            
            # Check if fitness certificate is DigiLocker verified
            if not fitness_doc.get("digilocker_verified"):
                fitness_failures.append({
                    "vehicle_id": str(vehicle.id),
                    "registration": vehicle.registration_number,
                    "error": "Fitness certificate not verified via DigiLocker. Manual uploads not accepted."
                })
                continue
            
            # Check fitness certificate expiry
            if "expiry_date" in fitness_doc:
                expiry = datetime.fromisoformat(fitness_doc["expiry_date"].replace('Z', '+00:00'))
                if expiry < datetime.utcnow():
                    fitness_failures.append({
                        "vehicle_id": str(vehicle.id),
                        "registration": vehicle.registration_number,
                        "error": f"Fitness certificate EXPIRED on {expiry.date()}. Please renew."
                    })
        
        if fitness_failures:
            error_details = "\n".join([
                f"- {f['registration']}: {f['error']}" 
                for f in fitness_failures
            ])
            raise ValueError(
                f"FITNESS VALIDATION FAILED for {len(fitness_failures)} vehicle(s):\n{error_details}\n\n"
                f"Gold Premium membership cannot be approved without valid fitness certificates for ALL vehicles, "
                f"even with expedited payment (₹2,500/vehicle). Please ensure all vehicles have valid DigiLocker "
                f"fitness certificates before applying."
            )
        
        # Calculate fees - EC-003, EC-004
        vehicle_count = len(vehicle_ids)
        base_amount = Decimal(str(pricing_config['base_price_per_vehicle'])) * vehicle_count
        expedite_amount = Decimal("0")
        
        if is_expedited:
            expedite_amount = Decimal(str(pricing_config['expedite_fee_per_vehicle'])) * vehicle_count
        
        total_amount = base_amount + expedite_amount
        
        # Calculate auto-approve date (15 days from now if not expedited)
        auto_approve_date = None
        if not is_expedited:
            auto_approve_date = datetime.utcnow() + timedelta(days=pricing_config['auto_approve_days'])
        
        # Calculate membership validity (6 months)
        valid_from = datetime.utcnow() if is_expedited else auto_approve_date
        valid_until = valid_from + timedelta(days=30 * pricing_config['membership_duration_months'])
        
        # Create membership application
        membership = GoldPremiumMembership(
            owner_id=owner_id,
            price_per_vehicle=Decimal(str(pricing_config['base_price_per_vehicle'])),
            expedite_fee_per_vehicle=Decimal(str(pricing_config['expedite_fee_per_vehicle'])),
            renewal_fee_per_vehicle=Decimal(str(pricing_config['renewal_fee_per_vehicle'])),
            total_vehicles_registered=len(vehicles),
            vehicles_in_current_application=vehicle_count,
            valid_from=valid_from,
            valid_until=valid_until,
            membership_duration_months=pricing_config['membership_duration_months'],
            status='PENDING_PAYMENT',
            is_expedited=is_expedited,
            auto_approve_date=auto_approve_date,
            total_amount_paid=Decimal("0"),
            daily_commission_on_owner_earnings=Decimal(str(pricing_config.get('default_owner_commission_rate', 0)))
        )
        
        db.add(membership)
        await db.commit()
        await db.refresh(membership)
        
        logger.info(
            f"Gold Premium application created: Owner {owner_id}, "
            f"{vehicle_count} vehicles, Amount: ₹{total_amount}, "
            f"Expedited: {is_expedited}"
        )
        
        return {
            "membership_id": str(membership.id),
            "vehicle_count": vehicle_count,
            "base_amount": float(base_amount),
            "expedite_amount": float(expedite_amount),
            "total_amount": float(total_amount),
            "is_expedited": is_expedited,
            "status": "PENDING_PAYMENT",
            "auto_approve_date": auto_approve_date.isoformat() if auto_approve_date else None,
            "message": f"Total payment required: ₹{total_amount}. "
                      f"{'Same-day approval upon payment' if is_expedited else f'Auto-approval on {auto_approve_date.date()}'}"
        }
    
    async def process_membership_payment(
        self,
        membership_id: str,
        payment_amount: Decimal,
        payment_transaction_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Process membership payment
        EC-003: Validates full payment received
        EC-042: Payment reconciliation
        """
        from app.models.database import GoldPremiumMembership
        
        query = select(GoldPremiumMembership).where(
            GoldPremiumMembership.id == membership_id
        )
        result = await db.execute(query)
        membership = result.scalar_one_or_none()
        
        if not membership:
            raise ValueError("Membership application not found")
        
        if membership.status != 'PENDING_PAYMENT':
            raise ValueError(f"Membership status is {membership.status}, not pending payment")
        
        # Calculate expected amount
        expected_base = membership.price_per_vehicle * membership.vehicles_in_current_application
        expected_expedite = Decimal("0")
        if membership.is_expedited:
            expected_expedite = membership.expedite_fee_per_vehicle * membership.vehicles_in_current_application
        
        expected_total = expected_base + expected_expedite
        
        # EC-003: Validate full payment
        if payment_amount < expected_total:
            raise ValueError(
                f"Insufficient payment. Expected: ₹{expected_total}, Received: ₹{payment_amount}. "
                f"Pending: ₹{expected_total - payment_amount}"
            )
        
        # Update membership
        membership.total_amount_paid = payment_amount
        membership.payment_transaction_id = payment_transaction_id
        
        if membership.is_expedited:
            # EC-004: Expedited - immediate approval
            membership.status = 'ACTIVE'
            membership.approved_at = datetime.utcnow()
            membership.expedite_paid_at = datetime.utcnow()
            logger.info(f"Gold Premium membership {membership_id} ACTIVE (expedited)")
        else:
            # Regular flow - pending approval (15 days)
            membership.status = 'PENDING_APPROVAL'
            logger.info(
                f"Gold Premium membership {membership_id} pending approval. "
                f"Auto-approve on {membership.auto_approve_date}"
            )
        
        await db.commit()
        await db.refresh(membership)
        
        return {
            "membership_id": str(membership.id),
            "status": membership.status,
            "payment_received": float(payment_amount),
            "approved_at": membership.approved_at.isoformat() if membership.approved_at else None,
            "auto_approve_date": membership.auto_approve_date.isoformat() if membership.auto_approve_date else None,
            "valid_from": membership.valid_from.isoformat() if membership.valid_from else None,
            "valid_until": membership.valid_until.isoformat() if membership.valid_until else None,
            "message": "Payment successful. " + (
                "Membership activated immediately!" if membership.is_expedited 
                else f"Membership will auto-activate on {membership.auto_approve_date.date()}"
            )
        }
    
    async def process_auto_approvals(self, db: AsyncSession) -> int:
        """
        Auto-approve memberships after 15 days
        Run as scheduled job
        EC-009: Queue-based processing
        """
        from app.models.database import GoldPremiumMembership
        
        # Find memberships pending auto-approval
        query = select(GoldPremiumMembership).where(
            and_(
                GoldPremiumMembership.status == 'PENDING_APPROVAL',
                GoldPremiumMembership.auto_approve_date <= datetime.utcnow()
            )
        )
        
        result = await db.execute(query)
        pending_memberships = result.scalars().all()
        
        approved_count = 0
        for membership in pending_memberships:
            membership.status = 'ACTIVE'
            membership.approved_at = datetime.utcnow()
            approved_count += 1
            
            logger.info(
                f"Auto-approved Gold Premium membership {membership.id} "
                f"for owner {membership.owner_id}"
            )
        
        if approved_count > 0:
            await db.commit()
        
        return approved_count
    
    async def renew_membership(
        self,
        owner_id: str,
        membership_id: str,
        is_expedited: bool,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Renew existing membership
        EC-005: Calculate based on current active vehicles
        EC-006: Early renewal extends from current expiry
        """
        from app.models.database import GoldPremiumMembership, Vehicle
        
        query = select(GoldPremiumMembership).where(
            and_(
                GoldPremiumMembership.id == membership_id,
                GoldPremiumMembership.owner_id == owner_id
            )
        )
        result = await db.execute(query)
        membership = result.scalar_one_or_none()
        
        if not membership:
            raise ValueError("Membership not found")
        
        # EC-006: Allow early renewal
        if membership.status == 'ACTIVE':
            # Count current active vehicles
            vehicles_query = select(Vehicle).where(
                and_(
                    Vehicle.owner_id == owner_id,
                    Vehicle.status.in_(['ACTIVE', 'DELEGATED'])
                )
            )
            vehicles_result = await db.execute(vehicles_query)
            active_vehicles = vehicles_result.scalars().all()
            vehicle_count = len(active_vehicles)
            
            if vehicle_count < 2:
                raise ValueError("You need at least 2 active vehicles to renew")
            
            # Calculate renewal fee - EC-005
            renewal_amount = membership.renewal_fee_per_vehicle * vehicle_count
            
            # EC-006: New period starts from current expiry
            new_valid_from = membership.valid_until
            new_valid_until = new_valid_from + timedelta(days=30 * membership.membership_duration_months)
            
            logger.info(
                f"Renewal for membership {membership_id}: {vehicle_count} vehicles, "
                f"₹{renewal_amount}, extends to {new_valid_until}"
            )
            
            return {
                "membership_id": str(membership.id),
                "vehicle_count": vehicle_count,
                "renewal_amount": float(renewal_amount),
                "current_expiry": membership.valid_until.isoformat(),
                "new_expiry": new_valid_until.isoformat(),
                "status": "PENDING_RENEWAL_PAYMENT",
                "message": f"Renewal fee: ₹{renewal_amount} for {vehicle_count} vehicles. "
                          f"Membership will extend to {new_valid_until.date()}"
            }
        
        elif membership.status == 'EXPIRED':
            # EC-007: Expired membership - can renew or wait 15 days
            days_since_expiry = (datetime.utcnow() - membership.valid_until).days
            
            if days_since_expiry <= 15:
                # Grace period - allow renewal
                vehicles_query = select(Vehicle).where(
                    and_(
                        Vehicle.owner_id == owner_id,
                        Vehicle.status.in_(['ACTIVE', 'INACTIVE'])
                    )
                )
                vehicles_result = await db.execute(vehicles_query)
                active_vehicles = vehicles_result.scalars().all()
                vehicle_count = len(active_vehicles)
                
                renewal_amount = membership.renewal_fee_per_vehicle * vehicle_count
                
                return {
                    "membership_id": str(membership.id),
                    "vehicle_count": vehicle_count,
                    "renewal_amount": float(renewal_amount),
                    "grace_period": True,
                    "status": "PENDING_RENEWAL_PAYMENT",
                    "message": f"Grace period renewal: ₹{renewal_amount}"
                }
            else:
                # Need to wait 15 days or apply fresh
                raise ValueError(
                    f"Membership expired {days_since_expiry} days ago. "
                    "You can either apply for a new membership or wait for auto-approval (15 days)."
                )
        
        else:
            raise ValueError(f"Cannot renew membership with status: {membership.status}")
    
    async def check_membership_validity(
        self,
        owner_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Check if owner has valid Gold Premium membership"""
        from app.models.database import GoldPremiumMembership
        
        query = select(GoldPremiumMembership).where(
            GoldPremiumMembership.owner_id == owner_id
        ).order_by(GoldPremiumMembership.created_at.desc())
        
        result = await db.execute(query)
        membership = result.scalar_one_or_none()
        
        if not membership:
            return {
                "has_membership": False,
                "status": None,
                "message": "No Gold Premium membership found"
            }
        
        # Check expiry - EC-002
        if membership.status == 'ACTIVE':
            if membership.valid_until < datetime.utcnow():
                # Expired
                membership.status = 'EXPIRED'
                await db.commit()
                
                return {
                    "has_membership": True,
                    "status": "EXPIRED",
                    "expired_at": membership.valid_until.isoformat(),
                    "grace_period_ends": (membership.valid_until + timedelta(days=7)).isoformat(),
                    "message": "Membership expired. 7-day grace period for existing delegations."
                }
            
            # Check 7-day advance warning
            days_until_expiry = (membership.valid_until - datetime.utcnow()).days
            if days_until_expiry <= 7:
                return {
                    "has_membership": True,
                    "status": "ACTIVE",
                    "valid_until": membership.valid_until.isoformat(),
                    "days_remaining": days_until_expiry,
                    "warning": f"Membership expires in {days_until_expiry} days. Please renew.",
                    "can_create_delegations": True
                }
            
            return {
                "has_membership": True,
                "status": "ACTIVE",
                "valid_until": membership.valid_until.isoformat(),
                "can_create_delegations": True
            }
        
        return {
            "has_membership": True,
            "status": membership.status,
            "can_create_delegations": False,
            "message": f"Membership status: {membership.status}"
        }
    
    async def get_membership_privileges(self, db: AsyncSession) -> List[Dict[str, Any]]:
        """Get configurable Gold Premium privileges"""
        from app.models.database import GoldMembershipPrivilege
        
        query = select(GoldMembershipPrivilege).where(
            GoldMembershipPrivilege.is_active == True
        )
        
        result = await db.execute(query)
        privileges = result.scalars().all()
        
        # Default privileges if none configured
        if not privileges:
            default_privileges = [
                {
                    "code": "MULTI_VEHICLE_DELEGATION",
                    "title": "Multi-Vehicle Power of Attorney",
                    "description": "Delegate vehicles to verified drivers with time-bound access"
                },
                {
                    "code": "ZERO_COMMISSION_DEFAULT",
                    "title": "Zero Commission (Default)",
                    "description": "0% platform commission on owner's earnings (configurable)"
                },
                {
                    "code": "PRIORITY_SUPPORT",
                    "title": "Priority Customer Support",
                    "description": "24/7 priority support for fleet management issues"
                },
                {
                    "code": "ADVANCED_ANALYTICS",
                    "title": "Advanced Fleet Analytics",
                    "description": "Detailed reports on vehicle utilization, earnings, driver performance"
                },
                {
                    "code": "BULK_OPERATIONS",
                    "title": "Bulk Vehicle Operations",
                    "description": "Add, update, delegate multiple vehicles in one action"
                },
                {
                    "code": "CUSTOM_INSURANCE_PLANS",
                    "title": "Custom Insurance Plans",
                    "description": "Access to fleet insurance partners with better rates"
                },
                {
                    "code": "EXPEDITED_VERIFICATION",
                    "title": "Expedited Vehicle Verification",
                    "description": "Fast-track verification for new vehicles (₹2,500/vehicle)"
                },
                {
                    "code": "API_ACCESS",
                    "title": "API Access for Integration",
                    "description": "Integrate your fleet management systems with Navigate APIs"
                }
            ]
            
            return default_privileges
        
        return [
            {
                "code": p.privilege_code,
                "title": p.title,
                "description": p.description,
                "config": p.config
            }
            for p in privileges
        ]


# Singleton instance
gold_membership_engine = GoldMembershipEngine()
