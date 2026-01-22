# Navigate India - Freelancer Development Milestone Plan

**Contract Duration:** Jan 23 – Feb 9, 2026 (18 Days)  
**Total Budget:** $650  
**Current Development Stage:** Pre-Production (Alpha Testing)  
**Target:** Production Launch on Google Play Store & Apple App Store  
**Classification:** CONFIDENTIAL - Internal Use Only

---

## 📋 UPWORK POSTING - CONCISE MILESTONES

**Project Title:** Flutter Mobile App - Payment Integration & Store Submission

**Budget:** $650 USD (Fixed Price)  
**Timeline:** 18 days (Jan 23 - Feb 9, 2026)  
**Meeting Schedule:** Every 2 days (30-60 min)

### **Milestone 1: Environment Setup & Crash Fixes** | $150 | 4 Days
Setup Flutter environment, build working APK/IPA for physical devices. Fix all critical crashes preventing app launch and login. Stabilize authentication (OTP flow) and navigation across all screens. Remove unstable AI-generated UI components. Deliverables: Working APK, screen recording walkthrough, bug fix report, Antigravity usage log.

### **Milestone 2: Integrations & Business Logic** | $200 | 5 Days
Integrate Razorpay/UPI payment gateway (production keys), API Setu (DigiLocker/Vahan verification), MSG91 (SMS OTP). Implement end-to-end user journeys (driver onboarding, customer booking, ride acceptance). Handle 10+ backend API edge cases (timeouts, errors, network loss). Fix all Store permissions compliance. Deliverables: ₹1 payment proof, journey videos, edge case report.

### **Milestone 3: Store Submission** | $100 | 4 Days
Generate signed production builds (AAB for Android, IPA for iOS). Create all Store listing assets (screenshots, descriptions, icons). Upload to Google Play Console and Apple App Store. Handle immediate metadata rejections within 4 hours. Deliverables: "In Review" screenshots from both stores, AAB/IPA files, store listing URLs.

### **Milestone 4: DevOps & Security** | $125 | 5 Days
Setup CI/CD pipeline (GitHub Actions for automated builds). Implement security hardening (Cloudflare WAF, ProGuard obfuscation, secrets management). Fix all medium/low priority bugs. Handle any Store review rejections within 8 hours. Deliverables: Passing CI pipeline, security audit report, bug fix videos, resubmission proof if applicable.

### **Milestone 5: Production Support** | $75 | 7 Days (Post-Launch)
Monitor live app via Firebase Crashlytics. Fix any critical bugs affecting >1% users within 24 hours. Provide complete technical documentation (5 docs: Deployment, API Reference, Database Schema, Secrets Management, Troubleshooting). Full code and access handover. Deliverables: 7-day crash report, 5 technical docs, access transfer confirmations.

**Requirements:**
- Flutter 3.19+ expertise (Dart, Riverpod, GoRouter)
- Experience with Razorpay, DigiLocker/API Setu, MSG91
- Google Play & Apple App Store submission experience
- Strong security practices (NO hardcoded secrets, proper encryption)
- Daily progress reports (6 PM IST)
- **Antigravity Tool:** Allowed for UI/syntax only, NEVER for business logic/secrets
- Sign NDA with AI usage restrictions

---

## 🛠️ INTERNAL SPECIFICATIONS - DEVELOPMENT TOOLS & ENVIRONMENT

### **Antigravity Tool Usage**

The freelancer will use **Antigravity** (AI-powered coding assistant) for rapid development and testing. This section defines acceptable usage boundaries to maintain security and code quality.

**✅ ALLOWED Use Cases for Antigravity:**
- **Generic Code Generation**: Boilerplate UI components, widgets, utilities (NO business logic)
- **Syntax Assistance**: Dart/Flutter syntax help, formatting, linting fixes
- **Debugging Help**: Stack trace analysis (ONLY after removing sensitive data)
- **Testing**: Generate unit test templates, mock data structures
- **Documentation**: Generate comments for public methods (NO internal architecture details)
- **Refactoring**: Code optimization suggestions for performance (after security review)

**❌ PROHIBITED Use Cases for Antigravity:**
```
NEVER feed the following into Antigravity or any AI tool:
1. API Keys, Secrets, Tokens (Razorpay, MSG91, DigiLocker, Firebase)
2. Database connection strings, credentials
3. User PII data (phone numbers, Aadhaar, payment info)
4. Backend API endpoints with authentication details
5. Business logic containing pricing algorithms, commission calculations
6. Internal architecture diagrams, microservice communication patterns
7. Security implementations (encryption, hashing, JWT validation)
8. Compliance-related code (RBI wallet limits, KYC verification)
9. Production environment variables or .env files
10. Any code snippet containing "Navigate", "Razorpay", "MSG91", "API Setu" with credentials
```

**⚠️ SECURITY PROTOCOL for Antigravity:**

Before using Antigravity for ANY code snippet:
1. **Sanitize**: Remove all secrets, replace with placeholders (`YOUR_API_KEY`, `PLACEHOLDER_SECRET`)
2. **Anonymize**: Replace company-specific names with generic terms (`MyApp`, `PaymentService`)
3. **Redact**: Remove all PII data, replace with fake data (`+91-99999-00000`, `XXXX-XXXX-1234`)
4. **Review**: After Antigravity generates code, manually audit for security issues
5. **Test**: Verify generated code works with actual (non-placeholder) credentials in local environment ONLY

**Example - Safe Antigravity Usage:**
```dart
// ✅ SAFE - Generic widget, no secrets
// Prompt: "Create a Flutter button widget with loading state"

class LoadingButton extends StatelessWidget {
  final String label;
  final bool isLoading;
  final VoidCallback onPressed;
  
  const LoadingButton({
    required this.label,
    required this.isLoading,
    required this.onPressed,
  });

  @override
  Widget build(BuildContext context) {
    return ElevatedButton(
      onPressed: isLoading ? null : onPressed,
      child: isLoading ? CircularProgressIndicator() : Text(label),
    );
  }
}
```

**Example - UNSAFE Antigravity Usage:**
```dart
// ❌ UNSAFE - Contains actual API key
// DO NOT ASK ANTIGRAVITY: "Fix this payment integration code"

final razorpay = Razorpay();
razorpay.init(
  key: "rzp_live_AbCdEf12345XyZ",  // LEAKED SECRET!
  secret: "your_secret_here"
);
```

