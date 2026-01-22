# Customer UI Feature Matrix (Titanium V49)

Date: January 09, 2026

Version: V49

Status: Draft (Canonical list)

## 1) Purpose

This document is the canonical feature matrix for the **Customer UI** (Passenger app) in the Titanium monorepo.

It is intentionally written as a "product surface area" list so engineering, design, and QA can align on what exists (and what is planned) without reading code.

## 2) Feature Matrix (30)

### A) Identity & Account

1. **Phone/Email Login**
2. **OTP Verification**
3. **Session Persistence (JWT)**
4. **Profile Editing (Name/Photo/Email)**
5. **Saved Places (Home/Work/Favorites)**

### B) Booking & Trip Lifecycle

6. **Pickup/Drop Selection**
7. **Fare Estimate + ETA Preview**
8. **Ride Request / Dispatch**
9. **Live Trip Tracking (Map)**
10. **Driver Details Panel (Vehicle/Plate/Rating)**
11. **Trip Status Timeline (Requested → Assigned → Arrived → Started → Completed)**
12. **Cancel Ride (with reason codes)**
13. **Trip History**
14. **Trip Receipt / Invoice**

### C) Payments & Commerce

15. **Wallet (Stored Value)**
16. **Add Payment Method (Card/UPI placeholder)**
17. **Promo Codes / Coupons**
18. **Dynamic Pricing / Surge Disclosure**

### D) Safety & Trust

19. **Sentinel SOS**
20. **Share Trip / Live Link**
21. **Trusted Contacts**
22. **Driver Rating + Feedback**
23. **Report an Issue (Safety / Conduct / Vehicle)**

### E) Support & Operations

24. **In-App Support Tickets**
25. **Support Chat (async messaging placeholder)**
26. **Refund / Dispute Flow**

### F) Performance, UX, and Platform

27. **Neon Mode (Design System Theme)**
28. **Offline Awareness (No-Internet UI state)**
29. **Ghost Tracking (Live location continuity / state recovery)**
30. **Sovereign Map Abstraction (MapWidget; vendor-agnostic)**

## 3) Notes

- "Ghost Tracking" is defined as the app’s ability to recover and continue showing accurate trip context (location + trip state) after interruptions (app killed, network drops, background/foreground transitions).
- "Sovereign Map Abstraction" ensures we can swap map providers without rewriting the application UI surface.
