"""
Unified OpenAPI Configuration for Navigate Monorepo.

Defines actor-based tags and global OpenAPI metadata.
"""

from typing import Dict, Any

# Actor-based tag definitions
OPENAPI_TAGS = [
    {
        "name": "🚴 Rider Journey",
        "description": "Endpoints for rider/passenger interactions including ride requests, promotions, and registration."
    },
    {
        "name": "🚗 Driver Journey",
        "description": "Endpoints for driver interactions including bid submission, registration, and compliance."
    },
    {
        "name": "💰 Financial Engine",
        "description": "Endpoints for payment processing, invoicing, refunds, and cancellation penalties."
    },
    {
        "name": "🧠 System Intelligence",
        "description": "Endpoints for system monitoring, analytics, data archiving, and gateway services."
    },
    {
        "name": "📊 Offer Management",
        "description": "Endpoints for offer creation, management, and real-time metrics tracking."
    },
    {
        "name": "🔴 Real-Time Bidding",
        "description": "WebSocket endpoints for live bid streaming to drivers with geofencing, state awareness, and priority-driven counter-offer management."
    }
]

# Tag mapping for agents
AGENT_TAG_MAP = {
    "matchmaker": ["🚴 Rider Journey", "🚗 Driver Journey"],
    "registration-passenger": ["🚴 Rider Journey"],
    "registration-driver": ["🚗 Driver Journey"],
    "treasurer": ["💰 Financial Engine"],
    "cancellation": ["💰 Financial Engine"],
    "compliance-audit": ["🚗 Driver Journey", "🧠 System Intelligence"],
    "supervisor": ["🧠 System Intelligence"],
    "strategist": ["🧠 System Intelligence"],
    "archivist": ["🧠 System Intelligence"],
    "gateway": ["🧠 System Intelligence"],
    "promotions": ["🚴 Rider Journey", "🚗 Driver Journey"],
    "offer-management": ["📊 Offer Management"],
    "matchmaker": ["🚴 Rider Journey", "🚗 Driver Journey", "🔴 Real-Time Bidding"]
}

# BAU Flow definitions
BAU_FLOWS = {
    "rider_journey": {
        "name": "🚴 Rider Journey",
        "description": "Validate Identity -> Check 3km Radius -> Apply 'Max-of-Both' Promo -> Create Auction",
        "agents": ["matchmaker", "promotions", "registration-passenger"],
        "fail_safe": "If Promo logic fails, stop the ride request and ask user to remove promo."
    },
    "driver_journey": {
        "name": "🚗 Driver Journey",
        "description": "Verify License/RC -> Check Daily 12h Work Limit -> Allow 3km Bidding",
        "agents": ["matchmaker", "registration-driver", "compliance-audit"],
        "fail_safe": "If Compliance Audit detects expired insurance, lock the /bid endpoint immediately."
    },
    "financial_flow": {
        "name": "💰 Financial Flow",
        "description": "Calculate 10% Penalty (max ₹100) -> Split 90/10 via Razorpay Route -> Generate Zoho Invoice",
        "agents": ["treasurer", "cancellation"],
        "fail_safe": "If Razorpay fails, DO NOT generate the Zoho Invoice. Stop and move to 'Financial_Recovery_Queue'."
    },
    "governance": {
        "name": "🧠 Governance",
        "description": "Monitor Heartbeats -> Calculate Surge -> Move data to Permanent Logs",
        "agents": ["supervisor", "strategist", "archivist", "gateway"],
        "fail_safe": "If any governance agent fails, continue with degraded monitoring."
    }
}