**Audit Trail:**
- Freelancer must maintain a log of ALL Antigravity prompts used (save in `antigravity_usage_log.md`)
- Format: `[Date] [File] [Prompt Summary] [Generated: Yes/No] [Reviewed: Yes/No]`
- Example: `[Jan 24] [payment_screen.dart] [Button loading state] [Generated: Yes] [Reviewed: Yes]`
- Client reserves right to audit this log at any milestone review

---

## 📅 MEETING SCHEDULE

**Frequency:** Every 2 days (Day 1, 3, 5, 7, 9, 11, 13, 15, 17)  
**Duration:** 30 minutes (scheduled), may extend up to 60 minutes if needed  
**Format:** Video call (Google Meet/Zoom)  
**Time:** 6:00 PM IST (flexible based on availability)

**Meeting Dates:**
- **Day 1 (Jan 23)**: Project kickoff, M1 clarifications, Antigravity usage training
- **Day 3 (Jan 25)**: M1 progress check, blocker review, code quality audit
- **Day 5 (Jan 27)**: M1 completion + M2 kickoff, Antigravity log review
- **Day 7 (Jan 29)**: M2 payment integration review, security checklist
- **Day 9 (Jan 31)**: M2 completion + M3 submission prep
- **Day 11 (Feb 2)**: M3 store listing review, screenshot approval
- **Day 13 (Feb 4)**: M3 completion + M4 security audit
- **Day 15 (Feb 6)**: M4 CI/CD review, rejection handling (if applicable)
- **Day 17 (Feb 8)**: M5 monitoring status, final handover prep

**Agenda Template:**
1. **Progress Update** (10 min): Completed tasks, Antigravity-generated code review
2. **Demo** (10 min): Screen share of working features
3. **Blockers** (5 min): Issues needing client input/approval
4. **Next Steps** (5 min): Tasks for next 2 days
5. **Q&A** (Optional): Extended discussion if needed

**Required from Freelancer (2 hours before meeting):**
- [ ] Screen recording of current state
- [ ] List of completed tasks (GitHub commit hashes)
- [ ] Antigravity usage log (updated)
- [ ] List of blockers/questions
- [ ] Updated timeline if delays expected

---

## 🎯 PROJECT OVERVIEW

**Current State:**
- ✅ Backend microservices 80% complete (identity, fleet, negotiator, support, communications)
- ✅ Flutter apps scaffold complete (driver-ui, customer-ui)
- ⚠️ **BLOCKERS**: Payment integration incomplete, API verification unstable, Store compliance issues
- ⚠️ **SECURITY GAPS**: Hardcoded secrets, no ProGuard obfuscation, AI-generated code not audited
- ❌ **NOT PRODUCTION READY**: Crashes on specific flows, permissions incorrect, no CI/CD

**End Goal:**
- Live apps on Google Play Store (Production) and Apple App Store (Public)
- Zero crashes on critical user journeys (Login, Booking, Payment, Verification)
- All secrets secured, no AI code leaks, compliance-ready
- 99.9% uptime for 7 days post-launch

---

## 🚨 CRITICAL SECURITY & COMPLIANCE RULES

### **RULE #1: ZERO AI/LLM ACCESS TO INTERNAL DATA**

**STRICTLY PROHIBITED:**
- ❌ **NO** uploading code containing API keys, secrets, or credentials to any AI service (ChatGPT, Claude, Copilot, Antigravity, etc.)
- ❌ **NO** pasting logs containing user data (phone numbers, Aadhaar, payment info) into AI tools
- ❌ **NO** using AI code generation for security-critical modules (auth, payments, encryption)
- ❌ **NO** storing sensitive data in AI chat history or sharing session links
- ❌ **NO** using Antigravity with production .env files or real credentials

**ENFORCEMENT:**
- Freelancer must sign NDA with specific AI usage restrictions (Appendix A)
- Random code audits for AI-generated patterns (e.g., ChatGPT comments, Copilot suggestions, Antigravity signatures)
- **Antigravity usage log** must be submitted at every milestone
- Immediate contract termination + legal action if internal data found in AI tool logs

**Verification Process:**
- Client will run automated scan for AI signatures: `// Generated by`, `// AI:`, `// Antigravity`
- Client will check for hardcoded secrets: `grep -r "rzp_live\|MSG91\|AADHAAR" .`
- Client will review Antigravity usage log for prohibited prompts

---

### **RULE #2: DATA PROTECTION & SECRETS MANAGEMENT**

**Secrets to NEVER Commit to Git:**
```bash
# CRITICAL - Must be in .gitignore and .env only
RAZORPAY_KEY_ID=
RAZORPAY_KEY_SECRET=
MSG91_AUTHKEY=
DIGILOCKER_CLIENT_ID=
DIGILOCKER_CLIENT_SECRET=
API_SETU_CLIENT_ID=
API_SETU_CLIENT_SECRET=
FIREBASE_SERVER_KEY=
NAVIGATE_JWT_SECRET=
POSTGRES_PASSWORD=
REDIS_PASSWORD=
```

**Secret Management Requirements:**
- All secrets in `.env` files (NEVER in code)
- Use `flutter_dotenv` for Flutter apps
- Backend: Python `python-dotenv` + environment variables
- Production: AWS Secrets Manager or HashiCorp Vault
- Test keys ONLY in test environments
- **NEVER paste .env contents into Antigravity**

**PII Data Handling:**
- Customer Aadhaar: Last 4 digits only in UI, full number encrypted at rest (AES-256)
- Phone numbers: Masked in logs (`+91-XXXXX-43210`)
- Payment card details: NEVER stored (Razorpay tokenization only)
- DigiLocker tokens: Stored encrypted, 24-hour TTL

---

### **RULE #3: COMPLIANCE REQUIREMENTS**

**Google Play Store:**
- Data Safety Declaration: Complete all 7 sections (data collected, sharing, security, deletion)
- Target API Level: Android 13 (SDK 33) minimum
- Permissions Justification: Every permission must have clear in-app explanation
- Content Rating: PEGI 3 (Transport category)

**Apple App Store:**
- Info.plist: All `NSUsage*Description` strings must be present and clear
- Privacy Nutrition Label: Accurate declaration of data usage
- Minimum iOS Version: 14.0
- App Review Guidelines 4.0 (Design), 5.0 (Legal) compliance

**Indian Regulations:**
- IT Act 2000: Reasonable security practices (ISO 27001 alignment)
- Motor Vehicles Act 1988: State-specific fare caps enforced
- RBI PPI License: Wallet balance limits (₹10,000/user until license)
- Data Protection Bill 2023: User consent, data portability, right to deletion

---

## 📅 MILESTONE BREAKDOWN (Detailed)

---

## **MILESTONE 1: Environment Setup & Critical Path Fixes**

