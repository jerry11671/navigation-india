# AUDIT_RISKS.md

Hostile audit. No fixes. Direct evidence only.

## 0) Executive Summary (What is objectively broken)

- **FIXED: Admin panel now has a centralized client-side route guard (`ProtectedRoute`).**
  - Evidence: `admin-panel-new/src/components/ProtectedRoute.jsx:1-13`
  - Evidence: `admin-panel-new/src/App.js:85-172`
- **CRITICAL: Admin token handling is inconsistent (sessionStorage vs localStorage).**
  - Evidence: `admin-panel-new/src/components/loginReg/Login.jsx:38-41` writes token to `sessionStorage`.
  - Evidence: `admin-panel-new/src/AuthContext.js:31-47` clears tokens from **localStorage** (different keyspace).
- **FIXED: Policy pages sanitize HTML using DOMPurify before injection.**
  - Evidence:
    - `admin-panel-new/src/components/pages/Terms.jsx:92-148`
    - `admin-panel-new/src/components/pages/Privacy.jsx:92-148`
    - `admin-panel-new/src/components/pages/Refund.jsx:92-147`
- **FIXED: Admin “approve driver docs” removes `user.password` from payload before PUT.**
  - Evidence: `admin-panel-new/src/components/admin/DocumentMng.jsx:240-259` and `:433-459`

- **OPERATIONAL GAP: `dompurify` package must be installed where Node/npm is available.**
  - Evidence: `admin-panel-new/package.json:21-24` includes `dompurify` dependency.
  - This IDE environment could not run `npm` (PowerShell: command not found).


## 1) Admin Panel Blind Spots

### 1.1 XSS

- **FIXED: Policy pages now sanitize CMS HTML with DOMPurify**
  - `admin-panel-new/src/components/pages/Terms.jsx:92-140`
  - `admin-panel-new/src/components/pages/Privacy.jsx:92-141`
  - `admin-panel-new/src/components/pages/Refund.jsx:92-139`

Residual risk: any other usage of `dangerouslySetInnerHTML` or HTML-capable components can reintroduce XSS.

### 1.2 Leaky State / Secrets in Bundle

- **Hardcoded base URLs in config (12-factor violation):**
  - `admin-panel-new/src/config.js:1-6` defaults to `http://localhost:8000/api/v1` and `https://narayanaluminium.com:6060/images/`.

- **Token is stored in sessionStorage (XSS-readable)**
  - `admin-panel-new/src/components/loginReg/Login.jsx:38-41`
  - Any XSS can exfiltrate `sessionStorage.token`.

### 1.3 Route Protection / RBAC

- **Protected routes exist, but this is still client-side enforcement**
  - `admin-panel-new/src/components/ProtectedRoute.jsx:1-13`
  - `admin-panel-new/src/App.js:85-172`

Client-side gating is not a substitute for server-side authorization checks.

- **Client-side token checks are scattered and incomplete**
  - Example check exists:
    - `admin-panel-new/src/components/admin/CustomerDetails.jsx:82-87` redirects if missing token.
  - Example of missing check:
    - `admin-panel-new/src/components/admin/RidesManagement.jsx:128-139` does not check for missing token before sending request.

- **CRITICAL: No RBAC in codebase**
  - No role parsing from JWT and no permission maps in `AuthContext`.
  - Evidence: `admin-panel-new/src/AuthContext.js:9-75` contains no role logic.

### 1.4 Pagination / Performance Suicide

- **CRITICAL: Rides Management loads all rides with no server-side pagination params**
  - `admin-panel-new/src/components/admin/RidesManagement.jsx:128-140` calls `GET ${apipath}/manage/rides/`.

- **Caches potentially massive arrays in localStorage**
  - `admin-panel-new/src/components/admin/RidesManagement.jsx:95-101` stores full ride data.

- **Polling loop every 10 seconds**
  - `admin-panel-new/src/components/admin/RidesManagement.jsx:51-56`.

### 1.5 Critical Admin Actions: “Approve Driver”

- **CRITICAL: Approve/Reject is implemented as a full `PUT` to driver endpoint**
  - `admin-panel-new/src/components/admin/DocumentMng.jsx:277-281`.

- **Password is removed, but other user fields are still sent**
  - Bulk payload uses `cleanUser` and excludes password:
    - `admin-panel-new/src/components/admin/DocumentMng.jsx:240-259`
  - Single-doc payload uses `cleanUser` and excludes password:
    - `admin-panel-new/src/components/admin/DocumentMng.jsx:433-459`

