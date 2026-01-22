from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import AppConfig


class Religion(str, Enum):
    HINDU = "HINDU"
    MUSLIM = "MUSLIM"
    CHRISTIAN = "CHRISTIAN"
    SIKH = "SIKH"
    BUDDHIST = "BUDDHIST"
    JAIN = "JAIN"
    SECULAR = "SECULAR"


@dataclass
class Celebration:
    name: str
    religion: Religion
    date: str
    states: List[str]
    demand_multiplier: float
    surge_cap: float
    marketing_message: str


class CelebrationCalendar:
    """
    Comprehensive Multi-Religion Celebration Calendar
    
    CRITICAL: Respects all religions equally (Constitution Statute 001)
    
    Covers:
    - Hindu festivals (Diwali, Holi, Ganesh Chaturthi, Navratri, etc.)
    - Muslim festivals (Eid-ul-Fitr, Eid-ul-Adha, Muharram, etc.)
    - Christian festivals (Christmas, Easter, Good Friday, etc.)
    - Sikh festivals (Guru Nanak Jayanti, Vaisakhi, etc.)
    - Buddhist festivals (Buddha Purnima, etc.)
    - Jain festivals (Mahavir Jayanti, Paryushana, etc.)
    - Secular holidays (Republic Day, Independence Day, etc.)
    
    State-wise variations:
    - Pongal (Tamil Nadu)
    - Onam (Kerala)
    - Bihu (Assam)
    - Durga Puja (West Bengal)
    - Ganesh Chaturthi (Maharashtra)
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._calendar_path = base_dir / "multi_religion_calendar.json"
        self.celebrations: List[Celebration] = []
        self._initialize_celebrations()
        self._save_calendar()

    def _initialize_celebrations(self) -> None:
        """
        Initialize comprehensive celebration calendar.
        
        Top 10 celebrations per state, covering ALL major religions.
        """
        self.celebrations = [
            # NATIONAL CELEBRATIONS (All States)
            Celebration(
                name="Diwali",
                religion=Religion.HINDU,
                date="2026-10-24",
                states=["ALL"],
                demand_multiplier=1.8,
                surge_cap=1.5,
                marketing_message="Happy Diwali! Celebrate the festival of lights with Navigate. No surge pricing.",
            ),
            Celebration(
                name="Eid-ul-Fitr",
                religion=Religion.MUSLIM,
                date="2026-04-03",
                states=["ALL"],
                demand_multiplier=1.6,
                surge_cap=1.5,
                marketing_message="Eid Mubarak! Celebrate with family. Navigate keeps you connected.",
            ),
            Celebration(
                name="Christmas",
                religion=Religion.CHRISTIAN,
                date="2026-12-25",
                states=["ALL"],
                demand_multiplier=1.5,
                surge_cap=1.5,
                marketing_message="Merry Christmas! Spread joy with Navigate. Fair pricing guaranteed.",
            ),
            Celebration(
                name="Holi",
                religion=Religion.HINDU,
                date="2026-03-14",
                states=["ALL"],
                demand_multiplier=1.5,
                surge_cap=1.5,
                marketing_message="Happy Holi! Play safe, travel safe with Navigate.",
            ),
            Celebration(
                name="Guru Nanak Jayanti",
                religion=Religion.SIKH,
                date="2026-11-15",
                states=["Punjab", "Haryana", "Delhi", "ALL"],
                demand_multiplier=1.4,
                surge_cap=1.5,
                marketing_message="Guru Nanak Jayanti: Navigate with devotion. Fair rides for all.",
            ),
            Celebration(
                name="Eid-ul-Adha",
                religion=Religion.MUSLIM,
                date="2026-06-10",
                states=["ALL"],
                demand_multiplier=1.6,
                surge_cap=1.5,
                marketing_message="Eid-ul-Adha Mubarak! Navigate makes your journey easier.",
            ),
            Celebration(
                name="Buddha Purnima",
                religion=Religion.BUDDHIST,
                date="2026-05-05",
                states=["Maharashtra", "Bihar", "Uttar Pradesh", "ALL"],
                demand_multiplier=1.3,
                surge_cap=1.5,
                marketing_message="Buddha Purnima: Navigate with peace and compassion.",
            ),
            Celebration(
                name="Mahavir Jayanti",
                religion=Religion.JAIN,
                date="2026-04-12",
                states=["Gujarat", "Rajasthan", "Maharashtra", "ALL"],
                demand_multiplier=1.3,
                surge_cap=1.5,
                marketing_message="Mahavir Jayanti: Navigate with non-violence and truth.",
            ),
            Celebration(
                name="Good Friday",
                religion=Religion.CHRISTIAN,
                date="2026-04-10",
                states=["Goa", "Kerala", "Tamil Nadu", "ALL"],
                demand_multiplier=1.3,
                surge_cap=1.5,
                marketing_message="Good Friday: Navigate with faith and hope.",
            ),
            Celebration(
                name="Republic Day",
                religion=Religion.SECULAR,
                date="2026-01-26",
                states=["ALL"],
                demand_multiplier=1.4,
                surge_cap=1.3,
                marketing_message="Republic Day: Celebrate India's diversity. Navigate unites us all.",
            ),
            Celebration(
                name="Independence Day",
                religion=Religion.SECULAR,
                date="2026-08-15",
                states=["ALL"],
                demand_multiplier=1.4,
                surge_cap=1.3,
                marketing_message="Independence Day: Freedom to move. Navigate India.",
            ),
            
            # STATE-SPECIFIC CELEBRATIONS
            Celebration(
                name="Pongal",
                religion=Religion.HINDU,
                date="2026-01-14",
                states=["Tamil Nadu"],
                demand_multiplier=1.7,
                surge_cap=1.5,
                marketing_message="Pongal Vazhthukkal! Harvest festival rides with Navigate.",
            ),
            Celebration(
                name="Onam",
                religion=Religion.HINDU,
                date="2026-08-30",
                states=["Kerala"],
                demand_multiplier=1.7,
                surge_cap=1.5,
                marketing_message="Onam Ashamsakal! Celebrate Kerala's harvest with Navigate.",
            ),
            Celebration(
                name="Durga Puja",
                religion=Religion.HINDU,
                date="2026-10-15",
                states=["West Bengal", "Assam", "Odisha"],
                demand_multiplier=1.9,
                surge_cap=1.5,
                marketing_message="Durga Puja: Navigate the pandal hopping safely.",
            ),
            Celebration(
                name="Ganesh Chaturthi",
                religion=Religion.HINDU,
                date="2026-09-13",
                states=["Maharashtra", "Karnataka", "Goa"],
                demand_multiplier=1.7,
                surge_cap=1.3,
                marketing_message="Ganpati Bappa Morya! Navigate the visarjan processions safely.",
            ),
            Celebration(
                name="Bihu",
                religion=Religion.HINDU,
                date="2026-04-14",
                states=["Assam"],
                demand_multiplier=1.5,
                surge_cap=1.5,
                marketing_message="Bihu celebrations: Navigate Assam's harvest festival.",
            ),
            Celebration(
                name="Vaisakhi",
                religion=Religion.SIKH,
                date="2026-04-13",
                states=["Punjab", "Haryana"],
                demand_multiplier=1.6,
                surge_cap=1.5,
                marketing_message="Vaisakhi: Celebrate Punjab's harvest with Navigate.",
            ),
            Celebration(
                name="Ugadi",
                religion=Religion.HINDU,
                date="2026-03-22",
                states=["Karnataka", "Andhra Pradesh", "Telangana"],
                demand_multiplier=1.5,
                surge_cap=1.5,
                marketing_message="Ugadi Subhakankshalu! New Year rides with Navigate.",
            ),
            Celebration(
                name="Vishu",
                religion=Religion.HINDU,
                date="2026-04-14",
                states=["Kerala"],
                demand_multiplier=1.5,
                surge_cap=1.5,
                marketing_message="Vishu Ashamsakal! Kerala's New Year with Navigate.",
            ),
            Celebration(
                name="Paryushana",
                religion=Religion.JAIN,
                date="2026-08-25",
                states=["Gujarat", "Rajasthan", "Maharashtra"],
                demand_multiplier=1.2,
                surge_cap=1.3,
                marketing_message="Paryushana: Navigate with peace and reflection.",
            ),
            Celebration(
                name="Muharram",
                religion=Religion.MUSLIM,
                date="2026-07-17",
                states=["ALL"],
                demand_multiplier=1.3,
                surge_cap=1.3,
                marketing_message="Muharram: Navigate with respect and solemnity.",
            ),
            Celebration(
                name="Navratri",
                religion=Religion.HINDU,
                date="2026-10-07",
                states=["Gujarat", "Maharashtra", "ALL"],
                demand_multiplier=1.6,
                surge_cap=1.5,
                marketing_message="Navratri: Navigate the garba nights safely.",
            ),
            Celebration(
                name="Janmashtami",
                religion=Religion.HINDU,
                date="2026-08-15",
                states=["ALL"],
                demand_multiplier=1.5,
                surge_cap=1.5,
                marketing_message="Janmashtami: Celebrate Krishna's birth with Navigate.",
            ),
            Celebration(
                name="Ram Navami",
                religion=Religion.HINDU,
                date="2026-04-02",
                states=["ALL"],
                demand_multiplier=1.4,
                surge_cap=1.5,
                marketing_message="Ram Navami: Navigate with devotion and faith.",
            ),
            Celebration(
                name="Maha Shivaratri",
                religion=Religion.HINDU,
                date="2026-02-26",
                states=["ALL"],
                demand_multiplier=1.4,
                surge_cap=1.5,
                marketing_message="Maha Shivaratri: Navigate the night vigil safely.",
            ),
            Celebration(
                name="Easter",
                religion=Religion.CHRISTIAN,
                date="2026-04-12",
                states=["Goa", "Kerala", "Tamil Nadu", "ALL"],
                demand_multiplier=1.3,
                surge_cap=1.5,
                marketing_message="Easter: Navigate with hope and renewal.",
            ),
            Celebration(
                name="Raksha Bandhan",
                religion=Religion.HINDU,
                date="2026-08-03",
                states=["ALL"],
                demand_multiplier=1.4,
                surge_cap=1.5,
                marketing_message="Raksha Bandhan: Navigate to your siblings with love.",
            ),
            Celebration(
                name="Karva Chauth",
                religion=Religion.HINDU,
                date="2026-10-20",
                states=["Punjab", "Haryana", "Rajasthan", "Uttar Pradesh"],
                demand_multiplier=1.3,
                surge_cap=1.5,
                marketing_message="Karva Chauth: Navigate safely under the moonlight.",
            ),
            Celebration(
                name="Lohri",
                religion=Religion.HINDU,
                date="2026-01-13",
                states=["Punjab", "Haryana", "Delhi"],
                demand_multiplier=1.4,
                surge_cap=1.5,
                marketing_message="Lohri: Celebrate the harvest with Navigate.",
            ),
            Celebration(
                name="Makar Sankranti",
                religion=Religion.HINDU,
                date="2026-01-14",
                states=["ALL"],
                demand_multiplier=1.4,
                surge_cap=1.5,
                marketing_message="Makar Sankranti: Navigate the kite festival safely.",
            ),
            Celebration(
                name="Baisakhi",
                religion=Religion.SIKH,
                date="2026-04-13",
                states=["Punjab", "Haryana"],
                demand_multiplier=1.6,
                surge_cap=1.5,
                marketing_message="Baisakhi: Celebrate the harvest with Navigate.",
            ),
        ]

    def get_celebrations_by_state(self, state: str) -> List[Celebration]:
        """
        Get celebrations for a specific state.
        
        Returns celebrations that apply to:
        1. Specific state
        2. ALL states
        """
        return [
            c for c in self.celebrations
            if state in c.states or "ALL" in c.states
        ]

    def get_celebrations_by_religion(self, religion: Religion) -> List[Celebration]:
        """
        Get celebrations for a specific religion.
        
        ANTI-DISCRIMINATION: This is for calendar management only, NOT for targeting.
        Never use religion for user targeting or discrimination.
        """
        return [c for c in self.celebrations if c.religion == religion]

    def get_upcoming_celebrations(self, *, days_ahead: int = 30, state: Optional[str] = None) -> List[Celebration]:
        """
        Get celebrations in the next N days.
        
        Args:
            days_ahead: Look ahead this many days
            state: Filter by state (optional)
        """
        from datetime import datetime, timedelta
        
        today = datetime.now()
        cutoff = today + timedelta(days=days_ahead)
        
        upcoming = []
        for celebration in self.celebrations:
            try:
                celebration_date = datetime.strptime(celebration.date, "%Y-%m-%d")
                if today <= celebration_date <= cutoff:
                    if state is None or state in celebration.states or "ALL" in celebration.states:
                        upcoming.append(celebration)
            except Exception:
                continue
        
        return sorted(upcoming, key=lambda c: c.date)

    def validate_no_discrimination(self, campaign: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Validate that campaign doesn't discriminate based on religion, race, caste, gender, color.
        
        CONSTITUTIONAL ENFORCEMENT (Statute 001).
        
        Returns:
            (is_valid, violation_reason)
        """
        # Check for discriminatory targeting
        if "target_religion" in campaign:
            return False, "CONSTITUTIONAL VIOLATION: Cannot target by religion"
        
        if "target_caste" in campaign:
            return False, "CONSTITUTIONAL VIOLATION: Cannot target by caste"
        
        if "target_race" in campaign:
            return False, "CONSTITUTIONAL VIOLATION: Cannot target by race"
        
        if "target_gender" in campaign:
            return False, "CONSTITUTIONAL VIOLATION: Cannot target by gender"
        
        # Check message for bias
        message = campaign.get("message", "").lower()
        
        # Ensure message is inclusive
        exclusive_words = ["only for", "exclusively for", "just for"]
        for word in exclusive_words:
            if word in message:
                return False, f"Message contains exclusive language: '{word}'"
        
        return True, None

    def get_state_top_10(self, state: str) -> List[Celebration]:
        """
        Get top 10 celebrations for a specific state.
        
        Sorted by demand multiplier (cultural significance).
        """
        state_celebrations = self.get_celebrations_by_state(state)
        
        # Sort by demand multiplier (proxy for cultural significance)
        sorted_celebrations = sorted(
            state_celebrations,
            key=lambda c: c.demand_multiplier,
            reverse=True
        )
        
        return sorted_celebrations[:10]

    def get_religion_distribution(self) -> Dict[str, int]:
        """
        Get distribution of celebrations by religion.
        
        For transparency and balance verification.
        """
        distribution = {}
        
        for celebration in self.celebrations:
            religion = celebration.religion.value
            distribution[religion] = distribution.get(religion, 0) + 1
        
        return distribution

    def _save_calendar(self) -> None:
        """
        Save celebration calendar.
        """
        data = [
            {
                "name": c.name,
                "religion": c.religion.value,
                "date": c.date,
                "states": c.states,
                "demand_multiplier": c.demand_multiplier,
                "surge_cap": c.surge_cap,
                "marketing_message": c.marketing_message,
            }
            for c in self.celebrations
        ]
        
        self._calendar_path.parent.mkdir(parents=True, exist_ok=True)
        self._calendar_path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def get_celebration_calendar(config: Optional[AppConfig] = None) -> CelebrationCalendar:
    """
    Get singleton celebration calendar instance.
    """
    return CelebrationCalendar(config=config)
