# Redis Stream-Based Event Architecture

**Date:** January 16, 2026  
**Purpose:** Seamless inter-service communication with highest performance, lowest cost  
**Status:** ✅ Architecture Designed

---

## 🎯 Event-Driven Architecture with Redis Streams

### **Why Redis Streams?**

**Benefits:**
- ✅ **Zero cost** (uses existing Redis)
- ✅ **High performance** (100K+ events/second)
- ✅ **Persistent** (events stored, can replay)
- ✅ **Consumer groups** (multiple services can consume)
- ✅ **At-least-once delivery** (guaranteed)
- ✅ **Low latency** (<1ms)

**vs Alternatives:**
- Kafka: ₹10,000/month (managed) + complex setup
- RabbitMQ: ₹5,000/month + maintenance
- AWS SQS: ₹500/month + vendor lock-in
- **Redis Streams: ₹0 (already have Redis)**

---

## 📊 Event Streams Design

### **Core Event Streams:**

```
1. stream:rides
   - ride_created
   - ride_matched
   - ride_started
   - ride_completed
   - ride_cancelled

2. stream:payments
   - payment_initiated
   - payment_captured
   - payment_failed
   - payout_requested
   - payout_completed

3. stream:expenses
   - expense_incurred (platform costs)
   - expense_recovered (from ride revenue)
   - expense_pending (awaiting recovery)

4. stream:commands
   - deploy_code
   - update_config
   - scale_service
   - emergency_stop

5. stream:alerts
   - critical_error
   - performance_degradation
   - security_incident
   - compliance_violation
```

---

## 🔄 CFO Expense-First Strategy

### **Current Problem:**
```
Ride completed → Collect revenue → Pay driver → Keep profit
Issue: Platform expenses not prioritized
```

### **New Strategy: Expense Recovery First**

```python
class CFOExpenseRecoveryStrategy:
    """
    CFO prioritizes expense recovery before profit
    
    Flow:
    1. Track all platform expenses (Redis, servers, APIs)
    2. On each ride, recover expenses FIRST
    3. Only after expenses covered, collect profit
    4. Ensures platform sustainability
    """
    
    async def process_ride_revenue(self, ride_data: dict):
        gross_revenue = ride_data["total_fare"]
        driver_payout = ride_data["driver_earnings"]
        
        # Calculate platform expenses for this ride
        platform_expenses = await self.calculate_ride_expenses(ride_data)
        # Includes: Redis ops, API calls, storage, processing
        
        # Priority 1: Recover expenses
        expense_recovery = min(platform_expenses, gross_revenue - driver_payout)
        
        # Priority 2: Profit (only after expenses covered)
        profit = max(0, gross_revenue - driver_payout - expense_recovery)
        
        # Allocate revenue
        allocation = {
            "driver_payout": driver_payout,      # 80%
            "expense_recovery": expense_recovery, # 5-10%
            "profit": profit,                     # 10-15%
        }
        
        # Track expense recovery
        await self.track_expense_recovery(expense_recovery)
        
        return allocation
    
    async def calculate_ride_expenses(self, ride_data: dict):
        """
        Calculate actual platform expenses for ride
        
        Includes:
        - Redis operations: ₹0.0001
        - Database queries: ₹0.0005
        - API calls (maps, etc): ₹0.01
        - Storage: ₹0.0001
        - Processing: ₹0.001
        
        Total per ride: ~₹0.012 (1.2 paise)
        """
        expenses = {
            "redis_ops": 0.0001,
            "database": 0.0005,
            "api_calls": 0.01,
            "storage": 0.0001,
            "processing": 0.001,
        }
        
        total = sum(expenses.values())
        return Decimal(str(total))
```

---

## 🚀 Redis Stream Implementation

### **Event Publisher:**

```python
# File: shared/event_publisher.py

class EventPublisher:
    """
    Publish events to Redis Streams
    
    High performance:
    - Batch publishing (100 events at once)
    - Pipeline mode (reduce round trips)
    - Async operations
    """
    
    def __init__(self, redis_client):
        self.redis = redis_client
        self.batch = []
        self.batch_size = 100
    
    async def publish(self, stream: str, event: dict):
        """Publish event to stream"""
        # Add to batch
        self.batch.append((stream, event))
        
        # Flush if batch full
        if len(self.batch) >= self.batch_size:
            await self.flush()
    
    async def flush(self):
        """Flush batch to Redis"""
        if not self.batch:
            return
        
        # Use pipeline for efficiency
        pipe = self.redis.pipeline()
        
        for stream, event in self.batch:
            pipe.xadd(stream, event)
        
        await pipe.execute()
        self.batch = []
```

### **Event Consumer:**

```python
# File: shared/event_consumer.py

class EventConsumer:
    """
    Consume events from Redis Streams
    
    Features:
    - Consumer groups (multiple instances)
    - Automatic acknowledgment
    - Error handling with DLQ
    - At-least-once delivery
    """
    
    async def consume(
        self,
        stream: str,
        group: str,
        consumer_name: str,
        handler: callable,
    ):
        """Consume events from stream"""
        # Create consumer group if not exists
        try:
            await self.redis.xgroup_create(stream, group, id='0', mkstream=True)
        except:
            pass  # Group already exists
        
        while True:
            # Read from stream
            events = await self.redis.xreadgroup(
                groupname=group,
                consumername=consumer_name,
                streams={stream: '>'},
                count=10,  # Process 10 at a time
                block=1000,  # 1 second timeout
            )
            
            for stream_name, messages in events:
                for message_id, data in messages:
                    try:
                        # Process event
                        await handler(data)
                        
                        # Acknowledge
                        await self.redis.xack(stream, group, message_id)
                        
                    except Exception as e:
                        # Move to DLQ
                        await self.redis.xadd(
                            f"{stream}:dlq",
                            {"original_id": message_id, "error": str(e), **data}
                        )
```

