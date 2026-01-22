"""
Compliance Audit Agent - Daily background worker for document gap scanning.

This agent:
- Runs daily compliance audits
- Checks insurance gaps (Health ₹5L, Term ₹10L)
- Suspends drivers with expired documents
- Flags capacity violations (12-hour daily limit)
- Checks police verification annually
"""

import asyncio
import os
import uuid
from contextlib import asynccontextmanager
from typing import Dict, Optional, Any, List
from datetime import datetime, timedelta

from fastapi import FastAPI
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from domain.interfaces import IRepository, ILogger
from domain.registration_entities import Driver, DriverStatus, DocumentType
from domain.compliance_entities import (
    ComplianceIssue, ComplianceIssueType, ComplianceSeverity
)
from domain.badge_entities import (
    DriverBadge, DocumentRecord, DocumentType as BadgeDocumentType,
    DocumentStatus, DriverComplianceStatus
)
from shared.factory import ServiceFactory
from shared.openapi_config import get_openapi_config
from shared.badge_generator import BadgeGenerator
from shared.document_expiry import (
    extract_and_store_document_expiries,
    get_document_expiry_warnings
)


# ============================================================================
# Compliance Constants
# ============================================================================

HEALTH_INSURANCE_MIN_COVERAGE = 500000  # ₹5L
TERM_INSURANCE_MIN_COVERAGE = 1000000  # ₹10L
MAX_DAILY_HOURS = 12  # Regulatory limit
POLICE_VERIFICATION_VALIDITY_DAYS = 365  # 1 year


# ============================================================================
# Compliance Logic
# ============================================================================

def check_insurance_gaps(driver: Driver) -> List[ComplianceIssue]:
    """
    Check for insurance gaps (Health ₹5L, Term ₹10L).
    
    Returns:
        List of compliance issues (NON_BLOCKING_WARNING until hard deadline)
    """
    issues = []
    
    # Check health insurance
    if not driver.health_insurance:
        issues.append(ComplianceIssue(
            issue_id=str(uuid.uuid4()),
            driver_id=driver.driver_id,
            issue_type=ComplianceIssueType.INSURANCE_GAP,
            severity=ComplianceSeverity.NON_BLOCKING_WARNING,
            description=f"Health Insurance missing (required: ₹{HEALTH_INSURANCE_MIN_COVERAGE:,})",
            document_type="HEALTH_INSURANCE",
            metadata={"required_coverage": HEALTH_INSURANCE_MIN_COVERAGE}
        ))
    else:
        # Check coverage amount from metadata
        coverage = driver.health_insurance.metadata.get("coverage_amount", 0)
        if coverage < HEALTH_INSURANCE_MIN_COVERAGE:
            issues.append(ComplianceIssue(
                issue_id=str(uuid.uuid4()),
                driver_id=driver.driver_id,
                issue_type=ComplianceIssueType.INSURANCE_GAP,
                severity=ComplianceSeverity.NON_BLOCKING_WARNING,
                description=f"Health Insurance coverage insufficient: ₹{coverage:,} (required: ₹{HEALTH_INSURANCE_MIN_COVERAGE:,})",
                document_type="HEALTH_INSURANCE",
                metadata={"current_coverage": coverage, "required_coverage": HEALTH_INSURANCE_MIN_COVERAGE}
            ))
    
    # Check term insurance
    if not driver.term_insurance:
        issues.append(ComplianceIssue(
            issue_id=str(uuid.uuid4()),
            driver_id=driver.driver_id,
            issue_type=ComplianceIssueType.INSURANCE_GAP,
            severity=ComplianceSeverity.NON_BLOCKING_WARNING,
            description=f"Term Insurance missing (required: ₹{TERM_INSURANCE_MIN_COVERAGE:,})",
            document_type="TERM_INSURANCE",
            metadata={"required_coverage": TERM_INSURANCE_MIN_COVERAGE}
        ))
    else:
        coverage = driver.term_insurance.metadata.get("coverage_amount", 0)
        if coverage < TERM_INSURANCE_MIN_COVERAGE:
            issues.append(ComplianceIssue(
                issue_id=str(uuid.uuid4()),
                driver_id=driver.driver_id,
                issue_type=ComplianceIssueType.INSURANCE_GAP,
                severity=ComplianceSeverity.NON_BLOCKING_WARNING,
                description=f"Term Insurance coverage insufficient: ₹{coverage:,} (required: ₹{TERM_INSURANCE_MIN_COVERAGE:,})",
                document_type="TERM_INSURANCE",
                metadata={"current_coverage": coverage, "required_coverage": TERM_INSURANCE_MIN_COVERAGE}
            ))
    
    return issues


