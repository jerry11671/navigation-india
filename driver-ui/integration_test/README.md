# Navigate Driver App - E2E Test Suite

## Overview

Comprehensive end-to-end testing framework for the Navigate Driver App covering all driver-side features with **100% mocked providers** (no backend API calls).

## Test Coverage

| Category | Tests | Description |
|----------|-------|-------------|
| **Bid & Auction** | 7 | Ride requests, bid placement, auction win/lose |
| **Ride Flow** | 8 | Assignment, navigation, OTP, completion, cancellation |
| **Invoice** | 6 | View, tax breakdown, PDF download, history |
| **Notifications** | 7 | All 4 priority levels, badge, navigation |
| **Chatbot** | 7 | Safety/sentiment trapdoors, escalation |
| **Training** | 10 | Dashboard, quiz, lockout, multi-language |
| **Certificate** | 7 | Status, validity, PDF, premium badge |
| **Earnings** | 8 | Daily/weekly, wallet, payouts, referrals |
| **Edge Cases** | 5 | Offline, session expiry, frozen account |

**Total: 65+ test cases**

## Run Commands

### Run All Tests
```bash
cd driver-ui
flutter pub get
flutter test integration_test/driver_e2e_test.dart
```

### Run with Verbose Output
```bash
flutter test integration_test/driver_e2e_test.dart --reporter expanded
```

### Run Specific Test Group
```bash
# Bid & Auction tests only
flutter test integration_test/driver_e2e_test.dart --name "Bid & Auction"

# Invoice tests only
flutter test integration_test/driver_e2e_test.dart --name "Invoice"

# Training tests only
flutter test integration_test/driver_e2e_test.dart --name "Training"
```

### Run on Device/Emulator
```bash
flutter drive --driver=test_driver/integration_test.dart --target=integration_test/driver_e2e_test.dart
```

## Test Structure

```
integration_test/
├── driver_e2e_test.dart      # Main test suite (entry point)
├── test_app.dart             # Mock app with all screens
├── test_report.dart          # Markdown report generator
├── README.md                 # This file
├── mocks/
│   └── mock_providers.dart   # Riverpod provider mocks
└── tests/
    ├── bid_auction_test.dart
    ├── ride_flow_test.dart
    ├── invoice_test.dart
    ├── notification_test.dart
    ├── chatbot_test.dart
    ├── training_test.dart
    ├── certificate_test.dart
    └── earnings_test.dart
```

## Features Tested

### Booking Types (Color Coded)
- 🔵 **Passenger** - Blue (#2196F3)
- 🟠 **Cargo** - Orange (#FF9800)
- 🟣 **Passenger+Cargo** - Purple (#9C27B0)

### Notification Priority Levels
- 🔴 **Critical** - Red - Payment issues
- 🟠 **High** - Orange - New ride requests
- 🔵 **Medium** - Blue - Training reminders
- ⚪ **Low** - Gray - Promotions

### Training Enforcement Levels
- ✅ **None** (>15 days) - Normal operation
- 💬 **Reminder** (15-4 days) - Dismissible notification
- ⚠️ **Mandatory** (4-2 days) - Must complete 20%/day
- 🔒 **Lockout** (<2 days) - Cannot drive until 100%

### Chatbot Trapdoors
- 🚨 **Safety** - Emergency keywords trigger priority alert
- 😤 **Sentiment** - Frustration keywords route to finance specialist

## Test Report

After running tests, a markdown report is generated at:
```
integration_test/driver_test_report.md
```

Report includes:
- Summary with pass/fail counts
- Category breakdown
- Detailed test results
- Feature coverage matrix
- Execution logs

## Mock Data

All tests use mocked providers defined in `mocks/mock_providers.dart`:
- `mockDriverProvider` - Driver profile state
- `mockCertificationProvider` - Training/certification status
- `mockRideRequestsProvider` - Available ride requests
- `mockActiveRideProvider` - Current ride state
- `mockInvoicesProvider` - Invoice history
- `mockNotificationsProvider` - Notification list
- `mockChatHistoryProvider` - Chat messages
- `mockTrainingChaptersProvider` - Training content

## Expected Output

```
✅ Navigate Driver App E2E Tests
  ✅ Bid & Auction System (7 tests)
  ✅ Complete Ride Flow (8 tests)
  ✅ Invoice System (6 tests)
  ✅ Notification System (7 tests)
  ✅ Support Chatbot (7 tests)
  ✅ Training Module (10 tests)
  ✅ Certificate & Premium Features (7 tests)
  ✅ Earnings & Payouts (8 tests)
  ✅ Edge Cases & Error Handling (5 tests)

All 65 tests passed!
```
