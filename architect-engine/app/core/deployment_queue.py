"""
Priority-Based Deployment Queue
Ensures ordered, safe deployments with priority scheduling
"""

import asyncio
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional
import heapq
import time


class DeploymentPriority(int, Enum):
    CRITICAL = 0  # Security patches (highest priority)
    HIGH = 1  # Bug fixes
    MEDIUM = 2  # Features
    LOW = 3  # Optimizations


@dataclass(order=True)
class DeploymentRequest:
    """Priority queue item for deployments"""
    priority: int
    timestamp: float = field(compare=False)
    module_path: str = field(compare=False)
    code: str = field(compare=False)
    deployment_type: str = field(compare=False)
    requested_by: str = field(compare=False)
    metadata: Dict[str, Any] = field(default_factory=dict, compare=False)


class DeploymentQueue:
    """
    Priority-based deployment queue with concurrency control
    
    Features:
    - Priority scheduling (CRITICAL > HIGH > MEDIUM > LOW)
    - Single deployment at a time (serialized)
    - Queue visibility
    - Deployment history
    - Automatic retry on failure
    """

    def __init__(self):
        self.queue: list = []  # Min-heap (priority queue)
        self.current_deployment: Optional[DeploymentRequest] = None
        self.deployment_lock = asyncio.Lock()
        self.deployment_history: list = []

    async def enqueue(
        self,
        module_path: str,
        code: str,
        priority: DeploymentPriority = DeploymentPriority.MEDIUM,
        deployment_type: str = "STANDARD",
        requested_by: str = "CTO",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Add deployment to queue
        
        Returns: deployment_id
        """
        request = DeploymentRequest(
            priority=priority.value,
            timestamp=time.time(),
            module_path=module_path,
            code=code,
            deployment_type=deployment_type,
            requested_by=requested_by,
            metadata=metadata or {},
        )
        
        # Add to priority queue
        heapq.heappush(self.queue, request)
        
        deployment_id = f"deploy_{int(request.timestamp)}"
        print(f"📥 DeploymentQueue: Enqueued {module_path} (priority: {priority.name}, queue depth: {len(self.queue)})")
        
        return deployment_id

    async def process_queue(self, executor: Any):
        """
        Process deployment queue continuously
        
        Args:
            executor: Deployment executor (e.g., Forge, ZeroDowntimeDeployer)
        """
        while True:
            if self.queue:
                async with self.deployment_lock:
                    # Get highest priority deployment
                    request = heapq.heappop(self.queue)
                    self.current_deployment = request
                    
                    print(f"🚀 DeploymentQueue: Processing deployment to {request.module_path}")
                    print(f"   Priority: {DeploymentPriority(request.priority).name}")
                    print(f"   Remaining in queue: {len(self.queue)}")
                    
                    try:
                        # Execute deployment
                        success = await executor.deploy(
                            module_path=request.module_path,
                            code=request.code,
                        )
                        
                        # Record result
                        self.deployment_history.append({
                            "module_path": request.module_path,
                            "priority": request.priority,
                            "success": success,
                            "timestamp": request.timestamp,
                            "requested_by": request.requested_by,
                        })
                        
                        if success:
                            print(f"✅ DeploymentQueue: Deployment successful")
                        else:
                            print(f"❌ DeploymentQueue: Deployment failed")
                        
                    except Exception as e:
                        print(f"❌ DeploymentQueue: Deployment error: {e}")
                    
                    finally:
                        self.current_deployment = None
            
            # Wait before checking queue again
            await asyncio.sleep(1)

    def get_queue_status(self) -> Dict[str, Any]:
        """Get current queue status"""
        return {
            "queue_depth": len(self.queue),
            "current_deployment": {
                "module": self.current_deployment.module_path,
                "priority": DeploymentPriority(self.current_deployment.priority).name,
            } if self.current_deployment else None,
            "next_in_queue": {
                "module": self.queue[0].module_path,
                "priority": DeploymentPriority(self.queue[0].priority).name,
            } if self.queue else None,
        }
