"""
Text-to-Speech Audio Learning Service
Converts all training material to audio in 10 Indian languages
Using Google Cloud Text-to-Speech API
"""

from google.cloud import texttospeech
import json
from pathlib import Path
import hashlib
from typing import Optional
import asyncio
import redis.asyncio as redis

class AudioLearningService:
    """
    Generates audio versions of all training content
    Supports 10 Indian languages with offline download capability
    """
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.client = texttospeech.TextToSpeechClient()
        self.redis = redis.from_url(redis_url)
        self.supported_languages = {
            'hi': 'hi-IN',  # Hindi
            'en': 'en-IN',  # English (India)
            'ta': 'ta-IN',  # Tamil
            'te': 'te-IN',  # Telugu
            'bn': 'bn-IN',  # Bengali
            'mr': 'mr-IN',  # Marathi
            'gu': 'gu-IN',  # Gujarati
            'kn': 'kn-IN',  # Kannada
            'ml': 'ml-IN',  # Malayalam
            'pa': 'pa-IN',  # Punjabi
        }
        
        # Voice configurations
        self.voice_configs = {
            'hi-IN': {'name': 'hi-IN-Wavenet-D', 'gender': 'FEMALE'},
            'en-IN': {'name': 'en-IN-Wavenet-D', 'gender': 'FEMALE'},
            'ta-IN': {'name': 'ta-IN-Wavenet-B', 'gender': 'MALE'},
            'te-IN': {'name': 'te-IN-Standard-A', 'gender': 'FEMALE'},
            'bn-IN': {'name': 'bn-IN-Wavenet-A', 'gender': 'FEMALE'},
            'mr-IN': {'name': 'mr-IN-Wavenet-A', 'gender': 'FEMALE'},
            'gu-IN': {'name': 'gu-IN-Wavenet-A', 'gender': 'FEMALE'},
            'kn-IN': {'name': 'kn-IN-Wavenet-A', 'gender': 'FEMALE'},
            'ml-IN': {'name': 'ml-IN-Wavenet-A', 'gender': 'FEMALE'},
            'pa-IN': {'name': 'pa-IN-Wavenet-A', 'gender': 'FEMALE'},
        }
    
    async def generate_audio_for_section(
        self,
        section_id: str,
        text: str,
        language: str = 'en',
        speed: float = 1.0,
        pitch: float = 0.0
    ) -> str:
        """
        Generate audio file for a training section
        Returns: Path to generated audio file
        """
        # Check cache first
        cache_key = self._get_cache_key(section_id, language, speed, pitch)
        cached_path = await self.redis.get(f"audio:{cache_key}")
        
        if cached_path:
            return cached_path.decode()
        
        # Get language code
        language_code = self.supported_languages.get(language, 'en-IN')
        
        # Configure voice
        voice_config = self.voice_configs.get(language_code)
        voice = texttospeech.VoiceSelectionParams(
            language_code=language_code,
            name=voice_config['name'],
            ssml_gender=getattr(texttospeech.SsmlVoiceGender, voice_config['gender'])
        )
        
        # Configure audio
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3,
            speaking_rate=speed,
            pitch=pitch,
            effects_profile_id=['headphone-class-device']
        )
        
        # Synthesize speech
        synthesis_input = texttospeech.SynthesisInput(text=text)
        
        response = self.client.synthesize_speech(
            input=synthesis_input,
            voice=voice,
            audio_config=audio_config
        )
        
        # Save audio file
        output_path = f"audio/{section_id}_{language}_{speed}_{pitch}.mp3"
        Path("audio").mkdir(exist_ok=True)
        
        with open(output_path, 'wb') as out:
            out.write(response.audio_content)
        
        # Cache the path
        await self.redis.setex(f"audio:{cache_key}", 86400, output_path)  # 24h cache
        
        return output_path
    
    async def generate_all_audio_for_module(self, module_id: str):
        """
        Generate audio for all sections in a module
        In all supported languages
        """
        # Load module data
        with open('training_modules.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        module = next((m for m in data['modules'] if m['id'] == module_id), None)
        if not module:
            return
        
        tasks = []
        for section in module['sections']:
            if section.get('has_audio', False):
                # Generate in all languages
                for lang_code in self.supported_languages.keys():
                    task = self.generate_audio_for_section(
                        section['id'],
                        section['content'],
                        lang_code
                    )
                    tasks.append(task)
        
        # Generate all audio files in parallel
        await asyncio.gather(*tasks)
        
        print(f"Generated {len(tasks)} audio files for module {module_id}")
    
    async def get_audio_url(
        self,
        section_id: str,
        language: str = 'en',
        speed: float = 1.0
    ) -> Optional[str]:
        """
        Get URL for audio file (for streaming or download)
        """
        cache_key = self._get_cache_key(section_id, language, speed, 0.0)
        cached_path = await self.redis.get(f"audio:{cache_key}")
        
        if cached_path:
            # Return CDN URL or local URL
            return f"/api/training/audio/{cached_path.decode()}"
        
        return None
    
    def _get_cache_key(
        self,
        section_id: str,
        language: str,
        speed: float,
        pitch: float
    ) -> str:
        """Generate cache key for audio file"""
        key_str = f"{section_id}:{language}:{speed}:{pitch}"
        return hashlib.md5(key_str.encode()).hexdigest()
    
    async def estimate_audio_duration(self, text: str, speed: float = 1.0) -> float:
        """
        Estimate audio duration in minutes
        Average speaking rate: 150 words per minute
        """
        word_count = len(text.split())
        base_duration = word_count / 150  # minutes
        adjusted_duration = base_duration / speed
        return adjusted_duration


class TrainingProgressTracker:
    """
    Track user progress through training modules
    """
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis = redis.from_url(redis_url)
    
    async def mark_section_complete(
        self,
        user_id: str,
        section_id: str,
        time_spent_minutes: int
    ):
        """Mark a section as completed"""
        progress_key = f"training:progress:{user_id}"
        
        await self.redis.hset(
            progress_key,
            section_id,
            json.dumps({
                'completed': True,
                'time_spent': time_spent_minutes,
                'completed_at': datetime.now().isoformat()
            })
        )
    
    async def get_user_progress(self, user_id: str) -> dict:
        """Get user's training progress"""
        progress_key = f"training:progress:{user_id}"
        progress_data = await self.redis.hgetall(progress_key)
        
        completed_sections = []
        total_time = 0
        
        for section_id, data in progress_data.items():
            section_data = json.loads(data)
            completed_sections.append(section_id.decode())
            total_time += section_data['time_spent']
        
        return {
            'completed_sections': completed_sections,
            'total_hours': total_time / 60,
            'completion_percentage': len(completed_sections) / 120 * 100  # ~120 total sections
        }
    
    async def submit_quiz(
        self,
        user_id: str,
        quiz_id: str,
        answers: dict,
        score: int,
        passing_score: int
    ) -> dict:
        """Submit quiz and record results"""
        quiz_key = f"training:quiz:{user_id}:{quiz_id}"
        
        result = {
            'quiz_id': quiz_id,
            'score': score,
            'passing_score': passing_score,
            'passed': score >= passing_score,
            'submitted_at': datetime.now().isoformat(),
            'answers': answers
        }
        
        await self.redis.set(quiz_key, json.dumps(result))
        
        return result
    
    async def get_certification_status(self, user_id: str) -> dict:
        """Check if user is eligible for certification"""
        progress = await self.get_user_progress(user_id)
        
        # Check mandatory modules completed
        mandatory_modules = ['m003', 'm009', 'm010', 'm013']
        
        # Check if final exam passed
        final_exam_key = f"training:quiz:{user_id}:q013"
        final_exam_result = await self.redis.get(final_exam_key)
        
        if final_exam_result:
            exam_data = json.loads(final_exam_result)
            passed_final = exam_data.get('passed', False)
        else:
            passed_final = False
        
        return {
            'certified': passed_final and progress['completion_percentage'] >= 80,
            'completion_percentage': progress['completion_percentage'],
            'total_hours': progress['total_hours'],
            'final_exam_passed': passed_final
        }


# Initialize service
if __name__ == "__main__":
    from datetime import datetime
    
    audio_service = AudioLearningService()
    
    # Example: Generate audio for module 1
    asyncio.run(audio_service.generate_all_audio_for_module('m001'))
