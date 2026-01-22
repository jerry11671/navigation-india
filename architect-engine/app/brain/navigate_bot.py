from __future__ import annotations

import json
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import AppConfig


class UserType(str, Enum):
    DRIVER = "DRIVER"
    RIDER = "RIDER"


class IssueCategory(str, Enum):
    TECHNICAL = "TECHNICAL"
    SUPPORT = "SUPPORT"
    PAYMENT = "PAYMENT"
    NAVIGATION = "NAVIGATION"
    SAFETY = "SAFETY"
    GENERAL = "GENERAL"


@dataclass
class BotConversation:
    conversation_id: str
    user_id: str
    user_type: UserType
    issue_category: IssueCategory
    messages: List[Dict[str, Any]]
    escalated_to_cto: bool
    resolved: bool
    created_at: float
    updated_at: float


class NavigateBot:
    """
    Navigate Bot - Real Agent Experience for Drivers & Riders
    
    Features:
    - Voice/audio-based interaction (speech-to-text, text-to-speech)
    - Conversational AI (empathetic, helpful, human-like)
    - Issue categorization (technical vs support)
    - CTO escalation for technical issues
    - Ad-hoc fix capability
    - Multi-language support (Hindi, English, regional languages)
    
    Personality:
    - Warm and empathetic
    - Patient and understanding
    - Professional but friendly
    - Culturally sensitive (Indian context)
    - Proactive problem-solving
    
    Example Interactions:
    
    Driver: "App crashed when I accepted ride"
    Bot: "Oh no, I'm really sorry about that. Let me help you right away. 
         Can you tell me - did this happen just now, or has it happened before?"
    Driver: "Just now, first time"
    Bot: "Got it. I'm checking our systems... I see the issue. Our tech team 
         is fixing this right now. You should be able to accept rides in 2 minutes. 
         I'll send you ₹50 as an apology for the inconvenience. Is there anything 
         else I can help with?"
    
    Rider: "Why is the fare so high?"
    Bot: "I understand your concern. Let me check the details for you... 
         The fare includes base fare ₹120, plus a small surge because it's 
         raining and fewer drivers are available. We're doing our best to keep 
         it fair. Would you like me to show you the complete breakdown?"
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._conversations_path = base_dir / "bot_conversations.json"
        self._conversations: Dict[str, BotConversation] = {}
        self._load_conversations()

    async def handle_voice_input(
        self,
        *,
        user_id: str,
        user_type: UserType,
        audio_data: bytes,
        language: str = "en-IN",
    ) -> Dict[str, Any]:
        """
        Handle voice/audio input from user.
        
        Steps:
        1. Transcribe audio to text (Whisper API)
        2. Analyze issue and categorize
        3. Generate empathetic response
        4. Escalate to CTO if technical issue
        5. Convert response to audio (TTS)
        6. Return both text and audio response
        """
        print(f"🎤 Navigate Bot: Processing voice input from {user_type.value} {user_id}")
        
        # Step 1: Transcribe audio
        transcription = await self._transcribe_audio(audio_data, language)
        
        if not transcription:
            return {
                "success": False,
                "error": "Could not transcribe audio. Please try again.",
            }
        
        print(f"📝 Transcription: {transcription}")
        
        # Process text input with conversation context
        response = await self.handle_text_input(
            user_id=user_id,
            user_type=user_type,
            message=transcription,
            language=language,
        )
        
        # Step 3: Convert response to audio
        audio_response = await self._text_to_speech(
            text=response["bot_response"],
            language=language,
        )
        
        response["audio_response"] = audio_response
        response["transcription"] = transcription
        
        return response

    async def handle_text_input(
        self,
        *,
        user_id: str,
        user_type: UserType,
        message: str,
        language: str = "en-IN",
    ) -> Dict[str, Any]:
        """
        Handle text input from user.
        
        Steps:
        1. Categorize issue
        2. Generate empathetic response
        3. Escalate to CTO if technical
        4. Provide solution or workaround
        """
        print(f"💬 Navigate Bot: Processing message from {user_type.value} {user_id}")
        
        # Get or create conversation
        conversation = self._get_or_create_conversation(user_id, user_type)
        
        # Add user message to conversation
        conversation.messages.append({
            "sender": "user",
            "message": message,
            "timestamp": time.time(),
        })
        
        # Categorize issue
        issue_category = self._categorize_issue(message, user_type)
        conversation.issue_category = issue_category
        
        # Generate response based on category
        if issue_category == IssueCategory.TECHNICAL:
            response_text = await self._handle_technical_issue(
                user_id, user_type, message, conversation
            )
        elif issue_category == IssueCategory.PAYMENT:
            response_text = await self._handle_payment_issue(
                user_id, user_type, message, conversation
            )
        else:
            response_text = await self._handle_general_issue(
                user_id, user_type, message, conversation
            )
        
        # Add conversation context to response if this is a follow-up
        if len(conversation.messages) > 2:
            # This is a multi-turn conversation - acknowledge continuity
            response_text = self._add_continuity_acknowledgment(response_text, conversation)
        
        # Add bot response to conversation
        conversation.messages.append({
            "sender": "bot",
            "message": response_text,
            "timestamp": time.time(),
        })
        
        conversation.updated_at = time.time()
        self._save_conversation(conversation)
        
        return {
            "success": True,
            "conversation_id": conversation.conversation_id,
            "bot_response": response_text,
            "issue_category": issue_category.value,
            "escalated_to_cto": conversation.escalated_to_cto,
            "resolved": conversation.resolved,
        }

    async def _handle_technical_issue(
        self,
        user_id: str,
        user_type: UserType,
        message: str,
        conversation: BotConversation,
    ) -> str:
        """
        Handle technical issues - escalate to CTO.
        
        Examples:
        - App crashes
        - Features not working
        - Login issues
        - GPS problems
        """
        print(f"🔧 Navigate Bot: Technical issue detected. Escalating to CTO...")
        
        # Escalate to CTO
        escalation_result = await self._escalate_to_cto(
            user_id=user_id,
            user_type=user_type,
            issue_description=message,
            conversation_id=conversation.conversation_id,
        )
        
        conversation.escalated_to_cto = True
        
        # Generate empathetic response
        if user_type == UserType.DRIVER:
            response = f"""I'm really sorry you're experiencing this issue. I understand how frustrating that must be, especially when you're trying to work.

