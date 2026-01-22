"""
Code Bug Detector - Realtime detection of code-level errors in containers.

This module monitors container logs for code-level bugs like:
- ImportError / ModuleNotFoundError
- SyntaxError
- AttributeError
- TypeError
- NameError
- Pydantic validation errors
- Configuration errors

When detected, it immediately notifies the CTO via multiple channels.
"""

import asyncio
import json
import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Set

from shared.logger import logger
from shared.redis_client import get_redis


class CodeBugSeverity(str, Enum):
    CRITICAL = "critical"  # Service cannot start
    HIGH = "high"  # Major functionality broken
    MEDIUM = "medium"  # Some features affected
    LOW = "low"  # Minor issues


class CodeBugCategory(str, Enum):
    IMPORT_ERROR = "import_error"
    SYNTAX_ERROR = "syntax_error"
    TYPE_ERROR = "type_error"
    ATTRIBUTE_ERROR = "attribute_error"
    NAME_ERROR = "name_error"
    CONFIG_ERROR = "config_error"
    PYDANTIC_ERROR = "pydantic_error"
    DEPENDENCY_ERROR = "dependency_error"
    RUNTIME_ERROR = "runtime_error"
    UNKNOWN = "unknown"


@dataclass
class CodeBug:
    """Represents a detected code bug."""
    bug_id: str
    container: str
    category: CodeBugCategory
    severity: CodeBugSeverity
    message: str
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    module_name: Optional[str] = None
    stack_trace: Optional[str] = None
    suggested_fix: Optional[str] = None
    detected_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    notified: bool = False
    resolved: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bug_id": self.bug_id,
            "container": self.container,
            "category": self.category.value,
            "severity": self.severity.value,
            "message": self.message,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "module_name": self.module_name,
            "stack_trace": self.stack_trace,
            "suggested_fix": self.suggested_fix,
            "detected_at": self.detected_at,
            "notified": self.notified,
            "resolved": self.resolved,
        }


# Patterns for detecting code bugs in container logs (Python)
CODE_BUG_PATTERNS = [
    # Import errors
    (r"ModuleNotFoundError: No module named ['\"]?([^'\"]+)['\"]?", CodeBugCategory.IMPORT_ERROR, CodeBugSeverity.CRITICAL),
    (r"ImportError: cannot import name ['\"]?([^'\"]+)['\"]? from ['\"]?([^'\"]+)['\"]?", CodeBugCategory.IMPORT_ERROR, CodeBugSeverity.CRITICAL),
    (r"ImportError: No module named ['\"]?([^'\"]+)['\"]?", CodeBugCategory.IMPORT_ERROR, CodeBugSeverity.CRITICAL),
    
    # Syntax errors
    (r"SyntaxError: (.+)", CodeBugCategory.SYNTAX_ERROR, CodeBugSeverity.CRITICAL),
    (r"IndentationError: (.+)", CodeBugCategory.SYNTAX_ERROR, CodeBugSeverity.CRITICAL),
    
    # Type errors
    (r"TypeError: (.+)", CodeBugCategory.TYPE_ERROR, CodeBugSeverity.HIGH),
    
    # Attribute errors
    (r"AttributeError: (.+)", CodeBugCategory.ATTRIBUTE_ERROR, CodeBugSeverity.HIGH),
    
    # Name errors
    (r"NameError: name ['\"]?([^'\"]+)['\"]? is not defined", CodeBugCategory.NAME_ERROR, CodeBugSeverity.HIGH),
    
    # Pydantic validation errors
    (r"pydantic.*ValidationError: (\d+) validation error", CodeBugCategory.PYDANTIC_ERROR, CodeBugSeverity.CRITICAL),
    (r"Value error, (.+) \[type=value_error", CodeBugCategory.CONFIG_ERROR, CodeBugSeverity.CRITICAL),
    
    # Configuration errors
    (r"KeyError: ['\"]?([^'\"]+)['\"]?", CodeBugCategory.CONFIG_ERROR, CodeBugSeverity.HIGH),
    (r"Environment variable ['\"]?([^'\"]+)['\"]? (is not set|not found|required)", CodeBugCategory.CONFIG_ERROR, CodeBugSeverity.CRITICAL),
    
    # Dependency errors
    (r"pkg_resources\.DistributionNotFound: (.+)", CodeBugCategory.DEPENDENCY_ERROR, CodeBugSeverity.CRITICAL),
    (r"ModuleNotFoundError: No module named ['\"]?pip['\"]?", CodeBugCategory.DEPENDENCY_ERROR, CodeBugSeverity.CRITICAL),
]

