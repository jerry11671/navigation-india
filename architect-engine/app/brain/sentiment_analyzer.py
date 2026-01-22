"""
AI-Powered Sentiment Analysis with Emotion Detection
Quantum-inspired semantic understanding
"""

import re
from typing import Tuple


class SentimentAnalyzer:
    """
    Emotion-aware sentiment analysis for Navigate Bot
    
    Detects:
    - Anger/frustration (escalate priority)
    - Fear/anxiety (provide reassurance)
    - Satisfaction (positive reinforcement)
    - Confusion (provide clarity)
    """

    def __init__(self):
        # Emotion lexicons
        self.anger_keywords = [
            "angry", "frustrated", "furious", "mad", "pissed", "annoyed",
            "terrible", "worst", "useless", "stupid", "idiot", "scam", "fraud"
        ]
        
        self.fear_keywords = [
            "scared", "afraid", "worried", "anxious", "nervous", "unsafe",
            "dangerous", "threat", "emergency", "help", "sos"
        ]
        
        self.satisfaction_keywords = [
            "great", "excellent", "amazing", "wonderful", "perfect", "love",
            "thank", "appreciate", "helpful", "good", "nice"
        ]
        
        self.confusion_keywords = [
            "confused", "don't understand", "unclear", "what", "how", "why",
            "explain", "help me understand"
        ]

    def analyze(self, text: str) -> Tuple[str, float, str]:
        """
        Analyze sentiment and emotion
        
        Returns: (sentiment: str, confidence: float, emotion: str)
        """
        text_lower = text.lower()
        
        # Count emotion indicators
        anger_score = sum(1 for word in self.anger_keywords if word in text_lower)
        fear_score = sum(1 for word in self.fear_keywords if word in text_lower)
        satisfaction_score = sum(1 for word in self.satisfaction_keywords if word in text_lower)
        confusion_score = sum(1 for word in self.confusion_keywords if word in text_lower)
        
        # Determine dominant emotion
        scores = {
            "ANGER": anger_score,
            "FEAR": fear_score,
            "SATISFACTION": satisfaction_score,
            "CONFUSION": confusion_score,
        }
        
        dominant_emotion = max(scores, key=scores.get)
        max_score = scores[dominant_emotion]
        
        # Calculate confidence
        total_score = sum(scores.values())
        confidence = max_score / total_score if total_score > 0 else 0.0
        
        # Determine sentiment
        if dominant_emotion in ["ANGER", "FEAR"]:
            sentiment = "NEGATIVE"
        elif dominant_emotion == "SATISFACTION":
            sentiment = "POSITIVE"
        else:
            sentiment = "NEUTRAL"
        
        return sentiment, confidence, dominant_emotion

    def should_escalate(self, text: str) -> Tuple[bool, str]:
        """
        Determine if message should be escalated
        
        Returns: (should_escalate: bool, reason: str)
        """
        sentiment, confidence, emotion = self.analyze(text)
        
        # Escalate if high-confidence negative emotion
        if sentiment == "NEGATIVE" and confidence > 0.7:
            if emotion == "ANGER":
                return True, "High anger detected - escalating to human agent"
            elif emotion == "FEAR":
                return True, "Safety concern detected - escalating immediately"
        
        # Check for safety keywords
        safety_keywords = ["accident", "emergency", "police", "harassment", "assault", "threat"]
        if any(keyword in text.lower() for keyword in safety_keywords):
            return True, "Safety keyword detected - CRITICAL escalation"
        
        return False, ""

    def get_response_tone(self, emotion: str) -> str:
        """Get appropriate response tone based on emotion"""
        tones = {
            "ANGER": "empathetic_apologetic",
            "FEAR": "reassuring_supportive",
            "SATISFACTION": "positive_reinforcing",
            "CONFUSION": "clear_explanatory",
        }
        return tones.get(emotion, "neutral_helpful")
