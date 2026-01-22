from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Iterable, Mapping, Optional


class PrimaryEmotion(str, Enum):
    JOY = "JOY"
    ANGER = "ANGER"
    SADNESS = "SADNESS"
    TRUST = "TRUST"
    DISGUST = "DISGUST"
    FEAR = "FEAR"


class IntentLabel(str, Enum):
    CHURN_RISK = "CHURN_RISK"
    SUPPORT_REQUEST = "SUPPORT_REQUEST"
    PRAISE = "PRAISE"
    NEUTRAL = "NEUTRAL"


class Aspect(str, Enum):
    ASPECT_COMFORT = "ASPECT_COMFORT"
    ASPECT_SAFETY = "ASPECT_SAFETY"
    ASPECT_CLEANLINESS = "ASPECT_CLEANLINESS"
    ASPECT_PUNCTUALITY = "ASPECT_PUNCTUALITY"
    ASPECT_ROUTE = "ASPECT_ROUTE"
    ASPECT_BEHAVIOR = "ASPECT_BEHAVIOR"


@dataclass(frozen=True)
class BehavioralAnalysis:
    sentiment_score: float  # -1.0 .. +1.0
    primary_emotion: PrimaryEmotion
    intent_label: IntentLabel
    trust_weight: float  # 0.0 .. 1.0
    context_tags: Dict[str, float]
    credibility_score: float  # 0.0 .. 1.0


