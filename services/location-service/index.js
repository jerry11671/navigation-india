/**
 * Navigate Location Service
 * Real-time GPS tracking with WebSockets
 */
const express = require('express');
const http = require('http');
const { Server } = require('socket.io');
const Redis = require('ioredis');
const cors = require('cors');

const app = express();
const server = http.createServer(app);
const io = new Server(server, {
  cors: { origin: '*' }
});

app.use(cors());
app.use(express.json());

// Configuration
const PORT = process.env.PORT || 8003;
const REDIS_URL = process.env.REDIS_URL || 'redis://localhost:6379/1';
const MAX_SEARCH_RADIUS_KM = parseFloat(process.env.MAX_SEARCH_RADIUS_KM || '10');

// Redis client
const redis = new Redis(REDIS_URL);

// Health check
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    service: 'location-service',
    version: '2.0.0',
    timestamp: new Date().toISOString(),
    connections: io.engine.clientsCount
  });
});

// ============================================================================
// WebSocket Handlers
// ============================================================================

io.on('connection', (socket) => {
  console.log(`Client connected: ${socket.id}`);
  
  let driverId = null;
  
  // Driver connects and starts sharing location
  socket.on('driver:connect', async (data) => {
    driverId = data.driver_id;
    socket.join(`driver:${driverId}`);
    
    // Mark driver as online
    await redis.set(`driver:${driverId}:status`, 'online');
    await redis.expire(`driver:${driverId}:status`, 600); // 10 min expiry
    
    console.log(`Driver ${driverId} connected`);
    socket.emit('connected', { driver_id: driverId });
  });
  
  // Driver updates location (every 5 seconds)
  socket.on('driver:location', async (data) => {
    const { driver_id, lat, lng, heading, speed } = data;
    
    try {
      // Store location in Redis Geo index
      await redis.geoadd(
        'drivers:locations',
        lng, lat, driver_id
      );
      
      // Store additional metadata
      await redis.hmset(`driver:${driver_id}:metadata`, {
        heading: heading || 0,
        speed: speed || 0,
        updated_at: Date.now()
      });
      
      // Set expiry
      await redis.expire(`driver:${driver_id}:metadata`, 300);
      
      socket.emit('location:ack', { timestamp: Date.now() });
    } catch (err) {
      console.error('Error storing location:', err);
    }
  });
  
  // Customer subscribes to driver location
  socket.on('customer:track', async (data) => {
    const { driver_id } = data;
    socket.join(`track:${driver_id}`);
    console.log(`Customer tracking driver ${driver_id}`);
  });
  
  socket.on('disconnect', async () => {
    if (driverId) {
      // Mark driver as offline
      await redis.set(`driver:${driverId}:status`, 'offline');
      console.log(`Driver ${driverId} disconnected`);
    }
    console.log(`Client disconnected: ${socket.id}`);
  });
});

// ============================================================================
// REST API Endpoints
// ============================================================================

/**
 * POST /location/update
 * Update driver location (REST fallback if WebSocket not available)
 */
app.post('/location/update', async (req, res) => {
  const { driver_id, lat, lng, heading, speed } = req.body;
  
  try {
    await redis.geoadd('drivers:locations', lng, lat, driver_id);
    
    await redis.hmset(`driver:${driver_id}:metadata`, {
      heading: heading || 0,
      speed: speed || 0,
      updated_at: Date.now()
    });
    
    await redis.expire(`driver:${driver_id}:metadata`, 300);
    
    // Broadcast to tracking customers via WebSocket
    io.to(`track:${driver_id}`).emit('driver:location', { driver_id, lat, lng, heading, speed });
    
    res.json({ success: true, timestamp: Date.now() });
  } catch (err) {
    console.error('Error updating location:', err);
    res.status(500).json({ success: false, error: err.message });
  }
});

/**
 * GET /location/nearby-drivers
 * Find nearby available drivers using Redis geospatial search
 */