**Duration:** Jan 23 – Jan 26 (4 Days)  
**Payment:** $150 (23% of total)  
**Intensity:** 🔥🔥🔥 HIGH  
**Meetings:** Day 1 (Kickoff), Day 3 (Progress Check), Day 5 (Completion Review)

### **Objectives**
1. Build working `.apk` (Android) and `.ipa` (iOS) that install on physical devices
2. Fix ALL Blocker/Critical crashes preventing app launch or login
3. Stabilize Authentication and Navigation flows
4. Remove unstable AI-generated UI components
5. **Setup Antigravity environment with security constraints**

### **Deliverables**

#### **1.1 Environment Setup**
- [ ] **Flutter SDK**: Version 3.19+ installed, `flutter doctor` passes with 0 errors
- [ ] **Android Studio**: Gradle sync successful, no dependency conflicts
- [ ] **Xcode**: CocoaPods installed, iOS build successful on Simulator
- [ ] **Physical Devices**: Test on at least 2 Android devices (OS 8.0+, 13.0+) and 1 iPhone (iOS 14.0+)
- [ ] **Antigravity Setup**: Install and configure with security settings (prompt sanitization enabled)
- [ ] **Antigravity Log**: Create `antigravity_usage_log.md` in project root

#### **1.2 Build Verification**
- [ ] **driver-ui**: `flutter build apk --release` succeeds (output: `app-release.apk`)
- [ ] **customer-ui**: `flutter build apk --release` succeeds
- [ ] **iOS Build**: `flutter build ios --release` succeeds (requires Mac with Xcode)
- [ ] **APK Size**: < 50MB (compression + asset optimization)
- [ ] **Install Test**: APK installs via `adb install` without errors

#### **1.3 Crash Fixes (BLOCKERS)**
**Must Fix (Zero Tolerance):**
- [ ] **Crash on Launch**: App opens to home screen without white screen/freeze
- [ ] **Auth Crash**: Login with phone number → OTP screen → No crash
- [ ] **Navigation Crash**: Tap all bottom nav items → No crash
- [ ] **Back Button Crash**: Android back button works on all screens
- [ ] **Permission Crash**: Location/Camera permission denial doesn't crash app

**Audit Process:**
1. Run app on physical device
2. Enable Flutter DevTools + Crashlytics
3. Reproduce each crash scenario
4. Fix root cause (NOT band-aid try-catch)
5. **If using Antigravity for fix**: Sanitize stack trace before pasting
6. Verify fix with 10 consecutive successful runs

#### **1.4 Authentication Hardening**
- [ ] **OTP Flow**: Phone → OTP (6 digits) → Verification → Dashboard (100% success rate)
- [ ] **Error Handling**: Invalid OTP shows user-friendly message (NOT generic "Error 500")
- [ ] **Session Management**: Login persists across app restarts (SharedPreferences/Keychain)
- [ ] **Logout**: Clears session, returns to login screen
- [ ] **Single Device Login**: Device switch triggers OTP confirmation (security requirement)

**⚠️ Antigravity Note:** Auth logic is SECURITY-CRITICAL. Use Antigravity ONLY for UI components (OTP input boxes, phone formatter). NEVER paste JWT validation or session management code into Antigravity.

#### **1.5 Navigation Stability**
**All Screens Must Load Without Errors:**

**Driver UI (driver-ui):**
- [ ] `/dashboard` - Dashboard with stats
- [ ] `/profile` - Profile screen
- [ ] `/profile/vehicle-information` - Vehicle list
- [ ] `/profile/vehicle-registration` - Vehicle registration form
- [ ] `/active-ride/:rideId` - Active ride with map
- [ ] `/rides/upcoming-detail` - Upcoming ride detail
- [ ] `/rides/completed-detail` - Completed ride detail
- [ ] `/support/chat` - Support chat

**Customer UI (customer-ui):**
- [ ] `/home` - Home screen with booking
- [ ] `/auction/:id` - Live auction screen
- [ ] `/profile` - Customer profile
- [ ] `/rides` - Ride history
- [ ] `/wallet` - Wallet screen
- [ ] `/support` - Support chat

**✅ Antigravity Allowed:** Use for navigation logic, route guards, screen scaffolding (NO authentication checks)

#### **1.6 AI Code Refactoring**
**Identify & Replace Unstable AI-Generated Components:**
- [ ] **Audit**: Search codebase for AI comments (`// Generated by ChatGPT`, `// Copilot suggestion`, `// Antigravity`)
- [ ] **Performance**: Profile UI frames (must maintain 60fps, target 120fps on high-end devices)
- [ ] **Lag Sources**: Remove unnecessary `setState()` calls, optimize ListView builders
- [ ] **Memory Leaks**: Fix un-disposed controllers, listeners, timers
- [ ] **Rebuild**: Rewrite any widget causing jank or crashes (using Navigate UI design system)

**✅ Antigravity Allowed:** Use for performance optimization suggestions (after manual code review)

### **Acceptance Criteria (M1)**
✅ App installs on 3+ physical devices (2 Android, 1 iOS) without errors  
✅ Login → Dashboard flow works 10/10 times  
✅ Navigate to ALL screens without crash  
✅ No Blocker/Critical issues remaining in bug tracker  
✅ Code passes `flutter analyze` with 0 errors (warnings acceptable)  
✅ Freelancer provides screen recording of full app walkthrough  
✅ **Antigravity usage log submitted** (all entries reviewed and approved)

### **Payment Trigger**
- Invoice submitted with:
  - APK file (signed debug)
  - Screen recording (5-10 min walkthrough)
  - Bug fix report (issues closed in tracker)
  - **Antigravity usage log** (`antigravity_usage_log.md`)
  - Code commit hash

---

## **MILESTONE 2: The "Heavy Lift" – Integrations & Business Logic**

**Duration:** Jan 27 – Jan 31 (5 Days)  
**Payment:** $200 (31% of total)  
**Intensity:** 🔥🔥🔥🔥 EXTREME  
**Meetings:** Day 7 (Progress Check), Day 9 (Completion Review)

### **Objectives**
1. Complete Razorpay/UPI payment integration (Production keys)
2. Integrate API Setu (DigiLocker, Vahan verification)
3. Integrate MSG91 (SMS OTP)
4. Ensure "Happy Path" user journeys work end-to-end
5. Fix ALL permissions for Store compliance

