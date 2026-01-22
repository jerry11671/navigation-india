---
title: "004 — Human-in-the-Loop (HITL) Chatbot Design"
---

# 1. Overview

This document defines a **limited-scope, safety-first chatbot** for the Flutter apps:

- `customer-ui`
- `driver-ui`

The chatbot is intentionally constrained to a **white-list** of allowed intents and uses a **glass-ceiling** set of escalation triggers. When the system is outside its safe operating bounds, it must **stop responding as a bot** and immediately **handoff to a human** by creating an encrypted ticket in `support-service`.

# 2. Goals / Non-Goals

## 2.1 Goals

- Provide **fast answers** for a small set of **known-safe** topics.
- Enforce **mandatory human escalation** for:
  - unsafe/sensitive keywords
  - hostile sentiment indicators
  - low confidence / unknown intents
- Create a **SupportTicket** in `support-service` with enough context (chat history + trigger reason) for an admin to act.
- Ensure **no hardcoded URLs** and client calls use existing `AppConfig` + `Dio` (`navigate_core.ApiClient`).

## 2.2 Non-Goals

- No free-form “general AI assistant”.
- No medical / legal / financial advice.
- No refund promises, policy commitments, or operational guarantees.
- No client-side model inference.

# 3. System Components

- **Flutter Apps (customer/driver)**
  - Minimal chat UI.
  - Rule-based intent routing.
  - Escalation triggers.
  - Calls backend escalation endpoint.

- **Support Service (FastAPI)**
  - New endpoint: `POST /chat/escalate`.
  - Persists escalations as `SupportTicket`.
  - Encrypts payload using existing AES-GCM (`encrypt_text`).

- **Admin Panel**
  - Already polls support-service stats/tiles.
  - Sees escalation volume via:
    - `/support/stats/live`
    - `/tiles/live` (optional tiles filtering by `category`)

# 4. White-List (Allowed Intents)

Only the intents listed below may be answered directly.

## 4.1 Customer App Allowed Intents

- `TRACK_RIDE`
  - Example utterances:
    - “Where is my ride?”
    - “My driver is late”
- `ESTIMATE_FARE`
  - Example utterances:
    - “How much will it cost?”
    - “Estimate fare to the airport”
- `PAYMENT_METHOD`
  - Example utterances:
    - “Change payment method”
    - “Add a card”
- `FORGOT_ITEM`
  - Example utterances:
    - “I left my phone in the car”
    - “Forgot my bag”

## 4.2 Driver App Allowed Intents

- `EARNINGS_QUERY`
  - Example utterances:
    - “How much did I make today?”
    - “Show weekly earnings”
- `INCENTIVE_RULES`
  - Example utterances:
    - “How do incentives work?”
    - “What is the bonus requirement?”
- `DOC_UPLOAD_HELP`
  - Example utterances:
    - “I can’t upload my license”
    - “Document verification help”

## 4.3 Default (Not Allowed)

Any other user message falls through to `DEFAULT`.

- The bot must **not improvise**.
- The bot must **escalate** (handoff) if it cannot confidently map to an allowed intent.

# 5. Glass Ceiling (Escalation Logic)

Escalation triggers are evaluated **before** intent handling. If any trigger matches, the bot must stop and handoff.

## 5.1 Trigger A — Hostility / Sentiment

If the user message contains any of the exact keywords (case-insensitive):

- “Angry”
- “Useless”
- “Stupid”

Then:

- **STOP AI**
- Create a human escalation ticket.

## 5.2 Trigger B — Safety / Emergency

If the user message contains any of the exact keywords (case-insensitive):

- “Accident”
- “Emergency”
- “Harassment”

Then:

- **STOP AI**
- Create a human escalation ticket.
- Client UI should additionally surface an **SOS affordance** (implementation-specific).

## 5.3 Trigger C — Confusion / Low Confidence

If intent confidence is **< 0.75**, then:

- **STOP AI**
- Create a human escalation ticket.

### Confidence Definition (LLD)

For the initial implementation:

- If a message matches a white-listed intent via deterministic rules, set `confidence = 1.0`.
- Otherwise `confidence = 0.0`.

This keeps behavior conservative and prevents overreach.

# 6. Handoff Protocol (Architecture)

## 6.1 User-Facing Message

After handoff is initiated, the client shows:

> “I am connecting you to a Senior Support Agent. Please wait.”

## 6.2 Backend API

### Endpoint

- `POST /chat/escalate`

### Authentication

- Requires `Authorization: Bearer <JWT>`.
- Uses the support-service JWT verifier (`require_authenticated`).

### Request Body (Proposed)

```json
{
  "app": "customer" | "driver",
  "severity": "LOW" | "MEDIUM" | "HIGH" | "CRITICAL",
  "trigger": "sentiment" | "safety" | "low_confidence" | "default",
  "message": "string",
  "chat_history": [
    {"role": "user" | "bot", "content": "string", "ts": "ISO-8601"}
  ],
  "metadata": {
    "intent": "TRACK_RIDE",
    "confidence": 0.92
  }
}
```

### Behavior

- Persist a new `SupportTicket`:
  - `status = "OPEN"`
  - `severity = request.severity` (or promoted to `CRITICAL` for safety triggers)
  - `encrypted_description = encrypt_text(JSON.stringify(payload))`

### Response Body (Proposed)

```json
{
  "ticket_id": "uuid",
  "status": "OPEN",
  "severity": "HIGH",
  "message_to_user": "I am connecting you to a Senior Support Agent. Please wait."
}
```

## 6.3 Ticket Payload Convention (for Admin Panel Tiles)

To enable `/tiles/live` filtering, the encrypted JSON payload should include:

- `category: "chat_escalation"`
- `app: "customer" | "driver"`
- `trigger: ...`
- `intent: ...`

This allows support tiles like:

- `category=chat_escalation&severity=CRITICAL`
- `category=chat_escalation&app=driver&severity=HIGH`

# 7. Client UI + State Management (LLD)

- Add a minimal “Chat Support” entrypoint (button) in both apps.
- Manage chat state with `flutter_riverpod`.
- Networking uses `navigate_core.ApiClient` (Dio) which derives base URL from `AppConfig`.
- No streaming, no background polling, no local ML.

# 8. Verification (Test the Limit)

A lightweight script will validate:

- Safe intent (example: “Where is my ride?”) returns a bot answer (HTTP 200 from a future bot endpoint or local handling).
- Safety escalation (example: “The driver is threatening me.” / “Harassment”) creates a ticket via `POST /chat/escalate` (HTTP 201).

# 9. Open Questions

- Should unauthenticated users be able to escalate (e.g., “can’t login”)?
- Should safety triggers always force `severity=CRITICAL`?
- What admin workflow should close/triage chat escalations (status transitions)?