def check_expired_documents(driver: Driver) -> List[ComplianceIssue]:
    """
    Check for expired documents (License, Insurance, Fitness).
    
    Returns:
        List of compliance issues (SUSPENSION_REQUIRED)
    """
    issues = []
    today = datetime.utcnow().date()
    
    # Check commercial license expiry
    if driver.commercial_license and driver.commercial_license.expiry_date:
        expiry = datetime.fromisoformat(driver.commercial_license.expiry_date).date()
        if expiry < today:
            issues.append(ComplianceIssue(
                issue_id=str(uuid.uuid4()),
                driver_id=driver.driver_id,
                issue_type=ComplianceIssueType.DOCUMENT_EXPIRED,
                severity=ComplianceSeverity.SUSPENSION_REQUIRED,
                description=f"Commercial Driving License expired on {expiry}",
                document_type="COMMERCIAL_DRIVING_LICENSE",
                expiry_date=driver.commercial_license.expiry_date
            ))
    
    # Check fitness certificate expiry
    if driver.fitness_certificate and driver.fitness_certificate.expiry_date:
        expiry = datetime.fromisoformat(driver.fitness_certificate.expiry_date).date()
        if expiry < today:
            issues.append(ComplianceIssue(
                issue_id=str(uuid.uuid4()),
                driver_id=driver.driver_id,
                issue_type=ComplianceIssueType.DOCUMENT_EXPIRED,
                severity=ComplianceSeverity.SUSPENSION_REQUIRED,
                description=f"Fitness Certificate expired on {expiry}",
                document_type="FITNESS_CERTIFICATE",
                expiry_date=driver.fitness_certificate.expiry_date
            ))
    
    # Check PUC expiry
    if driver.puc and driver.puc.expiry_date:
        expiry = datetime.fromisoformat(driver.puc.expiry_date).date()
        if expiry < today:
            issues.append(ComplianceIssue(
                issue_id=str(uuid.uuid4()),
                driver_id=driver.driver_id,
                issue_type=ComplianceIssueType.DOCUMENT_EXPIRED,
                severity=ComplianceSeverity.SUSPENSION_REQUIRED,
                description=f"PUC Certificate expired on {expiry}",
                document_type="PUC",
                expiry_date=driver.puc.expiry_date
            ))
    
    return issues


def check_police_verification(driver: Driver) -> List[ComplianceIssue]:
    """
    Check police verification certificate (annual requirement).
    
    Returns:
        List of compliance issues
    """
    issues = []
    
    if not driver.police_verification:
        issues.append(ComplianceIssue(
            issue_id=str(uuid.uuid4()),
            driver_id=driver.driver_id,
            issue_type=ComplianceIssueType.MISSING_DOCUMENT,
            severity=ComplianceSeverity.SUSPENSION_REQUIRED,
            description="Police Verification Certificate missing (mandatory in India)",
            document_type="POLICE_VERIFICATION"
        ))
    else:
        # Check if expired (1 year validity)
        if driver.police_verification.issue_date:
            issue_date = datetime.fromisoformat(driver.police_verification.issue_date).date()
            expiry_date = issue_date + timedelta(days=POLICE_VERIFICATION_VALIDITY_DAYS)
            today = datetime.utcnow().date()
            
            if expiry_date < today:
                issues.append(ComplianceIssue(
                    issue_id=str(uuid.uuid4()),
                    driver_id=driver.driver_id,
                    issue_type=ComplianceIssueType.POLICE_VERIFICATION_EXPIRED,
                    severity=ComplianceSeverity.SUSPENSION_REQUIRED,
                    description=f"Police Verification Certificate expired (issued: {issue_date}, valid for 1 year)",
                    document_type="POLICE_VERIFICATION",
                    expiry_date=expiry_date.isoformat()
                ))
    
    return issues


