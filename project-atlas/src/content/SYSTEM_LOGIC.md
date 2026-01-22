# SYSTEM_LOGIC.md

This document reverse-engineers system behavior from source code. Every claim is backed by a **file path + line numbers**.

## Chapter 1: Admin Panel (`admin-panel-new`)

### 1.1 Boot / Composition Root

- **React root mounts providers and sets axios defaults**
  - `admin-panel-new/src/index.js:17-35`
    - Wraps the app with `AuthProvider` and `CartProvider`.
    - Sets `axios.defaults.baseURL` and `axios.defaults.timeout`.

### 1.2 Auth Flow (Login → Token Storage → Usage)

- **Login endpoint + token storage**
  - `admin-panel-new/src/components/loginReg/Login.jsx:21-47`
    - Performs `fetch(apipath + "/admin/login/")`.
    - On success stores JWT token in **sessionStorage**: `sessionStorage.setItem("token", result.data.token)` (`:38-41`).

- **Token usage in protected pages is ad-hoc and inconsistent**
  - `admin-panel-new/src/components/admin/DocumentMng.jsx:34-43`
    - Pulls token from **sessionStorage** (`sessionStorage.getItem("token")`) and uses `Authorization: Bearer ...`.
  - `admin-panel-new/src/components/admin/RidesManagement.jsx:135-140`
    - Pulls token from **sessionStorage** and hits `${apipath}/manage/rides/`.
  - `admin-panel-new/src/components/admin/CustomerDetails.jsx:11-17`
    - Builds a module-level `TOKEN = sessionStorage.getItem("token")` and `axiosConfig` once at module load.

- **AuthContext is not the source of truth for token storage**
  - `admin-panel-new/src/AuthContext.js:26-48`
    - `login()` only sets `isLoggedIn` boolean and does **not** persist token.
    - `logout()` clears **localStorage** keys `token/name/userId/email` (not sessionStorage) (`:31-38`).
    - `adminLogout()` clears **localStorage** keys `admintoken/adminname/adminemail/adminId` (not sessionStorage) (`:40-47`).

- **Sidebar logout clears session token, but references an unused localStorage admin token**
  - `admin-panel-new/src/components/admin/AdminSidebar.jsx:23-40`
    - Reads `localStorage.getItem("admintoken")` but does not use it to gate rendering (`:23-25`).
    - `adminLogout()` clears `sessionStorage.token` and some local storage keys, then forces reload (`:27-39`).

### 1.3 Auto-Logout / Session Expiry

- **There is token-expiration logic, but it is effectively dead code (not wired in)**
  - `admin-panel-new/src/AuthContext.js:50-60`
    - Defines `checkTokenExpiration()` which decodes `localStorage.getItem("token")` and logs out if expired.
    - **CRITICAL: Not invoked anywhere in this repo** (no call sites found by grep; AuthProvider does not call it).

- **Global route guard exists (client-side)**
  - `admin-panel-new/src/components/ProtectedRoute.jsx:1-13`
    - Checks `sessionStorage.token || localStorage.token`.
    - Redirects to `/admin/login` if missing.
  - `admin-panel-new/src/App.js:85-172`
    - Wraps most routes with `<ProtectedRoute>...`.
    - Exposes public routes: `/admin/login`, `/terms`, `/privacy`, `/refund`.

### 1.4 State Management Pattern

- **No Redux; mostly local component state + some Context**
  - `admin-panel-new/src/AuthContext.js:9-25` uses React Context but only for base URLs + a preconfigured axios client.
  - `admin-panel-new/src/components/admin/DocumentMng.jsx:8-22` uses `useState` for all driver data and UI state.
  - `admin-panel-new/src/components/admin/RidesManagement.jsx:9-25` uses `useState` for rides; caches into localStorage.

### 1.5 RBAC (Roles)

- **CRITICAL: Role-based access control is not implemented client-side**
  - `admin-panel-new/src/App.js:132-168`
    - Admin pages are routable without any role checks.
  - `admin-panel-new/src/AuthContext.js:9-75`
    - No role stored, no claims enforcement, no permission mapping.

