from __future__ import annotations

import json
import time
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

import redis

from app.core.config import AppConfig
from app.security.constitutional_guard import ConstitutionalGuard
from app.brain.c_suite.edge_case_handler import CSuiteEdgeCaseHandler
from app.core.redis_pool_manager import get_redis_pool_manager
from app.core.request_deduplicator import get_request_deduplicator
from app.core.structured_logger import create_logger, LogCategory


@dataclass
class FinancialReport:
    report_id: str
    period: str
    revenue: Decimal
    costs: Decimal
    profit: Decimal
    profit_margin: float
    cash_position: Decimal
    burn_rate: Decimal
    runway_days: int
    generated_at: float


@dataclass
class BudgetAllocation:
    category: str
    allocated: Decimal
    spent: Decimal
    remaining: Decimal
    variance_percent: float


class CFO:
    """
    Chief Financial Officer - The Treasurer
    
    Responsibilities:
    - Financial planning and budgeting
    - Cash flow management
    - Profitability analysis
    - ROI calculations
    - Revenue forecasting
    - Cost optimization
    - Financial risk assessment
    - Tax strategy coordination
    
    Autonomous Actions:
    - Daily cash flow monitoring
    - Budget variance analysis
    - Profitability reports
    - Cost anomaly detection
    
    Requires Chairman Approval:
    - Budget allocation changes
    - Major investments
    - Debt/financing decisions
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[3]
        self._reports_path = base_dir / "financial_reports.json"
        self._budgets_path = base_dir / "budget_allocations.json"
        self._reports: List[Dict[str, Any]] = []
        self._redis_pool_manager = get_redis_pool_manager(self.config.redis_url) if self.config.redis_url else None
        self._request_deduplicator = None
        self._report_cache_ttl = 300  # 5 minutes
        self.logger = create_logger("CFO", LogCategory.AGENT)
        self._load_data()
        
        self.logger.agent_started()

    async def generate_daily_report(self) -> FinancialReport:
        """
        Generate daily financial report.
        
        Reads from Redis:
        - master_vault:{ride_id} for revenue/profit
        - financial_silo:* for costs
        
        OPTIMIZATION: Cached for 5 minutes to prevent expensive recalculation.
        """
        if not self.config.redis_url:
            return self._generate_placeholder_report()

        try:
            r = redis.from_url(self.config.redis_url, decode_responses=True)
            
            # Check cache first
            cache_key = "cfo:daily_report"
            cached = r.get(cache_key)
            if cached:
                try:
                    cached_data = json.loads(cached)
                    print("📊 CFO: Returning cached daily report")
                    return FinancialReport(
                        report_id=cached_data["report_id"],
                        period=cached_data["period"],
                        revenue=Decimal(cached_data["revenue"]),
                        costs=Decimal(cached_data["costs"]),
                        profit=Decimal(cached_data["profit"]),
                        profit_margin=cached_data["profit_margin"],
                        cash_position=Decimal(cached_data["cash_position"]),
                        burn_rate=Decimal(cached_data["burn_rate"]),
                        runway_days=cached_data["runway_days"],
                        generated_at=cached_data["generated_at"],
                    )
                except Exception:
                    pass
            
            # Calculate revenue from last 24 hours
            revenue, costs, profit = await self._calculate_daily_financials(r)
            
            # Calculate cash position and runway
            cash_position = await self._get_cash_position(r)
            burn_rate = await self._calculate_burn_rate(r)
            runway_days = int(cash_position / burn_rate) if burn_rate > 0 else 9999
            
            # Calculate profit margin
            profit_margin = float(profit / revenue * 100) if revenue > 0 else 0.0
            
            r.close()
            
            report = FinancialReport(
                report_id=f"daily_{int(time.time())}",
                period="DAILY",
                revenue=revenue,
                costs=costs,
                profit=profit,
                profit_margin=profit_margin,
                cash_position=cash_position,
                burn_rate=burn_rate,
                runway_days=runway_days,
                generated_at=time.time(),
            )
            
            self._save_report(report)
            
            # Cache report for 5 minutes
            cache_data = {
                "report_id": report.report_id,
                "period": report.period,
                "revenue": str(report.revenue),
                "costs": str(report.costs),
                "profit": str(report.profit),
                "profit_margin": report.profit_margin,
                "cash_position": str(report.cash_position),
                "burn_rate": str(report.burn_rate),
                "runway_days": report.runway_days,
                "generated_at": report.generated_at,
            }
            r.setex(cache_key, self._report_cache_ttl, json.dumps(cache_data))
            
            print(f"📊 CFO: Daily Financial Report (cached for {self._report_cache_ttl}s)")
            print(f"   Revenue: ₹{revenue:,.2f}")
            print(f"   Costs: ₹{costs:,.2f}")
            print(f"   Profit: ₹{profit:,.2f} ({profit_margin:.2f}%)")
            print(f"   Cash Position: ₹{cash_position:,.2f}")
            print(f"   Runway: {runway_days} days")
            
            return report

        except Exception as e:
            print(f"❌ CFO: Failed to generate report: {e}")
            return self._generate_placeholder_report()

    async def _calculate_daily_financials(self, r: redis.Redis) -> tuple[Decimal, Decimal, Decimal]:
        """
        Calculate revenue, costs, and profit from last 24 hours.
        """
        # Get rides from last 24 hours
        twenty_four_hours_ago_ms = int((time.time() - 24 * 3600) * 1000)
        
        events = r.xrevrange("stream:rides", count=10000)
        
        total_revenue = Decimal("0")
        total_costs = Decimal("0")
        
        for event_id, fields in events:
            try:
                event_ts_ms = int(event_id.split("-")[0])
                if event_ts_ms < twenty_four_hours_ago_ms:
                    break
                
                ride_id = fields.get("ride_id") or fields.get("auction_id")
                if not ride_id:
                    continue
                
                # Fetch master vault
                vault_data = r.get(f"master_vault:{ride_id}")
                if vault_data:
                    vault = json.loads(vault_data)
                    
                    platform_revenue = Decimal(str(vault.get("platform_revenue", 0)))
                    driver_earnings = Decimal(str(vault.get("driver_net_earnings", 0)))
                    
                    total_revenue += platform_revenue
                    total_costs += driver_earnings
            
            except Exception:
                continue
        
        profit = total_revenue - total_costs
        
        return total_revenue, total_costs, profit

    async def _get_cash_position(self, r: redis.Redis) -> Decimal:
        """
        Get current cash position.
        
        In production, this would read from accounting system.
        """
        # Placeholder: Read from Redis key or external accounting API
        cash_key = "financial:cash_position"
        cash_str = r.get(cash_key)
        
        if cash_str:
            return Decimal(cash_str)
        
        # Default placeholder
        return Decimal("5000000")  # ₹5M

    async def _calculate_burn_rate(self, r: redis.Redis) -> Decimal:
        """
        Calculate daily burn rate (costs - revenue).
        """
        # Get average daily costs from last 7 days
        # Placeholder: In production, calculate from actual data
        return Decimal("200000")  # ₹200k/day

    async def generate_geographic_report(
        self, *, level: str = "city", region: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate comprehensive geographic financial report.
        
        Args:
            level: "city", "district", or "state"
            region: Specific region to analyze (optional, returns all if None)
        
        Returns:
            Financial breakdown by geographic region
        
        OPTIMIZATION: Cached for 5 minutes per level/region combination.
        """
        if not self.config.redis_url:
            return self._generate_placeholder_geographic_report(level, region)

        # Check cache first
        cache_key = f"cfo:geo_report:{level}:{region or 'all'}"
        try:
            r = redis.from_url(self.config.redis_url, decode_responses=True)
            cached = r.get(cache_key)
            if cached:
                print(f"📊 CFO: Returning cached geographic report ({level})")
                return json.loads(cached)
        except Exception:
            pass

        try:
            r = redis.from_url(self.config.redis_url, decode_responses=True)
            
            # Get rides from last 24 hours
            twenty_four_hours_ago_ms = int((time.time() - 24 * 3600) * 1000)
            events = r.xrevrange("stream:rides", count=10000)
            
            # Aggregate by region
            regional_data: Dict[str, Dict[str, Decimal]] = {}
            
            for event_id, fields in events:
                try:
                    event_ts_ms = int(event_id.split("-")[0])
                    if event_ts_ms < twenty_four_hours_ago_ms:
                        break
                    
                    ride_id = fields.get("ride_id") or fields.get("auction_id")
                    if not ride_id:
                        continue
                    
                    # Fetch master vault
                    vault_data = r.get(f"master_vault:{ride_id}")
                    if not vault_data:
                        continue
                    
                    vault = json.loads(vault_data)
                    
                    # Extract geographic info (from payload or separate geo key)
                    geo_info = self._extract_geo_info(r, ride_id, fields)
                    region_key = geo_info.get(level, "Unknown")
                    
                    # Edge case: Skip rides with missing geo data (don't pollute reports with "Unknown")
                    if region_key == "Unknown":
                        continue
                    
                    if region and region_key != region:
                        continue
                    
                    # Initialize region if new
                    if region_key not in regional_data:
                        regional_data[region_key] = {
                            "revenue": Decimal("0"),
                            "costs": Decimal("0"),
                            "rides": 0,
                        }
                    
                    # Aggregate financials
                    platform_revenue = Decimal(str(vault.get("navigate_total_revenue", 0)))
                    driver_earnings = Decimal(str(vault.get("driver_net_earnings", 0)))
                    
                    regional_data[region_key]["revenue"] += platform_revenue
                    regional_data[region_key]["costs"] += driver_earnings
                    regional_data[region_key]["rides"] += 1
                
                except Exception as e:
                    continue
            
            r.close()
            
            # Calculate metrics for each region
            report = {
                "level": level,
                "period": "last_24_hours",
                "regions": {},
            }
            
            for region_key, data in regional_data.items():
                profit = data["revenue"] - data["costs"]
                profit_margin = float(profit / data["revenue"] * 100) if data["revenue"] > 0 else 0.0
                
                report["regions"][region_key] = {
                    "revenue": float(data["revenue"]),
                    "costs": float(data["costs"]),
                    "profit": float(profit),
                    "profit_margin": profit_margin,
                    "rides_completed": data["rides"],
                    "revenue_per_ride": float(data["revenue"] / data["rides"]) if data["rides"] > 0 else 0.0,
                }
            
            # Cache report
            try:
                r.setex(cache_key, self._report_cache_ttl, json.dumps(report))
            except Exception:
                pass
            
            return report

        except Exception as e:
            print(f"❌ CFO: Geographic report failed: {e}")
            return self._generate_placeholder_geographic_report(level, region)

    async def generate_vehicle_type_report(self) -> Dict[str, Any]:
        """
        Generate financial report by vehicle type.
        
        Returns profitability analysis for each vehicle type:
        - SEDAN, SUV, HATCHBACK, AUTO, BIKE
        
        OPTIMIZATION: Cached for 5 minutes.
        """
        if not self.config.redis_url:
            return self._generate_placeholder_vehicle_report()

        # Check cache first
        cache_key = "cfo:vehicle_report"
        try:
            r = redis.from_url(self.config.redis_url, decode_responses=True)
            cached = r.get(cache_key)
            if cached:
                print("📊 CFO: Returning cached vehicle report")
                return json.loads(cached)
        except Exception:
            pass

        try:
            r = redis.from_url(self.config.redis_url, decode_responses=True)
            
            # Get rides from last 24 hours
            twenty_four_hours_ago_ms = int((time.time() - 24 * 3600) * 1000)
            events = r.xrevrange("stream:rides", count=10000)
            
            # Aggregate by vehicle type
            vehicle_data: Dict[str, Dict[str, Decimal]] = {}
            
            for event_id, fields in events:
                try:
                    event_ts_ms = int(event_id.split("-")[0])
                    if event_ts_ms < twenty_four_hours_ago_ms:
                        break
                    
                    ride_id = fields.get("ride_id") or fields.get("auction_id")
                    if not ride_id:
                        continue
                    
                    # Fetch master vault
                    vault_data = r.get(f"master_vault:{ride_id}")
                    if not vault_data:
                        continue
                    
                    # Edge case: Validate JSON
                    try:
                        vault = json.loads(vault_data)
                    except json.JSONDecodeError:
                        print(f"⚠️ CFO: Corrupted vault for {ride_id}. Skipping.")
                        continue
                    
                    vehicle_type = vault.get("vehicle_type", "UNKNOWN")
                    
                    # Edge case: Validate vehicle type is valid
                    valid_types = ["SEDAN", "SUV", "HATCHBACK", "AUTO", "BIKE"]
                    if vehicle_type not in valid_types:
                        print(f"⚠️ CFO: Invalid vehicle type '{vehicle_type}' for {ride_id}. Skipping.")
                        continue
                    
                    # Initialize vehicle type if new
                    if vehicle_type not in vehicle_data:
                        vehicle_data[vehicle_type] = {
                            "revenue": Decimal("0"),
                            "costs": Decimal("0"),
                            "rides": 0,
                            "commission_collected": Decimal("0"),
                            "safety_fees": Decimal("0"),
                        }
                    
                    # Aggregate financials
                    platform_revenue = Decimal(str(vault.get("navigate_total_revenue", 0)))
                    driver_earnings = Decimal(str(vault.get("driver_net_earnings", 0)))
                    commission = Decimal(str(vault.get("navigate_commission", 0)))
                    safety_fee = Decimal(str(vault.get("safety_fee", 0)))
                    
                    vehicle_data[vehicle_type]["revenue"] += platform_revenue
                    vehicle_data[vehicle_type]["costs"] += driver_earnings
                    vehicle_data[vehicle_type]["rides"] += 1
                    vehicle_data[vehicle_type]["commission_collected"] += commission
                    vehicle_data[vehicle_type]["safety_fees"] += safety_fee
                
                except Exception:
                    continue
            
            r.close()
            
            # Calculate metrics for each vehicle type
            report = {
                "period": "last_24_hours",
                "vehicle_types": {},
            }
            
            for vehicle_type, data in vehicle_data.items():
                profit = data["revenue"] - data["costs"]
                profit_margin = float(profit / data["revenue"] * 100) if data["revenue"] > 0 else 0.0
                
                report["vehicle_types"][vehicle_type] = {
                    "revenue": float(data["revenue"]),
                    "costs": float(data["costs"]),
                    "profit": float(profit),
                    "profit_margin": profit_margin,
                    "rides_completed": data["rides"],
                    "revenue_per_ride": float(data["revenue"] / data["rides"]) if data["rides"] > 0 else 0.0,
                    "commission_collected": float(data["commission_collected"]),
                    "safety_fees_collected": float(data["safety_fees"]),
                    "avg_commission_per_ride": float(data["commission_collected"] / data["rides"]) if data["rides"] > 0 else 0.0,
                }
            
            # Cache report
            try:
                r.setex(cache_key, self._report_cache_ttl, json.dumps(report))
            except Exception:
                pass
            
            return report

        except Exception as e:
            print(f"❌ CFO: Vehicle type report failed: {e}")
            return self._generate_placeholder_vehicle_report()

    def _extract_geo_info(self, r: redis.Redis, ride_id: str, fields: Dict[str, Any]) -> Dict[str, str]:
        """
        Extract geographic information for a ride.
        
        Returns: {"city": "Mumbai", "district": "Mumbai Suburban", "state": "Maharashtra"}
        """
        # Try to get from ride payload
        payload_str = fields.get("payload")
        if payload_str:
            try:
                payload = json.loads(payload_str)
                if "city" in payload or "pickup_city" in payload:
                    return {
                        "city": payload.get("city") or payload.get("pickup_city", "Unknown"),
                        "district": payload.get("district", "Unknown"),
                        "state": payload.get("state", "Unknown"),
                    }
            except Exception:
                pass
        
        # Try to get from separate geo key
        geo_key = f"geo:ride:{ride_id}"
        geo_data = r.get(geo_key)
        if geo_data:
            try:
                geo = json.loads(geo_data)
                return {
                    "city": geo.get("city", "Unknown"),
                    "district": geo.get("district", "Unknown"),
                    "state": geo.get("state", "Unknown"),
                }
            except Exception:
                pass
        
        # Default fallback
        return {"city": "Unknown", "district": "Unknown", "state": "Unknown"}

    def _generate_placeholder_geographic_report(self, level: str, region: Optional[str]) -> Dict[str, Any]:
        """
        Generate placeholder geographic report.
        """
        return {
            "level": level,
            "period": "last_24_hours",
            "regions": {
                "Mumbai": {
                    "revenue": 500000.0,
                    "costs": 450000.0,
                    "profit": 50000.0,
                    "profit_margin": 10.0,
                    "rides_completed": 1500,
                    "revenue_per_ride": 333.33,
                },
                "Delhi": {
                    "revenue": 400000.0,
                    "costs": 370000.0,
                    "profit": 30000.0,
                    "profit_margin": 7.5,
                    "rides_completed": 1200,
                    "revenue_per_ride": 333.33,
                },
            },
        }

    def _generate_placeholder_vehicle_report(self) -> Dict[str, Any]:
        """
        Generate placeholder vehicle type report.
        """
        return {
            "period": "last_24_hours",
            "vehicle_types": {
                "SEDAN": {
                    "revenue": 300000.0,
                    "costs": 270000.0,
                    "profit": 30000.0,
                    "profit_margin": 10.0,
                    "rides_completed": 900,
                    "revenue_per_ride": 333.33,
                    "commission_collected": 27000.0,
                    "safety_fees_collected": 3000.0,
                    "avg_commission_per_ride": 30.0,
                },
                "SUV": {
                    "revenue": 200000.0,
                    "costs": 170000.0,
                    "profit": 30000.0,
                    "profit_margin": 15.0,
                    "rides_completed": 400,
                    "revenue_per_ride": 500.0,
                    "commission_collected": 25500.0,
                    "safety_fees_collected": 4500.0,
                    "avg_commission_per_ride": 63.75,
                },
                "AUTO": {
                    "revenue": 100000.0,
                    "costs": 88000.0,
                    "profit": 12000.0,
                    "profit_margin": 12.0,
                    "rides_completed": 800,
                    "revenue_per_ride": 125.0,
                    "commission_collected": 10560.0,
                    "safety_fees_collected": 1440.0,
                    "avg_commission_per_ride": 13.2,
                },
                "BIKE": {
                    "revenue": 50000.0,
                    "costs": 47500.0,
                    "profit": 2500.0,
                    "profit_margin": 5.0,
                    "rides_completed": 500,
                    "revenue_per_ride": 100.0,
                    "commission_collected": 2375.0,
                    "safety_fees_collected": 125.0,
                    "avg_commission_per_ride": 4.75,
                },
            },
        }

    def calculate_roi(
        self, *, investment: float, projected_returns: Dict[str, float], risk_level: str
    ) -> Dict[str, Any]:
        """
        Calculate ROI for chairman approval requests.
        
        Args:
            investment: Amount to invest
            projected_returns: {"year_1": 50000, "year_2": 100000}
            risk_level: LOW, MEDIUM, HIGH
        
        Returns:
            ROI analysis with payback period and risk-adjusted return
        """
        total_return = sum(projected_returns.values())
        roi_percent = (total_return - investment) / investment * 100 if investment > 0 else 0
        
        # Calculate payback period
        cumulative = 0
        payback_years = 0
        for year, returns in sorted(projected_returns.items()):
            cumulative += returns
            payback_years += 1
            if cumulative >= investment:
                break
        
        # Risk adjustment
        risk_multipliers = {"LOW": 1.0, "MEDIUM": 0.8, "HIGH": 0.6}
        risk_adjusted_roi = roi_percent * risk_multipliers.get(risk_level, 0.8)
        
        recommendation = "APPROVE" if risk_adjusted_roi > 15 else "REJECT"
        
        return {
            "investment": investment,
            "total_return": total_return,
            "roi_percent": roi_percent,
            "risk_adjusted_roi": risk_adjusted_roi,
            "payback_years": payback_years,
            "risk_level": risk_level,
            "recommendation": recommendation,
            "reasoning": f"Risk-adjusted ROI: {risk_adjusted_roi:.1f}%. Payback: {payback_years} years.",
        }

    def monitor_budget_variance(self) -> List[BudgetAllocation]:
        """
        Monitor budget variance across categories.
        
        Alerts if any category exceeds budget by > 10%.
        """
        variances = []
        
        for category, allocation in self._budgets.items():
            if allocation.variance_percent > 10:
                print(f"⚠️ CFO: Budget variance alert - {category}")
                print(f"   Allocated: ₹{allocation.allocated:,.2f}")
                print(f"   Spent: ₹{allocation.spent:,.2f}")
                print(f"   Variance: {allocation.variance_percent:.1f}%")
                variances.append(allocation)
        
        return variances

    def forecast_revenue(self, *, months: int = 3) -> Dict[str, Any]:
        """
        Forecast revenue for next N months.
        
        Uses historical data and growth trends.
        """
        # Placeholder: In production, use time series forecasting
        current_monthly_revenue = 15000000  # ₹15M/month
        growth_rate = 0.04  # 4% monthly growth
        
        forecast = {}
        for month in range(1, months + 1):
            projected = current_monthly_revenue * ((1 + growth_rate) ** month)
            forecast[f"month_{month}"] = projected
        
        return {
            "forecast_period_months": months,
            "current_monthly_revenue": current_monthly_revenue,
            "growth_rate": growth_rate,
            "forecast": forecast,
            "total_projected": sum(forecast.values()),
        }

    def _generate_placeholder_report(self) -> FinancialReport:
        """
        Generate placeholder report when Redis unavailable.
        """
        return FinancialReport(
            report_id=f"daily_{int(time.time())}",
            period="DAILY",
            revenue=Decimal("500000"),
            costs=Decimal("450000"),
            profit=Decimal("50000"),
            profit_margin=10.0,
            cash_position=Decimal("5000000"),
            burn_rate=Decimal("200000"),
            runway_days=25,
            generated_at=time.time(),
        )

    def _save_report(self, report: FinancialReport) -> None:
        """
        Save financial report to disk.
        """
        record = {
            "report_id": report.report_id,
            "period": report.period,
            "revenue": str(report.revenue),
            "costs": str(report.costs),
            "profit": str(report.profit),
            "profit_margin": report.profit_margin,
            "cash_position": str(report.cash_position),
            "burn_rate": str(report.burn_rate),
            "runway_days": report.runway_days,
            "generated_at": report.generated_at,
        }
        
        self._reports.append(record)
        
        # Keep only last 365 days
        if len(self._reports) > 365:
            self._reports = self._reports[-365:]
        
        self._reports_path.parent.mkdir(parents=True, exist_ok=True)
        self._reports_path.write_text(json.dumps(self._reports, indent=2), encoding="utf-8")

    def _get_redis_connection(self) -> redis.Redis:
        """
        Get Redis connection with pooling to prevent exhaustion.
        
        Edge case: Connection pool exhaustion under high load.
        """
        if self._redis_connection_pool is None:
            self._redis_connection_pool = redis.ConnectionPool.from_url(
                self.config.redis_url,
                max_connections=50,
                decode_responses=True
            )
        
        return redis.Redis(connection_pool=self._redis_connection_pool)

    def _load_data(self) -> None:
        """
        Load financial reports and budgets.
        """
        if self._reports_path.exists():
            try:
                self._reports = json.loads(self._reports_path.read_text(encoding="utf-8"))
            except Exception:
                self._reports = []
        
        if self._budgets_path.exists():
            try:
                data = json.loads(self._budgets_path.read_text(encoding="utf-8"))
                self._budgets = {
                    k: BudgetAllocation(
                        category=v["category"],
                        allocated=Decimal(v["allocated"]),
                        spent=Decimal(v["spent"]),
                        remaining=Decimal(v["remaining"]),
                        variance_percent=v["variance_percent"],
                    )
                    for k, v in data.items()
                }
            except Exception:
                self._budgets = {}