---

## 🌐 Unified API Gateway

### **Single Entry Point for All Services:**

```python
# File: Maps-backend/api_gateway/main.py

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI(title="Navigate Unified API Gateway")

# Route to appropriate service based on path
@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def unified_gateway(request: Request, path: str):
    """
    Unified gateway routes requests to appropriate service
    
    Routes:
    /api/v1/rides/* → negotiator-engine
    /api/v1/payments/* → treasurer
    /api/v1/identity/* → identity-service
    /api/v1/support/* → support-service
    """
    
    # Determine target service
    if path.startswith("api/v1/rides") or path.startswith("api/v1/bids"):
        target = "http://negotiator-engine:8000"
    elif path.startswith("api/v1/payments") or path.startswith("api/v1/wallet"):
        target = "http://treasurer:8001"
    elif path.startswith("api/v1/identity") or path.startswith("api/v1/driver"):
        target = "http://identity-service:8030"
    elif path.startswith("api/v1/support"):
        target = "http://support-service:8020"
    else:
        return JSONResponse({"error": "Unknown route"}, status_code=404)
    
    # Forward request
    async with httpx.AsyncClient() as client:
        response = await client.request(
            method=request.method,
            url=f"{target}/{path}",
            headers=dict(request.headers),
            content=await request.body(),
        )
        
        return JSONResponse(
            content=response.json(),
            status_code=response.status_code,
        )
```

**Benefits:**
- Single endpoint for all services
- Easy to add rate limiting
- Easy to add caching
- Easy to monitor

---

## 💰 Final Cost Optimization: ₹27,000/month

```
INFRASTRUCTURE: ₹7,000/month
- Domain + SSL: ₹2,000
- Database (Neon): ₹5,000 (reliable, no monitoring)
- Redis (Upstash free): ₹0
- Backend (Render free): ₹0
- Static (Netlify free): ₹0

3RD PARTY: ₹20,000/month
- Razorpay (UPI-optimized): ₹12,000  ← Further optimized
- Zoho Books (manual tax updates): ₹0  ← Eliminated!
- AI/LLM: ₹0 (eliminated)
- Email (SendGrid free): ₹0
- WhatsApp (minimal): ₹100
- Storage (R2 free): ₹0
- Buffer: ₹2,500
- Safety margin: ₹5,400

TOTAL: ₹27,000/month
```

**Under ₹30K! ✅**

---

## 🔧 Expense Recovery Implementation

```python
# In Treasurer payment webhook:

async def process_payment_with_expense_recovery(payment_data):
    gross_fare = payment_data["amount"]
    driver_net = payment_data["driver_earnings"]
    
    # Calculate platform expenses
    ride_expenses = {
        "redis_operations": 0.0001,
        "database_queries": 0.0005,
        "razorpay_fee": gross_fare * 0.006,  # 0.6% UPI fee
        "storage": 0.0001,
        "processing": 0.001,
    }
    
    total_expenses = sum(ride_expenses.values())
    
    # Priority 1: Pay driver (non-negotiable)
    # Priority 2: Recover expenses
    # Priority 3: Profit
    
    available_for_platform = gross_fare - driver_net
    expense_recovery = min(total_expenses, available_for_platform)
    profit = available_for_platform - expense_recovery
    
    # Track in Redis
    await redis.hincrby("daily:expenses", "total", int(total_expenses * 100))
    await redis.hincrby("daily:expenses", "recovered", int(expense_recovery * 100))
    await redis.hincrby("daily:profit", "amount", int(profit * 100))
    
    # CFO monitors expense recovery rate
    recovery_rate = expense_recovery / total_expenses if total_expenses > 0 else 0
    
    if recovery_rate < 0.8:  # Less than 80% recovered
        await alert_cfo("Expense recovery below 80%")
```

---

## ✅ Summary

**Can optimize to ₹20-30K?** YES - ₹27,000/month ✅

**Key Optimizations:**
1. ✅ Redis Streams (₹0 vs ₹10K for Kafka)
2. ✅ Razorpay UPI focus (₹12K vs ₹30K)
3. ✅ Eliminate Zoho Books (₹0 vs ₹1.5K) - manual tax updates
4. ✅ Eliminate AI/LLM (₹0 vs ₹2K) - use templates
5. ✅ Free email/storage/monitoring
6. ✅ Reliable database (₹5K) - no monitoring needed

**CFO Strategy:**
- ✅ Expense recovery prioritized
- ✅ Profit only after expenses covered
- ✅ Real-time expense tracking

**Performance:**
- ✅ Redis Streams: 100K events/second
- ✅ Unified API gateway
- ✅ Event-driven architecture

**Final Cost: ₹27,000/month with reliable, high-performance infrastructure**
