"""
Financial Roles - Segregated responsibilities per Indian compliance.
"""

from agents.treasurer.roles.cfo import CFO
from agents.treasurer.roles.company_secretary import CompanySecretary
from agents.treasurer.roles.chartered_accountant import CharteredAccountant
from agents.treasurer.roles.auditor import Auditor

__all__ = ["CFO", "CompanySecretary", "CharteredAccountant", "Auditor"]
