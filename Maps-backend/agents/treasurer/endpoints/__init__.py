# Expose routers for main.py imports
from .silos import financial_silos_router as silos_router
from .silos import financial_silos_router

from .system import router as system_router

try:
    from .finance_roles import router as finance_roles_router
except ImportError:
    finance_roles_router = None