**Implication:** Any “RBAC” is entirely dependent on the server rejecting requests. Client does not enforce role separation.

### 1.6 Critical Action Trace: “Approve Driver” / Document Approval

What the UI calls “approve” is actually a **PUT to overwrite the driver record and its documents**.

- **Fetch driver list for document management**
  - `admin-panel-new/src/components/admin/DocumentMng.jsx:29-53`
    - Calls `GET ${apipath}/manage/drivers/` with bearer token.

- **Bulk approve/reject all documents**
  - `admin-panel-new/src/components/admin/DocumentMng.jsx:224-281`
    - Builds `updatedDocuments` array by mapping all docs and setting `verification_status` to `approved`/`rejected`.
    - Calls `PUT ${apipath}/manage/drivers/${selectedDriver.id}/` (`:277-281`).

- **Single-document approve/reject**
  - `admin-panel-new/src/components/admin/DocumentMng.jsx:414-477`
    - Updates one document’s `verification_status` but still calls the same `PUT ${apipath}/manage/drivers/${selectedDriver.id}/`.

- **Password field is explicitly removed before PUT**
  - Bulk action: `admin-panel-new/src/components/admin/DocumentMng.jsx:224-285`
    - `const cleanUser = { ...selectedDriver.user }; delete cleanUser.password;` then uses `cleanUser` (`:240-259`).
  - Single doc action: `admin-panel-new/src/components/admin/DocumentMng.jsx:418-485`
    - `const cleanUser = { ...selectedDriver.user }; delete cleanUser.password;` then uses `cleanUser` (`:433-459`).

- **Document validity checks are mostly presentation-level**
  - `admin-panel-new/src/components/admin/DocumentMng.jsx:103-139`
    - Calculates status based on `verification_status` counts and expiry heuristics.
    - **CRITICAL: Approve action does not validate expiry/issue dates or require proof of correctness before sending approval**.

### 1.7 Rides Management (Data Volume Behavior)

- **CRITICAL: Fetches the entire rides list without pagination parameters**
  - `admin-panel-new/src/components/admin/RidesManagement.jsx:128-196`
    - `GET ${apipath}/manage/rides/` with no `limit/offset/page`.

- **Caches entire ride list in localStorage**
  - `admin-panel-new/src/components/admin/RidesManagement.jsx:95-101` and `:181-185`
    - Stores all rides data into localStorage.

- **Polling “real-time” is a 10-second client-side interval**
  - `admin-panel-new/src/components/admin/RidesManagement.jsx:51-63`
    - `setInterval(fetchRides, 10000)` when real-time enabled.

### 1.8 XSS-Sensitive Rendering

- **Policy HTML is sanitized with DOMPurify before injection**
  - `admin-panel-new/src/components/pages/Terms.jsx:92-148`
  - `admin-panel-new/src/components/pages/Privacy.jsx:92-148`
  - `admin-panel-new/src/components/pages/Refund.jsx:92-147`

Implementation: `dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(content) }}`.

### 1.9 Config / Environment Handling

- **Hardcoded defaults exist (12-factor violation)**
  - `admin-panel-new/src/config.js:1-8`
    - `API_BASE_URL` defaults to `http://localhost:8000/api/v1`.
    - `FILE_BASE_URL` defaults to `https://narayanaluminium.com:6060/images/`.


## Chapter 2: Mobile Frontends (`driver-app-new` and `customer-app-new`)

### 2.1 State Management Pattern

- **Both apps are GetX-driven, controllers hold business logic**
  - Driver example: `driver-app-new/lib/Screens/homeScreen/controller/homecontroller.dart:25-57`
  - Customer example: `customer-app-new/lib/screens/passenger/controller/passengerController.dart:27-55`

**Anti-pattern:** network + business logic + timers + location logic live inside controller classes with direct `print()` and `Get.snackbar()`.

### 2.2 Socket / Realtime Engine

- **CRITICAL: No WebSocket client implementation found in either Flutter app**
  - Workspace grep for `socket_io_client`, `websocket`, `WebSocketChannel`, etc. returned no hits in:
    - `driver-app-new/lib`
    - `customer-app-new/lib`

