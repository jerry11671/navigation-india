from __future__ import annotations

import json
import os
from typing import Any, Dict, List

from .tags import TAG_LIBRARY

from textblob import TextBlob

DB_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "lotus_profiles.json"))


class LotusEngine:
    def __init__(self):
        self.db = self._load_db()

    def _load_db(self) -> Dict[str, Any]:
        if not os.path.exists(DB_FILE):
            return {"driver": {}, "rider": {}}
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    return {"driver": {}, "rider": {}}
                if "driver" not in data:
                    data["driver"] = {}
                if "rider" not in data:
                    data["rider"] = {}
                return data
        except Exception:
            return {"driver": {}, "rider": {}}

    def _save_db(self) -> None:
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(self.db, f, indent=2, ensure_ascii=False)

    def extract_tags(self, text: str) -> List[str]:
        found_tags: List[str] = []
        text_lower = text.lower()

        for keyword, tag in TAG_LIBRARY.items():
            if keyword in text_lower:
                found_tags.append(tag)

        return list(set(found_tags))

    def _sentiment_score(self, text: str) -> float:
        if TextBlob is None:
            return 0.0
        try:
            blob = TextBlob(text)
            return float(blob.sentiment.polarity)
        except Exception:
            return 0.0

    def process_feedback(self, target_id: str, role: str, text: str) -> Dict[str, Any]:
        sentiment_score = self._sentiment_score(text)
        new_tags = self.extract_tags(text)

        if role not in self.db:
            self.db[role] = {}
        if target_id not in self.db[role]:
            self.db[role][target_id] = {
                "tags": {},
                "sentiment_avg": 0.0,
                "review_count": 0,
            }

        profile = self.db[role][target_id]

        total_score = (profile["sentiment_avg"] * profile["review_count"]) + sentiment_score
        profile["review_count"] += 1
        profile["sentiment_avg"] = total_score / profile["review_count"]

        for tag in new_tags:
            profile["tags"][tag] = profile["tags"].get(tag, 0) + 1

        self._save_db()

        return {
            "target_id": target_id,
            "generated_tags": new_tags,
            "current_mood": "Positive" if profile["sentiment_avg"] > 0 else "Critical",
            "top_badges": sorted(profile["tags"], key=profile["tags"].get, reverse=True)[:3],
        }
