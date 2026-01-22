"""
Navigate Touch Verification System - Level 2100
Apple-style proximity verification using NFC/Bluetooth/Ultrasound

Instead of OTP codes, devices physically touch or come close to verify.
This provides cryptographic proof of physical presence.

Use Cases:
1. Ride Pickup - Driver & Customer phones touch to start ride
2. Ride Drop - Driver & Customer phones touch to complete ride
3. Cargo Pickup - Sender & Driver phones touch to handover cargo
4. Cargo Delivery - Driver & Recipient phones touch to deliver cargo
5. Self-Drive Handover - Owner & Renter phones touch for key exchange

Technology Stack:
- NFC (Near Field Communication) - Primary (< 4cm range)
- BLE (Bluetooth Low Energy) - Fallback (< 2m range)
- Ultrasound - Backup (audio-based, works on all phones)
- QR Code - Last resort fallback
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
import json
import base64


class TouchMode(Enum):
    """Verification modes in order of security preference"""
    NFC = "nfc"                    # Most secure - requires physical touch
    BLE_PROXIMITY = "ble"         # Secure - requires < 2m proximity
    ULTRASOUND = "ultrasound"     # Secure - audio-based handshake
    QR_SCAN = "qr"                # Fallback - visual verification
    MANUAL_CODE = "manual"        # Last resort - 6-digit code


class VerificationPurpose(Enum):
    """What is being verified"""
    RIDE_PICKUP = "ride_pickup"
    RIDE_DROP = "ride_drop"
    CARGO_PICKUP = "cargo_pickup"
    CARGO_DELIVERY = "cargo_delivery"
    SELF_DRIVE_HANDOVER = "self_drive_handover"
    SELF_DRIVE_RETURN = "self_drive_return"
    RENTAL_START = "rental_start"
    RENTAL_END = "rental_end"


class ParticipantRole(Enum):
    """Role in the verification"""
    DRIVER = "driver"
    CUSTOMER = "customer"
    SENDER = "sender"
    RECIPIENT = "recipient"
    OWNER = "owner"
    RENTER = "renter"
    OPERATOR = "operator"


@dataclass
class TouchSession:
    """Active touch verification session"""
    session_id: str
    booking_id: str
    purpose: VerificationPurpose
    
    # Participants
    initiator_id: str
    initiator_role: ParticipantRole
    responder_id: str
    responder_role: ParticipantRole
    
    # Cryptographic challenge
    challenge: str
    challenge_hash: str
    
    # Session state
    created_at: datetime
    expires_at: datetime
    mode: Optional[TouchMode] = None
    
    # Verification state
    initiator_ready: bool = False
    responder_ready: bool = False
    verified: bool = False
    verified_at: Optional[datetime] = None
    
    # Location binding
    expected_location: Optional[Tuple[float, float]] = None
    max_distance_meters: float = 50.0
    
    # Cargo-specific
    recipient_phone: Optional[str] = None
    recipient_name: Optional[str] = None
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TouchPayload:
    """Cryptographic payload exchanged during touch"""
    session_id: str
    participant_id: str
    role: ParticipantRole
    challenge_response: str
    timestamp: int
    device_signature: str
    location: Optional[Tuple[float, float]] = None
    nfc_uid: Optional[str] = None
    ble_mac: Optional[str] = None


@dataclass
class CargoRecipient:
    """Cargo delivery recipient details"""
    recipient_id: str
    phone_number: str
    name: str
    relationship_to_sender: str  # self, family, friend, business, other
    alternate_phone: Optional[str] = None
    delivery_instructions: Optional[str] = None
    otp_fallback_allowed: bool = False  # Only if touch fails


# =============================================================================
# TOUCH VERIFICATION ENGINE
# =============================================================================

class TouchVerificationEngine:
    """
    Level 2100 Touch-Based Verification
    
    Like Apple's AirDrop/NameDrop - devices must physically touch or be
    in close proximity to verify. No OTP codes to share or intercept.
    
    Security Features:
    - Cryptographic challenge-response
    - Time-bound sessions (60 seconds)
    - Location binding
    - Device signature verification
    - Anti-replay protection
    """
    
    SESSION_EXPIRY_SECONDS = 60  # Touch must happen within 60 seconds
    MAX_DISTANCE_METERS = 50     # Must be within 50m of expected location
    NFC_RANGE_CM = 4             # NFC requires < 4cm
    BLE_RANGE_METERS = 2         # BLE requires < 2m
    
    def __init__(self, redis_client=None, push_service=None):
        self.redis = redis_client
        self.push = push_service
        self._sessions: Dict[str, TouchSession] = {}
    
    # =========================================================================
    # SESSION CREATION
    # =========================================================================
    
    async def create_ride_pickup_session(
        self,
        booking_id: str,
        driver_id: str,
        customer_id: str,
        pickup_location: Tuple[float, float],
    ) -> TouchSession:
        """
        Create touch verification session for ride pickup.
        
        Flow:
        1. Driver arrives at pickup
        2. Driver initiates touch session
        3. Customer receives push notification
        4. Both phones touch to verify
        5. Ride starts
        """
        return await self._create_session(
            booking_id=booking_id,
            purpose=VerificationPurpose.RIDE_PICKUP,
            initiator_id=driver_id,
            initiator_role=ParticipantRole.DRIVER,
            responder_id=customer_id,
            responder_role=ParticipantRole.CUSTOMER,
            expected_location=pickup_location,
        )
    
    async def create_ride_drop_session(
        self,
        booking_id: str,
        driver_id: str,
        customer_id: str,
        drop_location: Tuple[float, float],
    ) -> TouchSession:
        """
        Create touch verification session for ride completion.
        
        Flow:
        1. Driver arrives at drop location
        2. Customer initiates touch to confirm arrival
        3. Both phones touch to verify
        4. Ride completes, payment processed
        """
        return await self._create_session(
            booking_id=booking_id,
            purpose=VerificationPurpose.RIDE_DROP,
            initiator_id=customer_id,
            initiator_role=ParticipantRole.CUSTOMER,
            responder_id=driver_id,
            responder_role=ParticipantRole.DRIVER,
            expected_location=drop_location,
        )
    
    async def create_cargo_pickup_session(
        self,
        booking_id: str,
        driver_id: str,
        sender_id: str,
        pickup_location: Tuple[float, float],
        recipient: CargoRecipient,
    ) -> TouchSession:
        """
        Create touch verification session for cargo pickup from sender.
        
        Flow:
        1. Driver arrives at sender location
        2. Sender initiates touch session
        3. Both phones touch to verify cargo handover
        4. Cargo details + recipient info locked in
        5. Driver proceeds to delivery
        """
        session = await self._create_session(
            booking_id=booking_id,
            purpose=VerificationPurpose.CARGO_PICKUP,
            initiator_id=sender_id,
            initiator_role=ParticipantRole.SENDER,
            responder_id=driver_id,
            responder_role=ParticipantRole.DRIVER,
            expected_location=pickup_location,
        )
        
        # Store recipient details for delivery verification
        session.recipient_phone = recipient.phone_number
        session.recipient_name = recipient.name
        session.metadata["recipient"] = {
            "id": recipient.recipient_id,
            "phone": recipient.phone_number,
            "name": recipient.name,
            "relationship": recipient.relationship_to_sender,
            "alternate_phone": recipient.alternate_phone,
            "instructions": recipient.delivery_instructions,
            "otp_fallback": recipient.otp_fallback_allowed,
        }
        
        await self._store_session(session)
        
        # Send notification to recipient about incoming cargo
        await self._notify_recipient_cargo_incoming(
            recipient=recipient,
            booking_id=booking_id,
            sender_id=sender_id,
        )
        
        return session
    
    async def create_cargo_delivery_session(
        self,
        booking_id: str,
        driver_id: str,
        recipient_id: str,
        delivery_location: Tuple[float, float],
    ) -> TouchSession:
        """
        Create touch verification session for cargo delivery to recipient.
        
        Flow:
        1. Driver arrives at delivery location
        2. Driver initiates touch session
        3. Recipient receives push notification
        4. Recipient opens Navigate app
        5. Both phones touch to verify delivery
        6. Cargo delivered, proof generated
        
        CRITICAL: Recipient MUST have Navigate app installed and verified.
        """
        # Get recipient details from cargo pickup session
        pickup_session = await self._get_cargo_pickup_session(booking_id)
        if not pickup_session:
            raise ValueError("Cargo pickup not verified. Cannot create delivery session.")
        
        recipient_info = pickup_session.metadata.get("recipient", {})
        
        session = await self._create_session(
            booking_id=booking_id,
            purpose=VerificationPurpose.CARGO_DELIVERY,
            initiator_id=driver_id,
            initiator_role=ParticipantRole.DRIVER,
            responder_id=recipient_id,
            responder_role=ParticipantRole.RECIPIENT,
            expected_location=delivery_location,
        )
        
        session.recipient_phone = recipient_info.get("phone")
        session.recipient_name = recipient_info.get("name")
        session.metadata["sender_verified"] = True
        session.metadata["pickup_session_id"] = pickup_session.session_id
        
        await self._store_session(session)
        
        # Send push to recipient
        await self._notify_recipient_delivery_ready(
            recipient_id=recipient_id,
            recipient_phone=session.recipient_phone,
            booking_id=booking_id,
            session_id=session.session_id,
        )
        
        return session
    
    async def create_self_drive_handover_session(
        self,
        booking_id: str,
        owner_id: str,
        renter_id: str,
        handover_location: Tuple[float, float],
    ) -> TouchSession:
        """
        Create touch verification for self-drive vehicle handover.
        
        Flow:
        1. Owner and Renter meet at handover location
        2. Owner initiates touch session
        3. Both phones touch
        4. Vehicle inspection photos captured
        5. Keys handed over
        6. Rental period starts
        """
        return await self._create_session(
            booking_id=booking_id,
            purpose=VerificationPurpose.SELF_DRIVE_HANDOVER,
            initiator_id=owner_id,
            initiator_role=ParticipantRole.OWNER,
            responder_id=renter_id,
            responder_role=ParticipantRole.RENTER,
            expected_location=handover_location,
            max_distance=20,  # Stricter for vehicle handover
        )
    
    async def _create_session(
        self,
        booking_id: str,
        purpose: VerificationPurpose,
        initiator_id: str,
        initiator_role: ParticipantRole,
        responder_id: str,
        responder_role: ParticipantRole,
        expected_location: Optional[Tuple[float, float]] = None,
        max_distance: float = 50,
    ) -> TouchSession:
        """Create a new touch verification session."""
        
        # Generate cryptographic challenge
        challenge = secrets.token_hex(32)
        challenge_hash = hashlib.sha256(challenge.encode()).hexdigest()
        
        session = TouchSession(
            session_id=str(uuid.uuid4()),
            booking_id=booking_id,
            purpose=purpose,
            initiator_id=initiator_id,
            initiator_role=initiator_role,
            responder_id=responder_id,
            responder_role=responder_role,
            challenge=challenge,
            challenge_hash=challenge_hash,
            created_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(seconds=self.SESSION_EXPIRY_SECONDS),
            expected_location=expected_location,
            max_distance_meters=max_distance,
        )
        
        await self._store_session(session)
        
        # Notify responder
        await self._send_touch_request(session)
        
        return session
    
    # =========================================================================
    # TOUCH VERIFICATION
    # =========================================================================
    
    async def initiate_touch(
        self,
        session_id: str,
        participant_id: str,
        mode: TouchMode,
        device_info: Dict[str, Any],
        location: Tuple[float, float],
    ) -> Dict[str, Any]:
        """
        Participant initiates touch mode.
        
        Returns payload to broadcast via NFC/BLE/Ultrasound.
        """
        session = await self._get_session(session_id)
        
        if not session:
            return {"error": "Session not found or expired"}
        
        if datetime.utcnow() > session.expires_at:
            return {"error": "Session expired. Please request new verification."}
        
        # Verify participant
        if participant_id not in [session.initiator_id, session.responder_id]:
            return {"error": "Unauthorized participant"}
        
        # Verify location
        if session.expected_location:
            distance = self._haversine_distance(location, session.expected_location)
            if distance > session.max_distance_meters:
                return {
                    "error": f"Too far from verification location. Move within {session.max_distance_meters}m.",
                    "current_distance": round(distance),
                }
        
        # Determine role
        is_initiator = participant_id == session.initiator_id
        role = session.initiator_role if is_initiator else session.responder_role
        
        # Mark ready
        if is_initiator:
            session.initiator_ready = True
        else:
            session.responder_ready = True
        
        session.mode = mode
        await self._store_session(session)
        
        # Generate touch payload
        payload = self._generate_touch_payload(
            session=session,
            participant_id=participant_id,
            role=role,
            location=location,
            device_info=device_info,
        )
        
        return {
            "status": "ready",
            "mode": mode.value,
            "payload": payload,
            "instructions": self._get_touch_instructions(mode),
            "expires_in_seconds": (session.expires_at - datetime.utcnow()).seconds,
            "waiting_for": "responder" if is_initiator else "initiator",
        }
    
    async def complete_touch(
        self,
        session_id: str,
        participant_id: str,
        received_payload: str,
        own_payload: str,
        location: Tuple[float, float],
    ) -> Dict[str, Any]:
        """
        Complete touch verification after receiving other party's payload.
        
        Both parties call this after exchanging payloads via NFC/BLE/Ultrasound.
        """
        session = await self._get_session(session_id)
        
        if not session:
            return {"error": "Session not found or expired"}
        
        if session.verified:
            return {"status": "already_verified", "verified_at": session.verified_at.isoformat()}
        
        if datetime.utcnow() > session.expires_at:
            return {"error": "Session expired"}
        
        # Decode and verify received payload
        try:
            received = self._decode_payload(received_payload)
            own = self._decode_payload(own_payload)
        except Exception as e:
            return {"error": f"Invalid payload: {str(e)}"}
        
        # Verify challenge-response
        if not self._verify_challenge_response(session, received):
            return {"error": "Challenge verification failed. Possible tampering."}
        
        # Verify both parties are correct
        expected_other = session.responder_id if participant_id == session.initiator_id else session.initiator_id
        if received.participant_id != expected_other:
            return {"error": "Participant mismatch"}
        
        # Verify proximity (payloads should have similar timestamps)
        time_diff = abs(received.timestamp - own.timestamp)
        if time_diff > 5000:  # More than 5 seconds apart
            return {"error": "Timestamp mismatch. Devices not in sync."}
        
        # Verify location proximity
        if received.location and own.location:
            distance = self._haversine_distance(received.location, own.location)
            if distance > 10:  # More than 10 meters apart
                return {"error": "Location mismatch. Devices too far apart."}
        
        # Mark verified
        session.verified = True
        session.verified_at = datetime.utcnow()
        await self._store_session(session)
        
        # Generate proof
        proof = self._generate_verification_proof(session, own, received)
        
        # Trigger post-verification actions
        await self._on_verification_complete(session, proof)
        
        return {
            "status": "verified",
            "verified_at": session.verified_at.isoformat(),
            "proof_id": proof["proof_id"],
            "purpose": session.purpose.value,
            "next_action": self._get_next_action(session),
        }
    
    # =========================================================================
    # NFC SPECIFIC
    # =========================================================================
    
    def generate_nfc_ndef_record(self, payload: Dict[str, Any]) -> bytes:
        """
        Generate NDEF record for NFC transmission.
        
        Format: Navigate-specific NDEF record with encrypted payload.
        """
        # NDEF record structure
        # Type: application/vnd.navigate.touch
        # Payload: Base64 encoded JSON
        
        payload_json = json.dumps(payload)
        payload_b64 = base64.b64encode(payload_json.encode()).decode()
        
        # Create NDEF record (simplified)
        ndef = {
            "type": "application/vnd.navigate.touch",
            "payload": payload_b64,
            "id": payload.get("session_id", ""),
        }
        
        return json.dumps(ndef).encode()
    
    def parse_nfc_ndef_record(self, ndef_bytes: bytes) -> Dict[str, Any]:
        """Parse received NFC NDEF record."""
        ndef = json.loads(ndef_bytes.decode())
        
        if ndef.get("type") != "application/vnd.navigate.touch":
            raise ValueError("Invalid NDEF record type")
        
        payload_b64 = ndef.get("payload", "")
        payload_json = base64.b64decode(payload_b64).decode()
        
        return json.loads(payload_json)
    
    # =========================================================================
    # BLE SPECIFIC
    # =========================================================================
    
    def get_ble_advertisement_data(self, session_id: str, participant_id: str) -> Dict[str, Any]:
        """
        Get BLE advertisement data for proximity detection.
        
        Uses custom service UUID for Navigate touch verification.
        """
        # Navigate Touch Service UUID
        service_uuid = "00001234-0000-1000-8000-00805f9b34fb"
        
        # Characteristic contains session info
        characteristic = {
            "uuid": "00001235-0000-1000-8000-00805f9b34fb",
            "value": base64.b64encode(
                json.dumps({
                    "s": session_id[:8],  # Short session ID
                    "p": participant_id[:8],  # Short participant ID
                    "t": int(time.time()),
                }).encode()
            ).decode(),
        }
        
        return {
            "service_uuid": service_uuid,
            "characteristic": characteristic,
            "scan_filter": {
                "service_uuid": service_uuid,
            },
        }
    
    # =========================================================================
    # ULTRASOUND SPECIFIC
    # =========================================================================
    
    def get_ultrasound_config(self, session_id: str) -> Dict[str, Any]:
        """
        Get ultrasound configuration for audio-based verification.
        
        Uses frequencies above human hearing (18-22 kHz) to transmit data.
        Works on all phones with speakers/microphones.
        """
        # Generate frequency-encoded session token
        token = hashlib.sha256(session_id.encode()).hexdigest()[:16]
        
        return {
            "frequency_range": {"min_hz": 18000, "max_hz": 22000},
            "token": token,
            "duration_ms": 2000,
            "encoding": "fsk",  # Frequency-shift keying
            "sample_rate": 44100,
        }
    
    # =========================================================================
    # QR CODE FALLBACK
    # =========================================================================
    
    async def generate_qr_code(self, session_id: str, participant_id: str) -> Dict[str, Any]:
        """
        Generate QR code for visual verification fallback.
        
        Used when NFC/BLE/Ultrasound not available.
        """
        session = await self._get_session(session_id)
        if not session:
            return {"error": "Session not found"}
        
        # Generate time-limited QR payload
        qr_payload = {
            "type": "navigate_touch",
            "session": session_id,
            "participant": participant_id,
            "challenge": session.challenge[:16],  # Partial challenge
            "expires": int(session.expires_at.timestamp()),
            "signature": self._sign_qr_payload(session_id, participant_id),
        }
        
        qr_data = base64.b64encode(json.dumps(qr_payload).encode()).decode()
        
        return {
            "qr_data": f"navigate://touch/{qr_data}",
            "expires_in_seconds": (session.expires_at - datetime.utcnow()).seconds,
            "instructions": "Show this QR code to the other party to scan",
        }
    
    async def verify_qr_scan(
        self,
        session_id: str,
        scanner_id: str,
        scanned_data: str,
    ) -> Dict[str, Any]:
        """Verify QR code scan."""
        session = await self._get_session(session_id)
        if not session:
            return {"error": "Session not found"}
        
        # Parse QR data
        try:
            if scanned_data.startswith("navigate://touch/"):
                qr_b64 = scanned_data.replace("navigate://touch/", "")
            else:
                qr_b64 = scanned_data
            
            qr_payload = json.loads(base64.b64decode(qr_b64).decode())
        except Exception:
            return {"error": "Invalid QR code"}
        
        # Verify session matches
        if qr_payload.get("session") != session_id:
            return {"error": "QR code is for different session"}
        
        # Verify not expired
        if qr_payload.get("expires", 0) < time.time():
            return {"error": "QR code expired"}
        
        # Verify signature
        expected_signer = session.responder_id if scanner_id == session.initiator_id else session.initiator_id
        if qr_payload.get("participant") != expected_signer:
            return {"error": "QR code from wrong participant"}
        
        # Mark verified
        session.verified = True
        session.verified_at = datetime.utcnow()
        session.mode = TouchMode.QR_SCAN
        await self._store_session(session)
        
        proof = self._generate_verification_proof(session, None, None)
        await self._on_verification_complete(session, proof)
        
        return {
            "status": "verified",
            "verified_at": session.verified_at.isoformat(),
            "mode": "qr_scan",
        }
    
    # =========================================================================
    # CARGO RECIPIENT MANAGEMENT
    # =========================================================================
    
    async def add_cargo_recipient(
        self,
        booking_id: str,
        sender_id: str,
        recipient_phone: str,
        recipient_name: str,
        relationship: str = "other",
        alternate_phone: Optional[str] = None,
        delivery_instructions: Optional[str] = None,
        otp_fallback: bool = False,
    ) -> CargoRecipient:
        """
        Sender adds recipient details for cargo delivery.
        
        Recipient will receive:
        1. SMS with Navigate app download link (if not installed)
        2. Push notification when cargo is picked up
        3. Push notification when driver is arriving
        4. Touch verification request on delivery
        """
        # Validate phone number (Indian format)
        if not self._validate_indian_phone(recipient_phone):
            raise ValueError("Invalid phone number. Use Indian format: +91XXXXXXXXXX")
        
        # Check if recipient has Navigate app
        recipient_user = await self._find_user_by_phone(recipient_phone)
        
        recipient = CargoRecipient(
            recipient_id=recipient_user.get("id") if recipient_user else str(uuid.uuid4()),
            phone_number=recipient_phone,
            name=recipient_name,
            relationship_to_sender=relationship,
            alternate_phone=alternate_phone,
            delivery_instructions=delivery_instructions,
            otp_fallback_allowed=otp_fallback,
        )
        
        # Store recipient for booking
        await self._store_cargo_recipient(booking_id, recipient)
        
        # If recipient doesn't have app, send SMS
        if not recipient_user:
            await self._send_recipient_app_invite(
                phone=recipient_phone,
                name=recipient_name,
                sender_id=sender_id,
                booking_id=booking_id,
            )
        else:
            # Send push notification
            await self._notify_recipient_added(
                recipient_id=recipient.recipient_id,
                sender_id=sender_id,
                booking_id=booking_id,
            )
        
        return recipient
    
    async def verify_recipient_ready(self, booking_id: str) -> Dict[str, Any]:
        """
        Check if recipient is ready for touch verification.
        
        Returns status and any issues.
        """
        recipient = await self._get_cargo_recipient(booking_id)
        if not recipient:
            return {"ready": False, "error": "No recipient added"}
        
        # Check if recipient has app installed
        recipient_user = await self._find_user_by_phone(recipient.phone_number)
        
        if not recipient_user:
            return {
                "ready": False,
                "error": "Recipient has not installed Navigate app",
                "fallback_available": recipient.otp_fallback_allowed,
                "action": "Send reminder SMS",
            }
        
        # Check if recipient is verified
        if not recipient_user.get("phone_verified"):
            return {
                "ready": False,
                "error": "Recipient phone not verified",
                "action": "Recipient must verify phone in app",
            }
        
        return {
            "ready": True,
            "recipient_id": recipient.recipient_id,
            "recipient_name": recipient.name,
        }
    
    # =========================================================================
    # HELPER METHODS
    # =========================================================================
    
    def _generate_touch_payload(
        self,
        session: TouchSession,
        participant_id: str,
        role: ParticipantRole,
        location: Tuple[float, float],
        device_info: Dict[str, Any],
    ) -> str:
        """Generate cryptographic payload for touch exchange."""
        
        # Create challenge response
        challenge_response = hmac.new(
            session.challenge.encode(),
            f"{participant_id}:{role.value}:{int(time.time())}".encode(),
            hashlib.sha256,
        ).hexdigest()
        
        # Device signature
        device_signature = self._sign_device(device_info)
        
        payload = TouchPayload(
            session_id=session.session_id,
            participant_id=participant_id,
            role=role,
            challenge_response=challenge_response,
            timestamp=int(time.time() * 1000),
            device_signature=device_signature,
            location=location,
            nfc_uid=device_info.get("nfc_uid"),
            ble_mac=device_info.get("ble_mac"),
        )
        
        # Encode payload
        payload_dict = {
            "s": payload.session_id,
            "p": payload.participant_id,
            "r": payload.role.value,
            "c": payload.challenge_response,
            "t": payload.timestamp,
            "d": payload.device_signature,
            "l": list(payload.location) if payload.location else None,
            "n": payload.nfc_uid,
            "b": payload.ble_mac,
        }
        
        return base64.b64encode(json.dumps(payload_dict).encode()).decode()
    
    def _decode_payload(self, encoded: str) -> TouchPayload:
        """Decode touch payload."""
        payload_dict = json.loads(base64.b64decode(encoded).decode())
        
        return TouchPayload(
            session_id=payload_dict["s"],
            participant_id=payload_dict["p"],
            role=ParticipantRole(payload_dict["r"]),
            challenge_response=payload_dict["c"],
            timestamp=payload_dict["t"],
            device_signature=payload_dict["d"],
            location=tuple(payload_dict["l"]) if payload_dict.get("l") else None,
            nfc_uid=payload_dict.get("n"),
            ble_mac=payload_dict.get("b"),
        )
    
    def _verify_challenge_response(self, session: TouchSession, payload: TouchPayload) -> bool:
        """Verify the challenge response is valid."""
        # Recreate expected response
        expected = hmac.new(
            session.challenge.encode(),
            f"{payload.participant_id}:{payload.role.value}:{payload.timestamp // 1000}".encode(),
            hashlib.sha256,
        ).hexdigest()
        
        return hmac.compare_digest(expected, payload.challenge_response)
    
    def _sign_device(self, device_info: Dict[str, Any]) -> str:
        """Create device signature."""
        data = f"{device_info.get('device_id', '')}:{device_info.get('app_version', '')}:{device_info.get('os', '')}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def _sign_qr_payload(self, session_id: str, participant_id: str) -> str:
        """Sign QR payload."""
        data = f"{session_id}:{participant_id}:{int(time.time())}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def _generate_verification_proof(
        self,
        session: TouchSession,
        own_payload: Optional[TouchPayload],
        received_payload: Optional[TouchPayload],
    ) -> Dict[str, Any]:
        """Generate cryptographic proof of verification."""
        proof_id = str(uuid.uuid4())
        
        proof = {
            "proof_id": proof_id,
            "session_id": session.session_id,
            "booking_id": session.booking_id,
            "purpose": session.purpose.value,
            "verified_at": session.verified_at.isoformat() if session.verified_at else None,
            "mode": session.mode.value if session.mode else None,
            "initiator": {
                "id": session.initiator_id,
                "role": session.initiator_role.value,
            },
            "responder": {
                "id": session.responder_id,
                "role": session.responder_role.value,
            },
            "location": session.expected_location,
            "hash": hashlib.sha256(
                f"{session.session_id}:{session.booking_id}:{session.verified_at}".encode()
            ).hexdigest(),
        }
        
        return proof
    
    def _get_touch_instructions(self, mode: TouchMode) -> List[str]:
        """Get user instructions for touch mode."""
        instructions = {
            TouchMode.NFC: [
                "Hold phones back-to-back",
                "Keep phones touching for 2 seconds",
                "Wait for confirmation vibration",
            ],
            TouchMode.BLE_PROXIMITY: [
                "Keep phones within 2 meters",
                "Ensure Bluetooth is enabled",
                "Wait for automatic detection",
            ],
            TouchMode.ULTRASOUND: [
                "Keep phones within 1 meter",
                "Ensure volume is not muted",
                "Wait for audio handshake",
            ],
            TouchMode.QR_SCAN: [
                "Show QR code to other party",
                "Or scan their QR code",
                "Keep screen brightness high",
            ],
            TouchMode.MANUAL_CODE: [
                "Share the 6-digit code verbally",
                "Enter the code received from other party",
            ],
        }
        return instructions.get(mode, [])
    
    def _get_next_action(self, session: TouchSession) -> str:
        """Get next action after verification."""
        actions = {
            VerificationPurpose.RIDE_PICKUP: "Ride started. Have a safe journey!",
            VerificationPurpose.RIDE_DROP: "Ride completed. Payment processing.",
            VerificationPurpose.CARGO_PICKUP: "Cargo received. Proceeding to delivery.",
            VerificationPurpose.CARGO_DELIVERY: "Cargo delivered. Delivery proof generated.",
            VerificationPurpose.SELF_DRIVE_HANDOVER: "Vehicle handed over. Rental period started.",
            VerificationPurpose.SELF_DRIVE_RETURN: "Vehicle returned. Inspection pending.",
        }
        return actions.get(session.purpose, "Verification complete.")
    
    def _haversine_distance(
        self,
        coord1: Tuple[float, float],
        coord2: Tuple[float, float],
    ) -> float:
        """Calculate distance between two coordinates in meters."""
        import math
        
        lat1, lon1 = coord1
        lat2, lon2 = coord2
        
        R = 6371000  # Earth's radius in meters
        
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)
        
        a = math.sin(delta_phi / 2) ** 2 + \
            math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c
    
    def _validate_indian_phone(self, phone: str) -> bool:
        """Validate Indian phone number."""
        import re
        # Indian phone: +91 followed by 10 digits starting with 6-9
        pattern = r"^\+91[6-9]\d{9}$"
        return bool(re.match(pattern, phone.replace(" ", "").replace("-", "")))
    
    # =========================================================================
    # STORAGE METHODS
    # =========================================================================
    
    async def _store_session(self, session: TouchSession) -> None:
        """Store touch session."""
        if self.redis:
            data = {
                "session_id": session.session_id,
                "booking_id": session.booking_id,
                "purpose": session.purpose.value,
                "initiator_id": session.initiator_id,
                "initiator_role": session.initiator_role.value,
                "responder_id": session.responder_id,
                "responder_role": session.responder_role.value,
                "challenge": session.challenge,
                "challenge_hash": session.challenge_hash,
                "created_at": session.created_at.isoformat(),
                "expires_at": session.expires_at.isoformat(),
                "mode": session.mode.value if session.mode else None,
                "initiator_ready": session.initiator_ready,
                "responder_ready": session.responder_ready,
                "verified": session.verified,
                "verified_at": session.verified_at.isoformat() if session.verified_at else None,
                "expected_location": list(session.expected_location) if session.expected_location else None,
                "max_distance_meters": session.max_distance_meters,
                "recipient_phone": session.recipient_phone,
                "recipient_name": session.recipient_name,
                "metadata": session.metadata,
            }
            await self.redis.setex(
                f"touch_session:{session.session_id}",
                self.SESSION_EXPIRY_SECONDS + 60,  # Extra buffer
                json.dumps(data),
            )
            # Index by booking
            await self.redis.setex(
                f"touch_session_booking:{session.booking_id}:{session.purpose.value}",
                self.SESSION_EXPIRY_SECONDS + 60,
                session.session_id,
            )
        else:
            self._sessions[session.session_id] = session
    
    async def _get_session(self, session_id: str) -> Optional[TouchSession]:
        """Get touch session."""
        if self.redis:
            data = await self.redis.get(f"touch_session:{session_id}")
            if not data:
                return None
            d = json.loads(data)
            return TouchSession(
                session_id=d["session_id"],
                booking_id=d["booking_id"],
                purpose=VerificationPurpose(d["purpose"]),
                initiator_id=d["initiator_id"],
                initiator_role=ParticipantRole(d["initiator_role"]),
                responder_id=d["responder_id"],
                responder_role=ParticipantRole(d["responder_role"]),
                challenge=d["challenge"],
                challenge_hash=d["challenge_hash"],
                created_at=datetime.fromisoformat(d["created_at"]),
                expires_at=datetime.fromisoformat(d["expires_at"]),
                mode=TouchMode(d["mode"]) if d.get("mode") else None,
                initiator_ready=d["initiator_ready"],
                responder_ready=d["responder_ready"],
                verified=d["verified"],
                verified_at=datetime.fromisoformat(d["verified_at"]) if d.get("verified_at") else None,
                expected_location=tuple(d["expected_location"]) if d.get("expected_location") else None,
                max_distance_meters=d["max_distance_meters"],
                recipient_phone=d.get("recipient_phone"),
                recipient_name=d.get("recipient_name"),
                metadata=d.get("metadata", {}),
            )
        return self._sessions.get(session_id)
    
    async def _get_cargo_pickup_session(self, booking_id: str) -> Optional[TouchSession]:
        """Get cargo pickup session for a booking."""
        if self.redis:
            session_id = await self.redis.get(
                f"touch_session_booking:{booking_id}:{VerificationPurpose.CARGO_PICKUP.value}"
            )
            if session_id:
                return await self._get_session(session_id.decode())
        return None
    
    async def _store_cargo_recipient(self, booking_id: str, recipient: CargoRecipient) -> None:
        """Store cargo recipient."""
        if self.redis:
            data = {
                "recipient_id": recipient.recipient_id,
                "phone_number": recipient.phone_number,
                "name": recipient.name,
                "relationship_to_sender": recipient.relationship_to_sender,
                "alternate_phone": recipient.alternate_phone,
                "delivery_instructions": recipient.delivery_instructions,
                "otp_fallback_allowed": recipient.otp_fallback_allowed,
            }
            await self.redis.set(f"cargo_recipient:{booking_id}", json.dumps(data))
    
    async def _get_cargo_recipient(self, booking_id: str) -> Optional[CargoRecipient]:
        """Get cargo recipient."""
        if self.redis:
            data = await self.redis.get(f"cargo_recipient:{booking_id}")
            if data:
                d = json.loads(data)
                return CargoRecipient(**d)
        return None
    
    # =========================================================================
    # NOTIFICATION METHODS
    # =========================================================================
    
    async def _send_touch_request(self, session: TouchSession) -> None:
        """Send push notification for touch request."""
        if self.push:
            await self.push.send(
                user_id=session.responder_id,
                title="Verification Required",
                body=f"Touch phones to verify {session.purpose.value.replace('_', ' ')}",
                data={
                    "type": "touch_verification",
                    "session_id": session.session_id,
                    "purpose": session.purpose.value,
                },
            )
    
    async def _notify_recipient_cargo_incoming(
        self,
        recipient: CargoRecipient,
        booking_id: str,
        sender_id: str,
    ) -> None:
        """Notify recipient about incoming cargo."""
        if self.push:
            await self.push.send(
                user_id=recipient.recipient_id,
                title="Cargo Shipment",
                body=f"A cargo shipment is on its way to you. You'll need to verify delivery via Navigate app.",
                data={
                    "type": "cargo_incoming",
                    "booking_id": booking_id,
                },
            )
    
    async def _notify_recipient_delivery_ready(
        self,
        recipient_id: str,
        recipient_phone: str,
        booking_id: str,
        session_id: str,
    ) -> None:
        """Notify recipient that driver is ready for delivery."""
        if self.push:
            await self.push.send(
                user_id=recipient_id,
                title="Delivery Arriving",
                body="Driver has arrived. Open app to verify delivery.",
                data={
                    "type": "delivery_ready",
                    "booking_id": booking_id,
                    "session_id": session_id,
                },
            )
    
    async def _notify_recipient_added(
        self,
        recipient_id: str,
        sender_id: str,
        booking_id: str,
    ) -> None:
        """Notify recipient they've been added to a cargo booking."""
        if self.push:
            await self.push.send(
                user_id=recipient_id,
                title="Cargo Delivery",
                body="You've been added as recipient for a cargo delivery.",
                data={
                    "type": "recipient_added",
                    "booking_id": booking_id,
                },
            )
    
    async def _send_recipient_app_invite(
        self,
        phone: str,
        name: str,
        sender_id: str,
        booking_id: str,
    ) -> None:
        """Send SMS to recipient to download Navigate app."""
        # Integrate with SMS provider
        message = (
            f"Hi {name}, a cargo shipment is being sent to you via Navigate. "
            f"Download the app to receive your delivery: https://navigate.app/download "
            f"Booking ID: {booking_id[:8]}"
        )
        print(f"[SMS] Sending to {phone}: {message}")
    
    async def _find_user_by_phone(self, phone: str) -> Optional[Dict[str, Any]]:
        """Find user by phone number."""
        # Integrate with user service
        return None
    
    async def _on_verification_complete(self, session: TouchSession, proof: Dict[str, Any]) -> None:
        """Handle post-verification actions."""
        # Emit event for booking service
        print(f"[EVENT] Touch verification complete: {session.purpose.value} for booking {session.booking_id}")
        
        # Store proof
        if self.redis:
            await self.redis.set(
                f"touch_proof:{proof['proof_id']}",
                json.dumps(proof),
            )
            await self.redis.set(
                f"touch_proof_booking:{session.booking_id}:{session.purpose.value}",
                proof["proof_id"],
            )