### **⚠️ ANTIGRAVITY RESTRICTIONS FOR M2**
**Payment integration is EXTREMELY sensitive. The following are STRICTLY PROHIBITED:**
- ❌ NO Razorpay code in Antigravity (webhooks, signature verification, order creation)
- ❌ NO DigiLocker OAuth tokens or API endpoints
- ❌ NO MSG91 auth keys or phone numbers
- ❌ NO wallet balance calculation logic
- ✅ ALLOWED: UI components for payment screens, loading states, success/error messages (generic only)

### **Deliverables**

#### **2.1 Razorpay/UPI Integration (CRITICAL)**
**Backend (Maps-backend/agents/treasurer):**
- [ ] **Razorpay Setup**: Production Key ID + Secret configured in `.env` (NEVER in code)
- [ ] **Webhook**: `/razorpay/webhook` endpoint handles `payment.captured` event
- [ ] **Order Creation**: `POST /v1/wallet/load` creates Razorpay order with amount/currency
- [ ] **Verification**: Signature verification using `hmac_sha256(order_id|payment_id, secret)`
- [ ] **Wallet Credit**: On success, credits user wallet in PostgreSQL + Redis cache

**Flutter (driver-ui, customer-ui):**
- [ ] **Razorpay Package**: `razorpay_flutter: ^1.3.5` integrated
- [ ] **Payment Sheet**: Displays Razorpay checkout with UPI/Card/Net Banking options
- [ ] **Success Handling**: On `onPaymentSuccess`, calls backend to verify + update UI
- [ ] **Failure Handling**: On `onPaymentError`, shows retry option (NOT silent failure)
- [ ] **₹1 Test**: Freelancer completes a ₹1 transaction end-to-end (PROOF: Screenshot of Razorpay dashboard)

**Security Requirements:**
- [ ] **Never store card details** - Razorpay handles PCI compliance
- [ ] **TLS 1.3**: All API calls over HTTPS
- [ ] **Webhook Auth**: Verify `X-Razorpay-Signature` header (reject if missing/invalid)
- [ ] **NO Antigravity**: Payment logic coded manually, peer-reviewed before commit

#### **2.2 API Setu Integration (DigiLocker + Vahan)**
**Package Location**: `packages/api_setu_service/lib/src/api_setu_service.dart`

**DigiLocker OAuth Flow:**
- [ ] **OAuth2**: Implement authorization code flow (redirect to DigiLocker)
- [ ] **Consent Screen**: User authorizes document access (RC, DL, FITNESS)
- [ ] **Token Exchange**: Exchange auth code for access token
- [ ] **Document Fetch**: `GET /api/digilocker/fetch-rc` returns vehicle registration certificate
- [ ] **Metadata Extraction**: Parse RC for registration number, owner name, expiry date
- [ ] **Storage**: Store encrypted in PostgreSQL (fleet-service), DO NOT log sensitive data

**Vahan Verification:**
- [ ] **RC Verification**: `POST /api/vahan/verify-rc` with vehicle number → returns owner details
- [ ] **Mismatch Handling**: If DigiLocker name ≠ Vahan name → flag for manual review
- [ ] **Expiry Check**: Reject if fitness certificate expired

**Acceptance Test:**
- [ ] Driver enters vehicle number → System fetches RC from DigiLocker → Displays owner name (PROOF: Screenshot)

**✅ Antigravity Allowed:** UI for document upload screens, file picker, progress indicators (NO OAuth logic)

#### **2.3 MSG91 Integration (SMS OTP)**
**Backend (communications-service):**
- [ ] **MSG91 Config**: `MSG91_AUTHKEY` in `.env`
- [ ] **Send OTP**: `POST /v1/otp/send` → Calls MSG91 API → Returns OTP ID
- [ ] **Verify OTP**: `POST /v1/otp/verify` → Validates against MSG91
- [ ] **Rate Limiting**: Max 3 OTPs per phone number per 10 minutes (prevent abuse)
- [ ] **Webhook**: `POST /webhooks/msg91/status` receives delivery status

**Flutter:**
- [ ] **Phone Input**: Format `+91-XXXXX-XXXXX` with automatic hyphenation
- [ ] **OTP Screen**: 6-digit input boxes with auto-focus
- [ ] **Resend OTP**: Cooldown timer (60 seconds)

**Acceptance Test:**
- [ ] Enter phone → Receive SMS within 5 seconds → Enter OTP → Login successful (PROOF: SMS screenshot)

**✅ Antigravity Allowed:** Phone formatter, OTP input UI, timer widget (NO API calls or validation logic)

#### **2.4 Happy Path User Journeys**

**Journey 1: Driver Onboarding (30 Minutes)**
1. Download app → Open
2. Enter phone number → Receive OTP → Verify
3. Complete profile (name, photo, address)
4. Add vehicle → Enter RC number → DigiLocker fetches details → Auto-fill form
5. Upload DL, Insurance → API Setu verifies
6. Submit for approval → Gold Premium application created
7. (Background: Auto-approval in 24 hours)

**Journey 2: Customer Booking a Ride**
1. Open app → Login (if needed)
2. Enter pickup + drop location (Google Maps autocomplete)
3. Select vehicle type (Auto, Cab, Bike)
4. Tap "Request Ride" → Auction created
5. See live bids from nearby drivers (WebSocket updates)
6. Accept lowest bid → Driver matched
7. Track driver approaching on map
8. Ride starts → Real-time tracking
9. Ride ends → Fare breakdown shown
10. Payment: Wallet balance deducted OR UPI payment sheet
11. Rate driver (1-5 stars) → Ride complete

**Journey 3: Driver Accepting a Ride**
1. App open → Online toggle ON
2. Receive ride request notification
3. See pickup location + estimated fare
4. Place bid (auto-suggest or manual)
5. Bid accepted → Navigate to pickup
6. Arrive → Tap "Start Ride"
7. Navigate to drop location
8. Arrive → Tap "End Ride"
9. Fare calculated → Driver earnings shown
10. Customer pays → Wallet credited instantly

**Validation:**
- [ ] Freelancer records video of ALL 3 journeys (15-20 min total)
- [ ] Zero crashes, zero API errors, zero UI glitches
- [ ] All data persists correctly in database

**✅ Antigravity Allowed:** UI polish, animations, transitions (NOT business logic for bidding/fare calculation)

#### **2.5 Backend API Edge Cases**

