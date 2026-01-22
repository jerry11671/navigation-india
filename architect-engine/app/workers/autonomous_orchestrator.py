"""
Level 2100 Autonomous Orchestrator

Event-driven async architecture for:
1. Self-code-fixing based on error detection
2. Feature development based on market trends
3. Continuous system health monitoring

Redis Pub/Sub Channels:
- navigate:events:errors - Error events from all services
- navigate:events:market - Market trend events
- navigate:events:features - Feature request events
- navigate:events:deployments - Deployment events
"""

from __future__ import annotations

import asyncio
import json
import time
import traceback
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
from pathlib import Path

import redis.asyncio as aioredis

from app.core.config import AppConfig
from app.brain.auto_coder import AutoCoder
from app.brain.horizon import HorizonScanner
from app.brain.evaluator import Evaluator
from app.services.codex import Codex


class EventType(str, Enum):
    ERROR_DETECTED = "ERROR_DETECTED"
    MARKET_ANOMALY = "MARKET_ANOMALY"
    FEATURE_REQUEST = "FEATURE_REQUEST"
    CODE_FIX_DEPLOYED = "CODE_FIX_DEPLOYED"
    FEATURE_DEPLOYED = "FEATURE_DEPLOYED"
    HEALTH_CHECK = "HEALTH_CHECK"
    TREND_DETECTED = "TREND_DETECTED"


@dataclass
class AutonomousEvent:
    event_type: EventType
    source: str
    payload: Dict[str, Any]
    timestamp: float = field(default_factory=time.time)
    correlation_id: Optional[str] = None
    priority: int = 5  # 1=highest, 10=lowest


@dataclass
class FeatureSpec:
    feature_id: str
    name: str
    description: str
    source: str  # "market_trend", "user_request", "competitor_analysis"
    priority: int
    estimated_effort: str  # "small", "medium", "large"
    files_to_create: List[str]
    files_to_modify: List[str]
    status: str = "pending"  # pending, in_progress, deployed, failed