The request still sends other user fields (email/username/etc). Whether this is safe depends on backend validation.

- **CRITICAL: No client-side document validation gates approval**
  - Status calculations exist, but approval executes regardless:
    - Status computation: `admin-panel-new/src/components/admin/DocumentMng.jsx:103-139`
    - Approval action path: `:224-238` → `:277-281`


## 2) Mobile & Config Blind Spots

### 2.1 Hardcoded Secrets / URLs

- **FIXED (mitigated): Legacy production IP is preserved but moved behind a named fallback constant**
  - Driver: `driver-app-new/lib/api/apiUrl.dart:3-9`
  - Customer: `customer-app-new/lib/api/apiUrl.dart:3-9`

**Remaining risk:** If release builds omit `--dart-define API_BASE_URL=...`, they will still use the legacy fallback.

This violates “never hardcode URLs” and risks shipping a release build pointed at a fixed IP.

- **Google Maps key is sourced from Dart defines (good), but can silently be empty**
  - Driver: `driver-app-new/lib/api/commonApiMethod.dart:9-12` (`MAPS_API_KEY` defaultValue '')
  - Customer: `customer-app-new/lib/api/commonApiMethod.dart:9-12`

### 2.2 Exception Swallowing / Crash Masking

- **CRITICAL: Networking code frequently logs and returns null/empty rather than surfacing failures**
  - Driver: `driver-app-new/lib/api/commonApiMethod.dart:70-112`
    - `catch (e) { print("API Error: $e"); return null; }` (`:108-111`)
  - Customer: `customer-app-new/lib/api/commonApiMethod.dart:44-86`
    - same pattern: returns null (`:82-85`)

This creates non-deterministic UI behavior and hides production incidents.

### 2.3 Zombie Listeners / Memory Leaks

- **FIXED: Driver app cancels `positionStream` in `onClose()`**
  - Subscription is created:
    - `driver-app-new/lib/Screens/homeScreen/controller/homecontroller.dart:270-297`
  - `onClose()` cancels both timer and stream:
    - `driver-app-new/lib/Screens/homeScreen/controller/homecontroller.dart:545-551`

### 2.4 Background Location Accuracy Claims

- **CRITICAL: Driver app has no explicit background/foreground service implementation**
  - Location updates are via `Geolocator.getPositionStream` (`homecontroller.dart:272-296`).
  - No background execution plugin appears in code search.

If you expect “GPS updates while minimized”, that is not guaranteed.


## 3) Logic & Boundary Failures

### 3.1 The “Double Pay” Bug

- **CRITICAL: Payment idempotency is not proven for normal ride payments**

What exists:
- Cancellation penalties are idempotent:
  - Key generator: `Navigate-monorepo/shared/cancellation.py:207-222`
  - Check + store: `Navigate-monorepo/agents/treasurer/main.py:644-657` and `:713-723`

What is missing:
- I have not located an equivalent idempotency guard for **standard ride payment link generation**.
  - Payment processing loop: `Navigate-monorepo/agents/treasurer/main.py:1145-1202`
    - Pops from `PAYMENT_QUEUE` and creates payment link.
    - **No idempotency key check** before creating the link.

Implication: If `payment_queue` receives duplicate events (at-least-once), duplicate payment links/orders may be generated.

### 3.2 The “Null Island” Bug

- **Backend Matchmaker blocks (0,0) implicitly via India bounds validator**
  - `Navigate-monorepo/agents/matchmaker/main.py:53-64`

- **CRITICAL: Driver client uses `[0.0, 0.0]` as fallback coords in UI**
  - `driver-app-new/lib/Screens/homeScreen/view/rideConfirm.dart:32-37`
    - `pickupCoords: ... ?? [0.0, 0.0]`
    - `dropCoords: ... ?? [0.0, 0.0]`

- **FIXED: Map rendering is skipped when coords are `[0.0, 0.0]`**
  - `driver-app-new/lib/Screens/homeScreen/view/rideConfirm.dart:48-114`
    - Renders `Center(child: Text("Location details missing"))` instead of `GoogleMap`.

This means if a ride payload is missing coords, UI will render a route to Null Island (Gulf of Guinea) or crash downstream.

### 3.3 Race Conditions: Cancel vs Accept

- **Backend has an atomic booking script to prevent double accept**
  - `Navigate-monorepo/agents/matchmaker/main.py:257-292` (Lua)
  - enforced in `accept_bid`: `:1281-1315`

