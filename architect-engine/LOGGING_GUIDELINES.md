# Logging Guidelines - What to Log and What Not to Log

**Purpose:** Ensure proper logging without over-logging  
**Date:** January 16, 2026

---

## ✅ ALWAYS Log These Events

### **1. Agent Lifecycle**
```python
logger.agent_started()  # When agent initializes
logger.agent_stopped()  # When agent shuts down
logger.agent_failed(error)  # When agent crashes
```

### **2. Critical Decisions**
```python
logger.info("Decision made", decision=recommendation, requires_chairman=True)
logger.warning("Chairman approval required", budget=50000)
```

### **3. Failures and Errors**
```python
logger.error("Operation failed", error=exception, retry_count=3)
logger.critical("System degraded", component="Redis", circuit_state="OPEN")
```

### **4. Security Events**
```python
logger.warning("Authentication failed", user_id="123", ip_address="1.2.3.4")
logger.critical("Security breach detected", attack_type="SQL_injection")
```

### **5. Performance Issues**
```python
logger.warning("Slow query detected", duration_ms=5000, query="SELECT...")
logger.error("Timeout occurred", operation="generate_report", timeout=30)
```

### **6. State Changes**
```python
logger.info("Circuit breaker opened", service="government_portal", failures=5)
logger.info("Deployment started", module="tax_engine.py", version=123)
```

---

## ❌ NEVER Log These (Over-Logging)

### **1. Every Function Call**
```python
# ❌ DON'T DO THIS
logger.debug("Entering function calculate_total")
logger.debug("Exiting function calculate_total")
```

### **2. Routine Successful Operations**
```python
# ❌ DON'T DO THIS
logger.info("Redis connection successful")  # Every time
logger.info("Database query successful")  # Every query
```

### **3. Loop Iterations**
```python
# ❌ DON'T DO THIS
for ride in rides:
    logger.debug(f"Processing ride {ride.id}")  # 10,000 log entries!
```

### **4. Sensitive Data**
```python
# ❌ DON'T DO THIS
logger.info("User logged in", password="secret123")  # Security risk!
logger.info("Payment processed", card_number="1234-5678-9012-3456")
```

### **5. Redundant Information**
```python
# ❌ DON'T DO THIS
logger.info("Starting operation")
logger.info("Operation in progress")
logger.info("Operation 50% complete")
logger.info("Operation 75% complete")
logger.info("Operation complete")  # Too much!
```

---

## 📊 Logging Levels - When to Use

### **DEBUG** (Development Only)
- Variable values during debugging
- Detailed execution flow
- **NOT used in production**

### **INFO** (Important Events)
- Agent started/stopped
- Major operations completed
- Configuration loaded
- Deployment successful

### **WARNING** (Potential Issues)
- Retry attempts
- Fallback used
- Performance degradation
- Chairman approval needed

### **ERROR** (Failures)
- Operation failed
- Connection errors
- Validation errors
- Recoverable failures

### **CRITICAL** (System-Wide Issues)
- Agent crashed
- Security breach
- Data corruption
- Unrecoverable failures

---

## 🎯 Logging Best Practices

### **1. Use Correlation IDs**
```python
set_correlation_id("req_abc123")
logger.info("Processing request")  # Automatically includes correlation_id
```

### **2. Include Context**
```python
# Good
logger.error("Payment failed", user_id="123", amount=500, reason="insufficient_funds")

# Bad
logger.error("Payment failed")  # No context!
```

### **3. Log at Boundaries**
```python
# Log when entering/exiting system boundaries
logger.info("External API call started", api="razorpay")
logger.info("External API call completed", api="razorpay", duration_ms=250)
```

### **4. Don't Log in Loops**
```python
# Bad
for item in items:
    logger.debug(f"Processing {item}")  # 10,000 logs!

# Good
logger.info(f"Processing {len(items)} items")
# ... process all items ...
logger.info(f"Processed {len(items)} items", duration_ms=1500)
```

### **5. Use Structured Data**
```python
# Good
logger.info("Report generated", revenue=12500, rides=450, profit_margin=15.5)

# Bad
logger.info(f"Report generated: revenue=12500, rides=450, profit_margin=15.5")
```

---

## 📁 Log File Organization

```
logs/
├── ceo.jsonl          # CEO decisions
├── cfo.jsonl          # Financial operations
├── cto.jsonl          # Technical deployments
├── svp_monitoring.jsonl  # System monitoring
├── navigate_bot.jsonl    # User conversations
├── compliance.jsonl      # Compliance events
├── security.jsonl        # Security events
└── performance.jsonl     # Performance metrics
```

---

## ✅ Implementation Checklist

**Agents:**
- ✅ CEO - Decision-making, agent coordination
- ✅ CFO - Agent startup
- ✅ CTO - Agent startup, deployments
- ⏳ COO - Operations monitoring
- ⏳ CMO - Marketing decisions
- ⏳ CLO - Compliance actions
- ⏳ CSO - Strategic planning
- ⏳ CHRO - Driver health
- ⏳ CDO - Data quality
- ⏳ CRO - Risk assessment
- ⏳ CIO - Integration monitoring

**Services:**
- ✅ SVP Monitoring
- ✅ TechScout
- ⏳ Forge
- ⏳ AutoCoder
- ⏳ Evaluator
- ⏳ Navigate Bot

---

**Status:** Logging framework complete, integration in progress (3/11 agents done)