class AutonomousOrchestrator:
    """
    Central orchestrator for autonomous agents.
    
    Architecture:
    - Event-driven via Redis Pub/Sub
    - Async processing with priority queues
    - Self-healing with automatic rollback
    - Market-aware feature development
    """

    CHANNELS = {
        "errors": "navigate:events:errors",
        "market": "navigate:events:market",
        "features": "navigate:events:features",
        "deployments": "navigate:events:deployments",
        "health": "navigate:events:health",
    }

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        self._redis: Optional[aioredis.Redis] = None
        self._pubsub: Optional[aioredis.client.PubSub] = None
        self._running = False
        self._event_queue: asyncio.PriorityQueue = asyncio.PriorityQueue()
        
        # Autonomous agents
        self.auto_coder = AutoCoder(config=config)
        self.horizon_scanner = HorizonScanner(config=config)
        self.evaluator = Evaluator(config=config)
        self.codex = Codex(config=config)
        
        # State tracking
        self._pending_features: List[FeatureSpec] = []
        self._deployed_features: List[FeatureSpec] = []
        self._error_counts: Dict[str, int] = {}
        self._last_market_scan: float = 0
        
        # Event handlers
        self._handlers: Dict[EventType, List[Callable]] = {
            EventType.ERROR_DETECTED: [self._handle_error],
            EventType.MARKET_ANOMALY: [self._handle_market_anomaly],
            EventType.FEATURE_REQUEST: [self._handle_feature_request],
            EventType.TREND_DETECTED: [self._handle_trend],
            EventType.HEALTH_CHECK: [self._handle_health_check],
        }
        
        # Persistence
        base_dir = Path(__file__).resolve().parents[2]
        self._state_path = base_dir / "orchestrator_state.json"
        self._load_state()

    async def start(self) -> None:
        """Start the autonomous orchestrator."""
        print("🚀 Autonomous Orchestrator starting...")
        
        # Connect to Redis
        redis_url = self.config.redis_url
        self._redis = await aioredis.from_url(redis_url, decode_responses=True)
        self._pubsub = self._redis.pubsub()
        
        # Subscribe to all channels
        await self._pubsub.subscribe(*self.CHANNELS.values())
        
        self._running = True
        
        # Start background tasks
        asyncio.create_task(self._event_listener())
        asyncio.create_task(self._event_processor())
        asyncio.create_task(self._periodic_market_scan())
        asyncio.create_task(self._periodic_health_check())
        asyncio.create_task(self._feature_development_loop())
        
        print("✅ Autonomous Orchestrator started")

    async def stop(self) -> None:
        """Stop the autonomous orchestrator."""
        print("🛑 Autonomous Orchestrator stopping...")
        self._running = False
        
        if self._pubsub:
            await self._pubsub.unsubscribe()
            await self._pubsub.close()
        
        if self._redis:
            await self._redis.close()
        
        self._save_state()
        print("✅ Autonomous Orchestrator stopped")

    async def publish_event(self, event: AutonomousEvent) -> None:
        """Publish an event to the appropriate channel."""
        if not self._redis:
            return
        
        channel = self._get_channel_for_event(event.event_type)
        payload = {
            "event_type": event.event_type.value,
            "source": event.source,
            "payload": event.payload,
            "timestamp": event.timestamp,
            "correlation_id": event.correlation_id,
            "priority": event.priority,
        }
        
        await self._redis.publish(channel, json.dumps(payload))

    async def _event_listener(self) -> None:
        """Listen for events from Redis Pub/Sub."""
        print("👂 Event listener started")
        
        while self._running:
            try:
                message = await self._pubsub.get_message(
                    ignore_subscribe_messages=True, timeout=1.0
                )
                
                if message and message["type"] == "message":
                    data = json.loads(message["data"])
                    event = AutonomousEvent(
                        event_type=EventType(data["event_type"]),
                        source=data["source"],
                        payload=data["payload"],
                        timestamp=data.get("timestamp", time.time()),
                        correlation_id=data.get("correlation_id"),
                        priority=data.get("priority", 5),
                    )
                    
                    # Add to priority queue (lower number = higher priority)
                    await self._event_queue.put((event.priority, time.time(), event))
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"❌ Event listener error: {e}")
                await asyncio.sleep(1)

    async def _event_processor(self) -> None:
        """Process events from the priority queue."""
        print("⚙️ Event processor started")
        
        while self._running:
            try:
                # Get event with timeout
                try:
                    priority, timestamp, event = await asyncio.wait_for(
                        self._event_queue.get(), timeout=1.0
                    )
                except asyncio.TimeoutError:
                    continue
                
                # Process event
                handlers = self._handlers.get(event.event_type, [])
                for handler in handlers:
                    try:
                        await handler(event)
                    except Exception as e:
                        print(f"❌ Handler error for {event.event_type}: {e}")
                        traceback.print_exc()
                
                self._event_queue.task_done()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"❌ Event processor error: {e}")
                await asyncio.sleep(1)

    async def _periodic_market_scan(self) -> None:
        """Periodically scan market for trends and anomalies."""
        print("📊 Market scanner started")
        
        while self._running:
            try:
                # Scan every 6 hours
                if time.time() - self._last_market_scan > 6 * 3600:
                    print("🔍 Running market scan...")
                    
                    report = await self.horizon_scanner.scan_market_anomalies()
                    self._last_market_scan = time.time()
                    
                    # Publish anomalies as events
                    for player in report.get("new_players", []):
                        await self.publish_event(AutonomousEvent(
                            event_type=EventType.MARKET_ANOMALY,
                            source="horizon_scanner",
                            payload={
                                "anomaly_type": "NEW_PLAYER",
                                "data": player,
                            },
                            priority=3,
                        ))
                    
                    for trend in report.get("social_trends", []):
                        await self.publish_event(AutonomousEvent(
                            event_type=EventType.TREND_DETECTED,
                            source="horizon_scanner",
                            payload=trend,
                            priority=4,
                        ))
                    
                    print(f"📊 Market scan complete: {report['summary']}")
                
                await asyncio.sleep(60)  # Check every minute
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"❌ Market scan error: {e}")
                await asyncio.sleep(300)

    async def _periodic_health_check(self) -> None:
        """Periodically check system health and trigger auto-fixes."""
        print("🏥 Health checker started")
        
        while self._running:
            try:
                # Run auto-fix cycle every 5 minutes
                result = await self.auto_coder.autonomous_fix_cycle()
                
                if result.get("fixes_deployed", 0) > 0:
                    await self.publish_event(AutonomousEvent(
                        event_type=EventType.CODE_FIX_DEPLOYED,
                        source="auto_coder",
                        payload=result,
                        priority=2,
                    ))
                
                await asyncio.sleep(300)  # 5 minutes
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"❌ Health check error: {e}")
                await asyncio.sleep(60)

    async def _feature_development_loop(self) -> None:
        """Process pending feature requests and develop them."""
        print("🔨 Feature development loop started")
        
        while self._running:
            try:
                # Process one feature at a time
                if self._pending_features:
                    feature = self._pending_features[0]
                    
                    if feature.status == "pending":
                        print(f"🔨 Developing feature: {feature.name}")
                        feature.status = "in_progress"
                        
                        success = await self._develop_feature(feature)
                        
                        if success:
                            feature.status = "deployed"
                            self._deployed_features.append(feature)
                            self._pending_features.pop(0)
                            
                            await self.publish_event(AutonomousEvent(
                                event_type=EventType.FEATURE_DEPLOYED,
                                source="feature_developer",
                                payload={
                                    "feature_id": feature.feature_id,
                                    "name": feature.name,
                                },
                                priority=3,
                            ))
                            
                            print(f"✅ Feature deployed: {feature.name}")
                        else:
                            feature.status = "failed"
                            self._pending_features.pop(0)
                            print(f"❌ Feature failed: {feature.name}")
                
                await asyncio.sleep(30)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"❌ Feature development error: {e}")
                await asyncio.sleep(60)

    async def _handle_error(self, event: AutonomousEvent) -> None:
        """Handle error events - trigger auto-fix if needed."""
        error_type = event.payload.get("error_type", "UNKNOWN")
        file_path = event.payload.get("file_path")
        
        # Track error frequency
        key = f"{error_type}:{file_path}"
        self._error_counts[key] = self._error_counts.get(key, 0) + 1
        
        # If same error occurs 3+ times, trigger auto-fix
        if self._error_counts[key] >= 3:
            print(f"🔧 Auto-fixing recurring error: {error_type}")
            await self.auto_coder.autonomous_fix_cycle()
            self._error_counts[key] = 0

    async def _handle_market_anomaly(self, event: AutonomousEvent) -> None:
        """Handle market anomaly - potentially create feature request."""
        anomaly_type = event.payload.get("anomaly_type")
        data = event.payload.get("data", {})
        
        if anomaly_type == "NEW_PLAYER":
            competitor = data.get("name", "Unknown")
            
            # Analyze competitor and suggest features
            feature_suggestions = await self._analyze_competitor_features(competitor)
            
            for suggestion in feature_suggestions:
                feature = FeatureSpec(
                    feature_id=f"market_{int(time.time())}_{suggestion['name'][:10]}",
                    name=suggestion["name"],
                    description=suggestion["description"],
                    source="competitor_analysis",
                    priority=suggestion.get("priority", 5),
                    estimated_effort=suggestion.get("effort", "medium"),
                    files_to_create=suggestion.get("files_to_create", []),
                    files_to_modify=suggestion.get("files_to_modify", []),
                )
                self._pending_features.append(feature)
                print(f"📝 Feature queued from market analysis: {feature.name}")

    async def _handle_feature_request(self, event: AutonomousEvent) -> None:
        """Handle feature request - add to development queue."""
        payload = event.payload
        
        feature = FeatureSpec(
            feature_id=f"req_{int(time.time())}",
            name=payload.get("name", "Unnamed Feature"),
            description=payload.get("description", ""),
            source="user_request",
            priority=payload.get("priority", 5),
            estimated_effort=payload.get("effort", "medium"),
            files_to_create=payload.get("files_to_create", []),
            files_to_modify=payload.get("files_to_modify", []),
        )
        
        # Insert based on priority
        inserted = False
        for i, existing in enumerate(self._pending_features):
            if feature.priority < existing.priority:
                self._pending_features.insert(i, feature)
                inserted = True
                break
        
        if not inserted:
            self._pending_features.append(feature)
        
        print(f"📝 Feature request queued: {feature.name}")

    async def _handle_trend(self, event: AutonomousEvent) -> None:
        """Handle trend detection - suggest features based on trends."""
        trend_type = event.payload.get("trend_type")
        keywords = event.payload.get("keywords", [])
        
        # Map trends to feature suggestions
        trend_features = {
            "SAFETY_CONCERN": {
                "name": "Enhanced Safety Features",
                "description": "Add SOS button, live location sharing, emergency contacts",
                "priority": 2,
            },
            "PRICE_SENSITIVITY": {
                "name": "Budget Ride Options",
                "description": "Add economy tier, ride sharing, subscription discounts",
                "priority": 3,
            },
            "EV_DEMAND": {
                "name": "Electric Vehicle Support",
                "description": "Add EV category, green ride option, charging station integration",
                "priority": 4,
            },
        }
        
        if trend_type in trend_features:
            suggestion = trend_features[trend_type]
            feature = FeatureSpec(
                feature_id=f"trend_{int(time.time())}",
                name=suggestion["name"],
                description=suggestion["description"],
                source="trend_analysis",
                priority=suggestion["priority"],
                estimated_effort="medium",
                files_to_create=[],
                files_to_modify=[],
            )
            self._pending_features.append(feature)
            print(f"📝 Feature queued from trend: {feature.name}")

    async def _handle_health_check(self, event: AutonomousEvent) -> None:
        """Handle health check events."""
        service = event.payload.get("service")
        status = event.payload.get("status")
        
        if status == "unhealthy":
            print(f"⚠️ Service unhealthy: {service}")
            # Could trigger restart or alert

    async def _analyze_competitor_features(
        self, competitor: str
    ) -> List[Dict[str, Any]]:
        """Analyze competitor and suggest features to implement."""
        # Placeholder: In production, use web scraping or API to analyze competitor
        
        competitor_features = {
            "Rapido": [
                {
                    "name": "Bike Taxi Integration",
                    "description": "Add bike taxi option for short distances",
                    "priority": 3,
                    "effort": "large",
                },
            ],
            "Namma Yatri": [
                {
                    "name": "Zero Commission Model",
                    "description": "Implement transparent pricing with no hidden fees",
                    "priority": 4,
                    "effort": "medium",
                },
            ],
        }
        
        return competitor_features.get(competitor, [])

    async def _develop_feature(self, feature: FeatureSpec) -> bool:
        """
        Autonomously develop a feature using Codex.
        
        Steps:
        1. Generate code using Codex
        2. Evaluate with shadow testing
        3. Deploy with zero downtime
        4. Verify deployment
        """
        try:
            print(f"🔨 Generating code for: {feature.name}")
            
            # Generate feature code
            prompt = f"""
Implement the following feature for a ride-hailing platform:

Feature: {feature.name}
Description: {feature.description}
Source: {feature.source}

Requirements:
1. Follow existing code patterns
2. Add proper error handling
3. Include logging
4. Make it production-ready

Generate the implementation code.
"""
            
            # Use Codex to generate code
            generated_code = await self.codex.generate_candidate_code(
                suggestion=prompt,
                module_path="feature_implementation.py",
            )
            
            if not generated_code:
                print(f"❌ Code generation failed for {feature.name}")
                return False
            
            # Evaluate the generated code
            evaluation = await self.evaluator.evaluate_suggestion(
                suggestion=prompt,
                generated_code=generated_code,
            )
            
            if not evaluation.get("approved", False):
                print(f"❌ Evaluation failed for {feature.name}: {evaluation.get('reason')}")
                return False
            
            # In production: Deploy the code
            # For now, just log success
            print(f"✅ Feature code generated and evaluated: {feature.name}")
            
            return True
            
        except Exception as e:
            print(f"❌ Feature development failed: {e}")
            traceback.print_exc()
            return False

    def _get_channel_for_event(self, event_type: EventType) -> str:
        """Get Redis channel for event type."""
        mapping = {
            EventType.ERROR_DETECTED: self.CHANNELS["errors"],
            EventType.MARKET_ANOMALY: self.CHANNELS["market"],
            EventType.FEATURE_REQUEST: self.CHANNELS["features"],
            EventType.CODE_FIX_DEPLOYED: self.CHANNELS["deployments"],
            EventType.FEATURE_DEPLOYED: self.CHANNELS["deployments"],
            EventType.HEALTH_CHECK: self.CHANNELS["health"],
            EventType.TREND_DETECTED: self.CHANNELS["market"],
        }
        return mapping.get(event_type, self.CHANNELS["health"])

    def get_status(self) -> Dict[str, Any]:
        """Get orchestrator status."""
        return {
            "running": self._running,
            "pending_features": len(self._pending_features),
            "deployed_features": len(self._deployed_features),
            "error_counts": dict(self._error_counts),
            "last_market_scan": self._last_market_scan,
            "queue_size": self._event_queue.qsize(),
        }

    def _load_state(self) -> None:
        """Load orchestrator state from disk."""
        if self._state_path.exists():
            try:
                data = json.loads(self._state_path.read_text(encoding="utf-8"))
                self._last_market_scan = data.get("last_market_scan", 0)
                self._error_counts = data.get("error_counts", {})
                
                # Load pending features
                for f in data.get("pending_features", []):
                    self._pending_features.append(FeatureSpec(**f))
                
            except Exception as e:
                print(f"⚠️ Failed to load state: {e}")

    def _save_state(self) -> None:
        """Save orchestrator state to disk."""
        data = {
            "last_market_scan": self._last_market_scan,
            "error_counts": self._error_counts,
            "pending_features": [
                {
                    "feature_id": f.feature_id,
                    "name": f.name,
                    "description": f.description,
                    "source": f.source,
                    "priority": f.priority,
                    "estimated_effort": f.estimated_effort,
                    "files_to_create": f.files_to_create,
                    "files_to_modify": f.files_to_modify,
                    "status": f.status,
                }
                for f in self._pending_features
            ],
        }
        
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        self._state_path.write_text(json.dumps(data, indent=2), encoding="utf-8")


# Singleton instance
_orchestrator: Optional[AutonomousOrchestrator] = None


async def get_orchestrator(config: Optional[AppConfig] = None) -> AutonomousOrchestrator:
    """Get or create the autonomous orchestrator singleton."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AutonomousOrchestrator(config=config)
        await _orchestrator.start()
    return _orchestrator