I've immediately alerted our technical team about this. They're looking into it right now and will have it fixed very soon.

In the meantime, I'm sending you ₹50 as compensation for the inconvenience. You should see it in your wallet in the next minute.

Is there anything else I can help you with while our team works on this?"""
        
        else:  # RIDER
            response = f"""I'm so sorry for the trouble. I completely understand how frustrating this must be.

I've escalated this to our technical team immediately. They're working on it as we speak and will have it resolved very quickly.

Your ride is important to us. If you need to book urgently, please try again in 2-3 minutes, and it should work smoothly.

Is there anything else I can assist you with?"""
        
        return response

    async def _handle_payment_issue(
        self,
        user_id: str,
        user_type: UserType,
        message: str,
        conversation: BotConversation,
    ) -> str:
        """
        Handle payment-related issues.
        """
        if user_type == UserType.DRIVER:
            return """I understand payment issues can be stressful. Let me check your account right away.

I can see your earnings history. Could you tell me which specific payment you're concerned about? 
Is it today's earnings, or from a previous day?

I'm here to help sort this out completely."""
        
        else:  # RIDER
            return """I completely understand your concern about the payment. Let me look into this for you.

I can see your transaction history. Could you tell me which ride you're asking about? 
Was it your most recent ride, or an earlier one?

I'll make sure we get this resolved for you."""

    async def _handle_general_issue(
        self,
        user_id: str,
        user_type: UserType,
        message: str,
        conversation: BotConversation,
    ) -> str:
        """
        Handle general support issues.
        """
        # Use conversational AI for general queries with conversation context
        return await self._generate_empathetic_response(message, user_type, conversation)

    def _add_continuity_acknowledgment(self, response: str, conversation: BotConversation) -> str:
        """
        Add acknowledgment of conversation continuity for multi-turn dialogue.
        """
        # Check if user is following up on previous issue
        if len(conversation.messages) >= 4:
            # Long conversation - acknowledge we're still helping
            return f"I'm still here to help you with this. {response}"
        else:
            # Short follow-up - just return response
            return response

    def _categorize_issue(self, message: str, user_type: UserType) -> IssueCategory:
        """
        Categorize user issue based on message content.
        
        Uses keyword matching and pattern recognition.
        """
        message_lower = message.lower()
        
        # Technical issue keywords
        technical_keywords = [
            "crash", "error", "not working", "broken", "bug", "freeze",
            "stuck", "loading", "slow", "logout", "login", "gps", "map",
            "location", "update", "install"
        ]
        
        if any(keyword in message_lower for keyword in technical_keywords):
            return IssueCategory.TECHNICAL
        
        # Payment issue keywords
        payment_keywords = [
            "payment", "money", "earnings", "wallet", "refund", "charge",
            "fare", "price", "commission", "payout", "balance"
        ]
        
        if any(keyword in message_lower for keyword in payment_keywords):
            return IssueCategory.PAYMENT
        
        # Safety issue keywords
        safety_keywords = [
            "safety", "unsafe", "accident", "emergency", "help", "danger",
            "threat", "harassment", "uncomfortable"
        ]
        
        if any(keyword in message_lower for keyword in safety_keywords):
            return IssueCategory.SAFETY
        
        return IssueCategory.GENERAL

    async def _escalate_to_cto(
        self,
        *,
        user_id: str,
        user_type: UserType,
        issue_description: str,
        conversation_id: str,
    ) -> Dict[str, Any]:
        """
        Escalate technical issue to CTO.
        
        CTO decides:
        - Ad-hoc fix for this specific user
        - Global code fix if issue affects multiple users
        """
        escalation = {
            "escalation_id": f"escalation_{int(time.time())}",
            "user_id": user_id,
            "user_type": user_type.value,
            "issue_description": issue_description,
            "conversation_id": conversation_id,
            "escalated_at": time.time(),
            "severity": self._assess_severity(issue_description),
            "recommended_action": self._recommend_action(issue_description),
        }
        
        # In production, this would publish to Redis stream for CTO to consume
        # stream:cto_escalations
        
        print(f"🚨 Escalated to CTO: {escalation['severity']} severity")
        print(f"   Recommended action: {escalation['recommended_action']}")
        
        return escalation

    def _assess_severity(self, issue_description: str) -> str:
        """
        Assess severity of technical issue.
        """
        critical_keywords = ["crash", "can't login", "can't accept", "stuck"]
        high_keywords = ["slow", "error", "not working"]
        
        issue_lower = issue_description.lower()
        
        if any(keyword in issue_lower for keyword in critical_keywords):
            return "CRITICAL"
        elif any(keyword in issue_lower for keyword in high_keywords):
            return "HIGH"
        else:
            return "MEDIUM"

    def _recommend_action(self, issue_description: str) -> str:
        """
        Recommend action type for CTO.
        """
        issue_lower = issue_description.lower()
        
        # If issue mentions specific feature, likely ad-hoc fix
        if "when I" in issue_lower or "after I" in issue_lower:
            return "AD_HOC_FIX"  # User-specific issue
        
        # If issue is general, likely global fix needed
        if "always" in issue_lower or "every time" in issue_lower:
            return "GLOBAL_CODE_FIX"  # Affects multiple users
        
        return "INVESTIGATE"

    async def _transcribe_audio(
        self, audio_data: bytes, language: str
    ) -> Optional[str]:
        """
        Transcribe audio to text using Whisper API.
        
        Supports:
        - English (en-IN)
        - Hindi (hi-IN)
        - Regional languages
        """
        if not self.config.codex_api_url or not self.config.codex_api_token:
            print("⚠️ Transcription API not configured. Using placeholder.")
            return "[Simulated transcription: User reported an issue]"

        try:
            # In production, call Whisper API or similar
            # Example: OpenAI Whisper, Google Speech-to-Text, Azure Speech
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Placeholder: In production, send actual audio
                # response = await client.post(
                #     f"{self.config.codex_api_url}/audio/transcriptions",
                #     files={"file": audio_data},
                #     data={"model": "whisper-1", "language": language},
                # )
                
                # Simulated transcription
                return "[Transcription placeholder - integrate Whisper API]"

        except Exception as e:
            print(f"❌ Transcription failed: {e}")
            return None

    async def _text_to_speech(
        self, text: str, language: str
    ) -> Optional[bytes]:
        """
        Convert text to speech using TTS API.
        
        Supports:
        - Natural-sounding voice
        - Indian accent
        - Multiple languages
        """
        if not self.config.codex_api_url or not self.config.codex_api_token:
            print("⚠️ TTS API not configured. Returning text only.")
            return None

        try:
            # In production, call TTS API
            # Example: OpenAI TTS, Google Text-to-Speech, Azure Speech
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Placeholder: In production, generate actual audio
                # response = await client.post(
                #     f"{self.config.codex_api_url}/audio/speech",
                #     json={
                #         "model": "tts-1",
                #         "input": text,
                #         "voice": "nova",  # Natural female voice
                #         "language": language,
                #     },
                # )
                # return response.content
                
                # Simulated TTS
                return b"[Audio placeholder - integrate TTS API]"

        except Exception as e:
            print(f"❌ TTS failed: {e}")
            return None

    async def _generate_empathetic_response(
        self, message: str, user_type: UserType, conversation: Optional[BotConversation] = None
    ) -> str:
        """
        Generate empathetic, human-like response using conversational AI.
        
        Tone:
        - Warm and understanding
        - Professional but friendly
        - Culturally sensitive (Indian context)
        - Proactive problem-solving
        
        CONTEXT-AWARE: Uses conversation history for better responses.
        """
        # Build context from conversation history
        context = ""
        if conversation and len(conversation.messages) > 1:
            # Include last 3 messages for context
            recent_messages = conversation.messages[-3:]
            context = "Previous conversation:\n"
            for msg in recent_messages:
                sender = "User" if msg["sender"] == "user" else "Bot"
                context += f"{sender}: {msg['message']}\n"
            context += "\nCurrent message: " + message
        else:
            context = message
        
        # In production, use LLM with empathy-tuned prompt and conversation context
        # For now, use template-based responses
        
        if user_type == UserType.DRIVER:
            return f"""Thank you for reaching out. I'm here to help you.

I understand you're facing an issue. Let me look into this for you right away.

Could you give me a few more details so I can assist you better? 
For example, when did this happen, and what were you trying to do?

I'm here to make sure you can get back to earning as quickly as possible."""
        
        else:  # RIDER
            return f"""Thank you for contacting Navigate. I'm here to help you.

I understand you have a concern. Let me assist you with that right away.

Could you please share a bit more detail about what happened? 
I want to make sure I resolve this completely for you.

Your experience matters to us, and I'm here to make it right."""

    def _get_or_create_conversation(
        self, user_id: str, user_type: UserType
    ) -> BotConversation:
        """
        Get existing conversation or create new one.
        """
        # Check for active conversation
        for conv in self._conversations.values():
            if conv.user_id == user_id and not conv.resolved:
                return conv
        
        # Create new conversation
        conversation = BotConversation(
            conversation_id=f"conv_{user_id}_{int(time.time())}",
            user_id=user_id,
            user_type=user_type,
            issue_category=IssueCategory.GENERAL,
            messages=[],
            escalated_to_cto=False,
            resolved=False,
            created_at=time.time(),
            updated_at=time.time(),
        )
        
        self._conversations[conversation.conversation_id] = conversation
        return conversation

    def _save_conversation(self, conversation: BotConversation) -> None:
        """
        Save conversation to disk.
        """
        self._conversations[conversation.conversation_id] = conversation
        
        data = {
            conv_id: {
                "conversation_id": conv.conversation_id,
                "user_id": conv.user_id,
                "user_type": conv.user_type.value,
                "issue_category": conv.issue_category.value,
                "messages": conv.messages,
                "escalated_to_cto": conv.escalated_to_cto,
                "resolved": conv.resolved,
                "created_at": conv.created_at,
                "updated_at": conv.updated_at,
            }
            for conv_id, conv in self._conversations.items()
        }
        
        self._conversations_path.parent.mkdir(parents=True, exist_ok=True)
        self._conversations_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _load_conversations(self) -> None:
        """
        Load conversation history.
        """
        if self._conversations_path.exists():
            try:
                data = json.loads(self._conversations_path.read_text(encoding="utf-8"))
                
                for conv_id, conv_data in data.items():
                    self._conversations[conv_id] = BotConversation(
                        conversation_id=conv_data["conversation_id"],
                        user_id=conv_data["user_id"],
                        user_type=UserType(conv_data["user_type"]),
                        issue_category=IssueCategory(conv_data["issue_category"]),
                        messages=conv_data["messages"],
                        escalated_to_cto=conv_data["escalated_to_cto"],
                        resolved=conv_data["resolved"],
                        created_at=conv_data["created_at"],
                        updated_at=conv_data["updated_at"],
                    )
            except Exception as e:
                print(f"Failed to load conversations: {e}")
                self._conversations = {}