**Implication:** real-time features (if any) are not implemented via sockets in these apps; behavior relies on polling + REST.

### 2.3 Location Logic (Driver)

- **Driver app starts continuous location streaming on controller init**
  - `driver-app-new/lib/Screens/homeScreen/controller/homecontroller.dart:51-56` calls `initLocationService()`.
  - `:154-167` gets current position, sends it, then starts continuous updates.

- **Update frequency is distance-based (every ~10 meters), not time-based**
  - `driver-app-new/lib/Screens/homeScreen/controller/homecontroller.dart:272-296`
    - Uses `Geolocator.getPositionStream` with `distanceFilter: 10` (`:273-276`).

- **CRITICAL: This is NOT a background location service**
  - No foreground service / background isolates / background plugins are referenced.
  - Stream likely pauses when OS backgrounds the app (platform-dependent).

- **StreamSubscription is cancelled on controller teardown**
  - `driver-app-new/lib/Screens/homeScreen/controller/homecontroller.dart:270-297`
    - Stores subscription in `positionStream`.
  - `:545-551` cancels `_timer` and `positionStream`.

### 2.4 Location Logic (Customer)

- **Customer app location is “get once” style, not continuous tracking**
  - `customer-app-new/lib/screens/passenger/controller/passengerController.dart:145-148` calls `setUserLocation()` once.
  - `:255-283` uses `Geolocator.getCurrentPosition()`.
  - No `Geolocator.getPositionStream` usage found in this file.

### 2.5 Bid / Match Polling (Customer)

- **Customer app polls bids and ride confirmation aggressively**
  - `customer-app-new/lib/screens/passenger/controller/passengerController.dart:936-949`
    - `confirmRideTimer = Timer.periodic(Duration(seconds: 2), ...)`.
  - `:956-974`
    - Another timer ticks every 1 second, calling `getBidding()` and `getConfirmRide()`.

### 2.6 Bid Submission and UI Debounce

- **Driver bid submission is state-flagged but not robustly guarded**
  - `driver-app-new/lib/Screens/homeScreen/controller/homecontroller.dart:354-426`
    - Sets `isBidSubmitted=true` and posts bid.
    - On `catchError` it resets flag and shows generic snackbar.

**CRITICAL:** There is no explicit UI-level debounce pattern shown here (server must enforce idempotency / rate limiting).

### 2.7 HTTP / Networking

- **Both apps use `package:http` heavily (despite having Dio in driver pubspec)**
  - Driver: `driver-app-new/lib/api/commonApiMethod.dart:4` imports `package:http/http.dart`.
  - Customer: `customer-app-new/lib/api/commonApiMethod.dart:4` imports `package:http/http.dart`.

- **Legacy production IP is retained as a managed fallback constant**
  - Driver: `driver-app-new/lib/api/apiUrl.dart:3-9`
    - `_legacyProdFallback` preserves `http://97.74.92.87:8000/api/v1`.
    - `String.fromEnvironment('API_BASE_URL', defaultValue: _legacyProdFallback)`.
  - Customer: `customer-app-new/lib/api/apiUrl.dart:3-9` same.


## Chapter 3: Backend Agents (`Navigate-monorepo`) 

Note: No folder named `Maps-monorepo` exists in this workspace. The backend agent system is under `Navigate-monorepo/`.

### 3.1 Matchmaker Agent (Exact Algorithm)

- **Ride request TTL + auction window**
  - `Navigate-monorepo/agents/matchmaker/main.py:234-236`
    - `RIDE_TTL = 120` seconds.

- **Coordinate validation blocks “Null Island” (0,0) by construction**
  - `Navigate-monorepo/agents/matchmaker/main.py:53-64`
    - Validates coordinates are within India bounds.

- **Geofence enforcement (driver must be within radius)**
  - `Navigate-monorepo/agents/matchmaker/main.py:1005-1054`
    - Determines if driver is within `DEFAULT_SPATIAL_RADIUS_KM` (declared `:238-240`) using Redis GEO search + Haversine.