- **Backend cancellation agent prevents cancel-after-trip-start**
  - `Navigate-monorepo/agents/cancellation/main.py:45-72` and `:105-163`

- **CRITICAL: Frontend polling + async actions create windows for inconsistent UX**
  - Customer polls bids + confirm state every 1s/2s:
    - `customer-app-new/lib/screens/passenger/controller/passengerController.dart:936-974`

If server-side status transitions are not strongly validated by ride status, UI will show flicker / wrong state.


## 4) Additional Findings (Hostile Notes)

- **Driver app and customer app are GetX heavy; business logic in controllers; UI is not cleanly separated.**
  - Driver: `driver-app-new/lib/Screens/homeScreen/controller/homecontroller.dart` (location + network + UI side effects)
  - Customer: `customer-app-new/lib/screens/passenger/controller/passengerController.dart` (timers + network + UI side effects)

- **React Admin uses jQuery DataTables in 2026** (yes, really).
  - `admin-panel-new/src/components/admin/OrderManagement.jsx:6` imports `jquery`.
  - `:96-109` uses `$(...).DataTable()` and binds `keyup` handlers.

This increases XSS and maintenance risk and breaks React state expectations.


## 5) Phase 4 Containerization / Ops Risks

### 5.1 React build-time env injection (config frozen at build)

- **CRITICAL: React config is baked at build time; changing API or file base URLs requires rebuild**
  - `admin-panel-new/Dockerfile:5-15` exports `REACT_APP_*` env values during `npm run build`.
  - `docker-compose.yml:1-8` passes build args to `admin-web`.

Operational implication: a runtime-only env change will not affect a previously built image.

### 5.2 Lockfile drift / dependency mismatch

- **CRITICAL: Docker build uses `npm ci` (lockfile authoritative)**
  - `admin-panel-new/Dockerfile:11-15`

- **GAP: `build_adamantium.ps1` forces `npm install` via a Node container**
  - `build_adamantium.ps1:1-5`

If `package-lock.json` is modified, it can silently change dependency graph. This is operationally risky if not reviewed.

### 5.3 “Smart Config” for images (prod local, dev override)

- **GAP: `IMAGE_BASE_URL` defaults to `/images/` (local); dev must explicitly opt into remote assets**
  - Driver: `driver-app-new/lib/core/config/app_config.dart:12-66`
  - Customer: `customer-app-new/lib/core/config/app_config.dart:1-25`

- **RISK: backend image paths may already include the `images/` prefix**
  - Mitigated by normalization in `resolveImageUrl()`.

- **GAP: committed assets are required for offline/prod**
  - Directories exist but may be empty:
    - Driver: `driver-app-new/web/images/.gitkeep`
    - Customer: `customer-app-new/web/images/.gitkeep`
    - Admin: `admin-panel-new/public/images/.gitkeep`

- **GAP: vehicle icon filenames are DB-driven; a one-time hydration step may be required**
  - Driver vehicle types endpoint used by the app:
    - `driver-app-new/lib/api/apiUrl.dart:18` (`ApiUrl.getVehicleList`)
  - Icon field name:
    - `driver-app-new/lib/Screens/profileScreen/model/getVehicles.dart:77-106` (`icon_url`)
  - Operational workaround: run a one-time hydration script (`hydrate_assets.ps1`) to discover a working vehicle-types endpoint and download referenced icons into the static `/images/` folders.

- **RISK: hydration requires external network access and may require authentication**
  - Driver API client uses `Authorization: Bearer <token>` for the vehicle list call:
    - `driver-app-new/lib/api/commonApiMethod.dart:186-203`
  - The script prompts for a bearer token (masked input). If the token is missing/expired, hydration will fail and the UI will show broken images.

If required image files are missing at runtime, UI will degrade (broken images) and Flutter web may fall back off CanvasKit features depending on how assets are referenced.

### 5.4 COOP/COEP requires all subresources to be COEP-compliant

- **PERFORMANCE / SECURITY TRADEOFF: COOP/COEP is enabled at nginx for Flutter web**
  - `driver-app-new/nginx-flutter.conf:19-24`

If any non-local resource is loaded (images/fonts/scripts) without appropriate CORP/CORS headers, the page can fail to load shared array buffer features and may break CanvasKit.

### 5.5 Monitoring sentinel is always-on polling

- **GAP: sentinel loops forever and polls all targets at a fixed interval**
  - `monitoring/sentinel.py:45-68`

This can create noisy logs and unnecessary load if interval is too low or targets are unstable.
