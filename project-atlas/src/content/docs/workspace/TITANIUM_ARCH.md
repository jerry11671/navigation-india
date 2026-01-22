# Titanium Monorepo Architecture ("Titanium")

Date: January 09, 2026

Version: V49

Status: Implemented

## 1) Executive Summary

"Titanium" is the monorepo architecture that powers both mobile apps (Customer + Driver) from a shared core.

The strategy is simple:

- **`navigate_core` (Maps_core) = The Brain**
  - Networking, auth, persistence, configuration.
- **`navigate_ui` (Maps_ui) = The Face**
  - Theme system, atomic widgets, and the "Sovereign Map" abstraction.

This keeps UI development fast (lego-style assembly) while preserving long-term maintainability (single source of truth for auth/network/storage).

## 2) Shared Packages

### A) Maps_core (`packages/navigate_core`) — The Brain

`navigate_core` is the shared platform layer used by both apps.

#### AppConfig (compile-time configuration)

- **Purpose**: Centralize environment + secrets access.
- **Inputs**: `--dart-define` compile-time variables.
- **Key env vars**:
  - `API_BASE_URL` (required)
  - `MAPS_API_KEY` (preferred) / `MAP_API_KEY` (legacy fallback)

**Why this matters:**

- No URLs or secrets are hardcoded.
- Builds can target dev/stage/prod without changing code.

#### ApiClient (Dio + Interceptors)

- **Technology**: Dio.
- **Purpose**: Every HTTP call goes through one hardened client.
- **Interceptor chain (high level)**:
  - **Auth**: Reads the stored JWT and injects `Authorization: Bearer <token>`.
  - **Connectivity**: Detects offline conditions early and fails fast with a typed exception.
  - **Retry**: Retries transient errors (timeouts / 5xx / throttling) for eligible requests.
  - **Dev logging**: Helpful request/response visibility during local development.

This provides consistent behavior across Customer + Driver, while keeping the apps thin.

#### StorageService (Hive)

- **Technology**: Hive.
- **Purpose**: A minimal, testable persistence layer.
- **Primary use case**: JWT token persistence (and future lightweight caches).

The storage layer is implemented behind an interface so tests can use in-memory storage without touching disk.

#### AuthRepository (contract + controller)

- **Purpose**: Clean architecture boundary for authentication.
- **Surface area**:
  - `login(email, password)`
  - `logout()`
  - `authStatusStream` for reactive UI flows

The implementation restores an existing token on startup (if present) and emits a stable auth state for routing.

### B) Maps_ui (`packages/navigate_ui`) — The Face

`navigate_ui` is the shared design system and map abstraction.

#### AppTheme (Neon Theme Engine)

- **Variants**:
  - **Driver**: Electric Teal accent
  - **Customer**: Aurora Violet accent
- **Default mode**: Dark Mode
  - Background: Deep Void Black `#050505`
  - High-contrast text
- **Typography**:
  - Body: Inter
  - Numbers/codes: JetBrains Mono

A Riverpod `themeProvider` exposes theme mode switching (Dark/Light/System) and palette switching (Driver/Customer).

#### Atomic Widgets

- **GlassCard**: Blur + low-opacity border for the glassmorphism base layer.
- **NeonInput**: Text input with a neon glow focus state.
- **PrimaryButton**: Full-width button with hover/press glow behavior.

These widgets ensure both apps feel like they belong to the same universe.

#### Sovereign Map Abstraction

- **Primary widget**: `MapWidget(...)`
- **Implementation**: `flutter_map`
- **Tile provider**: configurable via `MAP_TILE_URL_TEMPLATE` (`--dart-define`)

The app code should depend on `MapWidget`, not the underlying map vendor widget tree.

**Default recommendation (dev):** OpenStreetMap tiles

- `https://tile.openstreetmap.org/{z}/{x}/{y}.png`

Because the tile template is injected, the fleet can later adopt dark-mode tiles or a paid tile provider without rewriting the app.

## 3) Monorepo Strategy (Melos)

### Why Melos

We use Melos to treat the repo as one product with multiple apps and shared packages.

Benefits:

- **Local linking**: `navigate_core` and `navigate_ui` are linked into `customer-ui` and `driver-ui` during development.
- **Consistency**: one version of core networking/auth/storage for the entire ecosystem.
- **Velocity**: ship design updates to both apps without copy/paste.

### What `melos bootstrap` does

At a high level:

- Reads `melos.yaml` workspace definition
- Resolves and links local packages
- Generates per-package overrides so apps can import:

- `package:navigate_core/navigate_core.dart`
- `package:navigate_ui/navigate_ui.dart`

## 4) Practical Rules (Titanium Guardrails)

- **No hardcoded URLs** (always go through compile-time configuration).
- **Shared network/auth lives in `navigate_core`**, not duplicated in app code.
- **Shared UI primitives live in `navigate_ui`**, not duplicated in app code.
- **App layers remain thin**: routing + screens + app-specific orchestration.
