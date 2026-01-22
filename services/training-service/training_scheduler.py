"""
Training Scheduler Service
Manages onboarding and 6-month refresher cycle enforcement
"""

from datetime import datetime, timedelta
from typing import Optional, Dict
import redis.asyncio as redis
import json

class TrainingScheduler:
    """
    Enforces training requirements:
    - Initial onboarding (app-related modules only) before first ride
    - 6-month refresher courses for continued operation
    """
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis = redis.from_url(redis_url)
        
        # Training requirements
        self.onboarding_modules = ["m001", "m002", "m005"]
        self.onboarding_quizzes = ["q001", "q002", "q005"]
        self.onboarding_min_score = 75
        
        self.refresher_modules = ["m003", "m009", "m010"]
        self.refresher_quizzes = ["q003", "q009", "q010"]
        self.refresher_min_score = 85
        self.refresher_frequency_months = 6
        self.grace_period_days = 15
    
    async def check_onboarding_status(self, user_id: str) -> Dict:
        """
        Check if user has completed initial onboarding
        Required before accepting first ride
        """
        onboarding_key = f"training:onboarding:{user_id}"
        status = await self.redis.get(onboarding_key)
        
        if status:
            data = json.loads(status)
            return {
                "completed": True,
                "completed_at": data["completed_at"],
                "can_accept_rides": True,
                "modules_completed": data["modules"],
                "quizzes_passed": data["quizzes"]
            }
        
        # Check progress
        progress = await self._get_module_progress(user_id, self.onboarding_modules)
        quiz_results = await self._get_quiz_results(user_id, self.onboarding_quizzes)
        
        modules_done = all(progress.values())
        quizzes_passed = all(
            result.get("passed", False) 
            for result in quiz_results.values()
        )
        
        return {
            "completed": modules_done and quizzes_passed,
            "can_accept_rides": modules_done and quizzes_passed,
            "modules_progress": progress,
            "quizzes_progress": quiz_results,
            "next_required_module": self._get_next_required_module(progress)
        }
    
    async def complete_onboarding(self, user_id: str) -> bool:
        """
        Mark onboarding as complete after verifying all requirements
        """
        status = await self.check_onboarding_status(user_id)
        
        if not status["completed"]:
            return False
        
        # Record onboarding completion
        onboarding_key = f"training:onboarding:{user_id}"
        data = {
            "completed_at": datetime.now().isoformat(),
            "modules": self.onboarding_modules,
            "quizzes": self.onboarding_quizzes
        }
        await self.redis.set(onboarding_key, json.dumps(data))
        
        # Schedule first refresher in 6 months
        await self.schedule_next_refresher(user_id)
        
        # Enable ride acceptance
        await self.redis.set(f"driver:can_accept_rides:{user_id}", "true")
        
        return True
    
    async def schedule_next_refresher(self, user_id: str):
        """
        Schedule next 6-month refresher course
        """
        next_due = datetime.now() + timedelta(days=30 * self.refresher_frequency_months)
        
        refresher_key = f"training:refresher:next_due:{user_id}"
        await self.redis.set(
            refresher_key,
            json.dumps({
                "due_date": next_due.isoformat(),
                "grace_period_ends": (next_due + timedelta(days=self.grace_period_days)).isoformat()
            })
        )
    
    async def check_refresher_status(self, user_id: str) -> Dict:
        """
        Check if user needs to complete refresher course
        """
        refresher_key = f"training:refresher:next_due:{user_id}"
        due_data = await self.redis.get(refresher_key)
        
        if not due_data:
            # No refresher scheduled yet (might be during onboarding)
            return {
                "due": False,
                "can_accept_rides": True,
                "message": "No refresher required yet"
            }
        
        due_info = json.loads(due_data)
        due_date = datetime.fromisoformat(due_info["due_date"])
        grace_ends = datetime.fromisoformat(due_info["grace_period_ends"])
        now = datetime.now()
        
        # Check if refresher is overdue
        if now > grace_ends:
            # Suspend ride acceptance
            await self.redis.set(f"driver:can_accept_rides:{user_id}", "false")
            return {
                "due": True,
                "overdue": True,
                "can_accept_rides": False,
                "due_date": due_date.isoformat(),
                "days_overdue": (now - grace_ends).days,
                "message": "Refresher course OVERDUE. Complete immediately to accept rides."
            }
        
        # Check if in grace period
        if now > due_date:
            days_remaining = (grace_ends - now).days
            return {
                "due": True,
                "in_grace_period": True,
                "can_accept_rides": True,
                "due_date": due_date.isoformat(),
                "days_remaining": days_remaining,
                "message": f"Refresher course due. {days_remaining} days grace period remaining."
            }
        
        # Check if upcoming (within 30 days)
        if (due_date - now).days <= 30:
            return {
                "due": False,
                "upcoming": True,
                "can_accept_rides": True,
                "due_date": due_date.isoformat(),
                "days_until_due": (due_date - now).days,
                "message": f"Refresher course due in {(due_date - now).days} days"
            }
        
        return {
            "due": False,
            "can_accept_rides": True,
            "next_due_date": due_date.isoformat(),
            "message": "No refresher required currently"
        }
    
    async def complete_refresher(self, user_id: str) -> bool:
        """
        Mark refresher as complete after verifying all requirements
        """
        # Check if all refresher modules and quizzes completed
        progress = await self._get_module_progress(user_id, self.refresher_modules)
        quiz_results = await self._get_quiz_results(user_id, self.refresher_quizzes)
        
        modules_done = all(progress.values())
        quizzes_passed = all(
            result.get("passed", False) and result.get("score", 0) >= self.refresher_min_score
            for result in quiz_results.values()
        )
        
        if not (modules_done and quizzes_passed):
            return False
        
        # Record refresher completion
        completion_key = f"training:refresher:completed:{user_id}"
        completion_data = {
            "completed_at": datetime.now().isoformat(),
            "modules": self.refresher_modules,
            "quizzes": self.refresher_quizzes
        }
        
        # Add to history
        history_key = f"training:refresher:history:{user_id}"
        await self.redis.lpush(history_key, json.dumps(completion_data))
        
        # Schedule next refresher
        await self.schedule_next_refresher(user_id)
        
        # Re-enable ride acceptance if it was suspended
        await self.redis.set(f"driver:can_accept_rides:{user_id}", "true")
        
        return True
    
    async def can_accept_rides(self, user_id: str) -> Dict:
        """
        Comprehensive check if driver can accept rides
        Combines onboarding and refresher status
        """
        # Check onboarding
        onboarding = await self.check_onboarding_status(user_id)
        if not onboarding["completed"]:
            return {
                "can_accept": False,
                "reason": "onboarding_incomplete",
                "message": "Complete initial onboarding modules to start accepting rides",
                "required_modules": self.onboarding_modules,
                "progress": onboarding
            }
        
        # Check refresher
        refresher = await self.check_refresher_status(user_id)
        if refresher.get("overdue", False):
            return {
                "can_accept": False,
                "reason": "refresher_overdue",
                "message": refresher["message"],
                "required_modules": self.refresher_modules,
                "days_overdue": refresher["days_overdue"]
            }
        
        return {
            "can_accept": True,
            "onboarding_completed": True,
            "refresher_status": refresher,
            "message": "Driver can accept rides"
        }
    
    async def get_driver_training_dashboard(self, user_id: str) -> Dict:
        """
        Get complete training status for driver dashboard
        """
        onboarding = await self.check_onboarding_status(user_id)
        refresher = await self.check_refresher_status(user_id)
        can_ride = await self.can_accept_rides(user_id)
        
        # Get completion history
        history_key = f"training:refresher:history:{user_id}"
        history_count = await self.redis.llen(history_key)
        
        return {
            "can_accept_rides": can_ride["can_accept"],
            "onboarding": {
                "status": "completed" if onboarding["completed"] else "in_progress",
                "modules": self.onboarding_modules,
                "progress": onboarding.get("modules_progress", {})
            },
            "refresher": {
                "status": "overdue" if refresher.get("overdue") else ("due" if refresher.get("due") else "current"),
                "next_due": refresher.get("due_date"),
                "modules": self.refresher_modules,
                "completed_count": history_count
            },
            "alerts": self._get_training_alerts(onboarding, refresher),
            "recommended_action": self._get_recommended_action(onboarding, refresher)
        }
    
    async def _get_module_progress(self, user_id: str, module_ids: list) -> Dict[str, bool]:
        """Check if modules are completed"""
        progress = {}
        progress_key = f"training:progress:{user_id}"
        
        for module_id in module_ids:
            # Check if any section from module is completed
            # Simplified: check if quiz for module is passed
            module_data = await self.redis.hget(progress_key, module_id)
            progress[module_id] = bool(module_data)
        
        return progress
    
    async def _get_quiz_results(self, user_id: str, quiz_ids: list) -> Dict:
        """Get quiz results"""
        results = {}
        
        for quiz_id in quiz_ids:
            quiz_key = f"training:quiz:{user_id}:{quiz_id}"
            result = await self.redis.get(quiz_key)
            
            if result:
                results[quiz_id] = json.loads(result)
            else:
                results[quiz_id] = {"passed": False, "score": 0}
        
        return results
    
    def _get_next_required_module(self, progress: Dict[str, bool]) -> Optional[str]:
        """Get next module that needs to be completed"""
        for module_id in self.onboarding_modules:
            if not progress.get(module_id, False):
                return module_id
        return None
    
    def _get_training_alerts(self, onboarding: Dict, refresher: Dict) -> list:
        """Generate alert messages"""
        alerts = []
        
        if not onboarding["completed"]:
            alerts.append({
                "level": "error",
                "message": "Complete onboarding to start accepting rides"
            })
        
        if refresher.get("overdue"):
            alerts.append({
                "level": "error",
                "message": f"Refresher course {refresher['days_overdue']} days overdue"
            })
        elif refresher.get("in_grace_period"):
            alerts.append({
                "level": "warning",
                "message": f"{refresher['days_remaining']} days to complete refresher"
            })
        elif refresher.get("upcoming"):
            alerts.append({
                "level": "info",
                "message": f"Refresher due in {refresher['days_until_due']} days"
            })
        
        return alerts
    
    def _get_recommended_action(self, onboarding: Dict, refresher: Dict) -> str:
        """Get recommended next action"""
        if not onboarding["completed"]:
            next_module = onboarding.get("next_required_module")
            return f"Complete module {next_module} to continue onboarding"
        
        if refresher.get("overdue"):
            return "Complete refresher course immediately to resume accepting rides"
        
        if refresher.get("in_grace_period") or refresher.get("upcoming"):
            return "Schedule time to complete refresher course"
        
        return "All training current. Keep up the good work!"


# Initialize scheduler
if __name__ == "__main__":
    import asyncio
    
    async def test():
        scheduler = TrainingScheduler()
        
        # Example: Check if driver can accept rides
        status = await scheduler.can_accept_rides("driver_123")
        print(json.dumps(status, indent=2))
        
        # Example: Get dashboard
        dashboard = await scheduler.get_driver_training_dashboard("driver_123")
        print(json.dumps(dashboard, indent=2))
    
    asyncio.run(test())