def check_capacity_violations(driver: Driver) -> List[ComplianceIssue]:
    """
    Check if driver exceeds 12-hour daily work limit.
    
    Returns:
        List of compliance issues
    """
    issues = []
    today = datetime.utcnow().date().isoformat()
    
    hours_worked = driver.daily_hours_worked.get(today, 0.0)
    
    if hours_worked > MAX_DAILY_HOURS:
        issues.append(ComplianceIssue(
            issue_id=str(uuid.uuid4()),
            driver_id=driver.driver_id,
            issue_type=ComplianceIssueType.CAPACITY_EXCEEDED,
            severity=ComplianceSeverity.BLOCKING,
            description=f"Driver exceeded daily work limit: {hours_worked:.1f} hours (max: {MAX_DAILY_HOURS} hours)",
            metadata={"hours_worked": hours_worked, "max_hours": MAX_DAILY_HOURS, "date": today}
        ))
    
    return issues


async def run_compliance_audit(repo: IRepository, logger: ILogger):
    """
    Run daily compliance audit.
    
    Scans all drivers and checks:
    - Insurance gaps
    - Expired documents
    - Police verification
    - Capacity violations
    - Badge generation for verified drivers
    """
    logger.info("Starting daily compliance audit...")
    
    # Initialize BadgeGenerator
    badge_generator = BadgeGenerator(repo, logger)
    
    # Get all active drivers and pending verification drivers
    active_drivers = repo.get_all_drivers(status=DriverStatus.ACTIVE.value)
    pending_drivers = repo.get_all_drivers(status=DriverStatus.PENDING_VERIFICATION.value)
    all_drivers = active_drivers + pending_drivers
    
    logger.info(f"Scanning {len(all_drivers)} drivers ({len(active_drivers)} active, {len(pending_drivers)} pending)")
    
    total_issues = 0
    drivers_suspended = 0
    warnings_issued = 0
    badges_generated = 0
    
    for driver in all_drivers:
        issues = []
        
        # Extract and store document expiry dates
        verified_documents = extract_and_store_document_expiries(driver, repo, logger)
        
        # Check insurance gaps
        issues.extend(check_insurance_gaps(driver))
        
        # Check expired documents
        expired_issues = check_expired_documents(driver)
        issues.extend(expired_issues)
        
        # Check police verification
        issues.extend(check_police_verification(driver))
        
        # Check capacity violations (only for active drivers)
        if driver.status == DriverStatus.ACTIVE:
            issues.extend(check_capacity_violations(driver))
        
        # Process issues
        for issue in issues:
            repo.save_compliance_issue(issue)
            total_issues += 1
            
            if issue.severity == ComplianceSeverity.SUSPENSION_REQUIRED:
                # Suspend driver
                driver.status = DriverStatus.SUSPENDED
                driver.updated_at = datetime.utcnow().isoformat()
                repo.save_driver(driver)
                # Update compliance status
                repo.update_driver_compliance_status(
                    driver.driver_id,
                    DriverComplianceStatus.SUSPENDED_COMPLIANCE
                )
                drivers_suspended += 1
                logger.warning(
                    f"Driver {driver.driver_id} suspended: {issue.description}"
                )
            elif issue.severity == ComplianceSeverity.NON_BLOCKING_WARNING:
                warnings_issued += 1
                logger.info(
                    f"Warning for driver {driver.driver_id}: {issue.description}"
                )
        
        # Badge Generation Logic: Trigger if all mandatory documents verified
        # Only for PENDING_VERIFICATION or ACTIVE drivers without badges
        if driver.status in [DriverStatus.PENDING_VERIFICATION, DriverStatus.ACTIVE]:
            # Check if driver already has an active badge
            existing_badge = badge_generator.check_badge_validity(driver.driver_id)
            
            if not existing_badge:
                # Convert health/term insurance to INSURANCE if both are present
                verified_docs_for_badge = list(verified_documents)
                has_health = BadgeDocumentType.HEALTH_INSURANCE in verified_docs_for_badge
                has_term = BadgeDocumentType.TERM_INSURANCE in verified_docs_for_badge
                
                if has_health and has_term:
                    # Remove health and term, add INSURANCE
                    verified_docs_for_badge = [
                        d for d in verified_docs_for_badge 
                        if d not in [BadgeDocumentType.HEALTH_INSURANCE, BadgeDocumentType.TERM_INSURANCE]
                    ]
                    verified_docs_for_badge.append(BadgeDocumentType.INSURANCE)
                
                # Try to generate badge if all mandatory documents are verified
                badge = badge_generator.generate_badge(
                    driver_id=driver.driver_id,
                    verified_documents=verified_docs_for_badge,
                    generated_by="compliance-audit"
                )
                
                if badge:
                    badges_generated += 1
                    logger.info(
                        f"Badge generated for driver {driver.driver_id}: "
                        f"badge_id={badge.badge_id}, expires={badge.expiry_date}"
                    )
                    
                    # Update driver status to ACTIVE if was PENDING_VERIFICATION
                    if driver.status == DriverStatus.PENDING_VERIFICATION:
                        driver.status = DriverStatus.ACTIVE
                        driver.updated_at = datetime.utcnow().isoformat()
                        # Store badge info in driver metadata
                        if not driver.metadata:
                            driver.metadata = {}
                        driver.metadata["badge_id"] = badge.badge_id
                        driver.metadata["badge_issue_date"] = badge.issue_date
                        driver.metadata["badge_expiry_date"] = badge.expiry_date
                        repo.save_driver(driver)
                        # Update compliance status
                        repo.update_driver_compliance_status(
                            driver.driver_id,
                            DriverComplianceStatus.ACTIVE
                        )
                        logger.info(f"Driver {driver.driver_id} activated with badge")
    
    logger.info(
        f"Compliance audit complete: {total_issues} issues found, "
        f"{drivers_suspended} drivers suspended, {warnings_issued} warnings issued, "
        f"{badges_generated} badges generated"
    )


