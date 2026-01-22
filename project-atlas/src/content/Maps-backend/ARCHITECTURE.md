# Navigate Monorepo - Clean Architecture

## Overview

This monorepo follows **Clean Architecture** principles with the **Strategy Pattern** to ensure 100% infrastructure independence. The core business logic is completely decoupled from specific infrastructure implementations.

## Architecture Layers

### 1. Domain Layer (`/domain`)

**Purpose**: Core business logic and interfaces - no infrastructure dependencies.

#### Entities (`domain/entities.py`)
- `Ride`: Core ride business object
- `Bid`: Driver bid entity
- `Payment`: Payment transaction entity
- `CancellationRecord`: Cancellation record entity

#### Interfaces (`domain/interfaces.py`)
- `IRepository`: Abstract base class for data persistence
- `IPaymentProcessor`: Abstract base class for payment processing
- `IStorageAdapter`: Abstract base class for file/object storage
- `ILogger`: Abstract base class for logging

**Key Principle**: All business logic depends only on these interfaces, never on concrete implementations.

### 2. Adapters Layer (`/adapters`)

**Purpose**: Infrastructure-specific implementations that implement domain interfaces.

#### Repository Adapters
- `RedisRepository`: Redis implementation of `IRepository`
- `MockRepository`: In-memory implementation for testing

#### Payment Adapters
- `RazorpayAdapter`: Razorpay SDK implementation of `IPaymentProcessor`
- `StripeAdapter`: Stripe SDK implementation of `IPaymentProcessor`

#### Storage Adapters
- `S3Adapter`: AWS S3 implementation of `IStorageAdapter`
- `LocalFileSystemAdapter`: Local filesystem implementation

**Key Principle**: Each adapter strictly implements the corresponding interface from the domain layer.

### 3. Factory Layer (`/shared/factory.py`)

**Purpose**: Dependency injection and adapter instantiation.

#### ServiceFactory
- Reads environment variables to determine which adapters to use
- `REPO_TYPE`: `REDIS` or `MOCK`
- `PAYMENT_PROVIDER`: `RAZORPAY`, `STRIPE`, or `NONE`
- `STORAGE_TYPE`: `S3` or `LOCAL`
- Creates and injects dependencies into agents at startup

**Key Principle**: Agents receive dependencies via constructor injection, never instantiate adapters directly.

## Agent Refactoring

### Before (Tightly Coupled)
```python
from shared.redis_client import get_redis

redis = get_redis()
redis.hset("ride:123", mapping={...})
```

### After (Dependency Injected)
```python
from domain.interfaces import IRepository

class MatchmakerState:
    def __init__(self, repo: IRepository, logger: ILogger):
        self.repo = repo
        self.logger = logger

# In lifespan:
deps = ServiceFactory.create_all_dependencies("matchmaker")
state = MatchmakerState(repo=deps["repo"], logger=deps["logger"])

# Usage:
state.repo.save_ride(ride)
```

## Environment Configuration

### `.env` File
```bash
# Repository
REPO_TYPE=REDIS  # or MOCK

# Payment
PAYMENT_PROVIDER=RAZORPAY  # or STRIPE, NONE

# Storage
STORAGE_TYPE=LOCAL  # or S3
STORAGE_BASE_PATH=/data
```

### Docker Compose
All services use `env_file: - .env` to load configuration. Switch between adapters by changing environment variables - **no code changes required**.

## Benefits

1. **Infrastructure Independence**: Switch from Redis to PostgreSQL by changing `REPO_TYPE`
2. **Testability**: Use `MockRepository` for unit tests
3. **Cloud Provider Flexibility**: Switch from S3 to Azure Blob by adding a new adapter
4. **Payment Gateway Flexibility**: Switch from Razorpay to Stripe via environment variable
5. **Clean Separation**: Business logic never depends on infrastructure

## Migration Guide

### For New Agents

1. Import domain interfaces:
```python
from domain.interfaces import IRepository, ILogger
```

2. Accept dependencies in constructor:
```python
class AgentState:
    def __init__(self, repo: IRepository, logger: ILogger):
        self.repo = repo
        self.logger = logger
```

3. Use ServiceFactory in lifespan:
```python
deps = ServiceFactory.create_all_dependencies("agent_name")
state = AgentState(repo=deps["repo"], logger=deps["logger"])
```

4. Use interfaces, never concrete implementations:
```python
# ✅ Good
state.repo.save_ride(ride)

# ❌ Bad
redis.hset("ride:123", ...)
```

## Logging

Every adapter initialization is logged:
```
INFO: Initialized [RedisRepository] for [matchmaker]
INFO: Initialized [RazorpayAdapter] for [treasurer]
INFO: Initialized [LocalFileSystemAdapter] for [archivist]
```

This provides visibility into which adapters are active in each service.

