from pydantic import BaseModel
from typing import Optional

# 1. Matches the "context" object sent by HTML
class RideContext(BaseModel):
    is_raining: bool = False
    urgency_score: int = 1

# 2. Matches the EXACT root payload sent by HTML
class DashboardBid(BaseModel):
    target_price: float
    context: RideContext
    driver_id: str
    amount: float

# 3. Matches the response HTML expects
class NegotiationResponse(BaseModel):
    status: str
    reasoning: str
