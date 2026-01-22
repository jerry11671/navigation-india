"""
Content Service - Manages training content retrieval and caching.

Handles:
- Multi-language content delivery
- Content caching in Redis
- Chapter and module listing
"""

import json
import os
from typing import Optional, Dict, Any, List

from shared.logger import logger
from shared.redis_client import get_redis
from shared.resource_provider import get_resource_provider

from agents.training.config import TrainingConfig
from agents.training.models import REDIS_KEYS, Language


class ContentService:
    """Service for managing training content"""
    
    def __init__(self, service_name: Optional[str] = None):
        self._service_name = service_name or TrainingConfig.SERVICE_NAME
    
    def get_module_overview(self, language: str = "en") -> Dict[str, Any]:
        """Get the active training module overview with all chapters"""
        provider = get_resource_provider()
        
        with provider.get_postgres_connection(self._service_name) as conn:
            with conn.cursor() as cur:
                # Get active module
                cur.execute("""
                    SELECT id, code, version, total_hours, validity_months,
                           passing_score_percent, quiz_interval_percent
                    FROM training_modules
                    WHERE is_active = true
                    ORDER BY version DESC
                    LIMIT 1
                """)
                module_row = cur.fetchone()
                
                if not module_row:
                    return {"error": "No active training module"}
                
                module_id = module_row[0]
                
                # Get chapters with content
                cur.execute("""
                    SELECT tc.id, tc.chapter_number, tc.estimated_minutes,
                           COALESCE(tcc.title, tcc_en.title) as title
                    FROM training_chapters tc
                    LEFT JOIN training_chapter_content tcc 
                        ON tc.id = tcc.chapter_id AND tcc.language = %s
                    LEFT JOIN training_chapter_content tcc_en 
                        ON tc.id = tcc_en.chapter_id AND tcc_en.language = 'en'
                    WHERE tc.module_id = %s
                    ORDER BY tc.chapter_number
                """, (language, module_id))
                chapters = cur.fetchall()
                
                chapter_list = [
                    {
                        "chapter_id": row[0],
                        "chapter_number": row[1],
                        "estimated_minutes": row[2],
                        "title": row[3] or f"Chapter {row[1]}",
                    }
                    for row in chapters
                ]
                
                total_minutes = sum(c["estimated_minutes"] for c in chapter_list)
                
                return {
                    "module_id": module_id,
                    "module_code": module_row[1],
                    "version": module_row[2],
                    "total_hours": module_row[3],
                    "total_chapters": len(chapter_list),
                    "total_estimated_minutes": total_minutes,
                    "validity_months": module_row[4],
                    "passing_score_percent": module_row[5],
                    "quiz_interval_percent": module_row[6],
                    "chapters": chapter_list,
                    "language": language,
                }
    
    def get_chapter_content(
        self, chapter_id: int, language: str = "en"
    ) -> Dict[str, Any]:
        """Get full content for a specific chapter"""
        redis = get_redis()
        
        # Check cache
        cache_key = REDIS_KEYS["training_content_cache"].format(
            module_id="*", chapter_id=chapter_id, lang=language
        )
        cached = redis.get(cache_key)
        if cached:
            try:
                return json.loads(cached)
            except Exception:
                pass
        
        provider = get_resource_provider()
        
        with provider.get_postgres_connection(self._service_name) as conn:
            with conn.cursor() as cur:
                # Get chapter info
                cur.execute("""
                    SELECT tc.id, tc.module_id, tc.chapter_number, tc.estimated_minutes,
                           tcc.title, tcc.content_json, tcc.language
                    FROM training_chapters tc
                    LEFT JOIN training_chapter_content tcc 
                        ON tc.id = tcc.chapter_id AND tcc.language = %s
                    WHERE tc.id = %s
                """, (language, chapter_id))
                row = cur.fetchone()
                
                if not row:
                    return {"error": "Chapter not found"}
                
                # Fallback to English if no content in requested language
                if not row[4]:  # title is null
                    cur.execute("""
                        SELECT title, content_json
                        FROM training_chapter_content
                        WHERE chapter_id = %s AND language = 'en'
                    """, (chapter_id,))
                    fallback = cur.fetchone()
                    if fallback:
                        title = fallback[0]
                        content_json = fallback[1]
                        actual_language = "en"
                    else:
                        title = f"Chapter {row[2]}"
                        content_json = {}
                        actual_language = language
                else:
                    title = row[4]
                    content_json = row[5] if isinstance(row[5], dict) else json.loads(row[5] or "{}")
                    actual_language = row[6]
                
                # Get next/prev chapter info
                cur.execute("""
                    SELECT id, chapter_number FROM training_chapters
                    WHERE module_id = %s AND chapter_number = %s
                """, (row[1], row[2] - 1))
                prev_chapter = cur.fetchone()
                
                cur.execute("""
                    SELECT id, chapter_number FROM training_chapters
                    WHERE module_id = %s AND chapter_number = %s
                """, (row[1], row[2] + 1))
                next_chapter = cur.fetchone()
                
                # Check if chapter has quiz
                cur.execute("""
                    SELECT COUNT(*) FROM training_quiz_questions WHERE chapter_id = %s
                """, (chapter_id,))
                quiz_count = cur.fetchone()[0]
                
                result = {
                    "chapter_id": row[0],
                    "module_id": row[1],
                    "chapter_number": row[2],
                    "estimated_minutes": row[3],
                    "title": title,
                    "content": content_json,
                    "language": actual_language,
                    "has_quiz": quiz_count > 0,
                    "quiz_question_count": quiz_count,
                    "prev_chapter_id": prev_chapter[0] if prev_chapter else None,
                    "next_chapter_id": next_chapter[0] if next_chapter else None,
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
    
    def get_driver_progress(
        self, driver_id: str, language: str = "en"
    ) -> Dict[str, Any]:
        """Get driver's progress on all chapters"""
        provider = get_resource_provider()
        
        with provider.get_postgres_connection(self._service_name) as conn:
            with conn.cursor() as cur:
                # Get active certification
                cur.execute("""
                    SELECT dc.id, dc.module_id, dc.status, dc.total_progress_percent,
                           dc.cycle_start_date, dc.cycle_end_date, dc.enforcement_level
                    FROM driver_certifications dc
                    WHERE dc.driver_id = %s 
                      AND dc.cycle_end_date > CURRENT_TIMESTAMP
                    ORDER BY dc.cycle_start_date DESC
                    LIMIT 1
                """, (driver_id,))
                cert_row = cur.fetchone()
                
                if not cert_row:
                    return {"error": "No active certification"}
                
                cert_id = cert_row[0]
                module_id = cert_row[1]
                
                # Get chapter progress
                cur.execute("""
                    SELECT tc.id, tc.chapter_number, tc.estimated_minutes,
                           COALESCE(tcc.title, tcc_en.title, 'Chapter ' || tc.chapter_number) as title,
                           dcp.started_at, dcp.completed_at, dcp.time_spent_seconds,
                           dcp.quiz_score_percent, dcp.quiz_passed
                    FROM training_chapters tc
                    LEFT JOIN training_chapter_content tcc 
                        ON tc.id = tcc.chapter_id AND tcc.language = %s
                    LEFT JOIN training_chapter_content tcc_en 
                        ON tc.id = tcc_en.chapter_id AND tcc_en.language = 'en'
                    LEFT JOIN driver_chapter_progress dcp 
                        ON tc.id = dcp.chapter_id AND dcp.certification_id = %s
                    WHERE tc.module_id = %s
                    ORDER BY tc.chapter_number
                """, (language, cert_id, module_id))
                chapters = cur.fetchall()
                
                chapter_progress = []
                for row in chapters:
                    status = "not_started"
                    if row[5]:  # completed_at
                        status = "completed" if row[8] else "quiz_pending"
                    elif row[4]:  # started_at
                        status = "in_progress"
                    
                    chapter_progress.append({
                        "chapter_id": row[0],
                        "chapter_number": row[1],
                        "estimated_minutes": row[2],
                        "title": row[3],
                        "status": status,
                        "time_spent_seconds": row[6] or 0,
                        "quiz_score_percent": float(row[7]) if row[7] else None,
                        "quiz_passed": row[8] or False,
                    })
                
                return {
                    "certification_id": cert_id,
                    "module_id": module_id,
                    "status": cert_row[2],
                    "total_progress_percent": float(cert_row[3]),
                    "cycle_start_date": str(cert_row[4]),
                    "cycle_end_date": str(cert_row[5]),
                    "enforcement_level": cert_row[6],
                    "chapters": chapter_progress,
                    "language": language,
                }
    
    def get_available_languages(self) -> List[Dict[str, str]]:
        """Get list of supported languages"""
        return [
            {"code": "en", "name": "English", "native_name": "English"},
            {"code": "hi", "name": "Hindi", "native_name": "हिन्दी"},
            {"code": "te", "name": "Telugu", "native_name": "తెలుగు"},
            {"code": "ta", "name": "Tamil", "native_name": "தமிழ்"},
            {"code": "kn", "name": "Kannada", "native_name": "ಕನ್ನಡ"},
        ]
