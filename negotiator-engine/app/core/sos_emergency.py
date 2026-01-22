"""
SOS Emergency System - Level 2100
Handles emergency situations during rides.

Features:
- One-tap SOS trigger
- Automatic location sharing
- Emergency contact notification
- Police/ambulance integration
- Real-time tracking for support team
- Audio/video recording (with consent)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4


class SOSType(str, Enum):
    MEDICAL = "medical"
    ACCIDENT = "accident"
    HARASSMENT = "harassment"
    THEFT = "theft"
    VEHICLE_BREAKDOWN = "vehicle_breakdown"
    UNSAFE_DRIVER = "unsafe_driver"
    UNSAFE_PASSENGER = "unsafe_passenger"
    ROUTE_DEVIATION = "route_deviation"
    OTHER = "other"


class SOSStatus(str, Enum):
    TRIGGERED = "triggered"
    ACKNOWLEDGED = "acknowledged"
    SUPPORT_ASSIGNED = "support_assigned"
    POLICE_NOTIFIED = "police_notified"
    AMBULANCE_DISPATCHED = "ambulance_dispatched"
    RESOLVED = "resolved"
    FALSE_ALARM = "false_alarm"


class SOSPriority(str, Enum):
    CRITICAL = "critical"  # Immediate danger - auto-notify police
    HIGH = "high"          # Serious situation - priority support
    MEDIUM = "medium"      # Concerning but not immediate danger
    LOW = "low"            # Minor issue, can wait


@dataclass
class Location:
    lat: float
    lng: float
    accuracy: float
    timestamp: datetime
    address: Optional[str] = None


@dataclass
class EmergencyContact:
    name: str
    phone: str
    relationship: str
    is_primary: bool = False


@dataclass
class SOSAlert:
    sos_id: str
    booking_id: str
    user_id: str
    user_type: str  # customer or driver
    
    sos_type: SOSType
    priority: SOSPriority
    status: SOSStatus
    
    location: Location
    location_history: List[Location] = field(default_factory=list)
    
    description: Optional[str] = None
    audio_recording_url: Optional[str] = None
    video_recording_url: Optional[str] = None
    
    emergency_contacts_notified: List[str] = field(default_factory=list)
    police_case_number: Optional[str] = None
    ambulance_dispatched: bool = False
    
    support_agent_id: Optional[str] = None
    support_notes: List[Dict] = field(default_factory=list)
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "sos_id": self.sos_id,
            "booking_id": self.booking_id,
            "user_id": self.user_id,
            "user_type": self.user_type,
            "sos_type": self.sos_type.value,
            "priority": self.priority.value,
            "status": self.status.value,
            "location": {
                "lat": self.location.lat,
                "lng": self.location.lng,
                "accuracy": self.location.accuracy,
                "address": self.location.address,
            },
            "description": self.description,
            "police_case_number": self.police_case_number,
            "ambulance_dispatched": self.ambulance_dispatched,
            "created_at": self.created_at.isoformat(),
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


# Priority mapping by SOS type
SOS_PRIORITY_MAP = {
    SOSType.MEDICAL: SOSPriority.CRITICAL,
    SOSType.ACCIDENT: SOSPriority.CRITICAL,
    SOSType.HARASSMENT: SOSPriority.CRITICAL,
    SOSType.THEFT: SOSPriority.HIGH,
    SOSType.UNSAFE_DRIVER: SOSPriority.HIGH,
    SOSType.UNSAFE_PASSENGER: SOSPriority.HIGH,
    SOSType.ROUTE_DEVIATION: SOSPriority.MEDIUM,
    SOSType.VEHICLE_BREAKDOWN: SOSPriority.LOW,
    SOSType.OTHER: SOSPriority.MEDIUM,
}


class SOSEmergencyEngine:
    """
    SOS Emergency Management System
    
    Handles:
    - Emergency alert triggering
    - Location tracking
    - Emergency contact notification
    - Police/ambulance coordination
    - Support team assignment
    """
    
    # Response time targets (seconds)
    ACKNOWLEDGMENT_TARGET_CRITICAL = 30
    ACKNOWLEDGMENT_TARGET_HIGH = 60
    ACKNOWLEDGMENT_TARGET_MEDIUM = 120
    ACKNOWLEDGMENT_TARGET_LOW = 300
    
    def __init__(self, notification_service=None, db_client=None):
        self.notifications = notification_service
        self.db = db_client
        
        # In-memory store
        self._alerts: Dict[str, SOSAlert] = {}
        self._emergency_contacts: Dict[str, List[EmergencyContact]] = {}
    
    async def trigger_sos(
        self,
        booking_id: str,
        user_id: str,
        user_type: str,
        sos_type: SOSType,
        location: Location,
        description: Optional[str] = None,
    ) -> SOSAlert:
        """Trigger SOS alert"""
        
        priority = SOS_PRIORITY_MAP.get(sos_type, SOSPriority.MEDIUM)
        
        alert = SOSAlert(
            sos_id=f"SOS{uuid4().hex[:10].upper()}",
            booking_id=booking_id,
            user_id=user_id,
            user_type=user_type,
            sos_type=sos_type,
            priority=priority,
            status=SOSStatus.TRIGGERED,
            location=location,
            location_history=[location],
            description=description,
        )
        
        self._alerts[alert.sos_id] = alert
        
        # Notify support team
        await self._notify_support_team(alert)
        
        # Notify emergency contacts
        await self._notify_emergency_contacts(alert)
        
        # For critical alerts, auto-notify police
        if priority == SOSPriority.CRITICAL:
            await self._notify_police(alert)
        
        # Notify the other party in the booking
        await self._notify_other_party(alert)
        
        return alert
    
    async def update_location(self, sos_id: str, location: Location):
        """Update location for active SOS"""
        alert = self._alerts.get(sos_id)
        if alert and alert.status not in [SOSStatus.RESOLVED, SOSStatus.FALSE_ALARM]:
            alert.location = location
            alert.location_history.append(location)
    
    async def acknowledge_sos(
        self,
        sos_id: str,
        support_agent_id: str,
    ) -> bool:
        """Support agent acknowledges SOS"""
        alert = self._alerts.get(sos_id)
        if not alert:
            return False
        
        alert.status = SOSStatus.ACKNOWLEDGED
        alert.acknowledged_at = datetime.utcnow()
        alert.support_agent_id = support_agent_id
        
        # Notify user
        if self.notifications:
            await self.notifications.send(
                self.notifications.create_notification(
                    user_id=alert.user_id,
                    user_type=alert.user_type,
                    notification_type="sos_acknowledged",
                    title="Help is on the way",
                    body="Our support team has acknowledged your emergency. Stay calm.",
                    priority="critical",
                )
            )
        
        return True
    
    async def resolve_sos(
        self,
        sos_id: str,
        resolution_notes: str,
        is_false_alarm: bool = False,
    ) -> bool:
        """Resolve SOS alert"""
        alert = self._alerts.get(sos_id)
        if not alert:
            return False
        
        alert.status = SOSStatus.FALSE_ALARM if is_false_alarm else SOSStatus.RESOLVED
        alert.resolved_at = datetime.utcnow()
        alert.support_notes.append({
            "timestamp": datetime.utcnow().isoformat(),
            "note": resolution_notes,
            "type": "resolution",
        })
        
        # Notify user
        if self.notifications:
            await self.notifications.send(
                self.notifications.create_notification(
                    user_id=alert.user_id,
                    user_type=alert.user_type,
                    notification_type="sos_resolved",
                    title="Emergency Resolved",
                    body="Your emergency has been marked as resolved. Stay safe.",
                    priority="high",
                )
            )
        
        return True
    
    async def dispatch_ambulance(self, sos_id: str) -> bool:
        """Dispatch ambulance for medical emergency"""
        alert = self._alerts.get(sos_id)
        if not alert:
            return False
        
        alert.status = SOSStatus.AMBULANCE_DISPATCHED
        alert.ambulance_dispatched = True
        
        # TODO: Integrate with ambulance service API
        
        return True
    
    async def _notify_support_team(self, alert: SOSAlert):
        """Notify support team about SOS"""
        if self.notifications:
            await self.notifications.send(
                self.notifications.create_notification(
                    user_id="support_team",
                    user_type="admin",
                    notification_type="sos_alert",
                    title=f"🚨 SOS ALERT - {alert.priority.value.upper()}",
                    body=f"{alert.sos_type.value}: {alert.description or 'No description'}",
                    priority="critical",
                    action_data=alert.to_dict(),
                )
            )
    
    async def _notify_emergency_contacts(self, alert: SOSAlert):
        """Notify user's emergency contacts"""
        contacts = self._emergency_contacts.get(alert.user_id, [])
        
        for contact in contacts:
            # In production, this would send SMS/call
            alert.emergency_contacts_notified.append(contact.phone)
    
    async def _notify_police(self, alert: SOSAlert):
        """Notify police for critical emergencies"""
        alert.status = SOSStatus.POLICE_NOTIFIED
        # TODO: Integrate with police API
        # For now, log the action
        alert.support_notes.append({
            "timestamp": datetime.utcnow().isoformat(),
            "note": "Police notified automatically due to critical priority",
            "type": "auto_action",
        })
    
    async def _notify_other_party(self, alert: SOSAlert):
        """Notify the other party in the booking"""
        # TODO: Get other party from booking
        pass
    
    async def register_emergency_contacts(
        self,
        user_id: str,
        contacts: List[EmergencyContact],
    ):
        """Register emergency contacts for a user"""
        self._emergency_contacts[user_id] = contacts
    
    async def get_active_alerts(self) -> List[SOSAlert]:
        """Get all active SOS alerts"""
        return [
            a for a in self._alerts.values()
            if a.status not in [SOSStatus.RESOLVED, SOSStatus.FALSE_ALARM]
        ]
    
    async def get_alert(self, sos_id: str) -> Optional[SOSAlert]:
        """Get SOS alert by ID"""
        return self._alerts.get(sos_id)