**Must Handle (100% Coverage):**
- [ ] **Timeout**: API call > 30 seconds → Show "Slow connection" message + retry
- [ ] **500 Error**: Backend crash → Show "Service unavailable, try again" (NOT raw error)
- [ ] **401 Unauthorized**: Session expired → Auto-logout + redirect to login
- [ ] **422 Validation Error**: Missing fields → Highlight specific input box in red
- [ ] **Duplicate Request**: User taps "Submit" 5 times → Debounce, only 1 API call
- [ ] **Network Loss**: Offline → Show banner "No internet connection" + queue request for retry
- [ ] **Payment Failure**: Razorpay timeout → Refund initiation + user notification
- [ ] **Concurrent Booking**: Customer books 2 rides simultaneously → Second ride queued
- [ ] **Driver Unavailable**: Accepted ride but driver app crashes → Auto-cancel after 5 min + refund
- [ ] **GPS Drift**: Driver location jumps 10km → Ignore outlier, use Kalman filter

**Error Logging:**
- [ ] All API errors logged to Sentry/Firebase Crashlytics (NOT console.log)
- [ ] Include user_id, request_id, timestamp, stack trace
- [ ] DO NOT log sensitive data (passwords, OTPs, Aadhaar numbers)

**✅ Antigravity Allowed:** Error message UI templates, retry logic patterns (after sanitizing actual errors)

#### **2.6 Permissions & Store Compliance**

**Android (`android/app/src/main/AndroidManifest.xml`):**
```xml
<!-- REQUIRED: Must have clear justification -->
<uses-permission android:name="android.permission.INTERNET"/>
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION"/>
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION"/>
<uses-permission android:name="android.permission.CAMERA"/>
<uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE"/>
<uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE"/>
<uses-permission android:name="android.permission.ACCESS_BACKGROUND_LOCATION"/>
```

**iOS (`ios/Runner/Info.plist`):**
```xml
<key>NSLocationWhenInUseUsageDescription</key>
<string>Navigate needs your location to show nearby drivers and provide accurate ride tracking.</string>

<key>NSLocationAlwaysUsageDescription</key>
<string>Navigate Driver app requires background location to track active rides and ensure passenger safety.</string>

<key>NSCameraUsageDescription</key>
<string>Camera access is required to upload your profile photo and vehicle documents.</string>

<key>NSPhotoLibraryUsageDescription</key>
<string>Photo library access is needed to select profile pictures and upload documents.</string>
```

**Permission Request Flow:**
- [ ] **Just-in-Time**: Request permission ONLY when feature is used
- [ ] **Explanation**: Show popup explaining WHY before requesting
- [ ] **Graceful Denial**: If user denies → Disable feature but don't crash app
- [ ] **Settings Deeplink**: If denied, show "Enable in Settings" button

**✅ Antigravity Allowed:** Permission request UI flow, explanation dialogs (NOT permission logic itself)

### **Acceptance Criteria (M2)**
✅ ₹1 Razorpay transaction completes successfully (screenshot proof)  
✅ SMS OTP received within 5 seconds (screenshot proof)  
✅ DigiLocker RC fetched and displayed (screenshot proof)  
✅ All 3 Happy Path journeys recorded on video (zero errors)  
✅ 10 edge cases tested and handled gracefully  
✅ Permissions work on Android 8.0, 13.0, and iOS 14.0  
✅ Code passes security audit (no hardcoded secrets)  
✅ **Antigravity usage log updated** (payment/integration code manually written, UI code reviewed)

### **Payment Trigger**
- Invoice submitted with:
  - Razorpay transaction screenshot
  - SMS OTP screenshot
  - DigiLocker verification screenshot
  - 15-min journey walkthrough video
  - Edge case test report
  - **Updated Antigravity usage log**
  - Code commit hash

---

## **MILESTONE 3: Store Submission (The Deadline)**

**Duration:** Feb 1 – Feb 4 (4 Days)  
**Payment:** $100 (15% of total)  
**Intensity:** 🔥🔥🔥 HIGH  
**Meetings:** Day 11 (Store Listing Review), Day 13 (Completion Review)

### **Objectives**
1. Generate signed production bundles (AAB for Android, Archive for iOS)
2. Create all Store listing assets (screenshots, descriptions, icons)
3. Upload to Google Play Console and Apple App Store
4. Handle immediate metadata rejection errors

### **✅ Antigravity Allowed for M3:**
- Generate store description variations (client approval required before use)
- Create release notes templates
- Format metadata text (NO actual content generation without approval)

### **Deliverables**

#### **3.1 Production Build (Android)**
- [ ] **Keystore**: Generate release keystore (`android/app/release-keystore.jks`)
- [ ] **Signing Config**: Update `android/app/build.gradle`
- [ ] **Build AAB**: `flutter build appbundle --release`
- [ ] **Output**: `app-release.aab` (< 50MB)
- [ ] **ProGuard**: Enable obfuscation (`minifyEnabled true`)
- [ ] **Version**: `versionCode 1`, `versionName "1.0.0"`

#### **3.2 Production Build (iOS)**
- [ ] **Provisioning Profile**: Create Distribution profile
- [ ] **Signing**: Configure Xcode with Team + Certificate
- [ ] **Archive**: `flutter build ipa --release`
- [ ] **Upload**: Xcode Organizer → "Distribute App"
- [ ] **Version**: `CFBundleVersion 1.0.0`

#### **3.3 Google Play Store Listing**

**App Details:**
- **App Name**: Navigate India - Ride Booking
- **Short Description**: "Book rides at your price. Fair, fast, and transparent."
- **Full Description**: (4000 chars - client-approved text)

**Screenshots (8 Required):**
- [ ] Home Screen
- [ ] Live Auction Screen
- [ ] Ride Tracking
- [ ] Payment Screen
- [ ] Driver Profile
- [ ] Wallet Screen
- [ ] Support Chat
- [ ] Profile Screen

**Graphic Assets:**
- [ ] App Icon: 512x512px PNG
- [ ] Feature Graphic: 1024x500px

**Data Safety Section:**
- [ ] Data Collected: Location, Personal info, Financial info
- [ ] Data Sharing: Razorpay only, NOT sold
- [ ] Security: TLS 1.3, deletable by user
- [ ] Deletion: In-app support or email

#### **3.4 Apple App Store Listing**

**App Information:**
- **Name**: Navigate India
- **Subtitle**: "Ride at Your Price"
- **Description**: (4000 chars - client-approved)

**Screenshots (iPhone 6.7", 6.5", 5.5" + iPad Pro 12.9"):**
- [ ] Minimum 3 per device size

**App Review Information:**
- [ ] Demo Account credentials
- [ ] Testing notes

**Privacy Nutrition Label:**
- [ ] Data Tracking: None
- [ ] Data Linked: Location, Contact, Financial
- [ ] Data Not Linked: Diagnostics

#### **3.5 Submission Process**

