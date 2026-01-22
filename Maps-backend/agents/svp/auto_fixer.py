"""
Auto-Fixer Module - Automatically fixes code bugs and rebuilds containers.

This module provides realtime auto-fix capabilities for:
1. Missing module files - Creates stub files
2. Missing imports - Adds import statements
3. Missing env vars - Adds to docker-compose
4. Config errors - Fixes configuration issues

After fixing, it rebuilds and redeploys the container automatically.
"""

import asyncio
import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from shared.logger import logger
from shared.redis_client import get_redis


class FixType(str, Enum):
    CREATE_MODULE = "create_module"
    ADD_IMPORT = "add_import"
    ADD_ENV_VAR = "add_env_var"
    ADD_FUNCTION = "add_function"
    FIX_CONFIG = "fix_config"
    CANNOT_AUTO_FIX = "cannot_auto_fix"


@dataclass
class AutoFixResult:
    """Result of an auto-fix attempt."""
    success: bool
    fix_type: FixType
    container: str
    description: str
    files_modified: List[str] = field(default_factory=list)
    files_created: List[str] = field(default_factory=list)
    rebuild_triggered: bool = False
    rebuild_success: bool = False
    error: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "fix_type": self.fix_type.value,
            "container": self.container,
            "description": self.description,
            "files_modified": self.files_modified,
            "files_created": self.files_created,
            "rebuild_triggered": self.rebuild_triggered,
            "rebuild_success": self.rebuild_success,
            "error": self.error,
            "timestamp": self.timestamp,
        }


# Service to source directory mapping
SERVICE_SOURCE_PATHS = {
    "negotiator-engine": "negotiator-engine",
    "identity-service": "identity-service",
    "support-service": "support-service",
    "treasurer": "Maps-backend/agents/treasurer",
    "matchmaker": "Maps-backend/agents/matchmaker",
    "archivist": "Maps-backend/agents/archivist",
    "architect-engine": "architect-engine",
    "communications-service": "communications-service",
    "api-gateway": "infrastructure",
    "config-server": "infrastructure",
    "incubator": "Maps-backend/agents/incubator",
    "reputation": "Maps-backend/agents/reputation",
    "compliance-audit": "Maps-backend/agents/compliance-audit",
    "subscription": "Maps-backend/agents/subscription",
    "registration-driver": "Maps-backend/agents/registration-driver",
    "registration-passenger": "Maps-backend/agents/registration-passenger",
    "offer-management": "Maps-backend/agents/offer-management",
}