- **CRITICAL: The “matchmaking algorithm” is not selection-based**
  - Matchmaker does not compute “best driver”.
  - It broadcasts bids to drivers in-range via WS manager (server-side), then waits for drivers to submit bids.
  - Acceptance is explicit by rider choosing a driver_id:
    - `Navigate-monorepo/agents/matchmaker/main.py:1180-1287` accepts a specific `driver_id`.

**Conclusion:** This is an auction system, not “select nearest driver”.

### 3.2 WebSocket Manager (Server-side realtime)

- **Holds active connections, pings, expiry sweep, and per-driver bid queues**
  - `Navigate-monorepo/agents/matchmaker/websocket_manager.py:56-79`

- **Connection health checking**
  - `Navigate-monorepo/agents/matchmaker/websocket_manager.py:68-72` sets `PING_INTERVAL=30`, `BID_TTL_SECONDS=30`.

### 3.3 Race Condition Control (Accept vs Accept / Cancel vs Start Trip)

- **Atomic accept bid prevents double booking**
  - Lua script defined in `Navigate-monorepo/agents/matchmaker/main.py:257-292`.
  - Enforced by `accept_bid()` running the script:
    - `Navigate-monorepo/agents/matchmaker/main.py:1281-1315`.

- **Cancellation agent uses atomic swap to prevent cancel-after-start**
  - `Navigate-monorepo/agents/cancellation/main.py:45-72` Lua script: cancellation fails if status already `IN_PROGRESS`.
  - Script invoked here:
    - `Navigate-monorepo/agents/cancellation/main.py:105-163`.

### 3.4 Treasurer Agent: Fare Math + Payment Flow

#### Fare / Fee Calculation (Mathematical Formula)

The fare “formula” is implemented across FeeController + financial_silos.

- **Total paid by rider**
  - `Navigate-monorepo/agents/treasurer/financial_silos.py:61-77`
    - `surge_amount = base_fare * (surge_multiplier - 1.0)` (`:61-63`)
    - `fare_with_surge = base_fare + surge_amount` (`:63-64`)
    - `safety_fee` comes from FeeController (`:65-69`)
    - `gst = (fare_with_surge + safety_fee) * 0.18` (`:71-74`)
    - `rider_total_paid = fare_with_surge + safety_fee + gst` (`:75-77`)

- **Driver net earnings**
  - `Navigate-monorepo/agents/treasurer/financial_silos.py:78-93`
    - `driver_gross_earnings = fare_with_surge` (`:78-80`)
    - `commission_amount = (driver_gross_earnings * commission_pct) / 100.0` (implemented in `FeeController`, see below)
    - `driver_net_earnings = driver_gross_earnings - commission_amount` (`:91-93`)

- **Commission amount formula**
  - `Navigate-monorepo/shared/fee_controller.py:239-247`
    - `commission_amount = (driver_gross_earnings * commission_pct) / 100.0`

#### Payment Queue Wiring

- **Matchmaker pushes to payment queue after acceptance**
  - `Navigate-monorepo/agents/matchmaker/main.py:1336-1349`

- **Treasurer consumes payment_queue and creates payment links**
  - `Navigate-monorepo/agents/treasurer/main.py:1145-1202`
    - `while True` loop `brpop(PAYMENT_QUEUE)`.
    - Calls `generate_payment_link()` and stores `order:{ride_uuid}` record.


## Chapter 4: Platform Web-Gating (Mobile Web Fallback)

- **Mobile Integrity Guard injected into web entrypoint**
  - Driver: `driver-app-new/web/index.html` (inline script at top of `<head>`)
  - Customer: `customer-app-new/web/index.html` (inline script at top of `<head>`)

This executes before Flutter bootstrap, blocking desktop / emulation by:
- UA check
- maxTouchPoints
- platform leak
- pointer fine

(See `web/index.html` in each project.)


## Chapter 5: Containerization / Deployment (Phase 4)

### 5.1 Image Base URL “Smart Config” (Dev Online, Prod Local)

- **Flutter image base URL is controlled by `IMAGE_BASE_URL` (defaults to local `/images/`)**
  - Driver: `driver-app-new/lib/core/config/app_config.dart:12-66`
  - Customer: `customer-app-new/lib/core/config/app_config.dart:1-25`

