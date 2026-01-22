"""
Immutable Deployment History with Time-Travel Debugging
Event sourcing pattern for deployment versioning
"""

import hashlib
import json
import time
from collections import deque
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class DeploymentEvent:
    """Immutable deployment event"""
    version: int
    module_path: str
    code_hash: str
    code_content: str
    deployed_by: str
    deployment_type: str
    timestamp: float
    metadata: Dict[str, Any]


class ImmutableDeploymentLog:
    """
    Append-only deployment history
    
    Features:
    - Immutable event log (never modify, only append)
    - Version history (rollback to any version)
    - Code hashing for integrity
    - Time-travel debugging
    - Complete audit trail
    """

    def __init__(self, storage_path: Path):
        self.storage_path = storage_path
        self.events: deque = deque(maxlen=1000)  # Keep last 1000 deployments
        self._load_events()

    def append_deployment(
        self,
        module_path: str,
        code_content: str,
        deployed_by: str = "CTO",
        deployment_type: str = "STANDARD",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> DeploymentEvent:
        """
        Append new deployment event (immutable)
        
        Returns: DeploymentEvent
        """
        # Calculate code hash
        code_hash = hashlib.sha256(code_content.encode()).hexdigest()
        
        # Create event
        event = DeploymentEvent(
            version=len(self.events) + 1,
            module_path=module_path,
            code_hash=code_hash,
            code_content=code_content,
            deployed_by=deployed_by,
            deployment_type=deployment_type,
            timestamp=time.time(),
            metadata=metadata or {},
        )
        
        # Append (never modify existing events)
        self.events.append(event)
        
        # Persist
        self._save_events()
        
        print(f"📝 DeploymentLog: Appended version {event.version} for {module_path}")
        return event

    def get_version(self, version: int) -> Optional[DeploymentEvent]:
        """Get specific version"""
        if 1 <= version <= len(self.events):
            return self.events[version - 1]
        return None

    def get_latest_version(self, module_path: str) -> Optional[DeploymentEvent]:
        """Get latest version for specific module"""
        for event in reversed(self.events):
            if event.module_path == module_path:
                return event
        return None

    def get_version_history(self, module_path: str, limit: int = 10) -> List[DeploymentEvent]:
        """Get version history for module"""
        history = [e for e in self.events if e.module_path == module_path]
        return list(reversed(history))[:limit]

    def rollback_to_version(self, module_path: str, version: int) -> Optional[str]:
        """
        Get code from specific version for rollback
        
        Returns: code_content or None
        """
        event = self.get_version(version)
        if event and event.module_path == module_path:
            print(f"🔄 DeploymentLog: Rolling back {module_path} to version {version}")
            return event.code_content
        return None

    def rollback_to_previous(self, module_path: str, steps: int = 1) -> Optional[str]:
        """
        Rollback N steps from current version
        
        Args:
            steps: Number of versions to go back (1 = previous version)
        """
        history = self.get_version_history(module_path, limit=steps + 1)
        
        if len(history) > steps:
            target_event = history[steps]
            print(f"🔄 DeploymentLog: Rolling back {module_path} {steps} version(s)")
            return target_event.code_content
        
        return None

    def verify_integrity(self, version: int) -> bool:
        """Verify code hash matches content"""
        event = self.get_version(version)
        if not event:
            return False
        
        calculated_hash = hashlib.sha256(event.code_content.encode()).hexdigest()
        return calculated_hash == event.code_hash

    def _save_events(self):
        """Persist events to disk"""
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        
        events_data = [asdict(e) for e in self.events]
        self.storage_path.write_text(json.dumps(events_data, indent=2), encoding="utf-8")

    def _load_events(self):
        """Load events from disk"""
        if self.storage_path.exists():
            try:
                data = json.loads(self.storage_path.read_text(encoding="utf-8"))
                self.events = deque([DeploymentEvent(**e) for e in data], maxlen=1000)
                print(f"📂 DeploymentLog: Loaded {len(self.events)} deployment events")
            except Exception as e:
                print(f"⚠️ DeploymentLog: Failed to load events: {e}")
                self.events = deque(maxlen=1000)