# Flutter/Dart specific error patterns
FLUTTER_BUG_PATTERNS = [
    # Dart compilation errors
    (r"Error: Couldn't resolve the package ['\"]?([^'\"]+)['\"]?", CodeBugCategory.IMPORT_ERROR, CodeBugSeverity.CRITICAL),
    (r"Error: Target of URI doesn't exist: ['\"]?([^'\"]+)['\"]?", CodeBugCategory.IMPORT_ERROR, CodeBugSeverity.CRITICAL),
    (r"Error: Undefined name ['\"]?([^'\"]+)['\"]?", CodeBugCategory.NAME_ERROR, CodeBugSeverity.CRITICAL),
    (r"Error: The method ['\"]?([^'\"]+)['\"]? isn't defined", CodeBugCategory.ATTRIBUTE_ERROR, CodeBugSeverity.CRITICAL),
    (r"Error: The getter ['\"]?([^'\"]+)['\"]? isn't defined", CodeBugCategory.ATTRIBUTE_ERROR, CodeBugSeverity.CRITICAL),
    (r"Error: The setter ['\"]?([^'\"]+)['\"]? isn't defined", CodeBugCategory.ATTRIBUTE_ERROR, CodeBugSeverity.CRITICAL),
    (r"Error: A value of type ['\"]?([^'\"]+)['\"]? can't be assigned", CodeBugCategory.TYPE_ERROR, CodeBugSeverity.CRITICAL),
    (r"Error: The argument type ['\"]?([^'\"]+)['\"]? can't be assigned", CodeBugCategory.TYPE_ERROR, CodeBugSeverity.CRITICAL),
    
    # Flutter widget errors
    (r"RenderFlex overflowed", CodeBugCategory.RUNTIME_ERROR, CodeBugSeverity.MEDIUM),
    (r"A RenderFlex overflowed by (\d+\.?\d*) pixels", CodeBugCategory.RUNTIME_ERROR, CodeBugSeverity.MEDIUM),
    (r"setState\(\) called after dispose\(\)", CodeBugCategory.RUNTIME_ERROR, CodeBugSeverity.HIGH),
    (r"Looking up a deactivated widget's ancestor", CodeBugCategory.RUNTIME_ERROR, CodeBugSeverity.HIGH),
    (r"Null check operator used on a null value", CodeBugCategory.TYPE_ERROR, CodeBugSeverity.HIGH),
    (r"type ['\"]?Null['\"]? is not a subtype of type", CodeBugCategory.TYPE_ERROR, CodeBugSeverity.HIGH),
    (r"NoSuchMethodError: The method ['\"]?([^'\"]+)['\"]? was called on null", CodeBugCategory.ATTRIBUTE_ERROR, CodeBugSeverity.HIGH),
    
    # Riverpod errors
    (r"ProviderNotFoundException", CodeBugCategory.CONFIG_ERROR, CodeBugSeverity.HIGH),
    (r"Bad state: No ProviderScope found", CodeBugCategory.CONFIG_ERROR, CodeBugSeverity.CRITICAL),
    
    # Dio/Network errors that indicate code issues
    (r"DioException.*Invalid argument", CodeBugCategory.TYPE_ERROR, CodeBugSeverity.HIGH),
    (r"FormatException: (.+)", CodeBugCategory.TYPE_ERROR, CodeBugSeverity.HIGH),
    
    # Build errors
    (r"FAILURE: Build failed with an exception", CodeBugCategory.SYNTAX_ERROR, CodeBugSeverity.CRITICAL),
    (r"Compiler message:", CodeBugCategory.SYNTAX_ERROR, CodeBugSeverity.CRITICAL),
    (r"lib/.*\.dart:\d+:\d+: Error:", CodeBugCategory.SYNTAX_ERROR, CodeBugSeverity.CRITICAL),
]