**Google Play Console:**
1. [ ] Create Production release
2. [ ] Upload AAB
3. [ ] Fill release notes
4. [ ] Submit for review
5. [ ] **PROOF**: "In review" screenshot

**Apple App Store Connect:**
1. [ ] Create new iOS app
2. [ ] Upload IPA
3. [ ] Fill metadata
4. [ ] Submit for review
5. [ ] **PROOF**: "Waiting for Review" screenshot

**Expected Timeline:**
- Google Play: 1-3 days
- Apple App Store: 24-48 hours

#### **3.6 Handle Immediate Rejections**

**Common Issues (fix within 4 hours):**
- [ ] Missing Privacy Policy
- [ ] Wrong Age Rating
- [ ] Incomplete Data Safety
- [ ] Low-Quality Screenshots

### **Acceptance Criteria (M3)**
✅ AAB uploaded to Google Play Console  
✅ IPA uploaded to Apple App Store Connect  
✅ Screenshots show "In Review" on BOTH stores  
✅ All metadata complete  
✅ Privacy policy live  
✅ Demo account provided  
✅ **Antigravity log shows only approved content generation**

### **Payment Trigger**
- Invoice with:
  - Google Play "In Review" screenshot
  - App Store "Waiting for Review" screenshot
  - Store listing URLs
  - AAB + IPA files
  - Antigravity usage log
  - Code commit hash

---

## **MILESTONE 4: DevOps, Security & Non-Critical Fixes**

**Duration:** Feb 5 – Feb 9 (5 Days)  
**Payment:** $125 (19% of total)  
**Intensity:** 🔥🔥 MEDIUM  
**Meetings:** Day 15 (CI/CD Review, Rejection Handling)

### **Objectives**
1. Setup CI/CD pipeline (GitHub Actions)
2. Implement security hardening
3. Fix Medium/Low priority bugs
4. Handle Store review rejections

### **✅ Antigravity Allowed for M4:**
- GitHub Actions YAML syntax help
- ProGuard rules suggestions
- Test case generation templates
- Bug fix suggestions (after sanitizing errors)

### **Deliverables**

#### **4.1 CI/CD Pipeline (GitHub Actions)**

**File**: `.github/workflows/flutter-ci.yml`

**Jobs:**
1. Build Android APK (on push to `main`)
2. Build iOS Archive (manual trigger)
3. Run Tests (on pull request, 60% coverage min)
4. Lint & Analyze (on all pushes, 0 errors)

**Acceptance:**
- [ ] Pipeline passes on `main`
- [ ] APK downloadable from Actions
- [ ] CI badge in README

#### **4.2 Security Hardening**

**Cloudflare WAF:**
- [ ] DNS: Point to Cloudflare
- [ ] WAF Rules: Block bots, rate limit (100 req/min)
- [ ] SSL/TLS: Full strict mode
- [ ] Caching: Static assets only

**Secrets Management:**
- [ ] Remove hardcoded keys
- [ ] All secrets in `.env`
- [ ] Use `flutter_secure_storage` for JWTs
- [ ] Backend: AWS Secrets Manager

**ProGuard Obfuscation:**
```gradle
buildTypes {
    release {
        minifyEnabled true
        shrinkResources true
        proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'
    }
}
```

**Security Checklist:**
- [ ] No plaintext passwords
- [ ] TLS 1.3 enforced
- [ ] API rate limiting
- [ ] Input validation
- [ ] SQL injection prevention
- [ ] XSS prevention

#### **4.3 Bug Fixing (Medium/Low Priority)**

**UI Bugs:**
- [ ] Button text overflow
- [ ] Bottom nav overlap
- [ ] Dark mode colors
- [ ] Keyboard hiding input
- [ ] Slow image loading

**Performance:**
- [ ] Reduce app size
- [ ] Lazy loading (pagination)
- [ ] Debouncing (search 300ms)
- [ ] Background tasks (Isolate)

**Accessibility:**
- [ ] Screen reader labels
- [ ] Font scaling (200% support)
- [ ] Color contrast (WCAG AA)

**✅ Antigravity Allowed:** Bug fix patterns, optimization suggestions (after code review)

#### **4.4 Store Rejection Handling**

**Process:**
1. Receive rejection (24-48 hours)
2. Read reason carefully
3. Fix immediately (max 8 hours)
4. Increment version
5. Rebuild + resubmit
6. Notify client

**Common Rejections:**
- iOS: Crash on launch, IPv6, Info.plist incomplete
- Android: Data Safety mismatch, API level too low, Permissions not justified

### **Acceptance Criteria (M4)**
✅ GitHub Actions pipeline passes  
✅ Security audit complete  
✅ ProGuard enabled (30%+ size reduction)  
✅ All Medium/Low bugs fixed  
✅ If rejection: resubmitted within 8 hours  
✅ **Antigravity log shows only approved usage**

### **Payment Trigger**
- Invoice with:
  - GitHub Actions badge (green)
  - Security audit report
  - Bug fix report
  - If applicable: Resubmission proof
  - Antigravity usage log
  - Code commit hash

---

## **MILESTONE 5: Production Support & Handover**

**Duration:** 7 Days (After both apps approved/live)  
**Payment:** $75 (12% of total)  
**Intensity:** 🔥 LOW  
**Meetings:** Day 17 (Monitoring, Final Handover)

### **Objectives**
1. Monitor live app for crashes
2. Fix critical bugs (>1% users) within 24 hours
3. Provide technical documentation
4. Complete handover

### **✅ Antigravity Allowed for M5:**
- Documentation generation (after manual review)
- Troubleshooting guide templates
- Knowledge base article drafts

### **Deliverables**

#### **5.1 Crash Monitoring**

**Firebase Crashlytics:**
- [ ] Package integrated
- [ ] Dashboard access shared
- [ ] Email alerts (>10 crashes/hour)

**Daily Monitoring (7 Days):**
- [ ] Check Crashlytics at 9 AM, 3 PM, 9 PM IST
- [ ] Report crashes >1% impact within 2 hours
- [ ] Provide fix within 24 hours

**Hotfix Process:**
1. Identify root cause
2. Fix in `hotfix/v1.0.1` branch
3. Test (10 consecutive runs)
4. Build + sign
5. Upload (Emergency/Expedited)
6. Monitor 24 hours

#### **5.2 Critical Bug Fixes**

**Critical:**
- App crash (>1% users)
- Payment failure (>5%)
- Login/OTP failure (>10%)
- GPS tracking stops
- Data loss

**Non-Critical (next update):**
- UI glitches
- Slow performance (<5s freeze)
- Minor features broken