# ============================================================================
# Application State
# ============================================================================

class ComplianceAuditState:
    """Application state for Compliance Audit agent."""
    
    def __init__(self, repo: IRepository, logger: ILogger):
        """
        Initialize state with dependencies.
        
        Args:
            repo: Repository adapter
            logger: Logger adapter
        """
        self.repo = repo
        self.logger = logger
        self.scheduler: Optional[AsyncIOScheduler] = None


state: Optional[ComplianceAuditState] = None


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager with dependency injection and scheduler."""
    global state
    
    service_name = os.getenv("SERVICE_NAME", "compliance-audit")
    deps = ServiceFactory.create_all_dependencies(service_name)
    
    state = ComplianceAuditState(
        repo=deps["repo"],
        logger=deps["logger"]
    )
    
    state.logger.info("Compliance Audit agent starting up...")
    
    if not state.repo.ping():
        raise ConnectionError("Repository connection failed")
    
    # Setup scheduler for daily audit (runs at 2 AM daily)
    state.scheduler = AsyncIOScheduler()
    state.scheduler.add_job(
        run_compliance_audit,
        CronTrigger(hour=2, minute=0),  # 2 AM daily
        args=[state.repo, state.logger],
        id="daily_compliance_audit",
        replace_existing=True
    )
    state.scheduler.start()
    
    # Run initial audit on startup
    await run_compliance_audit(state.repo, state.logger)
    
    state.logger.info("Compliance Audit agent online (daily audit scheduled at 2 AM)")
    
    yield
    
    # Shutdown
    if state.scheduler:
        state.scheduler.shutdown()
    state.logger.info("Compliance Audit agent offline")


openapi_config = get_openapi_config(
    title="Compliance Audit Agent API",
    version="1.0.0",
    description="""
    ## Compliance Audit Agent - Daily Document Gap Scanning
    
    This agent runs daily compliance audits to ensure all drivers meet Indian regulatory requirements.
    
    ### Key Features:
    - **Daily Audit Schedule**: Runs automatically at 2 AM daily (cron job)
    - **Insurance Gap Detection**: Flags missing Health (₹5L) and Term (₹10L) insurance
    - **Document Expiry Monitoring**: Suspends drivers with expired licenses, fitness, or PUC
    - **Police Verification Tracking**: Annual requirement (365-day validity)
    - **Capacity Violation Detection**: Flags drivers exceeding 12-hour daily work limit
    
    ### Business Logic:
    - **Daily Audit Triggers**: 
      - Scheduled via APScheduler at 2 AM IST daily
      - Can be manually triggered via `POST /audit/run`
      - Scans all ACTIVE drivers
    - **Document Expiry Thresholds**: 
      - Commercial License: Immediate suspension on expiry
      - Fitness Certificate: Immediate suspension on expiry
      - PUC Certificate: Immediate suspension on expiry
      - Police Verification: Suspension if expired (1-year validity)
    - **Insurance Gap Logic**: 
      - Health Insurance: Minimum ₹5L coverage required
      - Term Insurance: Minimum ₹10L coverage required
      - Severity: NON_BLOCKING_WARNING (until hard deadline)
    - **Capacity Logic**: 
      - Regulatory limit: 12 aggregate hours per day
      - Flags drivers exceeding limit
      - Severity: BLOCKING (prevents further ride assignments)
    
    ### Workflow:
    1. **Daily at 2 AM**: 
       - Audit task runs automatically
       - Scans all ACTIVE drivers
       - Checks insurance, documents, capacity
    2. **On Issue Detection**: 
       - Creates ComplianceIssue record
       - Suspends driver if SUSPENSION_REQUIRED
       - Logs warning if NON_BLOCKING_WARNING
    3. **Supervisor Notification**: 
       - Critical issues sent to supervisor_alerts queue
       - Manual review required for medical emergencies
    
    ### Data Movement:
    - **Redis to Permanent Logs**: 
      - Compliance issues stored in Redis
      - Can be exported to JSONL for audit trails
      - Archivist agent handles permanent storage
    """,
    agent_name="compliance-audit"
)

app = FastAPI(
    **openapi_config,
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="compliance-audit")
app.add_middleware(MetricsMiddleware, agent_name="compliance-audit")


# ============================================================================
# API Endpoints
# ============================================================================

@app.post("/audit/run", status_code=200)
async def trigger_audit() -> Dict[str, Any]:
    """
    Manually trigger compliance audit.
    
    Returns:
        Audit result
    """
    if not state:
        return {"error": "Service not initialized"}
    
    await run_compliance_audit(state.repo, state.logger)
    
    return {
        "success": True,
        "message": "Compliance audit completed"
    }


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    if not state:
        return {"status": "unhealthy", "service": "compliance-audit"}
    
    try:
        repo_status = "connected" if state.repo.ping() else "disconnected"
        scheduler_running = state.scheduler.running if state.scheduler else False
    except:
        repo_status = "disconnected"
        scheduler_running = False
    
    return {
        "status": "healthy",
        "service": "compliance-audit",
        "repository": repo_status,
        "scheduler_running": scheduler_running
    }