# Dart file path extraction pattern
DART_FILE_PATH_PATTERN = r'(lib/[^\s:]+\.dart):(\d+):(\d+)'

# File path extraction pattern
FILE_PATH_PATTERN = r'File "([^"]+)", line (\d+)'


class CodeBugDetector:
    """Detects code-level bugs by analyzing container logs and auto-fixes them."""
    
    def __init__(self):
        self.detected_bugs: Dict[str, CodeBug] = {}  # bug_id -> CodeBug
        self.container_bug_counts: Dict[str, int] = {}  # container -> count
        self.redis = None
        self.cto_notifier: Optional["CTONotifier"] = None
        self.auto_fixer: Optional[Any] = None
        self._checked_containers: Set[str] = set()
        self._last_log_positions: Dict[str, int] = {}  # container -> last checked line count
    
    async def initialize(self):
        """Initialize Redis connection, CTO notifier, and auto-fixer."""
        try:
            self.redis = get_redis()
            self.cto_notifier = CTONotifier()
            await self.cto_notifier.initialize()
            
            # Initialize auto-fixer for realtime fixes
            from agents.svp.auto_fixer import get_auto_fixer
            self.auto_fixer = get_auto_fixer()
            await self.auto_fixer.initialize()
            
            logger.info("🔍 Code Bug Detector initialized with Auto-Fixer")
        except Exception as e:
            logger.warning(f"Code Bug Detector initialization warning: {e}")
    
    async def _attempt_auto_fix(self, bug: CodeBug) -> Optional[Any]:
        """Attempt to automatically fix a detected code bug."""
        if not self.auto_fixer:
            return None
        
        try:
            return await self.auto_fixer.attempt_auto_fix(bug)
        except Exception as e:
            logger.error(f"Auto-fix attempt failed: {e}")
            return None
    
    async def scan_container_logs(self, container_name: str, tail_lines: int = 100) -> List[CodeBug]:
        """Scan a container's logs for code bugs."""
        bugs_found = []
        
        try:
            # Get container logs
            result = subprocess.run(
                ["docker", "logs", container_name, "--tail", str(tail_lines)],
                capture_output=True,
                text=True,
                timeout=10,
            )
            
            # Combine stdout and stderr
            logs = result.stdout + "\n" + result.stderr
            
            # Parse logs for code bugs
            bugs_found = self._parse_logs_for_bugs(container_name, logs)
            
            # Store new bugs and attempt auto-fix
            for bug in bugs_found:
                if bug.bug_id not in self.detected_bugs:
                    self.detected_bugs[bug.bug_id] = bug
                    self.container_bug_counts[container_name] = \
                        self.container_bug_counts.get(container_name, 0) + 1
                    
                    # Log the detection
                    logger.critical(
                        f"🐛 [CODE BUG DETECTED] {container_name}: {bug.category.value} - {bug.message}"
                    )
                    if bug.file_path:
                        logger.critical(f"   📁 File: {bug.file_path}:{bug.line_number}")
                    
                    # ATTEMPT AUTO-FIX FIRST before notifying CTO
                    fix_result = await self._attempt_auto_fix(bug)
                    
                    if fix_result and fix_result.success:
                        # Bug was auto-fixed - notify CTO of the fix, not the bug
                        logger.critical(
                            f"✅ [AUTO-FIXED] {container_name}: {fix_result.description}"
                        )
                        logger.critical(f"   🔨 Rebuild: {'Success' if fix_result.rebuild_success else 'Pending'}")
                        bug.resolved = True
                        
                        # Notify CTO that fix was applied
                        if self.cto_notifier:
                            await self.cto_notifier.notify_auto_fix(bug, fix_result)
                    else:
                        # Could not auto-fix - notify CTO for manual intervention
                        if bug.suggested_fix:
                            logger.warning(f"   💡 Manual fix required: {bug.suggested_fix}")
                        
                        if self.cto_notifier:
                            await self.cto_notifier.notify_code_bug(bug)
                    
                    # Store in Redis for persistence
                    if self.redis:
                        try:
                            self.redis.hset(
                                "svp:code_bugs",
                                bug.bug_id,
                                json.dumps(bug.to_dict())
                            )
                            self.redis.lpush("svp:code_bugs:recent", json.dumps(bug.to_dict()))
                            self.redis.ltrim("svp:code_bugs:recent", 0, 99)  # Keep last 100
                        except Exception as e:
                            logger.warning(f"Failed to store bug in Redis: {e}")
            
            return bugs_found
            
        except subprocess.TimeoutExpired:
            logger.warning(f"Timeout getting logs for {container_name}")
            return []
        except Exception as e:
            logger.warning(f"Error scanning logs for {container_name}: {e}")
            return []
    
    def _parse_logs_for_bugs(self, container_name: str, logs: str, is_flutter: bool = False) -> List[CodeBug]:
        """Parse log content for code bugs."""
        bugs = []
        lines = logs.split("\n")
        
        # Track file paths from stack traces
        current_file_path = None
        current_line_number = None
        
        # Choose patterns based on source
        patterns_to_check = FLUTTER_BUG_PATTERNS if is_flutter else CODE_BUG_PATTERNS
        # Also check Python patterns for Flutter containers that might have Python errors
        if not is_flutter:
            patterns_to_check = CODE_BUG_PATTERNS
        
        for i, line in enumerate(lines):
            # Extract file path from stack trace (Python)
            file_match = re.search(FILE_PATH_PATTERN, line)
            if file_match:
                current_file_path = file_match.group(1)
                current_line_number = int(file_match.group(2))
            
            # Extract file path from Dart stack trace
            dart_file_match = re.search(DART_FILE_PATH_PATTERN, line)
            if dart_file_match:
                current_file_path = dart_file_match.group(1)
                current_line_number = int(dart_file_match.group(2))
            
            # Check for bug patterns
            for pattern, category, severity in patterns_to_check:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    # Generate unique bug ID
                    bug_id = f"{container_name}_{category.value}_{hash(line) % 100000}"
                    
                    # Skip if already detected
                    if bug_id in self.detected_bugs:
                        continue
                    
                    # Extract module name for import errors
                    module_name = None
                    if category == CodeBugCategory.IMPORT_ERROR:
                        module_name = match.group(1) if match.groups() else None
                    
                    # Get surrounding context as stack trace
                    start_idx = max(0, i - 10)
                    end_idx = min(len(lines), i + 3)
                    stack_trace = "\n".join(lines[start_idx:end_idx])
                    
                    # Generate suggested fix
                    suggested_fix = self._generate_fix_suggestion(category, match, module_name)
                    
                    bug = CodeBug(
                        bug_id=bug_id,
                        container=container_name,
                        category=category,
                        severity=severity,
                        message=line.strip(),
                        file_path=current_file_path,
                        line_number=current_line_number,
                        module_name=module_name,
                        stack_trace=stack_trace,
                        suggested_fix=suggested_fix,
                    )
                    bugs.append(bug)
                    
                    # Reset file tracking after finding a bug
                    current_file_path = None
                    current_line_number = None
        
        return bugs
    
    def _generate_fix_suggestion(
        self, 
        category: CodeBugCategory, 
        match: re.Match, 
        module_name: Optional[str]
    ) -> str:
        """Generate a suggested fix for the bug."""
        if category == CodeBugCategory.IMPORT_ERROR:
            if module_name:
                # Check if it's a missing file or missing package
                if "." in module_name and "app." in module_name:
                    return f"Create the missing module file: {module_name.replace('.', '/')}.py"
                else:
                    return f"Install missing package: pip install {module_name}"
        
        elif category == CodeBugCategory.SYNTAX_ERROR:
            return "Fix syntax error in the indicated file and line"
        
        elif category == CodeBugCategory.CONFIG_ERROR:
            if match.groups():
                var_name = match.group(1)
                return f"Add missing environment variable or config: {var_name}"
        
        elif category == CodeBugCategory.PYDANTIC_ERROR:
            return "Fix Pydantic model validation - check field types and required fields"
        
        elif category == CodeBugCategory.DEPENDENCY_ERROR:
            return "Install missing dependencies: pip install -r requirements.txt"
        
        return "Review the stack trace and fix the indicated error"
    
    async def scan_all_restarting_containers(self) -> List[CodeBug]:
        """Scan all containers that are in restart loop for code bugs."""
        all_bugs = []
        
        try:
            # Get containers in restart loop or exited with error
            result = subprocess.run(
                ["docker", "ps", "-a", "--format", "{{.Names}}\t{{.Status}}"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            
            for line in result.stdout.strip().split("\n"):
                if not line.strip():
                    continue
                
                parts = line.split("\t")
                if len(parts) < 2:
                    continue
                
                container_name = parts[0]
                status = parts[1].lower()
                
                # Check containers that are restarting or exited with error
                if "restarting" in status or ("exited" in status and "exited (0)" not in status):
                    bugs = await self.scan_container_logs(container_name)
                    all_bugs.extend(bugs)
            
            return all_bugs
            
        except Exception as e:
            logger.error(f"Error scanning restarting containers: {e}")
            return []
    
    def get_unresolved_bugs(self) -> List[CodeBug]:
        """Get all unresolved bugs."""
        return [bug for bug in self.detected_bugs.values() if not bug.resolved]
    
    def get_bugs_by_container(self, container_name: str) -> List[CodeBug]:
        """Get all bugs for a specific container."""
        return [bug for bug in self.detected_bugs.values() if bug.container == container_name]
    
    def mark_resolved(self, bug_id: str) -> bool:
        """Mark a bug as resolved."""
        if bug_id in self.detected_bugs:
            self.detected_bugs[bug_id].resolved = True
            if self.redis:
                try:
                    self.redis.hset(
                        "svp:code_bugs",
                        bug_id,
                        json.dumps(self.detected_bugs[bug_id].to_dict())
                    )
                except Exception:
                    pass
            return True
        return False
    
    async def ingest_flutter_error(
        self,
        app_name: str,
        error_message: str,
        stack_trace: Optional[str] = None,
        file_path: Optional[str] = None,
        line_number: Optional[int] = None,
    ) -> Optional[CodeBug]:
        """
        Ingest a code bug reported from Flutter apps (customer-ui, driver-ui).
        
        This allows Flutter apps to report code-level errors directly to SVP
        for CTO notification.
        """
        # Parse the error message and stack trace for Flutter patterns
        full_text = f"{error_message}\n{stack_trace or ''}"
        
        # Check against Flutter patterns
        for pattern, category, severity in FLUTTER_BUG_PATTERNS:
            match = re.search(pattern, full_text, re.IGNORECASE)
            if match:
                # Generate unique bug ID
                bug_id = f"flutter_{app_name}_{category.value}_{hash(error_message) % 100000}"
                
                # Skip if already detected
                if bug_id in self.detected_bugs:
                    return self.detected_bugs[bug_id]
                
                # Extract file path from stack trace if not provided
                if not file_path and stack_trace:
                    dart_match = re.search(DART_FILE_PATH_PATTERN, stack_trace)
                    if dart_match:
                        file_path = dart_match.group(1)
                        line_number = int(dart_match.group(2))
                
                # Generate suggested fix
                suggested_fix = self._generate_flutter_fix_suggestion(category, match, error_message)
                
                bug = CodeBug(
                    bug_id=bug_id,
                    container=f"flutter:{app_name}",
                    category=category,
                    severity=severity,
                    message=error_message[:500],  # Truncate long messages
                    file_path=file_path,
                    line_number=line_number,
                    stack_trace=stack_trace[:2000] if stack_trace else None,
                    suggested_fix=suggested_fix,
                )
                
                # Store the bug
                self.detected_bugs[bug_id] = bug
                self.container_bug_counts[f"flutter:{app_name}"] = \
                    self.container_bug_counts.get(f"flutter:{app_name}", 0) + 1
                
                # Log the detection
                logger.critical(
                    f"🐛 [FLUTTER CODE BUG] {app_name}: {category.value} - {error_message[:100]}"
                )
                if file_path:
                    logger.critical(f"   📁 File: {file_path}:{line_number}")
                if suggested_fix:
                    logger.info(f"   💡 Suggested fix: {suggested_fix}")
                
                # Notify CTO immediately
                if self.cto_notifier:
                    await self.cto_notifier.notify_code_bug(bug)
                
                # Store in Redis
                if self.redis:
                    try:
                        self.redis.hset("svp:code_bugs", bug_id, json.dumps(bug.to_dict()))
                        self.redis.lpush("svp:code_bugs:flutter", json.dumps(bug.to_dict()))
                        self.redis.ltrim("svp:code_bugs:flutter", 0, 99)
                    except Exception as e:
                        logger.warning(f"Failed to store Flutter bug in Redis: {e}")
                
                return bug
        
        return None
    
    def _generate_flutter_fix_suggestion(
        self,
        category: CodeBugCategory,
        match: re.Match,
        error_message: str,
    ) -> str:
        """Generate a suggested fix for Flutter bugs."""
        if category == CodeBugCategory.IMPORT_ERROR:
            if "package" in error_message.lower():
                return "Run 'flutter pub get' to install missing packages"
            return "Check import path and ensure the file exists"
        
        elif category == CodeBugCategory.TYPE_ERROR:
            if "null" in error_message.lower():
                return "Add null check or use null-aware operators (?., ??)"
            return "Check type compatibility and add proper type casting"
        
        elif category == CodeBugCategory.ATTRIBUTE_ERROR:
            return "Check if the method/property exists on the object type"
        
        elif category == CodeBugCategory.NAME_ERROR:
            return "Define the variable/function or check for typos"
        
        elif category == CodeBugCategory.CONFIG_ERROR:
            if "ProviderScope" in error_message:
                return "Wrap your app with ProviderScope in main.dart"
            return "Check Riverpod provider configuration"
        
        elif category == CodeBugCategory.RUNTIME_ERROR:
            if "RenderFlex" in error_message:
                return "Wrap content in Expanded/Flexible or use SingleChildScrollView"
            if "setState" in error_message:
                return "Check if widget is still mounted before calling setState"
            return "Review widget lifecycle and state management"
        
        elif category == CodeBugCategory.SYNTAX_ERROR:
            return "Fix Dart syntax error - check for missing semicolons, brackets, etc."
        
        return "Review the error and stack trace for details"
    
    def get_flutter_bugs(self, app_name: Optional[str] = None) -> List[CodeBug]:
        """Get all Flutter-related bugs, optionally filtered by app."""
        bugs = [
            bug for bug in self.detected_bugs.values()
            if bug.container.startswith("flutter:")
        ]
        if app_name:
            bugs = [bug for bug in bugs if bug.container == f"flutter:{app_name}"]
        return bugs


class CTONotifier:
    """Notifies CTO of critical code bugs in realtime."""
    
    def __init__(self):
        self.redis = None
        self.notification_history: List[Dict[str, Any]] = []
        self.notification_channel = "svp:cto_alerts"
    
    async def initialize(self):
        """Initialize Redis connection."""
        try:
            self.redis = get_redis()
        except Exception as e:
            logger.warning(f"CTONotifier Redis init warning: {e}")
    
    async def notify_code_bug(self, bug: CodeBug):
        """Send immediate notification to CTO about a code bug."""
        notification = {
            "type": "CODE_BUG_ALERT",
            "priority": "IMMEDIATE" if bug.severity == CodeBugSeverity.CRITICAL else "HIGH",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "container": bug.container,
            "category": bug.category.value,
            "severity": bug.severity.value,
            "message": bug.message,
            "file_path": bug.file_path,
            "line_number": bug.line_number,
            "suggested_fix": bug.suggested_fix,
            "action_required": True,
        }
        
        # Log the notification
        logger.critical(
            f"🚨 [CTO ALERT] Code bug in {bug.container}: {bug.category.value}"
        )
        logger.critical(f"   📋 {bug.message}")
        if bug.suggested_fix:
            logger.critical(f"   💡 Fix: {bug.suggested_fix}")
        
        # Store notification
        self.notification_history.append(notification)
        if len(self.notification_history) > 100:
            self.notification_history = self.notification_history[-100:]
        
        # Publish to Redis for realtime subscribers
        if self.redis:
            try:
                # Publish to channel for realtime listeners
                self.redis.publish(self.notification_channel, json.dumps(notification))
                
                # Store in list for retrieval
                self.redis.lpush("svp:cto_notifications", json.dumps(notification))
                self.redis.ltrim("svp:cto_notifications", 0, 99)
                
                # Set a flag for pending critical issues
                if bug.severity == CodeBugSeverity.CRITICAL:
                    self.redis.set(
                        f"svp:critical_bug:{bug.container}",
                        json.dumps(bug.to_dict()),
                        ex=3600  # Expire after 1 hour
                    )
            except Exception as e:
                logger.warning(f"Failed to publish CTO notification: {e}")
        
        bug.notified = True
    
    async def notify_auto_fix(self, bug: CodeBug, fix_result: Any):
        """Notify CTO that a bug was automatically fixed."""
        notification = {
            "type": "AUTO_FIX_APPLIED",
            "priority": "INFO",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "container": bug.container,
            "category": bug.category.value,
            "original_bug": bug.message[:200],
            "fix_applied": fix_result.description if fix_result else "Unknown",
            "files_created": fix_result.files_created if fix_result else [],
            "files_modified": fix_result.files_modified if fix_result else [],
            "rebuild_success": fix_result.rebuild_success if fix_result else False,
            "action_required": False,
        }
        
        # Log the auto-fix notification
        logger.critical(
            f"✅ [CTO INFO] Auto-fixed {bug.container}: {fix_result.description if fix_result else 'Unknown'}"
        )
        logger.critical(f"   📁 Files: {(fix_result.files_created if fix_result else []) + (fix_result.files_modified if fix_result else [])}")
        logger.critical(f"   🔨 Rebuild: {'Success' if fix_result and fix_result.rebuild_success else 'Pending'}")
        
        # Store notification
        self.notification_history.append(notification)
        if len(self.notification_history) > 100:
            self.notification_history = self.notification_history[-100:]
        
        # Publish to Redis
        if self.redis:
            try:
                self.redis.publish(self.notification_channel, json.dumps(notification))
                self.redis.lpush("svp:cto_notifications", json.dumps(notification))
                self.redis.ltrim("svp:cto_notifications", 0, 99)
                
                # Clear critical bug flag since it's fixed
                self.redis.delete(f"svp:critical_bug:{bug.container}")
            except Exception as e:
                logger.warning(f"Failed to publish auto-fix notification: {e}")
        
        bug.notified = True
        bug.resolved = True
    
    async def notify_bug_resolved(self, bug: CodeBug):
        """Notify CTO that a bug has been resolved."""
        notification = {
            "type": "CODE_BUG_RESOLVED",
            "priority": "INFO",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "container": bug.container,
            "category": bug.category.value,
            "message": f"Bug resolved: {bug.message[:100]}",
        }
        
        logger.info(f"✅ [CTO NOTIFICATION] Bug resolved in {bug.container}")
        
        if self.redis:
            try:
                self.redis.publish(self.notification_channel, json.dumps(notification))
                self.redis.delete(f"svp:critical_bug:{bug.container}")
            except Exception:
                pass
    
    def get_pending_notifications(self) -> List[Dict[str, Any]]:
        """Get all pending notifications."""
        return self.notification_history


# Global instance
_code_bug_detector: Optional[CodeBugDetector] = None


def get_code_bug_detector() -> CodeBugDetector:
    """Get the global code bug detector instance."""
    global _code_bug_detector
    if _code_bug_detector is None:
        _code_bug_detector = CodeBugDetector()
    return _code_bug_detector


async def code_bug_scan_loop():
    """Background loop to continuously scan for code bugs."""
    detector = get_code_bug_detector()
    await detector.initialize()
    
    logger.info("🔍 Code Bug Scanner started - monitoring for code-level errors")
    
    while True:
        try:
            # Scan all restarting/errored containers
            bugs = await detector.scan_all_restarting_containers()
            
            if bugs:
                logger.warning(f"🐛 [SVP CODE SCAN] Found {len(bugs)} new code bugs")
            
            # Wait before next scan
            await asyncio.sleep(30)  # Scan every 30 seconds
            
        except Exception as e:
            logger.error(f"Code bug scan loop error: {e}")
            await asyncio.sleep(10)