#### **5.3 Technical Documentation**

**Required (Markdown):**

1. **DEPLOYMENT.md**
   - Build instructions
   - Signing
   - Environment variables
   - Firebase setup
   - Backend deployment

2. **API_REFERENCE.md**
   - All endpoints
   - Auth headers
   - Error codes
   - Rate limiting

3. **DATABASE_SCHEMA.md**
   - PostgreSQL tables
   - Relationships
   - Indexes
   - Migrations

4. **SECRETS.md**
   - Production secrets storage
   - Key rotation (quarterly)
   - Emergency revocation

5. **TROUBLESHOOTING.md**
   - Common errors
   - Crash log reading
   - Health checks
   - Rollback process

**✅ Antigravity Allowed:** Generate documentation drafts (client must review and approve before final)

#### **5.4 Code Handover**

**GitHub:**
- [ ] All code pushed to `main`
- [ ] No pending commits
- [ ] `.gitignore` configured
- [ ] README updated

**Access Transfer:**
- [ ] Google Play Console: Add client as Owner
- [ ] Apple App Store: Add client to App Store Connect (Admin)
- [ ] Firebase: Transfer ownership
- [ ] Razorpay: Add client as Admin
- [ ] AWS/Server: SSH keys or IAM credentials
- [ ] Domain/DNS: Transfer or Cloudflare access

**Knowledge Transfer (1 Hour):**
- [ ] Codebase walkthrough
- [ ] Architecture explanation
- [ ] Debugging demo
- [ ] Deployment demo
- [ ] Q&A

### **Acceptance Criteria (M5)**
✅ 7 days uptime (99.9%)  
✅ Critical crashes fixed within 24 hours  
✅ Technical documentation complete (5 docs)  
✅ Full access transferred  
✅ Knowledge transfer completed  
✅ **Final Antigravity usage log submitted**

### **Payment Trigger**
- Invoice with:
  - 7-day crash report (Firebase export)
  - Documentation files (5 markdown)
  - Access transfer confirmation
  - Knowledge transfer notes
  - **Complete Antigravity usage log** (all 18 days)
  - Final code commit hash

---

## 📊 DAILY PROGRESS REPORTING

**Required from Freelancer (Every Day at 6 PM IST):**

**Format (Slack/Email):**
```
📅 Daily Update - [Date]
🔢 Day [X] of 18

✅ COMPLETED TODAY:
- [Task 1] - Commit: abc123
- [Task 2] - Commit: def456
- [Feature tested on device XYZ]

🛠️ ANTIGRAVITY USAGE:
- [File name] - [Purpose] - [Reviewed: Yes/No]
- Example: payment_screen.dart - Button loading state - Reviewed: Yes

🚧 IN PROGRESS:
- [Task 1] - 60% complete
- [Task 2] - Starting tomorrow

⚠️ BLOCKERS:
- [Issue 1] - Need client input on [X]
- [Issue 2] - Waiting for [Y] credentials

📅 TOMORROW'S PLAN:
- [Task 1]
- [Task 2]
- [Task 3]

💾 CODE:
- Commits: [hash1, hash2, hash3]
- Branch: main
- Build: ✅ Passing / ❌ Failed

🎯 MILESTONE STATUS:
- Current: M[X] - [X]% complete
- On track: ✅ Yes / ⚠️ Needs attention / ❌ Delayed
```

---

## ⚠️ RISK MITIGATION & CONTINGENCIES

### **Risk 1: Store Rejection (High Probability - 60%)**

**Mitigation:**
- Pre-submission audit (Google Play Pre-Launch Report)
- Test on 5+ devices (various OS versions)
- Read guidelines 2x
- Backup build ready

**Contingency:**
- Day 3 rejection: Fix within 8 hours, resubmit same day
- Day 4 rejection: Extend 2 days, charge $50 overtime

### **Risk 2: Payment Gateway Issues (Medium - 40%)**

**Mitigation:**
- Sandbox mode first
- Test cards: `4111 1111 1111 1111` (success), `4000 0000 0000 0002` (decline)
- Test UPI with ₹1
- Enable webhooks early

**Contingency:**
- Razorpay fails: Switch to PayU (add 1 day, $30 extra)
- Both fail: Wallet-only mode temporarily

### **Risk 3: DigiLocker API Unavailable (Low - 20%)**

**Mitigation:**
- API Setu sandbox testing
- Fallback to manual upload
- Cache DigiLocker responses (24-hour TTL)

**Contingency:**
- DigiLocker down: Use manual upload
- API Setu credentials delayed: Launch customer-only app first

### **Risk 4: Antigravity Data Leak (Medium - 30%)**

**Mitigation:**
- Daily Antigravity log review
- Automated secret scanning (`git-secrets`, `trufflehog`)
- Manual code audit at each milestone
- NDA with specific AI tool clauses

**Contingency:**
- Secret found in log: Immediate key rotation, freelancer liable for costs
- PII leaked: Contract termination, legal action, notify affected users

### **Risk 5: Freelancer Abandons Project (Low - 15%)**

**Mitigation:**
- 30% payment upfront (M1 + M2 deposit)
- Daily progress reports
- Code in client's GitHub (client has access)
- Weekly video calls

**Contingency:**
- Freelancer disappears: Client has all code, hire replacement
- Milestone payments ensure partial completion paid

---

## 📝 CODE QUALITY STANDARDS

### **Flutter Best Practices**
- [ ] Use `const` constructors where possible
- [ ] Dispose controllers in `dispose()` method
- [ ] Use `Keys` for list items
- [ ] Implement error boundaries (`ErrorWidget.builder`)
- [ ] Follow Material Design 3 guidelines

### **Code Review Checklist**
- [ ] No `print()` statements (use proper logging)
- [ ] No hardcoded strings (use localization)
- [ ] No magic numbers (use named constants)
- [ ] Proper error handling (try-catch with specific errors)
- [ ] Comments on complex logic only (code should be self-explanatory)

### **Performance Targets**
- [ ] App launch: < 3 seconds (cold start)
- [ ] Screen navigation: < 300ms
- [ ] API response handling: < 500ms
- [ ] Frame rate: 60fps minimum, 120fps target
- [ ] Memory usage: < 200MB (idle), < 500MB (active ride)

### **Testing Requirements**
- [ ] Unit tests: 60% coverage minimum
- [ ] Widget tests: All critical user flows
- [ ] Integration tests: Payment, Auth, Booking flows
- [ ] Device testing: 2 Android (low-end + high-end) + 1 iOS

---

## 🎓 KNOWLEDGE TRANSFER REQUIREMENTS