# Error to Action mappings
ERROR_ACTION_MAP = {
    "403": {
        "error": "Radius Breach",
        "message": "Driver is > 3km from pickup location",
        "action": "View Map",
        "action_endpoint": "/map",
        "user_message": "Please move closer to the pickup location",
        "internal_logic": "Distance calculated via self-hosted OSRM engine (fallback: Haversine)"
    },
    "406": {
        "error": "Compliance Block",
        "message": "Identity/License Expired or missing documents",
        "action": "Go to Profile > Upload",
        "action_endpoint": "/documents/upload",
        "user_message": "Please upload your valid documents to continue",
        "internal_logic": "Compliance check via self-hosted PostgreSQL or Redis Stack"
    },
    "409": {
        "error": "Race Condition",
        "message": "Double booking detected (atomic lock)",
        "action": "Refresh Bids",
        "action_endpoint": "/bids/refresh",
        "user_message": "This ride was already accepted. Please refresh to see available rides",
        "internal_logic": "Atomic Lua script in Redis Stack prevents double-booking"
    },
    "402": {
        "error": "Financial Block",
        "message": "Unpaid 10% Cancellation Fee",
        "action": "Clear Dues to Continue",
        "action_endpoint": "/payment/penalty",
        "user_message": "Please clear your outstanding penalty to book new rides",
        "internal_logic": "Payment tracking via self-hosted Redis Stack or PostgreSQL"
    },
    "422": {
        "error": "Validation Error",
        "message": "Invalid coordinates or malformed data",
        "action": "Retry Request",
        "action_endpoint": None,
        "user_message": "Please check your input and try again",
        "internal_logic": "Coordinate validation for India bounds (8.4-37.6°N, 68.7-97.2°E)"
    },
    "503": {
        "error": "Agent Offline",
        "message": "Open-source service unavailable (OSRM, MinIO, PostgreSQL, etc.)",
        "action": "Auto-Redirect to Home",
        "action_endpoint": "/",
        "user_message": "System syncing. Please return to Home and try in 2 mins.",
        "internal_logic": "Dependency health check failed - service in degraded mode"
    }
}

# Common response schemas
COMMON_RESPONSES = {
    "403_RadiusBreach": {
        "description": "Driver is outside the 3km bidding radius from pickup location.",
        "content": {
            "application/json": {
                "example": {
                    "error": "OUT_OF_RADIUS",
                    "distance_km": 3.5,
                    "limit_km": 3.0,
                    "message": "Driver is 3.5km away, exceeds 3.0km limit"
                }
            }
        }
    },
    "406_ComplianceBlock": {
        "description": "Driver blocked due to missing or expired compliance documents.",
        "content": {
            "application/json": {
                "example": {
                    "error": "COMPLIANCE_BLOCK",
                    "reason": "Commercial Driving License expired",
                    "expiry_date": "2024-01-15",
                    "required_action": "Renew license and update documents"
                }
            }
        }
    },
    "409_RaceCondition": {
        "description": "Race condition detected - ride already accepted by another driver (atomic Lua lock).",
        "content": {
            "application/json": {
                "example": {
                    "error": "STATUS_CONFLICT",
                    "message": "Ride already accepted by another driver",
                    "current_status": "BOOKED",
                    "conflict_type": "ATOMIC_LOCK"
                }
            }
        }
    },
    "402_PaymentRequired": {
        "description": "Previous cancellation penalty (10% of fare, max ₹100) unpaid.",
        "content": {
            "application/json": {
                "example": {
                    "error": "PAYMENT_REQUIRED",
                    "outstanding_penalty": 50.0,
                    "currency": "INR",
                    "message": "Please clear outstanding cancellation penalty before booking new rides"
                }
            }
        }
    },
    "422_Validation": {
        "description": "Validation error - invalid Indian geo-coordinates, malformed PAN/License number, or other data format issues.",
        "content": {
            "application/json": {
                "example": {
                    "error": "VALIDATION_ERROR",
                    "message": "Malformed coordinates or invalid data",
                    "details": [
                        {
                            "field": "pickup.lat",
                            "message": "Latitude 45.0 is outside India's bounds (8.4 to 37.6)",
                            "type": "value_error"
                        }
                    ]
                }
            }
        }
    },
    "410_Gone": {
        "description": "Ride has expired (120-second atomic auction window elapsed).",
        "content": {
            "application/json": {
                "example": {
                    "error": "RIDE_EXPIRED",
                    "message": "Ride auction expired after 120 seconds",
                    "ride_uuid": "123e4567-e89b-12d3-a456-426614174000",
                    "expired_at": "2024-06-15T10:02:00Z"
                }
            }
        }
    },
    "500_FailSafe": {
        "description": "BAU break - Service stopped to protect data integrity",
        "content": {
            "application/json": {
                "example": {
                    "status": "FAIL_SAFE",
                    "error_code": "NAV_BAU_BREAK",
                    "message": "We've paused this process to protect your data.",
                    "action_item": "Please wait 2 minutes or return to Home.",
                    "internal_ref": "TRACE_ID_123",
                    "service": "matchmaker",
                    "dependency": "redis"
                }
            }
        }
    },
    "403_ExpiredID": {
        "description": "Government ID has expired - IDV verification rejected",
        "content": {
            "application/json": {
                "example": {
                    "error": "Expired_ID",
                    "message": "Your ID has expired. Please upload a valid document.",
                    "action": "Upload a valid Government ID document",
                    "id_expiry_date": "2023-12-31T00:00:00Z"
                }
            }
        }
    },
    "403_LadyDriverUnavailable": {
        "description": "No female drivers available for GenderPreference filter",
        "content": {
            "application/json": {
                "example": {
                    "error": "Lady_Driver_Unavailable",
                    "message": "No female drivers nearby. Try standard matching?",
                    "action": "Try standard matching or wait for a female driver to become available"
                }
            }
        }
    }
}


