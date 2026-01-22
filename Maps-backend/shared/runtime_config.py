import os
from typing import Dict


def build_internal_services() -> Dict[str, str]:
    defaults = {
        "archivist": "http://archivist:8000",
        "automation-testing": "http://automation-testing:8000",
        "bid-calibration": "http://bid-calibration:8000",
        "cancellation": "http://cancellation:8000",
        "compliance-audit": "http://compliance-audit:8000",
        "matchmaker": "http://matchmaker:8000",
        "monitoring": "http://monitoring:8000",
        "offer-management": "http://offer-management:8000",
        "outbox-relay": "http://outbox-relay:8000",
        "promotions": "http://promotions:8000",
        "registration-driver": "http://registration-driver:8000",
        "registration-passenger": "http://registration-passenger:8000",
        "reputation": "http://reputation:8000",
        "safety": "http://safety:8000",
        "strategist": "http://strategist:8000",
        "subscription": "http://subscription:8000",
        "supervisor": "http://supervisor:8000",
        "treasurer": "http://treasurer:8000",
    }

    resolved: Dict[str, str] = {}
    for service_name, default_url in defaults.items():
        env_key = f"{service_name.upper().replace('-', '_')}_URL"
        resolved[service_name] = os.getenv(env_key, default_url)

    return resolved
