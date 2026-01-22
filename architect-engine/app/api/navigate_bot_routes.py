from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, File, Form, UploadFile
from pydantic import BaseModel

from app.brain.navigate_bot import NavigateBot, UserType

router = APIRouter(prefix="/v1/bot", tags=["navigate_bot"])


class TextMessageRequest(BaseModel):
    user_id: str
    user_type: str
    message: str
    language: str = "en-IN"


@router.post("/voice")
async def handle_voice_input(
    user_id: str = Form(...),
    user_type: str = Form(...),
    language: str = Form("en-IN"),
    audio: UploadFile = File(...),
) -> Dict[str, Any]:
    """
    Handle voice/audio input from driver or rider.
    
    Navigate Bot provides real agent experience:
    - Transcribes audio to text (Whisper)
    - Analyzes issue and categorizes
    - Generates empathetic response
    - Escalates to CTO if technical issue
    - Converts response to audio (TTS)
    
    Returns both text and audio response.
    """
    bot = NavigateBot()
    
    # Read audio data
    audio_data = await audio.read()
    
    # Process voice input
    result = await bot.handle_voice_input(
        user_id=user_id,
        user_type=UserType(user_type),
        audio_data=audio_data,
        language=language,
    )
    
    return {
        "ok": True,
        "result": result,
    }


@router.post("/text")
async def handle_text_input(
    payload: TextMessageRequest,
) -> Dict[str, Any]:
    """
    Handle text input from driver or rider.
    
    Navigate Bot provides conversational support:
    - Categorizes issue (technical, payment, safety, general)
    - Generates empathetic response
    - Escalates to CTO if technical
    - Provides solutions or workarounds
    """
    bot = NavigateBot()
    
    result = await bot.handle_text_input(
        user_id=payload.user_id,
        user_type=UserType(payload.user_type),
        message=payload.message,
        language=payload.language,
    )
    
    return {
        "ok": True,
        "result": result,
    }


@router.get("/conversation/{user_id}")
async def get_conversation_history(
    user_id: str,
) -> Dict[str, Any]:
    """
    Get conversation history for a user.
    """
    bot = NavigateBot()
    
    # Find active conversation
    conversation = None
    for conv in bot._conversations.values():
        if conv.user_id == user_id and not conv.resolved:
            conversation = conv
            break
    
    if not conversation:
        return {
            "ok": True,
            "conversation": None,
            "message": "No active conversation found",
        }
    
    return {
        "ok": True,
        "conversation": {
            "conversation_id": conversation.conversation_id,
            "user_type": conversation.user_type.value,
            "issue_category": conversation.issue_category.value,
            "messages": conversation.messages,
            "escalated_to_cto": conversation.escalated_to_cto,
            "resolved": conversation.resolved,
        },
    }


@router.post("/conversation/{conversation_id}/resolve")
async def resolve_conversation(
    conversation_id: str,
) -> Dict[str, Any]:
    """
    Mark conversation as resolved.
    """
    bot = NavigateBot()
    
    if conversation_id in bot._conversations:
        conversation = bot._conversations[conversation_id]
        conversation.resolved = True
        conversation.updated_at = time.time()
        bot._save_conversation(conversation)
        
        return {
            "ok": True,
            "message": "Conversation marked as resolved",
        }
    
    return {
        "ok": False,
        "message": "Conversation not found",
    }


import time