def get_bau_flow_info(flow_name: str) -> Dict[str, Any]:
    """
    Get BAU flow information.
    
    Args:
        flow_name: Flow name (rider_journey, driver_journey, financial_flow, governance)
        
    Returns:
        Flow information dict
    """
    return BAU_FLOWS.get(flow_name, {})


def get_error_action_mapping(status_code: str) -> Dict[str, Any]:
    """
    Get error to action mapping for a status code.
    
    Args:
        status_code: HTTP status code (e.g., "403", "406")
        
    Returns:
        Action mapping dict
    """
    return ERROR_ACTION_MAP.get(status_code, {})


# Resource requirements for 100k concurrent users
RESOURCE_REQUIREMENTS = {
    "matchmaker": {
        "cpu": "2 cores",
        "memory": "4GB",
        "connections": "1000+",
        "rate_limit": "10000 requests/minute per instance"
    },
    "treasurer": {
        "cpu": "2 cores",
        "memory": "4GB",
        "connections": "500+",
        "rate_limit": "5000 requests/minute per instance"
    },
    "archivist": {
        "cpu": "1 core",
        "memory": "2GB",
        "connections": "100+",
        "rate_limit": "10000 writes/minute per instance"
    },
    "gateway": {
        "cpu": "4 cores",
        "memory": "8GB",
        "connections": "10000+",
        "rate_limit": "50000 requests/minute per instance"
    }
}


# Rate limit thresholds for 100k user scenario
RATE_LIMIT_THRESHOLDS = {
    "rider": {
        "requests_per_minute": 60,
        "burst": 10,
        "description": "Per-rider rate limit to prevent abuse"
    },
    "driver": {
        "requests_per_minute": 120,
        "burst": 20,
        "description": "Per-driver rate limit (higher due to frequent polling)"
    },
    "internal": {
        "requests_per_minute": 10000,
        "burst": 1000,
        "description": "Internal service-to-service rate limit"
    }
}


def get_openapi_config(
    title: str,
    version: str,
    description: str,
    agent_name: str
) -> Dict[str, Any]:
    """
    Get OpenAPI configuration for an agent.
    
    Args:
        title: API title
        version: API version
        description: API description
        agent_name: Agent name for tag mapping
        
    Returns:
        OpenAPI configuration dict
    """
    tags = AGENT_TAG_MAP.get(agent_name, ["🧠 System Intelligence"])
    
    return {
        "title": title,
        "version": version,
        "description": description,
        "openapi_tags": [tag for tag in OPENAPI_TAGS if tag["name"] in tags],
        "servers": [
            {
                "url": f"http://localhost:8000",
                "description": "Local development server"
            },
            {
                "url": f"http://{agent_name}:8000",
                "description": "Docker container service"
            }
        ],
        "contact": {
            "name": "Navigate API Support",
            "email": "api-support@navigate.in"
        },
        "license_info": {
            "name": "Proprietary",
            "url": "https://navigate.in/license"
        }
    }


def get_common_responses() -> Dict[str, Any]:
    """Get common response schemas for reuse."""
    return COMMON_RESPONSES

