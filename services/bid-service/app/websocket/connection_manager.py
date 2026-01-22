"""
WebSocket Connection Manager
Real-time bid notifications with 120fps support
"""
from typing import Dict, Set, Optional, Any
import json
import logging
import asyncio
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect
from collections import defaultdict

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections for real-time bid notifications
    Supports customer and driver connections with room-based broadcasting
    """
    
    def __init__(self):
        # Active connections by user type and user ID
        self.customer_connections: Dict[str, Set[WebSocket]] = defaultdict(set)
        self.driver_connections: Dict[str, Set[WebSocket]] = defaultdict(set)
        
        # Ride request subscriptions: ride_request_id -> set of customer websockets
        self.ride_subscriptions: Dict[str, Set[WebSocket]] = defaultdict(set)
        
        # Driver location zones: zone_id -> set of driver websockets
        self.driver_zones: Dict[str, Set[WebSocket]] = defaultdict(set)
        
        # Connection metadata
        self.connection_metadata: Dict[WebSocket, Dict[str, Any]] = {}
        
        # Heartbeat tracking
        self.last_heartbeat: Dict[WebSocket, datetime] = {}
        
        # Stats
        self.total_connections = 0
        self.total_messages_sent = 0
        
    async def connect_customer(
        self,
        websocket: WebSocket,
        customer_id: str
    ):
        """Connect customer WebSocket"""
        await websocket.accept()
        
        self.customer_connections[customer_id].add(websocket)
        self.connection_metadata[websocket] = {
            'user_id': customer_id,
            'user_type': 'CUSTOMER',
            'connected_at': datetime.utcnow()
        }
        self.last_heartbeat[websocket] = datetime.utcnow()
        self.total_connections += 1
        
        logger.info(
            f"Customer {customer_id} connected. "
            f"Total connections: {self.total_connections}"
        )
        
        # Send welcome message
        await self.send_to_customer(customer_id, {
            'type': 'CONNECTED',
            'message': 'Connected to Navigate bid service',
            'timestamp': datetime.utcnow().isoformat()
        })
    
    async def connect_driver(
        self,
        websocket: WebSocket,
        driver_id: str,
        zone_id: Optional[str] = None
    ):
        """Connect driver WebSocket"""
        await websocket.accept()
        
        self.driver_connections[driver_id].add(websocket)
        self.connection_metadata[websocket] = {
            'user_id': driver_id,
            'user_type': 'DRIVER',
            'zone_id': zone_id,
            'connected_at': datetime.utcnow()
        }
        self.last_heartbeat[websocket] = datetime.utcnow()
        self.total_connections += 1
        
        # Add to zone if specified
        if zone_id:
            self.driver_zones[zone_id].add(websocket)
        
        logger.info(
            f"Driver {driver_id} connected (zone: {zone_id}). "
            f"Total connections: {self.total_connections}"
        )
        
        # Send welcome message
        await self.send_to_driver(driver_id, {
            'type': 'CONNECTED',
            'message': 'Connected to Navigate bid service',
            'online_drivers': len(self.driver_connections),
            'timestamp': datetime.utcnow().isoformat()
        })
    
    async def disconnect(self, websocket: WebSocket):
        """Disconnect WebSocket and cleanup"""
        metadata = self.connection_metadata.get(websocket)
        
        if not metadata:
            return
        
        user_id = metadata['user_id']
        user_type = metadata['user_type']
        
        # Remove from connections
        if user_type == 'CUSTOMER':
            self.customer_connections[user_id].discard(websocket)
            if not self.customer_connections[user_id]:
                del self.customer_connections[user_id]
            
            # Remove from ride subscriptions
            for ride_id, sockets in list(self.ride_subscriptions.items()):
                sockets.discard(websocket)
                if not sockets:
                    del self.ride_subscriptions[ride_id]
        
        elif user_type == 'DRIVER':
            self.driver_connections[user_id].discard(websocket)
            if not self.driver_connections[user_id]:
                del self.driver_connections[user_id]
            
            # Remove from zones
            zone_id = metadata.get('zone_id')
            if zone_id:
                self.driver_zones[zone_id].discard(websocket)
                if not self.driver_zones[zone_id]:
                    del self.driver_zones[zone_id]
        
        # Cleanup metadata
        del self.connection_metadata[websocket]
        if websocket in self.last_heartbeat:
            del self.last_heartbeat[websocket]
        
        self.total_connections -= 1
        
        logger.info(
            f"{user_type} {user_id} disconnected. "
            f"Total connections: {self.total_connections}"
        )
    
    async def subscribe_to_ride(
        self,
        customer_id: str,
        ride_request_id: str
    ):
        """Subscribe customer to ride request updates"""
        customer_sockets = self.customer_connections.get(customer_id, set())
        for ws in customer_sockets:
            self.ride_subscriptions[ride_request_id].add(ws)
        
        logger.info(
            f"Customer {customer_id} subscribed to ride {ride_request_id}"
        )
    
    async def send_to_customer(
        self,
        customer_id: str,
        message: Dict[str, Any]
    ):
        """Send message to specific customer (all their connections)"""
        sockets = self.customer_connections.get(customer_id, set())
        
        if not sockets:
            logger.warning(f"No active connections for customer {customer_id}")
            return
        
        message_json = json.dumps(message, default=str)
        
        disconnected = set()
        for websocket in sockets:
            try:
                await websocket.send_text(message_json)
                self.total_messages_sent += 1
            except WebSocketDisconnect:
                disconnected.add(websocket)
            except Exception as e:
                logger.error(f"Error sending to customer: {e}")
                disconnected.add(websocket)
        
        # Cleanup disconnected sockets
        for ws in disconnected:
            await self.disconnect(ws)
    
    async def send_to_driver(
        self,
        driver_id: str,
        message: Dict[str, Any]
    ):
        """Send message to specific driver (all their connections)"""
        sockets = self.driver_connections.get(driver_id, set())
        
        if not sockets:
            logger.warning(f"No active connections for driver {driver_id}")
            return
        
        message_json = json.dumps(message, default=str)
        
        disconnected = set()
        for websocket in sockets:
            try:
                await websocket.send_text(message_json)
                self.total_messages_sent += 1
            except WebSocketDisconnect:
                disconnected.add(websocket)
            except Exception as e:
                logger.error(f"Error sending to driver: {e}")
                disconnected.add(websocket)
        
        # Cleanup disconnected sockets
        for ws in disconnected:
            await self.disconnect(ws)
    
    async def broadcast_to_ride(
        self,
        ride_request_id: str,
        message: Dict[str, Any]
    ):
        """Broadcast message to all subscribers of a ride request"""
        sockets = self.ride_subscriptions.get(ride_request_id, set())
        
        if not sockets:
            return
        
        message_json = json.dumps(message, default=str)
        
        disconnected = set()
        for websocket in sockets:
            try:
                await websocket.send_text(message_json)
                self.total_messages_sent += 1
            except WebSocketDisconnect:
                disconnected.add(websocket)
            except Exception as e:
                logger.error(f"Error broadcasting to ride: {e}")
                disconnected.add(websocket)
        
        # Cleanup disconnected sockets
        for ws in disconnected:
            await self.disconnect(ws)
    
    async def broadcast_to_zone(
        self,
        zone_id: str,
        message: Dict[str, Any],
        exclude_driver_ids: Optional[Set[str]] = None
    ):
        """Broadcast message to all drivers in a zone"""
        sockets = self.driver_zones.get(zone_id, set())
        
        if not sockets:
            return
        
        message_json = json.dumps(message, default=str)
        exclude_driver_ids = exclude_driver_ids or set()
        
        disconnected = set()
        for websocket in sockets:
            metadata = self.connection_metadata.get(websocket)
            if metadata and metadata['user_id'] in exclude_driver_ids:
                continue
            
            try:
                await websocket.send_text(message_json)
                self.total_messages_sent += 1
            except WebSocketDisconnect:
                disconnected.add(websocket)
            except Exception as e:
                logger.error(f"Error broadcasting to zone: {e}")
                disconnected.add(websocket)
        
        # Cleanup disconnected sockets
        for ws in disconnected:
            await self.disconnect(ws)
    
    async def broadcast_to_all_drivers(
        self,
        message: Dict[str, Any]
    ):
        """Broadcast message to all connected drivers"""
        all_driver_sockets = set()
        for sockets in self.driver_connections.values():
            all_driver_sockets.update(sockets)
        
        if not all_driver_sockets:
            return
        
        message_json = json.dumps(message, default=str)
        
        disconnected = set()
        for websocket in all_driver_sockets:
            try:
                await websocket.send_text(message_json)
                self.total_messages_sent += 1
            except WebSocketDisconnect:
                disconnected.add(websocket)
            except Exception as e:
                logger.error(f"Error broadcasting to all drivers: {e}")
                disconnected.add(websocket)
        
        # Cleanup disconnected sockets
        for ws in disconnected:
            await self.disconnect(ws)
    
    async def send_heartbeat(self, websocket: WebSocket):
        """Send heartbeat ping"""
        try:
            await websocket.send_json({'type': 'PING', 'timestamp': datetime.utcnow().isoformat()})
            self.last_heartbeat[websocket] = datetime.utcnow()
        except Exception as e:
            logger.error(f"Heartbeat failed: {e}")
            await self.disconnect(websocket)
    
    async def heartbeat_monitor(self):
        """Background task to monitor connection health"""
        while True:
            await asyncio.sleep(30)  # Check every 30 seconds
            
            now = datetime.utcnow()
            stale_connections = []
            
            for ws, last_ping in self.last_heartbeat.items():
                time_since_ping = (now - last_ping).total_seconds()
                
                if time_since_ping > 60:  # 1 minute timeout
                    stale_connections.append(ws)
                elif time_since_ping > 30:  # Send ping after 30s
                    await self.send_heartbeat(ws)
            
            # Disconnect stale connections
            for ws in stale_connections:
                logger.warning("Disconnecting stale connection")
                await self.disconnect(ws)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get connection statistics"""
        return {
            'total_connections': self.total_connections,
            'customer_connections': len(self.customer_connections),
            'driver_connections': len(self.driver_connections),
            'active_rides': len(self.ride_subscriptions),
            'active_zones': len(self.driver_zones),
            'total_messages_sent': self.total_messages_sent
        }


# Singleton instance
manager = ConnectionManager()