- **Client code resolves backend-provided image paths against the configured base**
  - Customer vehicle icons: `customer-app-new/lib/screens/passenger/view/vehicleSelectionScreen.dart:1-16,378-385`
  - Customer profile image: `customer-app-new/lib/screens/userProfile/view/profile.dart:1-13,68-80`

- **Static image directories exist for Nginx to serve**
  - Driver: `driver-app-new/web/images/.gitkeep`
  - Customer: `customer-app-new/web/images/.gitkeep`
  - Admin: `admin-panel-new/public/images/.gitkeep`

- **One-time vehicle icon hydration (DB-driven filenames)**
  - Driver fetches vehicle types from:
    - `driver-app-new/lib/api/apiUrl.dart:18` (`ApiUrl.getVehicleList`)
    - `driver-app-new/lib/Screens/profileScreen/controller/profileController.dart:66-80` (`getVehicle()`)
  - Vehicle icon URL field:
    - `driver-app-new/lib/Screens/profileScreen/model/getVehicles.dart:77-106` (`icon_url` → `VehicleType.iconUrl`)
  - A one-time local hydration script (`hydrate_assets.ps1`) can call the above endpoint(s) and download the referenced icons into the three static `/images/` folders.
    - Script behavior:
      - Prompts for a bearer token securely (masked input).
      - Tries multiple vehicle-types endpoint patterns and uses the first 200 OK.
      - Validates downloads are `image/*` content before saving.

### 5.2 React Admin Container (`admin-panel-new`)

- **Multi-stage build: Node builder → Nginx runtime**
  - `admin-panel-new/Dockerfile:1-32`
    - Builder: `node:20-alpine` with `npm ci` and `npm run build`.
    - Build args:
      - `API_URL` → exported as `REACT_APP_API_BASE_URL`.
      - `FILE_BASE_URL` → exported as `REACT_APP_FILE_BASE_URL` (intended `/images/`).
  - `admin-panel-new/nginx.conf:1-18`
    - SPA routing: `try_files $uri /index.html`.
    - Static caching for local images: `/images/` with `expires 1y`.

### 5.3 Flutter Web Containers (`driver-app-new`, `customer-app-new`)

- **Multi-stage build: Flutter builder → Nginx runtime**
  - `driver-app-new/Dockerfile:1-33`, `customer-app-new/Dockerfile:1-33`
    - Builder: `ghcr.io/cirruslabs/flutter:stable`.
    - Build arg: `API_URL`.
    - Build defines:
      - `API_BASE_URL=${API_URL}`
      - `IMAGE_BASE_URL=/images/`
      - `ALLOW_MOBILE_WEB=true`

- **Nginx config enables COOP/COEP for CanvasKit performance**
  - `driver-app-new/nginx-flutter.conf:1-25`, `customer-app-new/nginx-flutter.conf:1-25`
    - Adds headers on `/`:
      - `Cross-Origin-Opener-Policy: same-origin`
      - `Cross-Origin-Embedder-Policy: require-corp`
    - Enables gzip including wasm.
    - Serves `/images/` with long cache.

### 5.4 Monitoring Sentinel

- **Sentinel polls targets and logs success/failure with latency**
  - `monitoring/sentinel.py:1-73`
    - Reads `TARGETS` env (comma-separated URLs).
    - Catches DNS failures (surface as `socket.gaierror`).
  - `monitoring/Dockerfile:1-11`

### 5.5 Orchestration

- **docker-compose brings up all web frontends + sentinel**
  - `docker-compose.yml:1-67`
    - Network: `sovereign-grid`.
    - Services:
      - `admin-web` on `3000:80` (build args include `FILE_BASE_URL=/images/`).
      - `driver-web` on `3001:80` (build arg `API_URL`).
      - `customer-web` on `3002:80` (build arg `API_URL`).
      - `sentinel` depends on the three web services.

### 5.6 Build Orchestration Script

- **build script builds containers and tails sentinel logs**
  - `build_adamantium.ps1:1-7`
    - Installs `requests`.
    - Runs `npm install` inside a Node container for the admin panel.
    - Runs `docker-compose up --build -d`.
    - Tails sentinel logs.