### **Session 1: Codebase Overview (30 min)**
- Project structure (lib/ folder organization)
- State management (Riverpod providers)
- Navigation (GoRouter routes)
- API client (Dio configuration)
- Environment configuration (.env handling)

### **Session 2: Critical Flows (30 min)**
- Authentication (OTP flow, JWT handling)
- Payment integration (Razorpay lifecycle)
- Ride booking (WebSocket, bidding, acceptance)
- Real-time tracking (GPS, map updates)
- Error handling (retry logic, offline mode)

### **Session 3: Deployment & Monitoring (30 min)**
- Building releases (AAB, IPA)
- Signing configuration (keystore, provisioning)
- CI/CD pipeline (GitHub Actions)
- Monitoring (Firebase Crashlytics, Analytics)
- Rollback procedure (emergency hotfix)

### **Documentation Handover**
- [ ] All 5 technical documents (deployment, API, database, secrets, troubleshooting)
- [ ] Antigravity usage summary report
- [ ] Known issues list (with workarounds)
- [ ] Future enhancement suggestions
- [ ] Contact information for 30-day post-launch support (optional, separate agreement)

---

## ✍️ CONTRACT ADDENDUM: ANTIGRAVITY USAGE

**This addendum is part of the Freelancer Development Agreement dated Jan 23, 2026.**

### **Freelancer Obligations:**

1. **Usage Log Maintenance**
   - Maintain `antigravity_usage_log.md` in project root
   - Log every Antigravity prompt used (date, file, purpose, reviewed status)
   - Submit updated log at each milestone payment trigger

2. **Sanitization Protocol**
   - NEVER paste code containing secrets, credentials, API keys
   - Replace company/product names with generic placeholders
   - Remove all PII data before Antigravity usage
   - Manually review all Antigravity-generated code before commit

3. **Prohibited Actions**
   - Using Antigravity for security-critical modules (auth, payment, encryption)
   - Pasting production .env files or configuration
   - Sharing Antigravity session links with third parties
   - Using Antigravity outside approved use cases (defined in this document)

### **Client Rights:**

1. **Audit Rights**
   - Client may audit Antigravity usage log at any time
   - Client may run automated scans for AI-generated patterns
   - Client may request deletion of specific Antigravity sessions

2. **Rejection Rights**
   - Client may reject any Antigravity-generated code
   - Client may require manual rewrite of flagged code
   - Client may withhold payment if usage log incomplete or unauthorized usage detected

3. **Liability**
   - Freelancer liable for data leaks via Antigravity
   - Freelancer liable for key rotation costs if secrets exposed
   - Freelancer liable for legal costs if PII leaked

### **Penalties:**

- **Minor Violation** (e.g., missing log entry): Warning + $25 deduction
- **Moderate Violation** (e.g., API key in Antigravity without sanitization): $100 deduction + mandatory rewrite
- **Major Violation** (e.g., production secrets or user PII leaked): Contract termination + full refund + legal action

### **Freelancer Acknowledgment:**

I, [Freelancer Name], acknowledge that I have read and understood the Antigravity usage restrictions outlined in this document. I agree to:
- Maintain the usage log diligently
- Follow the sanitization protocol strictly
- Only use Antigravity for approved purposes
- Accept liability for any security breaches resulting from improper usage

**Signature:** _____________________  
**Date:** _____________________

---

## 📞 SUPPORT CONTACTS

**Client Project Manager:**  
Email: [client-email]  
Phone: [client-phone]  
Availability: Mon-Sat, 10 AM - 8 PM IST

**Emergency Contact (Critical Bugs Only):**  
Phone: [emergency-phone]  
Available 24/7 during production week (Feb 5-11)

**Meeting Links:**  
- Google Meet: [meet-link]
- Backup Zoom: [zoom-link]

**Shared Resources:**  
- GitHub Repo: [repo-url]
- Project Tracker: [tracker-url] (Jira/Linear)
- Documentation: [docs-url] (Notion/Confluence)
- Design Files: [figma-url]

---

## ✅ FINAL CHECKLIST (Before Contract Signature)

**Freelancer Confirms:**
- [ ] I have Flutter 3.19+ installed and working
- [ ] I have Xcode (for iOS builds) or access to Mac build server
- [ ] I have Android Studio with physical Android devices
- [ ] I have read and understood ALL security requirements
- [ ] I have read and understood Antigravity usage restrictions
- [ ] I will maintain daily progress reports
- [ ] I will attend all scheduled meetings (every 2 days)
- [ ] I will not use AI tools beyond approved use cases
- [ ] I will deliver all milestones on time or notify delays 24 hours in advance
- [ ] I have signed NDA with AI usage clauses

**Client Confirms:**
- [ ] Freelancer has required skills (Flutter, Dart, Python basics)
- [ ] Freelancer has access to GitHub repository
- [ ] Freelancer has been provided .env template (without actual secrets)
- [ ] Freelancer has access to project documentation
- [ ] Freelancer has access to Figma designs
- [ ] Payment terms agreed ($150, $200, $100, $125, $75)
- [ ] Meeting schedule confirmed
- [ ] Emergency contact information shared

---

**Document Version:** 1.0  
**Last Updated:** Jan 22, 2026  
**Next Review:** After M1 completion (Jan 26, 2026)

**Approval:**
- Client Signature: _____________________  Date: __________
- Freelancer Signature: _____________________  Date: __________

---

## 📎 APPENDIX A: NDA EXCERPT (AI TOOLS CLAUSE)

```
5. ARTIFICIAL INTELLIGENCE TOOLS USAGE

5.1 The Freelancer acknowledges that certain AI-powered development tools 
(including but not limited to ChatGPT, GitHub Copilot, Claude, Antigravity, 
and similar code generation or assistance tools) may be used during the 
performance of Services under this Agreement.

5.2 The Freelancer agrees that:
   a) No Confidential Information shall be input into any AI tool without 
      prior written consent from the Client.
   b) Confidential Information includes but is not limited to: API keys, 
      secrets, credentials, user data, internal architecture, business logic, 
      pricing algorithms, and any information marked as "Confidential" by the Client.
   c) Any AI-generated code shall be reviewed manually before integration 
      into the Client's codebase.
   d) The Freelancer shall maintain a log of all AI tool usage related to 
      this project.

5.3 The Freelancer acknowledges that breach of this clause constitutes a 
material breach of the Agreement and may result in immediate termination, 
liability for damages, and legal action.

5.4 This clause survives termination of the Agreement for a period of 2 years.
```

---

**END OF DOCUMENT**
