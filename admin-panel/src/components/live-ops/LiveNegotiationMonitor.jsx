import React, { useEffect, useState } from 'react';
// NO external imports (No mapbox, no react-window) to prevent import crashes

export default function LiveNegotiationMonitor() {
  const [wsStatus, setWsStatus] = useState('INIT');
  const [envCheck, setEnvCheck] = useState({});

  useEffect(() => {
    // 1. Capture Environment Variables immediately
    setEnvCheck({
      WS_URL: process.env.REACT_APP_NEXUS_WS_URL || 'MISSING',
      MAPBOX_TOKEN: process.env.REACT_APP_MAPBOX_TOKEN ? 'PRESENT' : 'MISSING',
      NODE_ENV: process.env.NODE_ENV
    });

    // 2. Test WebSocket Connection safely
    const url = process.env.REACT_APP_NEXUS_WS_URL;
    if (!url) {
      setWsStatus('ERROR: REACT_APP_NEXUS_WS_URL is undefined');
      return;
    }
    try {
      const ws = new WebSocket(url);
      setWsStatus('CONNECTING...');
      ws.onopen = () => setWsStatus('OPEN (Connected to Nexus)');
      ws.onclose = () => setWsStatus('CLOSED (Nexus unreachable)');
      ws.onerror = () => setWsStatus('ERROR (WebSocket failure)');
      return () => ws.close();
    } catch (e) {
      setWsStatus(`CRASH: ${e.message}`);
    }
  }, []);

  // 3. Render a Simple "Terminal Style" Report
  return (
    <div style={{ padding: '40px', background: 'black', color: '#0f0', height: '100vh', fontFamily: 'monospace', fontSize: '18px' }}>
      <h1> 🛑 NEXUS DIAGNOSTIC TERMINAL</h1>
      <hr style={{ borderColor: '#333' }} />

      <h3>1. Environment Check:</h3>
      <pre>{JSON.stringify(envCheck, null, 2)}</pre>
      <h3>2. WebSocket Status:</h3>
      <div style={{ padding: '10px', background: wsStatus.includes('OPEN') ? 'green' : 'red', color: 'white' }}>
        {wsStatus}
      </div>
      <h3>3. Instructions:</h3>
      <ul>
        <li>If Environment Check says "MISSING": Restart `npm start` or fix .env file.</li>
        <li>If WebSocket says "CLOSED": Ensure Nexus Core is running on port 8005.</li>
      </ul>
    </div>
  );
}
