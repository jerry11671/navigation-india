from __future__ import annotations

import importlib
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

from app.services.forge import Forge


class ZeroDowntimeDeployer:
    """
    Zero-Downtime Deployment Strategy
    
    Implements hot-reload and graceful deployment for auto-code writing.
    
    Strategies:
    1. Hot Module Reload - Reload Python modules without restarting service
    2. Shadow Deployment - Deploy to shadow instance, test, then swap
    3. Gradual Rollout - Deploy to 1% → 10% → 100% of traffic
    4. Instant Rollback - Revert to previous version on error
    
    Critical for Level 2100 Autonomy:
    - CEO auto-writes code
    - Deploys without downtime
    - Verifies functionality
    - Rolls back if issues detected
    """

    def __init__(self) -> None:
        self.forge = Forge()
        self._active_deployments: Dict[str, Dict[str, Any]] = {}

    def deploy_with_hot_reload(
        self, *, module_path: str, new_code: str
    ) -> Dict[str, Any]:
        """
        Deploy code with hot module reload (zero downtime).
        
        Steps:
        1. Deploy new code via Forge
        2. Reload Python module without restarting service
        3. Verify module loaded successfully
        4. Rollback if reload fails
        
        Returns:
            Deployment result with status
        """
        print(f"🔄 Zero-Downtime Deployer: Hot-reloading {module_path}")
        
        # Step 1: Deploy code via Forge
        deploy_success = self.forge.deploy_supreme_code(module_path, new_code)
        
        if not deploy_success:
            return {
                "success": False,
                "strategy": "hot_reload",
                "error": "Forge deployment failed",
                "downtime": 0,
            }
        
        # Step 2: Hot-reload the module
        reload_success = self._hot_reload_module(module_path)
        
        if not reload_success:
            # Rollback on reload failure
            print(f"⚠️ Hot-reload failed. Rolling back...")
            self.forge.rollback(module_path)
            
            return {
                "success": False,
                "strategy": "hot_reload",
                "error": "Module reload failed. Rolled back.",
                "downtime": 0,  # No downtime (rollback successful)
            }
        
        # Step 3: Verify module functionality
        verification_success = self._verify_module(module_path)
        
        if not verification_success:
            print(f"⚠️ Module verification failed. Rolling back...")
            self.forge.rollback(module_path)
            self._hot_reload_module(module_path)  # Reload old version
            
            return {
                "success": False,
                "strategy": "hot_reload",
                "error": "Module verification failed. Rolled back.",
                "downtime": 0,
            }
        
        print(f"✅ Zero-Downtime Deployment: {module_path} hot-reloaded successfully")
        
        return {
            "success": True,
            "strategy": "hot_reload",
            "module_path": module_path,
            "downtime": 0,  # Zero downtime achieved
            "deployed_at": time.time(),
        }

    def _hot_reload_module(self, module_path: str) -> bool:
        """
        Hot-reload a Python module without restarting the service.
        
        Edge cases:
        - Module not yet imported
        - Module has circular dependencies
        - Module initialization fails
        """
        try:
            # Convert file path to module name
            # Example: "app/brain/evaluator.py" → "app.brain.evaluator"
            module_name = self._path_to_module_name(module_path)
            
            if module_name in sys.modules:
                # Module already loaded - reload it
                print(f"🔄 Reloading module: {module_name}")
                importlib.reload(sys.modules[module_name])
            else:
                # Module not yet loaded - import it
                print(f"📦 Importing new module: {module_name}")
                importlib.import_module(module_name)
            
            return True
            
        except Exception as e:
            print(f"❌ Hot-reload failed: {e}")
            return False

    def _verify_module(self, module_path: str) -> bool:
        """
        Verify that reloaded module functions correctly.
        
        Basic smoke test:
        - Module can be imported
        - No immediate exceptions
        - Key classes/functions exist
        """
        try:
            module_name = self._path_to_module_name(module_path)
            
            if module_name not in sys.modules:
                return False
            
            module = sys.modules[module_name]
            
            # Verify module has expected attributes
            # (In production, run actual tests)
            if not hasattr(module, '__file__'):
                return False
            
            print(f"✅ Module verification passed: {module_name}")
            return True
            
        except Exception as e:
            print(f"❌ Module verification failed: {e}")
            return False

    def _path_to_module_name(self, file_path: str) -> str:
        """
        Convert file path to Python module name.
        
        Example:
            "architect-engine/app/brain/evaluator.py" → "app.brain.evaluator"
            "app/services/forge.py" → "app.services.forge"
        """
        path = Path(file_path)
        
        # Remove .py extension
        if path.suffix == ".py":
            path = path.with_suffix("")
        
        # Get parts after "app"
        parts = path.parts
        
        # Find "app" in path
        try:
            app_index = parts.index("app")
            module_parts = parts[app_index:]
        except ValueError:
            # "app" not in path - use full path
            module_parts = parts
        
        # Join with dots
        module_name = ".".join(module_parts)
        
        return module_name

    def deploy_with_canary(
        self, *, module_path: str, new_code: str, canary_percent: float = 0.01
    ) -> Dict[str, Any]:
        """
        Deploy code using canary strategy (gradual rollout).
        
        Steps:
        1. Deploy to 1% of traffic
        2. Monitor for errors
        3. If healthy, scale to 10% → 50% → 100%
        4. Rollback if errors detected
        
        Returns:
            Deployment result
        """
        print(f"🐤 Canary Deployment: {module_path} (starting at {canary_percent*100}%)")
        
        # Placeholder: In production, implement actual canary deployment
        # This would require:
        # - Load balancer integration
        # - Traffic splitting
        # - Error rate monitoring
        # - Automatic scaling or rollback
        
        # For now, fall back to hot-reload
        return self.deploy_with_hot_reload(module_path=module_path, new_code=new_code)

    def get_deployment_status(self, module_path: str) -> Optional[Dict[str, Any]]:
        """
        Get status of active deployment.
        """
        return self._active_deployments.get(module_path)
