// Load Testing with k6
// Validates claimed 1.5M concurrent users capacity

import http from 'k6/http';
import ws from 'k6/ws';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const errorRate = new Rate('errors');
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';

export const options = {
  stages: [
    // Ramp up
    { duration: '2m', target: 100 },      // 100 users
    { duration: '5m', target: 1000 },     // 1K users
    { duration: '10m', target: 10000 },   // 10K users
    { duration: '10m', target: 100000 },  // 100K users
    { duration: '10m', target: 500000 },  // 500K users
    { duration: '10m', target: 1000000 }, // 1M users
    { duration: '10m', target: 1500000 }, // 1.5M users (target)
    
    // Sustain peak load
    { duration: '30m', target: 1500000 },
    
    // Ramp down
    { duration: '5m', target: 0 },
  ],
  
  thresholds: {
    'http_req_duration': ['p(95)<100', 'p(99)<500'], // 95% < 100ms, 99% < 500ms
    'http_req_failed': ['rate<0.01'],                // Error rate < 1%
    'errors': ['rate<0.01'],
  },
};

// Test Scenarios
export default function() {
  const scenario = Math.random();
  
  if (scenario < 0.4) {
    testTileLoading();
  } else if (scenario < 0.6) {
    testRouteCalculation();
  } else if (scenario < 0.8) {
    testGeocode();
  } else {
    testRealtimeTracking();
  }
  
  sleep(Math.random() * 5); // Random 0-5s think time
}

function testTileLoading() {
  // Simulate map tile loading
  const z = Math.floor(Math.random() * 10) + 8;  // Zoom 8-18
  const x = Math.floor(Math.random() * Math.pow(2, z));
  const y = Math.floor(Math.random() * Math.pow(2, z));
  
  const res = http.get(
    `${BASE_URL}/v1/tiles/light/${z}/${x}/${y}.pbf`,
    {
      headers: { 'X-API-Key': 'test_key_123' },
    }
  );
  
  check(res, {
    'tile status 200': (r) => r.status === 200,
    'tile response time < 50ms': (r) => r.timings.duration < 50,
  }) || errorRate.add(1);
}

function testRouteCalculation() {
  // Simulate route calculation
  const payload = {
    origin: {
      lat: 28.6139 + (Math.random() - 0.5) * 2,
      lon: 77.2090 + (Math.random() - 0.5) * 2,
    },
    destination: {
      lat: 28.6139 + (Math.random() - 0.5) * 2,
      lon: 77.2090 + (Math.random() - 0.5) * 2,
    },
    profile: 'car',
  };
  
  const res = http.post(
    `${BASE_URL}/v1/route`,
    JSON.stringify(payload),
    {
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': 'test_key_123',
      },
    }
  );
  
  check(res, {
    'route status 200': (r) => r.status === 200,
    'route response time < 500ms': (r) => r.timings.duration < 500,
  }) || errorRate.add(1);
}

function testGeocode() {
  const addresses = [
    'Connaught Place, New Delhi',
    'Marine Drive, Mumbai',
    'MG Road, Bangalore',
  ];
  
  const address = addresses[Math.floor(Math.random() * addresses.length)];
  
  const res = http.get(
    `${BASE_URL}/v1/geocode?address=${encodeURIComponent(address)}`,
    {
      headers: { 'X-API-Key': 'test_key_123' },
    }
  );
  
  check(res, {
    'geocode status 200': (r) => r.status === 200,
    'geocode response time < 200ms': (r) => r.timings.duration < 200,
  }) || errorRate.add(1);
}

function testRealtimeTracking() {
  const url = `ws://localhost:8091/v1/ws/track/driver/test_${__VU}`;
  
  const res = ws.connect(url, {}, function (socket) {
    socket.on('open', () => {
      socket.send(JSON.stringify({
        type: 'location',
        lat: 28.6139 + (Math.random() - 0.5) * 0.1,
        lon: 77.2090 + (Math.random() - 0.5) * 0.1,
      }));
    });
    
    socket.on('message', (data) => {
      check(data, {
        'ws message received': (d) => d.length > 0,
      });
    });
    
    socket.setTimeout(() => {
      socket.close();
    }, 10000); // Keep connection open for 10s
  });
  
  check(res, {
    'ws connection successful': (r) => r && r.status === 101,
  }) || errorRate.add(1);
}

// Spike test - sudden traffic burst
export function spike() {
  for (let i = 0; i < 100; i++) {
    testTileLoading();
  }
}

// Stress test - beyond capacity
export function stress() {
  http.get(`${BASE_URL}/v1/tiles/light/10/512/384.pbf`, {
    headers: { 'X-API-Key': 'test_key_123' },
  });
}