class BehavioralAnalyzer:
    """Lightweight behavioral analyzer.

    Designed to be deterministic, fast, and dependency-minimal. If you later
    replace this with an ML/LLM classifier, keep the output contract stable.
    """

    _POS_WORDS: tuple[str, ...] = (
        "clean",
        "safe",
        "polite",
        "courteous",
        "helpful",
        "smooth",
        "great",
        "excellent",
        "on time",
        "punctual",
        "comfortable",
    )
    _NEG_WORDS: tuple[str, ...] = (
        "rash",
        "reckless",
        "dangerous",
        "unsafe",
        "rude",
        "late",
        "dirty",
        "smelly",
        "scared",
        "angry",
        "worst",
        "terrible",
    )

    _EMOTION_RULES: Mapping[PrimaryEmotion, tuple[str, ...]] = {
        PrimaryEmotion.JOY: (
            "great",
            "excellent",
            "amazing",
            "happy",
            "love",
            "awesome",
        ),
        PrimaryEmotion.ANGER: ("angry", "furious", "rude", "argue", "shout"),
        PrimaryEmotion.SADNESS: ("sad", "disappointed", "upset", "unhappy"),
        PrimaryEmotion.TRUST: ("safe", "careful", "professional", "reliable"),
        PrimaryEmotion.DISGUST: ("dirty", "smelly", "disgust", "gross"),
        PrimaryEmotion.FEAR: ("scared", "fear", "unsafe", "dangerous", "reckless"),
    }

    _INTENT_SUPPORT: tuple[str, ...] = (
        "refund",
        "support",
        "complaint",
        "report",
        "issue",
        "help",
        "charged",
    )
    _INTENT_CHURN: tuple[str, ...] = (
        "never again",
        "uninstall",
        "delete",
        "switch",
        "worst app",
    )

    _ASPECT_PATTERNS: Mapping[str, tuple[Aspect, tuple[str, ...]]] = {
        "comfort": (Aspect.ASPECT_COMFORT, (r"\bac\b", r"hot", r"sweating", r"no\s*ac")),
        "safety": (Aspect.ASPECT_SAFETY, (r"brake", r"fast", r"scared", r"rash", r"reckless")),
        "cleanliness": (Aspect.ASPECT_CLEANLINESS, (r"clean", r"dirty", r"smell", r"messy")),
        "punctuality": (Aspect.ASPECT_PUNCTUALITY, (r"late", r"on\s*time", r"delay", r"punctual")),
        "route_efficiency": (Aspect.ASPECT_ROUTE, (r"route", r"detour", r"long\s*way", r"traffic")),
        "behavior": (Aspect.ASPECT_BEHAVIOR, (r"polite", r"rude", r"respect", r"courteous")),
    }

    def analyze(
        self,
        *,
        text: str,
        rating: int,
        passenger_historical_avg_rating: Optional[float] = None,
        driver_consistency_score: Optional[float] = None,
    ) -> BehavioralAnalysis:
        norm_text = (text or "").strip().lower()
        base_sentiment = self._rating_to_sentiment(rating)
        text_sentiment = self._lexicon_sentiment(norm_text)
        sentiment_score = self._clamp((-1.0), 1.0, 0.65 * base_sentiment + 0.35 * text_sentiment)

        primary_emotion = self._detect_primary_emotion(norm_text, rating, sentiment_score)
        intent = self._detect_intent(norm_text, rating, sentiment_score)

        trust_weight = self._compute_trust_weight(
            passenger_historical_avg_rating=passenger_historical_avg_rating,
            driver_consistency_score=driver_consistency_score,
        )

        context_tags = self._extract_context_tags(norm_text)

        # credibility_score is separate from trust_weight so you can persist both.
        credibility_score = self._clamp(0.0, 1.0, 0.5 + 0.5 * trust_weight)

        return BehavioralAnalysis(
            sentiment_score=sentiment_score,
            primary_emotion=primary_emotion,
            intent_label=intent,
            trust_weight=trust_weight,
            context_tags=context_tags,
            credibility_score=credibility_score,
        )

    def _compute_trust_weight(
        self,
        *,
        passenger_historical_avg_rating: Optional[float],
        driver_consistency_score: Optional[float],
    ) -> float:
        if (
            passenger_historical_avg_rating is not None
            and driver_consistency_score is not None
            and passenger_historical_avg_rating < 2.0
            and driver_consistency_score > 4.8
        ):
            return 0.3
        return 1.0

    def _extract_context_tags(self, text: str) -> Dict[str, float]:
        tags: Dict[str, float] = {}
        for tag_name, (aspect, patterns) in self._ASPECT_PATTERNS.items():
            score = 0.0
            for pat in patterns:
                if re.search(pat, text, flags=re.IGNORECASE):
                    score += 1.0
            if score > 0:
                # normalize into 0..1 range (simple)
                tags[tag_name] = min(1.0, score / max(1.0, float(len(patterns))))
        return tags

    def _detect_intent(self, text: str, rating: int, sentiment: float) -> IntentLabel:
        if any(k in text for k in self._INTENT_SUPPORT):
            return IntentLabel.SUPPORT_REQUEST
        if any(k in text for k in self._INTENT_CHURN):
            return IntentLabel.CHURN_RISK
        if rating >= 5 and sentiment > 0.6:
            return IntentLabel.PRAISE
        if rating <= 2 and sentiment < -0.4:
            return IntentLabel.CHURN_RISK
        return IntentLabel.NEUTRAL

    def _detect_primary_emotion(self, text: str, rating: int, sentiment: float) -> PrimaryEmotion:
        scores: Dict[PrimaryEmotion, float] = {e: 0.0 for e in PrimaryEmotion}
        for emotion, keywords in self._EMOTION_RULES.items():
            for kw in keywords:
                if kw in text:
                    scores[emotion] += 1.0

        # tie-breakers using rating/sentiment
        if rating >= 4 and sentiment > 0.4:
            scores[PrimaryEmotion.JOY] += 0.75
            scores[PrimaryEmotion.TRUST] += 0.25
        if rating <= 2 and sentiment < -0.4:
            scores[PrimaryEmotion.ANGER] += 0.5
            scores[PrimaryEmotion.SADNESS] += 0.25
            if any(k in text for k in ("unsafe", "scared", "danger")):
                scores[PrimaryEmotion.FEAR] += 0.75

        best = max(scores.items(), key=lambda kv: kv[1])[0]
        if scores[best] == 0.0:
            return PrimaryEmotion.TRUST
        return best

    def _lexicon_sentiment(self, text: str) -> float:
        if not text:
            return 0.0

        pos = sum(1 for w in self._POS_WORDS if w in text)
        neg = sum(1 for w in self._NEG_WORDS if w in text)
        raw = float(pos - neg)
        # squish into [-1, 1]
        if raw == 0:
            return 0.0
        return self._clamp(-1.0, 1.0, raw / 5.0)

    def _rating_to_sentiment(self, rating: int) -> float:
        r = max(1, min(5, int(rating)))
        return (float(r) - 3.0) / 2.0

    @staticmethod
    def _clamp(lo: float, hi: float, x: float) -> float:
        return max(lo, min(hi, x))