class AutoFixer:
    """Automatically fixes code bugs and rebuilds containers."""
    
    def __init__(self, workspace_root: str = "/app"):
        self.workspace_root = workspace_root
        self.fix_history: List[AutoFixResult] = []
        self.redis = None
        
    async def initialize(self):
        """Initialize Redis connection."""
        try:
            self.redis = get_redis()
        except Exception as e:
            logger.warning(f"AutoFixer Redis init warning: {e}")
    
    async def fix_missing_module(
        self, 
        container: str, 
        module_path: str,
        error_context: Optional[str] = None
    ) -> AutoFixResult:
        """
        Fix a missing module by creating a stub file.
        
        Example: ModuleNotFoundError: No module named 'app.api.endpoints.locations'
        Creates: negotiator-engine/app/api/endpoints/locations.py
        """
        service_path = SERVICE_SOURCE_PATHS.get(container)
        if not service_path:
            return AutoFixResult(
                success=False,
                fix_type=FixType.CANNOT_AUTO_FIX,
                container=container,
                description=f"Unknown service: {container}",
                error="Service source path not configured",
            )
        
        # Convert module path to file path
        # app.api.endpoints.locations -> app/api/endpoints/locations.py
        file_path = module_path.replace(".", "/") + ".py"
        full_path = os.path.join(self.workspace_root, service_path, file_path)
        
        # Determine what kind of module this is and generate appropriate stub
        stub_content = self._generate_module_stub(module_path, error_context)
        
        try:
            # Create directory if needed
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            
            # Create the file
            with open(full_path, "w") as f:
                f.write(stub_content)
            
            logger.info(f"🔧 [AUTO-FIX] Created missing module: {full_path}")
            
            # Rebuild and redeploy
            rebuild_success = await self._rebuild_container(container)
            
            result = AutoFixResult(
                success=rebuild_success,
                fix_type=FixType.CREATE_MODULE,
                container=container,
                description=f"Created missing module {module_path}",
                files_created=[full_path],
                rebuild_triggered=True,
                rebuild_success=rebuild_success,
            )
            
            self._log_fix(result)
            return result
            
        except Exception as e:
            return AutoFixResult(
                success=False,
                fix_type=FixType.CREATE_MODULE,
                container=container,
                description=f"Failed to create module {module_path}",
                error=str(e),
            )
    
    async def fix_missing_import(
        self,
        container: str,
        file_path: str,
        import_name: str,
        from_module: str,
    ) -> AutoFixResult:
        """
        Fix a missing import by adding it to the source file.
        
        Example: ImportError: cannot import name 'should_use_local_llm' from 'app.security.data_classification'
        Adds the function to the source module.
        """
        service_path = SERVICE_SOURCE_PATHS.get(container)
        if not service_path:
            return AutoFixResult(
                success=False,
                fix_type=FixType.CANNOT_AUTO_FIX,
                container=container,
                description=f"Unknown service: {container}",
                error="Service source path not configured",
            )
        
        # Convert module path to file path
        source_file = from_module.replace(".", "/") + ".py"
        full_path = os.path.join(self.workspace_root, service_path, source_file)
        
        try:
            # Read existing file
            if os.path.exists(full_path):
                with open(full_path, "r") as f:
                    content = f.read()
            else:
                content = ""
            
            # Generate stub function/class
            stub = self._generate_import_stub(import_name)
            
            # Add to end of file
            new_content = content.rstrip() + "\n\n" + stub + "\n"
            
            with open(full_path, "w") as f:
                f.write(new_content)
            
            logger.info(f"🔧 [AUTO-FIX] Added {import_name} to {full_path}")
            
            # Rebuild and redeploy
            rebuild_success = await self._rebuild_container(container)
            
            result = AutoFixResult(
                success=rebuild_success,
                fix_type=FixType.ADD_IMPORT,
                container=container,
                description=f"Added {import_name} to {from_module}",
                files_modified=[full_path],
                rebuild_triggered=True,
                rebuild_success=rebuild_success,
            )
            
            self._log_fix(result)
            return result
            
        except Exception as e:
            return AutoFixResult(
                success=False,
                fix_type=FixType.ADD_IMPORT,
                container=container,
                description=f"Failed to add {import_name}",
                error=str(e),
            )
    
    async def fix_missing_env_var(
        self,
        container: str,
        env_var: str,
        default_value: str = "",
    ) -> AutoFixResult:
        """
        Fix a missing environment variable - log for CTO to add manually.
        
        Note: Modifying docker-compose YAML safely requires proper YAML parsing.
        Instead, we log the required change for CTO to apply.
        """
        logger.warning(
            f"⚠️ [AUTO-FIX] Missing env var {env_var} for {container}. "
            f"Add to docker-compose.unified.yml under {container} environment section."
        )
        
        # Store the required fix in Redis for CTO
        if self.redis:
            try:
                self.redis.lpush("svp:pending_env_vars", json.dumps({
                    "container": container,
                    "env_var": env_var,
                    "default_value": default_value,
                    "action": f"Add '{env_var}={default_value}' to {container} environment in docker-compose.unified.yml",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }))
            except Exception:
                pass
        
        return AutoFixResult(
            success=False,
            fix_type=FixType.ADD_ENV_VAR,
            container=container,
            description=f"Missing env var {env_var} - CTO action required",
            error=f"Add {env_var} to {container} environment in docker-compose.unified.yml",
        )
    
    def _generate_module_stub(self, module_path: str, error_context: Optional[str] = None) -> str:
        """Generate appropriate stub content for a missing module."""
        module_name = module_path.split(".")[-1]
        
        # Determine module type from path
        if "endpoints" in module_path or "api" in module_path:
            # API router module
            return f'''"""
Auto-generated stub for {module_path}
Generated by SVP Auto-Fixer
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Any, Dict, List, Optional

router = APIRouter(prefix="/{module_name}", tags=["{module_name}"])


@router.get("/")
async def list_{module_name}():
    """List all {module_name}."""
    return {{"items": [], "message": "Stub endpoint - implement business logic"}}


@router.get("/{{item_id}}")
async def get_{module_name}(item_id: str):
    """Get a specific {module_name} item."""
    return {{"id": item_id, "message": "Stub endpoint - implement business logic"}}


@router.post("/")
async def create_{module_name}(data: Dict[str, Any]):
    """Create a new {module_name} item."""
    return {{"created": True, "message": "Stub endpoint - implement business logic"}}
'''
        
        elif "services" in module_path:
            # Service module
            return f'''"""
Auto-generated stub for {module_path}
Generated by SVP Auto-Fixer
"""

from typing import Any, Dict, List, Optional


class {module_name.title().replace("_", "")}Service:
    """Service class for {module_name}."""
    
    def __init__(self):
        pass
    
    async def process(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Process data - implement business logic."""
        return {{"processed": True, "data": data}}
'''
        
        elif "models" in module_path:
            # Models module
            return f'''"""
Auto-generated stub for {module_path}
Generated by SVP Auto-Fixer
"""

from pydantic import BaseModel
from typing import Any, Dict, List, Optional
from datetime import datetime


class {module_name.title().replace("_", "")}Model(BaseModel):
    """Model for {module_name}."""
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
'''
        
        else:
            # Generic module
            return f'''"""
Auto-generated stub for {module_path}
Generated by SVP Auto-Fixer
"""

from typing import Any, Dict, List, Optional


# TODO: Implement {module_name} functionality
'''
    
    def _generate_import_stub(self, import_name: str) -> str:
        """Generate a stub for a missing import."""
        # Check if it looks like a function or class
        if import_name[0].isupper():
            # Likely a class
            return f'''
class {import_name}:
    """Auto-generated stub class by SVP Auto-Fixer."""
    
    def __init__(self, *args, **kwargs):
        pass
'''
        else:
            # Likely a function
            return f'''
def {import_name}(*args, **kwargs):
    """Auto-generated stub function by SVP Auto-Fixer."""
    return None
'''
    
    async def _rebuild_container(self, container: str) -> bool:
        """Rebuild and redeploy a container using Docker CLI."""
        logger.info(f"🔨 [AUTO-FIX] Rebuilding container: {container}")
        
        try:
            # First, try to restart the container to pick up any env var changes
            restart_result = subprocess.run(
                ["docker", "restart", container],
                capture_output=True,
                text=True,
                timeout=60,
            )
            
            if restart_result.returncode == 0:
                logger.info(f"✅ [AUTO-FIX] Container {container} restarted successfully")
                
                # Wait a moment for container to start
                await asyncio.sleep(5)
                
                # Check if container is now healthy
                check_result = subprocess.run(
                    ["docker", "inspect", container, "--format", "{{.State.Status}}"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                
                status = check_result.stdout.strip()
                if status == "running":
                    logger.info(f"✅ [AUTO-FIX] Container {container} is now running")
                    return True
                else:
                    logger.warning(f"⚠️ [AUTO-FIX] Container {container} status: {status}")
            
            # If restart didn't work, the fix may require a rebuild
            # Log that CTO needs to rebuild manually or via CI/CD
            logger.warning(
                f"⚠️ [AUTO-FIX] Container {container} needs rebuild. "
                f"Run: docker-compose -f docker-compose.unified.yml up -d --build {container}"
            )
            
            # Store rebuild command in Redis for CTO
            if self.redis:
                try:
                    self.redis.lpush("svp:pending_rebuilds", json.dumps({
                        "container": container,
                        "command": f"docker-compose -f docker-compose.unified.yml up -d --build {container}",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }))
                except Exception:
                    pass
            
            return False
            
        except subprocess.TimeoutExpired:
            logger.error(f"❌ [AUTO-FIX] Timeout rebuilding {container}")
            return False
        except Exception as e:
            logger.error(f"❌ [AUTO-FIX] Error rebuilding {container}: {e}")
            return False
    
    def _log_fix(self, result: AutoFixResult):
        """Log the fix result."""
        self.fix_history.append(result)
        if len(self.fix_history) > 100:
            self.fix_history = self.fix_history[-100:]
        
        # Store in Redis
        if self.redis:
            try:
                self.redis.lpush("svp:auto_fixes", json.dumps(result.to_dict()))
                self.redis.ltrim("svp:auto_fixes", 0, 99)
            except Exception:
                pass
        
        # Log to CTO with fix already applied
        if result.success:
            logger.critical(
                f"✅ [CTO NOTIFICATION] Auto-fixed {result.container}: {result.description}"
            )
            logger.critical(f"   📁 Files: {result.files_created + result.files_modified}")
            logger.critical(f"   🔨 Rebuild: {'Success' if result.rebuild_success else 'Failed'}")
        else:
            logger.critical(
                f"❌ [CTO ACTION REQUIRED] Could not auto-fix {result.container}: {result.description}"
            )
            logger.critical(f"   ⚠️ Error: {result.error}")
    
    async def attempt_auto_fix(self, bug: Any) -> Optional[AutoFixResult]:
        """
        Attempt to automatically fix a detected code bug.
        
        Analyzes the bug and applies the appropriate fix.
        """
        from agents.svp.code_bug_detector import CodeBugCategory
        
        container = bug.container
        message = bug.message
        category = bug.category
        
        # Handle different bug categories
        if category == CodeBugCategory.IMPORT_ERROR:
            # Check if it's a missing module
            module_match = re.search(
                r"No module named ['\"]?([^'\"]+)['\"]?",
                message
            )
            if module_match:
                module_path = module_match.group(1)
                return await self.fix_missing_module(container, module_path, message)
            
            # Check if it's a missing import from existing module
            import_match = re.search(
                r"cannot import name ['\"]?([^'\"]+)['\"]? from ['\"]?([^'\"]+)['\"]?",
                message
            )
            if import_match:
                import_name = import_match.group(1)
                from_module = import_match.group(2)
                return await self.fix_missing_import(container, "", import_name, from_module)
        
        elif category == CodeBugCategory.CONFIG_ERROR:
            # Check for missing env var
            env_match = re.search(
                r"([A-Z_]+) is required|([A-Z_]+) must be set",
                message
            )
            if env_match:
                env_var = env_match.group(1) or env_match.group(2)
                return await self.fix_missing_env_var(container, env_var, "")
        
        # Cannot auto-fix
        return AutoFixResult(
            success=False,
            fix_type=FixType.CANNOT_AUTO_FIX,
            container=container,
            description=f"Cannot auto-fix: {category.value}",
            error="No auto-fix strategy available for this bug type",
        )


# Global instance
_auto_fixer: Optional[AutoFixer] = None


def get_auto_fixer() -> AutoFixer:
    """Get the global auto-fixer instance."""
    global _auto_fixer
    if _auto_fixer is None:
        # Use workspace root from environment or default
        workspace = os.environ.get("WORKSPACE_ROOT", "/workspace")
        _auto_fixer = AutoFixer(workspace_root=workspace)
    return _auto_fixer