app.get('/location/nearby-drivers', async (req, res) => {
  const { lat, lng, radius_km, vehicle_type } = req.query;
  
  if (!lat || !lng) {
    return res.status(400).json({ error: 'lat and lng required' });
  }
  
  const radiusKm = parseFloat(radius_km || '5');
  
  try {
    // Search within radius
    const nearby = await redis.georadius(
      'drivers:locations',
      lng, lat,
      radiusKm, 'km',
      'WITHDIST', 'WITHCOORD', 'ASC'
    );
    
    // Parse results
    const drivers = [];
    for (let i = 0; i < nearby.length; i += 4) {
      const driver_id = nearby[i];
      const distance_km = parseFloat(nearby[i + 1]);
      const coords = nearby[i + 2];
      
      // Check if driver is online
      const status = await redis.get(`driver:${driver_id}:status`);
      
      if (status === 'online') {
        // Get metadata
        const metadata = await redis.hgetall(`driver:${driver_id}:metadata`);
        
        drivers.push({
          driver_id,
          distance_km: parseFloat(distance_km.toFixed(2)),
          lat: parseFloat(coords[1]),
          lng: parseFloat(coords[0]),
          heading: parseInt(metadata.heading || 0),
          speed: parseFloat(metadata.speed || 0),
          eta_minutes: Math.ceil((distance_km / 40) * 60) // Assume 40 km/h avg speed
        });
      }
    }
    
    res.json({
      success: true,
      count: drivers.length,
      drivers: drivers,
      search_radius_km: radiusKm
    });
  } catch (err) {
    console.error('Error finding nearby drivers:', err);
    res.status(500).json({ error: err.message });
  }
});

/**
 * GET /location/driver/:driver_id
 * Get current location of specific driver
 */
app.get('/location/driver/:driver_id', async (req, res) => {
  const { driver_id } = req.params;
  
  try {
    const position = await redis.geopos('drivers:locations', driver_id);
    
    if (!position || !position[0]) {
      return res.status(404).json({ error: 'Driver location not found' });
    }
    
    const [lng, lat] = position[0];
    const metadata = await redis.hgetall(`driver:${driver_id}:metadata`);
    const status = await redis.get(`driver:${driver_id}:status`);
    
    res.json({
      driver_id,
      lat: parseFloat(lat),
      lng: parseFloat(lng),
      heading: parseInt(metadata.heading || 0),
      speed: parseFloat(metadata.speed || 0),
      status: status || 'offline',
      updated_at: metadata.updated_at ? new Date(parseInt(metadata.updated_at)).toISOString() : null
    });
  } catch (err) {
    console.error('Error getting driver location:', err);
    res.status(500).json({ error: err.message });
  }
});

/**
 * GET /location/eta
 * Calculate ETA between two points
 */
app.get('/location/eta', (req, res) => {
  const { from_lat, from_lng, to_lat, to_lng } = req.query;
  
  if (!from_lat || !from_lng || !to_lat || !to_lng) {
    return res.status(400).json({ error: 'All coordinates required' });
  }
  
  // Haversine distance calculation
  const R = 6371; // Earth's radius in km
  const dLat = (parseFloat(to_lat) - parseFloat(from_lat)) * Math.PI / 180;
  const dLon = (parseFloat(to_lng) - parseFloat(from_lng)) * Math.PI / 180;
  
  const a = Math.sin(dLat/2) * Math.sin(dLat/2) +
            Math.cos(parseFloat(from_lat) * Math.PI / 180) * Math.cos(parseFloat(to_lat) * Math.PI / 180) *
            Math.sin(dLon/2) * Math.sin(dLon/2);
  
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
  const distance_km = R * c;
  
  // Assume average speed of 35 km/h in city
  const eta_minutes = Math.ceil((distance_km / 35) * 60);
  
  res.json({
    distance_km: parseFloat(distance_km.toFixed(2)),
    eta_minutes,
    eta_formatted: `${eta_minutes} min`
  });
});

// Graceful shutdown
process.on('SIGTERM', async () => {
  console.log('SIGTERM received, shutting down gracefully...');
  
  // Close WebSocket connections
  io.close(() => {
    console.log('WebSocket server closed');
  });
  
  // Close Redis connection
  await redis.quit();
  
  // Close HTTP server
  server.close(() => {
    console.log('HTTP server closed');
    process.exit(0);
  });
});

// Start server
server.listen(PORT, () => {
  console.log(`Location Service running on port ${PORT}`);
  console.log(`WebSocket endpoint: ws://localhost:${PORT}`);
});
