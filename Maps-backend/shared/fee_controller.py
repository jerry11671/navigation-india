"""
Fee Controller - Dynamic Safety Fee & Commission Engine.

Centralized logic for calculating safety fees and commissions with BAU safe-fail.
"""

import os
from typing import Dict, Any, Optional, Tuple
from datetime import datetime

from domain.financial_entities import (
    SafetyFeeConfig, CommissionConfig, FinancialConfig,
    VehicleType, InsuranceStatus, CommissionType
)
from shared.logger import logger
from shared.resilience import generate_trace_id, ErrorCodes
from shared.circuit_breaker import get_circuit_breaker, CircuitBreakerOpenError


class FeeController:
    """
    Fee Controller for dynamic safety fee and commission calculations.
    
    Implements BAU safe-fail logic and guardrails.
    """
    
    def __init__(self, repo, logger_instance):
        """
        Initialize Fee Controller.
        
        Args:
            repo: Repository adapter for config storage
            logger_instance: Logger instance
        """
        self.repo = repo
        self.logger = logger_instance
        self.config_cache: Optional[FinancialConfig] = None
        self.config_cache_ttl = 300  # 5 minutes
        self.config_cache_time: Optional[float] = None
        self.config_circuit = get_circuit_breaker("financial_config", logger=logger_instance)
    
    def get_financial_config(self, force_refresh: bool = False) -> FinancialConfig:
        """
        Get financial configuration with caching.
        
        Args:
            force_refresh: Force refresh from repository
            
        Returns:
            Financial configuration
            
        Raises:
            ValueError: If config is invalid
        """
        import time
        
        # Check cache
        if (
            not force_refresh and
            self.config_cache and
            self.config_cache_time and
            (time.time() - self.config_cache_time) < self.config_cache_ttl
        ):
            return self.config_cache
        
        # Check circuit breaker
        if self.config_circuit.is_open():
            self.logger.warning("Financial config circuit breaker open, using cached config")
            if self.config_cache:
                return self.config_cache
            # Fallback to default config
            return self._get_default_config()
        
        try:
            # Load from repository
            config_data = self.repo.get_key("financial_config")
            
            if not config_data:
                # No config found, use defaults
                default_config = self._get_default_config()
                self._save_config(default_config)
                return default_config
            
            # Parse config
            config = FinancialConfig(**config_data)
            
            # Validate
            if not config.safety_fee.validate():
                self.logger.error("Invalid safety fee config, using defaults")
                return self._get_default_config()
            
            # Cache
            self.config_cache = config
            self.config_cache_time = time.time()
            
            return config
            
        except Exception as e:
            self.logger.error(f"Failed to load financial config: {e}")
            # Use cached config if available
            if self.config_cache:
                return self.config_cache
            # Fallback to default
            return self._get_default_config()
    
    def _get_default_config(self) -> FinancialConfig:
        """Get default financial configuration."""
        return FinancialConfig(
            safety_fee=SafetyFeeConfig(
                default_safety_fee=10.0,
                min_safety_fee=5.0,
                max_safety_fee=50.0
            ),
            commission=CommissionConfig(
                vehicle_rates={
                    VehicleType.SUV: 15.0,
                    VehicleType.SEDAN: 10.0,
                    VehicleType.HATCHBACK: 8.0,
                    VehicleType.AUTO: 12.0,
                    VehicleType.BIKE: 5.0
                },
                insurance_override_enabled=True,
                standard_commission=10.0
            )
        )
    
    def _save_config(self, config: FinancialConfig):
        """Save configuration to repository."""
        try:
            self.repo.set_key("financial_config", config.dict(), ttl=None)
        except Exception as e:
            self.logger.error(f"Failed to save financial config: {e}")
    
    def calculate_safety_fee(
        self,
        base_fare: float,
        trace_id: Optional[str] = None
    ) -> Tuple[float, Dict[str, Any]]:
        """
        Calculate safety fee with BAU safe-fail.
        
        Args:
            base_fare: Base fare amount
            trace_id: Trace ID for logging
            
        Returns:
            Tuple of (safety_fee, config_used)
        """
        if not trace_id:
            trace_id = generate_trace_id()
        
        try:
            config = self.get_financial_config()
            safety_config = config.safety_fee
            
            # Use default safety fee
            fee = safety_config.default_safety_fee
            
            # Clamp to bounds (guardrails)
            fee = safety_config.clamp_fee(fee)
            
            config_used = {
                "default_safety_fee": safety_config.default_safety_fee,
                "min_safety_fee": safety_config.min_safety_fee,
                "max_safety_fee": safety_config.max_safety_fee,
                "fee_applied": fee,
                "clamped": fee != safety_config.default_safety_fee
            }
            
            self.logger.info(
                f"Safety fee calculated: {fee} INR (trace_id: {trace_id})"
            )
            
            return fee, config_used
            
        except CircuitBreakerOpenError:
            # BAU Safe-Fail: Use min safety fee as fallback
            self.logger.critical(
                f"BAU BREAK: Financial config circuit breaker open, "
                f"using min safety fee fallback (trace_id: {trace_id})"
            )
            
            # Get cached config or default
            config = self.get_financial_config()
            min_fee = config.safety_fee.min_safety_fee
            
            return min_fee, {
                "default_safety_fee": min_fee,
                "min_safety_fee": min_fee,
                "max_safety_fee": min_fee * 2,
                "fee_applied": min_fee,
                "clamped": False,
                "fallback": True,
                "reason": "Config circuit breaker open"
            }
        
        except Exception as e:
            self.logger.error(f"Error calculating safety fee: {e}")
            # BAU Safe-Fail: Use min safety fee
            config = self.get_financial_config()
            min_fee = config.safety_fee.min_safety_fee
            
            return min_fee, {
                "default_safety_fee": min_fee,
                "min_safety_fee": min_fee,
                "max_safety_fee": min_fee * 2,
                "fee_applied": min_fee,
                "clamped": False,
                "fallback": True,
                "reason": str(e)
            }
    
    def calculate_commission(
        self,
        driver_gross_earnings: float,
        vehicle_type: VehicleType,
        insurance_status: InsuranceStatus,
        trace_id: Optional[str] = None
    ) -> Tuple[float, float, CommissionType, Dict[str, Any]]:
        """
        Calculate commission with insurance override.
        
        Args:
            driver_gross_earnings: Gross earnings before commission
            vehicle_type: Vehicle type
            insurance_status: Insurance compliance status
            trace_id: Trace ID for logging
            
        Returns:
            Tuple of (commission_percentage, commission_amount, commission_type, config_used)
        """
        if not trace_id:
            trace_id = generate_trace_id()
        
        try:
            config = self.get_financial_config()
            commission_config = config.commission
            
            # Get commission rate
            commission_pct, commission_type = commission_config.get_commission_rate(
                vehicle_type,
                insurance_status
            )
            
            # Calculate commission amount
            commission_amount = (driver_gross_earnings * commission_pct) / 100.0
            
            config_used = {
                "vehicle_type": vehicle_type.value,
                "insurance_status": insurance_status.value,
                "commission_percentage": commission_pct,
                "commission_type": commission_type.value,
                "vehicle_rate": commission_config.vehicle_rates.get(vehicle_type),
                "insurance_override_enabled": commission_config.insurance_override_enabled
            }
            
            # Handle timeout case
            if insurance_status == InsuranceStatus.TIMEOUT:
                self.logger.warning(
                    f"Insurance check timeout, using standard vehicle commission "
                    f"(trace_id: {trace_id})"
                )
                config_used["manual_audit_required"] = True
                config_used["audit_reason"] = "Insurance check timeout"
            
            self.logger.info(
                f"Commission calculated: {commission_pct}% ({commission_amount} INR) "
                f"for {vehicle_type.value} (trace_id: {trace_id})"
            )
            
            return commission_pct, commission_amount, commission_type, config_used
            
        except Exception as e:
            self.logger.error(f"Error calculating commission: {e}")
            # BAU Safe-Fail: Use standard commission
            config = self.get_financial_config()
            standard_pct = config.commission.standard_commission
            commission_amount = (driver_gross_earnings * standard_pct) / 100.0
            
            return standard_pct, commission_amount, CommissionType.STANDARD, {
                "vehicle_type": vehicle_type.value,
                "insurance_status": insurance_status.value,
                "commission_percentage": standard_pct,
                "commission_type": "STANDARD",
                "fallback": True,
                "reason": str(e),
                "manual_audit_required": True
            }
    
    def update_financial_config(
        self,
        admin_id: str,
        safety_fee: Optional[SafetyFeeConfig] = None,
        commission: Optional[CommissionConfig] = None,
        reason: Optional[str] = None
    ) -> FinancialConfig:
        """
        Update financial configuration with audit logging.
        
        Args:
            admin_id: Admin ID making the change
            safety_fee: New safety fee config (optional)
            commission: New commission config (optional)
            reason: Reason for change
            
        Returns:
            Updated financial configuration
        """
        trace_id = generate_trace_id()
        
        # Get current config
        current_config = self.get_financial_config()
        old_value = current_config.dict()
        
        # Update config
        if safety_fee:
            if not safety_fee.validate():
                raise ValueError("Invalid safety fee configuration")
            current_config.safety_fee = safety_fee
            config_type = "SAFETY_FEE"
        
        if commission:
            current_config.commission = commission
            config_type = "COMMISSION" if not safety_fee else "BOTH"
        
        current_config.last_updated = datetime.utcnow()
        current_config.last_updated_by = admin_id
        current_config.version += 1
        
        # Save to repository
        self._save_config(current_config)
        
        # Log change for Archivist
        change_log = {
            "change_id": trace_id,
            "admin_id": admin_id,
            "timestamp": datetime.utcnow().isoformat(),
            "config_type": config_type,
            "old_value": old_value,
            "new_value": current_config.dict(),
            "reason": reason
        }
        
        # Push to audit queue
        try:
            self.repo.queue_push("financial_config_changes", change_log)
        except Exception as e:
            self.logger.error(f"Failed to log config change: {e}")
        
        # Invalidate cache
        self.config_cache = None
        self.config_cache_time = None
        
        self.logger.info(
            f"Financial config updated by {admin_id} (trace_id: {trace_id})"
        )
        
        return current_config

