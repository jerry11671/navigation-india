$ErrorActionPreference = 'Stop'

$env:REACT_APP_ALLOW_DEV_AUTH_BYPASS = 'true'

if (-not $env:REACT_APP_API_BASE_URL) {
  throw 'Missing env var REACT_APP_API_BASE_URL (e.g. http://127.0.0.1:8000/api/v1)'
}
if (-not $env:REACT_APP_TREASURER_BASE_URL) {
  throw 'Missing env var REACT_APP_TREASURER_BASE_URL (e.g. http://127.0.0.1:8002)'
}
if (-not $env:REACT_APP_NEXUS_WS_URL) {
  throw 'Missing env var REACT_APP_NEXUS_WS_URL (e.g. ws://127.0.0.1:8000/ws/live_negotiations)'
}

npm start
