"""
Training Engine - Core business logic for driver training and certification.

Handles:
- Certification lifecycle management
- Progress tracking and enforcement
- Quiz scoring and validation
- Lockout enforcement
"""

import json
import os
from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Optional, Dict, Any, List, Tuple

from shared.logger import logger
from shared.redis_client import get_redis
from shared.resource_provider import get_resource_provider

from agents.training.config import TrainingConfig
from agents.training.models import (
    CertificationStatus,
    EnforcementLevel,
    Language,
    REDIS_KEYS,
)


class TrainingEngine:
    """Core training and certification engine"""
    
    def __init__(self, service_name: Optional[str] = None):
        self._service_name = service_name or TrainingConfig.SERVICE_NAME
    
    # =========================================================================
    # Certification Lifecycle
    # =========================================================================
    
    def get_or_create_certification(self, driver_id: str) -> Dict[str, Any]:
        """
        Get current active certification or create a new one.
        
        Returns certification details with enforcement status.
        """
        redis = get_redis()
        provider = get_resource_provider()
        
        # Check cache first
        cache_key = REDIS_KEYS["driver_training_status"].format(driver_id=driver_id)
        cached = redis.get(cache_key)
        if cached:
            try:
                return json.loads(cached)
            except Exception:
                pass
        
        with provider.get_postgres_connection(self._service_name) as conn:
            conn.autocommit = False
            try:
                result = self._get_or_create_certification_db(conn, driver_id)
                conn.commit()
                
                # Cache the result
                try:
                    redis.setex(
                        cache_key,
                        TrainingConfig.STATUS_CACHE_TTL,
                        json.dumps(result, default=str)
                    )
                except Exception:
                    pass
                
                return result
            except Exception:
                conn.rollback()
                raise
    
    def _get_or_create_certification_db(self, conn, driver_id: str) -> Dict[str, Any]:
        """Database operation for get_or_create_certification"""
        with conn.cursor() as cur:
            # Get active module
            cur.execute("""
                SELECT id, code, version, total_hours, validity_months, 
                       renewal_gap_months, passing_score_percent, quiz_interval_percent
                FROM training_modules
                WHERE is_active = true
                ORDER BY version DESC
                LIMIT 1
            """)
            module_row = cur.fetchone()
            
            if not module_row:
                return {
                    "status": "no_module",
                    "message": "No active training module configured",
                    "enforcement_level": "none",
                    "can_drive": True,
                }
            
            module_id = module_row[0]
            module_code = module_row[1]
            total_hours = module_row[3]
            validity_months = module_row[4]
            renewal_gap_months = module_row[5]
            
            # Check for existing active certification
            cur.execute("""
                SELECT id, status, cycle_start_date, cycle_end_date, completed_at,
                       total_progress_percent, total_quiz_score_percent, enforcement_level
                FROM driver_certifications
                WHERE driver_id = %s AND module_id = %s
                  AND cycle_end_date > CURRENT_TIMESTAMP
                ORDER BY cycle_start_date DESC
                LIMIT 1
            """, (driver_id, module_id))
            cert_row = cur.fetchone()
            
            now = datetime.utcnow()
            
            if cert_row:
                cert_id = cert_row[0]
                status = cert_row[1]
                cycle_start = cert_row[2]
                cycle_end = cert_row[3]
                completed_at = cert_row[4]
                progress = float(cert_row[5] or 0)
                quiz_score = float(cert_row[6]) if cert_row[6] else None
                current_enforcement = cert_row[7]
                
                # Calculate days remaining
                days_remaining = (cycle_end - now).days if cycle_end > now else 0
                
                # Determine enforcement level
                enforcement = TrainingConfig.get_enforcement_level(days_remaining, progress)
                
                # Update enforcement level if changed
                if enforcement != current_enforcement:
                    cur.execute("""
                        UPDATE driver_certifications
                        SET enforcement_level = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s
                    """, (enforcement, cert_id))
                
                # Check if driver can drive
                can_drive = self._can_driver_operate(
                    enforcement, progress, status, driver_id, cur
                )
                
                return {
                    "certification_id": cert_id,
                    "module_code": module_code,
                    "status": status,
                    "cycle_start_date": str(cycle_start),
                    "cycle_end_date": str(cycle_end),
                    "days_remaining": days_remaining,
                    "total_progress_percent": progress,
                    "total_quiz_score_percent": quiz_score,
                    "enforcement_level": enforcement,
                    "can_drive": can_drive,
                    "completed_at": str(completed_at) if completed_at else None,
                    "total_hours_required": total_hours,
                }
            
            # Check if we need to wait for renewal gap
            cur.execute("""
                SELECT completed_at
                FROM driver_certifications
                WHERE driver_id = %s AND module_id = %s AND status = 'completed'
                ORDER BY completed_at DESC
                LIMIT 1
            """, (driver_id, module_id))
            last_completed = cur.fetchone()
            
            if last_completed and last_completed[0]:
                next_cycle_start = last_completed[0] + timedelta(days=renewal_gap_months * 30)
                if now < next_cycle_start:
                    return {
                        "status": "renewal_pending",
                        "next_cycle_start": str(next_cycle_start),
                        "enforcement_level": "none",
                        "can_drive": True,
                        "message": f"Next training cycle starts on {next_cycle_start.strftime('%Y-%m-%d')}",
                    }
            
            # Create new certification
            cycle_start = now
            cycle_end = now + timedelta(days=validity_months * 30)
            
            cur.execute("""
                INSERT INTO driver_certifications 
                (driver_id, module_id, status, cycle_start_date, cycle_end_date, enforcement_level)
                VALUES (%s, %s, 'not_started', %s, %s, 'none')
                RETURNING id
            """, (driver_id, module_id, cycle_start, cycle_end))
            cert_id = cur.fetchone()[0]
            
            # Initialize chapter progress records
            cur.execute("""
                SELECT id FROM training_chapters WHERE module_id = %s ORDER BY chapter_number
            """, (module_id,))
            chapters = cur.fetchall()
            
            for (chapter_id,) in chapters:
                cur.execute("""
                    INSERT INTO driver_chapter_progress (certification_id, chapter_id)
                    VALUES (%s, %s)
                    ON CONFLICT (certification_id, chapter_id) DO NOTHING
                """, (cert_id, chapter_id))
            
            days_remaining = (cycle_end - now).days
            
            return {
                "certification_id": cert_id,
                "module_code": module_code,
                "status": "not_started",
                "cycle_start_date": str(cycle_start),
                "cycle_end_date": str(cycle_end),
                "days_remaining": days_remaining,
                "total_progress_percent": 0,
                "total_quiz_score_percent": None,
                "enforcement_level": "none",
                "can_drive": True,
                "total_hours_required": total_hours,
            }
    
    def _can_driver_operate(
        self, enforcement: str, progress: float, status: str, driver_id: str, cur
    ) -> bool:
        """
        Determine if driver can operate based on training status.
        
        Lockout conditions:
        - Last 2 days and not 100% complete
        - Last 4 days and didn't complete 20% today (mandatory period)
        """
        if status == "completed":
            return True
        
        if enforcement == "lockout":
            # Last 2 days - must be 100% complete
            if progress < 100:
                return False
        
        if enforcement == "mandatory":
            # Check today's progress
            today = date.today()
            cur.execute("""
                SELECT progress_percent_start, progress_percent_end
                FROM driver_daily_progress dp
                JOIN driver_certifications dc ON dp.certification_id = dc.id
                WHERE dc.driver_id = %s AND dp.log_date = %s
                ORDER BY dp.created_at DESC
                LIMIT 1
            """, (driver_id, today))
            daily_row = cur.fetchone()
            
            if daily_row:
                daily_progress = float(daily_row[1]) - float(daily_row[0])
                if not TrainingConfig.is_daily_progress_sufficient(daily_progress, enforcement):
                    return False
        
        return True
    
    # =========================================================================
    # Progress Tracking
    # =========================================================================
    
    def record_chapter_progress(
        self,
        driver_id: str,
        chapter_id: int,
        time_spent_seconds: int,
        completed: bool = False,
    ) -> Dict[str, Any]:
        """Record progress on a chapter"""
        redis = get_redis()
        provider = get_resource_provider()
        
        with provider.get_postgres_connection(self._service_name) as conn:
            conn.autocommit = False
            try:
                result = self._record_chapter_progress_db(
                    conn, driver_id, chapter_id, time_spent_seconds, completed
                )
                conn.commit()
                
                # Invalidate cache
                cache_key = REDIS_KEYS["driver_training_status"].format(driver_id=driver_id)
                try:
                    redis.delete(cache_key)
                except Exception:
                    pass
                
                return result
            except Exception:
                conn.rollback()
                raise
    
    def _record_chapter_progress_db(
        self, conn, driver_id: str, chapter_id: int, time_spent_seconds: int, completed: bool
    ) -> Dict[str, Any]:
        """Database operation for recording chapter progress"""
        with conn.cursor() as cur:
            # Get active certification
            cur.execute("""
                SELECT dc.id, dc.module_id, dc.total_progress_percent
                FROM driver_certifications dc
                WHERE dc.driver_id = %s 
                  AND dc.cycle_end_date > CURRENT_TIMESTAMP
                  AND dc.status != 'completed'
                ORDER BY dc.cycle_start_date DESC
                LIMIT 1
            """, (driver_id,))
            cert_row = cur.fetchone()
            
            if not cert_row:
                return {"error": "No active certification found"}
            
            cert_id, module_id, current_progress = cert_row
            
            # Update chapter progress
            now = datetime.utcnow()
            
            if completed:
                cur.execute("""
                    UPDATE driver_chapter_progress
                    SET time_spent_seconds = time_spent_seconds + %s,
                        completed_at = COALESCE(completed_at, %s),
                        started_at = COALESCE(started_at, %s),
                        updated_at = %s
                    WHERE certification_id = %s AND chapter_id = %s
                    RETURNING id, time_spent_seconds, completed_at
                """, (time_spent_seconds, now, now, now, cert_id, chapter_id))
            else:
                cur.execute("""
                    UPDATE driver_chapter_progress
                    SET time_spent_seconds = time_spent_seconds + %s,
                        started_at = COALESCE(started_at, %s),
                        updated_at = %s
                    WHERE certification_id = %s AND chapter_id = %s
                    RETURNING id, time_spent_seconds, completed_at
                """, (time_spent_seconds, now, now, cert_id, chapter_id))
            
            progress_row = cur.fetchone()
            if not progress_row:
                return {"error": "Chapter progress record not found"}
            
            # Calculate new total progress
            new_progress = self._calculate_total_progress(cur, cert_id, module_id)
            
            # Update certification progress
            status = "in_progress" if new_progress > 0 else "not_started"
            if new_progress >= 100:
                status = "completed" if self._all_quizzes_passed(cur, cert_id) else "in_progress"
            
            cur.execute("""
                UPDATE driver_certifications
                SET total_progress_percent = %s,
                    status = %s,
                    completed_at = CASE WHEN %s = 'completed' THEN CURRENT_TIMESTAMP ELSE completed_at END,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (new_progress, status, status, cert_id))
            
            # Update daily progress log
            today = date.today()
            cur.execute("""
                INSERT INTO driver_daily_progress 
                (certification_id, log_date, progress_percent_start, progress_percent_end, time_spent_seconds)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (certification_id, log_date) DO UPDATE SET
                    progress_percent_end = %s,
                    time_spent_seconds = driver_daily_progress.time_spent_seconds + %s
            """, (cert_id, today, current_progress, new_progress, time_spent_seconds,
                  new_progress, time_spent_seconds))
            
            return {
                "certification_id": cert_id,
                "chapter_id": chapter_id,
                "chapter_completed": completed,
                "total_progress_percent": float(new_progress),
                "status": status,
            }
    
    def _calculate_total_progress(self, cur, cert_id: int, module_id: int) -> Decimal:
        """Calculate total progress percentage"""
        # Count total chapters and completed chapters
        cur.execute("""
            SELECT 
                COUNT(*) as total,
                COUNT(CASE WHEN dcp.completed_at IS NOT NULL AND dcp.quiz_passed = true THEN 1 END) as completed
            FROM training_chapters tc
            LEFT JOIN driver_chapter_progress dcp 
                ON tc.id = dcp.chapter_id AND dcp.certification_id = %s
            WHERE tc.module_id = %s
        """, (cert_id, module_id))
        row = cur.fetchone()
        
        if not row or row[0] == 0:
            return Decimal("0")
        
        total, completed = row
        return Decimal(str(round((completed / total) * 100, 2)))
    
    def _all_quizzes_passed(self, cur, cert_id: int) -> bool:
        """Check if all chapter quizzes are passed"""
        cur.execute("""
            SELECT COUNT(*) FROM driver_chapter_progress
            WHERE certification_id = %s AND quiz_passed = false
        """, (cert_id,))
        row = cur.fetchone()
        return row[0] == 0 if row else True
    
    # =========================================================================
    # Quiz System
    # =========================================================================
    
    def get_chapter_quiz(
        self, chapter_id: int, language: str = "en"
    ) -> Dict[str, Any]:
        """Get quiz questions for a chapter"""
        redis = get_redis()
        provider = get_resource_provider()
        
        # Check cache
        cache_key = REDIS_KEYS["quiz_cache"].format(chapter_id=chapter_id, lang=language)
        cached = redis.get(cache_key)
        if cached:
            try:
                return json.loads(cached)
            except Exception:
                pass
        
        with provider.get_postgres_connection(self._service_name) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT tqq.id, tqc.question_text, tqc.options_json, tqc.explanation
                    FROM training_quiz_questions tqq
                    JOIN training_quiz_content tqc ON tqq.id = tqc.question_id
                    WHERE tqq.chapter_id = %s AND tqc.language = %s
                    ORDER BY tqq.question_order
                """, (chapter_id, language))
                rows = cur.fetchall()
                
                # Fallback to English if no content in requested language
                if not rows and language != "en":
                    cur.execute("""
                        SELECT tqq.id, tqc.question_text, tqc.options_json, tqc.explanation
                        FROM training_quiz_questions tqq
                        JOIN training_quiz_content tqc ON tqq.id = tqc.question_id
                        WHERE tqq.chapter_id = %s AND tqc.language = 'en'
                        ORDER BY tqq.question_order
                    """, (chapter_id,))
                    rows = cur.fetchall()
                
                questions = []
                for row in rows:
                    options = row[2] if isinstance(row[2], list) else json.loads(row[2] or "[]")
                    # Remove is_correct from options sent to client
                    client_options = [
                        {"id": opt.get("id"), "text": opt.get("text")}
                        for opt in options
                    ]
                    questions.append({
                        "question_id": row[0],
                        "question_text": row[1],
                        "options": client_options,
                    })
                
                result = {
                    "chapter_id": chapter_id,
                    "language": language,
                    "questions": questions,
                    "passing_score_percent": TrainingConfig.PASSING_SCORE_PERCENT,
                }
                
                # Cache the result
                try:
                    redis.setex(
                        cache_key,
                        TrainingConfig.CONTENT_CACHE_TTL,
                        json.dumps(result)
                    )
                except Exception:
                    pass
                
                return result
    
    def submit_quiz_answers(
        self,
        driver_id: str,
        chapter_id: int,
        answers: Dict[int, str],  # {question_id: selected_option_id}
    ) -> Dict[str, Any]:
        """Submit quiz answers and calculate score"""
        provider = get_resource_provider()
        redis = get_redis()
        
        with provider.get_postgres_connection(self._service_name) as conn:
            conn.autocommit = False
            try:
                result = self._submit_quiz_db(conn, driver_id, chapter_id, answers)
                conn.commit()
                
                # Invalidate cache
                cache_key = REDIS_KEYS["driver_training_status"].format(driver_id=driver_id)
                try:
                    redis.delete(cache_key)
                except Exception:
                    pass
                
                return result
            except Exception:
                conn.rollback()
                raise
    
    def _submit_quiz_db(
        self, conn, driver_id: str, chapter_id: int, answers: Dict[int, str]
    ) -> Dict[str, Any]:
        """Database operation for quiz submission"""
        with conn.cursor() as cur:
            # Get certification
            cur.execute("""
                SELECT dc.id, dcp.quiz_attempts, dcp.quiz_passed
                FROM driver_certifications dc
                JOIN driver_chapter_progress dcp ON dc.id = dcp.certification_id
                WHERE dc.driver_id = %s 
                  AND dcp.chapter_id = %s
                  AND dc.cycle_end_date > CURRENT_TIMESTAMP
                ORDER BY dc.cycle_start_date DESC
                LIMIT 1
            """, (driver_id, chapter_id))
            cert_row = cur.fetchone()
            
            if not cert_row:
                return {"error": "No active certification found"}
            
            cert_id, attempts, already_passed = cert_row
            
            if already_passed:
                return {
                    "already_passed": True,
                    "message": "Quiz already passed for this chapter",
                }
            
            if attempts >= TrainingConfig.MAX_QUIZ_ATTEMPTS:
                return {
                    "error": "Maximum quiz attempts reached",
                    "attempts": attempts,
                    "max_attempts": TrainingConfig.MAX_QUIZ_ATTEMPTS,
                }
            
            # Get correct answers
            cur.execute("""
                SELECT tqq.id, tqc.options_json
                FROM training_quiz_questions tqq
                JOIN training_quiz_content tqc ON tqq.id = tqc.question_id
                WHERE tqq.chapter_id = %s
            """, (chapter_id,))
            question_rows = cur.fetchall()
            
            correct_answers = {}
            for qid, options_json in question_rows:
                options = options_json if isinstance(options_json, list) else json.loads(options_json or "[]")
                for opt in options:
                    if opt.get("is_correct"):
                        correct_answers[qid] = opt.get("id")
                        break
            
            # Calculate score
            total_questions = len(correct_answers)
            if total_questions == 0:
                return {"error": "No quiz questions found for this chapter"}
            
            correct_count = sum(
                1 for qid, ans in answers.items()
                if correct_answers.get(qid) == ans
            )
            
            score_percent = round((correct_count / total_questions) * 100, 2)
            passed = score_percent >= TrainingConfig.PASSING_SCORE_PERCENT
            
            # Update progress
            cur.execute("""
                UPDATE driver_chapter_progress
                SET quiz_score_percent = %s,
                    quiz_attempts = quiz_attempts + 1,
                    quiz_passed = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE certification_id = %s AND chapter_id = %s
            """, (score_percent, passed, cert_id, chapter_id))
            
            # Get explanations for feedback
            explanations = {}
            cur.execute("""
                SELECT tqq.id, tqc.explanation
                FROM training_quiz_questions tqq
                JOIN training_quiz_content tqc ON tqq.id = tqc.question_id
                WHERE tqq.chapter_id = %s AND tqc.explanation IS NOT NULL
            """, (chapter_id,))
            for qid, explanation in cur.fetchall():
                if explanation:
                    explanations[qid] = explanation
            
            return {
                "score_percent": score_percent,
                "passed": passed,
                "correct_count": correct_count,
                "total_questions": total_questions,
                "passing_score": TrainingConfig.PASSING_SCORE_PERCENT,
                "attempts_used": attempts + 1,
                "max_attempts": TrainingConfig.MAX_QUIZ_ATTEMPTS,
                "explanations": explanations,
            }
    
    # =========================================================================
    # Lockout Check (for driver mode activation)
    # =========================================================================
    
    def check_driver_lockout(self, driver_id: str) -> Dict[str, Any]:
        """
        Check if driver is locked out from operating.
        Called when driver tries to go online.
        """
        redis = get_redis()
        
        # Quick check from Redis
        lockout_key = REDIS_KEYS["lockout_flag"].format(driver_id=driver_id)
        if redis.exists(lockout_key):
            cached = redis.get(lockout_key)
            if cached:
                try:
                    return json.loads(cached)
                except Exception:
                    pass
        
        # Full check from database
        cert_status = self.get_or_create_certification(driver_id)
        
        can_drive = cert_status.get("can_drive", True)
        enforcement = cert_status.get("enforcement_level", "none")
        progress = cert_status.get("total_progress_percent", 0)
        
        result = {
            "locked_out": not can_drive,
            "enforcement_level": enforcement,
            "progress_percent": progress,
            "days_remaining": cert_status.get("days_remaining"),
            "message": self._get_lockout_message(enforcement, progress, can_drive),
        }
        
        # Cache lockout status briefly
        if not can_drive:
            try:
                redis.setex(lockout_key, 60, json.dumps(result))  # 1 minute cache
            except Exception:
                pass
        
        return result
    
    def _get_lockout_message(self, enforcement: str, progress: float, can_drive: bool) -> str:
        """Generate user-friendly lockout message"""
        if can_drive:
            if enforcement == "reminder":
                return f"📚 Training reminder: You have {100 - progress:.1f}% remaining. Complete before deadline!"
            elif enforcement == "mandatory":
                return f"⚠️ Mandatory training period! Complete at least 20% today to continue driving."
            return ""
        
        if enforcement == "lockout":
            return "🚫 Training incomplete! Complete your mandatory training to resume driving services."
        elif enforcement == "mandatory":
            return "⚠️ Daily training requirement not met. Complete 20% progress to unlock driving."
        
        return "Training required to continue."
