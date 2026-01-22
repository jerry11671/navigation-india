# Hyper-Speed Quickstart (Titanium Monorepo)

Date: January 09, 2026

Version: V49

Status: Ready

## 0) What this guide does

This is the fastest path to get the Titanium monorepo running locally:

- Link shared packages into the apps (Melos)
- Start the backend + admin panel stack (one command)
- Run Customer/Driver apps (dev) OR run web builds via Docker

## 1) Bootstrap (Critical first step)

From the repo root:

```powershell
melos bootstrap
```

If `melos` is not on PATH:

```powershell
dart run melos bootstrap
```

## 2) Start the backend + admin + support services (The Grid)

From the repo root:

```powershell
powershell -ExecutionPolicy Bypass -File .\launch_grid.ps1
```

What success looks like:

- Admin Panel: `http://localhost:3000`
- Driver Web: `http://localhost:3001`
- Customer Web: `http://localhost:3002`

Support Service verification:

- Health: `http://localhost:8020/health`
- Tiles live: `http://localhost:8020/tiles/live`

## 3) Run mobile (Dev mode, fastest)

### Option A: Customer UI (Flutter Web)

```bash
cd customer-ui
flutter run -d chrome \
  --dart-define=API_BASE_URL=http://localhost:8080/api/v1 \
  --dart-define=MAP_TILE_URL_TEMPLATE=https://tile.openstreetmap.org/{z}/{x}/{y}.png
```

### Option B: Driver UI (Flutter Web)

```bash
cd driver-ui
flutter run -d chrome \
  --dart-define=API_BASE_URL=http://localhost:8080/api/v1 \
  --dart-define=MAP_TILE_URL_TEMPLATE=https://tile.openstreetmap.org/{z}/{x}/{y}.png
```

Notes:

- `API_BASE_URL` is required by the shared core package (`navigate_core`).
- `MAP_TILE_URL_TEMPLATE` is required by the sovereign map abstraction (`navigate_ui`) unless you override the provider in-app.

## 4) Run web builds (Docker)

From the repo root:

```bash
docker compose up --build driver-web customer-web
```

## 5) Access Links (Localhost)

- Admin Panel: `http://localhost:3000`
- Driver Web: `http://localhost:3001`
- Customer Web: `http://localhost:3002`
- Support Service: `http://localhost:8020`

## 6) Docs Portal (Project Atlas)

If you are actively updating docs:

```bash
cd project-atlas
npm run refresh-docs
npm run dev
```

Then open:

- Project Atlas: `http://localhost:3005`

(If 3005 is taken, the dev server will fall back to 3006.)
