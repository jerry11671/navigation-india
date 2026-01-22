# Customer Support Portal - Permissions & Access Control

## Overview
Customer support agents have **LIMITED ACCESS** to assist customers without exposing sensitive data. Authentication is via **OTP sent to Navigate app** (not SMS) to verify customer identity before access.

---

## Authentication Flow

### Customer Support Login to Assist a User

1. **Customer contacts support** with issue
2. **Support agent requests customer ID** or phone number
3. **System generates 6-digit OTP** and sends to customer's Navigate app (push notification)
4. **Customer shares OTP** with support agent (verbally or via chat)
5. **Support agent enters OTP** in support portal
6. **OTP validated** (expires in 5 minutes)
7. **Support agent gets LIMITED VIEW** of customer account for 30 minutes

**Security:**
- No SMS OTP (prevents SIM swap attacks)
- OTP delivered only to Navigate app (authenticated device)
- OTP expires in 5 minutes
- Support session expires in 30 minutes
- All actions logged with support agent ID

---

## Support Agent Permission Levels

### Level 1: Support Agent (Low Privilege)
**Role:** Handle common customer issues, view basic info

**CAN DO:**
✅ View customer profile (name, phone, email)
✅ View ride history (last 30 days)
✅ View wallet balance
✅ View transaction history (last 30 days)
✅ View active Gold Premium membership status
✅ View vehicle delegation status
✅ View promo code usage
✅ Submit refund request with evidence (requires Admin approval)
✅ Submit document re-verification request
✅ Add notes to customer account
✅ View support ticket history
✅ Escalate issues to Level 2

**CANNOT DO:**
❌ Process refunds (only submit requests)
❌ Approve Gold Premium membership
❌ Approve vehicle delegation
❌ Access payment gateway details
❌ View full credit/debit card numbers
❌ View bank account details
❌ Modify wallet balance
❌ Cancel rides on behalf of customer
❌ Override system decisions
❌ Access other support agents' sessions
❌ Push Gold Premium approval through (fraud prevention)

**Hidden Data:**
- Credit card: Shows only last 4 digits
- Bank account: Shows only last 4 digits
- PAN: Shows only last 4 characters
- Aadhaar: Not visible at all
- DigiLocker tokens: Not visible
- Payment gateway transaction IDs: Masked
- Driver earnings breakdown: Not visible
- Platform commission details: Not visible

---

### Level 2: Senior Support Agent
**Role:** Handle escalations, more access to resolve complex issues

**Additional Permissions:**
✅ View ride history (last 90 days)
✅ View transaction history (last 90 days)
✅ Initiate manual KYC re-verification
✅ Request vehicle re-inspection
✅ Submit urgent escalation to Admin Level 3
✅ Access detailed error logs for debugging

**Still CANNOT:**
❌ Approve refunds
❌ Approve Gold Premium
❌ Modify financial data
❌ Access sensitive PII beyond what's needed

---

### Level 3: Admin Support (Admin Level 3)
**Role:** Handle critical escalations, fraud investigation

**Additional Permissions:**
✅ Approve refund requests (up to ₹5,000)
✅ Manually approve vehicle verification
✅ Suspend user accounts (with reason)
✅ Access full ride details (GPS, route)
✅ View fraud detection flags
✅ Request Gold Premium manual review
✅ Access audit logs

**Still CANNOT:**
❌ Approve Gold Premium membership (requires verification flow)
❌ Approve refunds >₹5,000 (requires Admin Level 4)
❌ Modify system configurations
❌ Access other admins' actions

---

### Level 4: Founder/Owner (Admin Level 4)
**Full Access** - Can do everything including:
✅ Approve refunds of any amount
✅ Override system decisions (with audit trail)
✅ Access all financial data
✅ Modify system configurations
✅ Approve Gold Premium memberships manually (if needed)

---

## Refund Workflow

### Customer Refund Request (Level 1 Support)

1. **Customer reports issue** requiring refund
2. **Support agent verifies issue** in system
3. **Agent submits refund request** with:
   - Reason for refund
   - Evidence (screenshots, ride details)
   - Refund amount
   - Customer account details

**Refund Approval Thresholds:**

**Amount-Based Routing:**
- **<₹400:** Auto-approved to customer wallet (system-level, no manual approval needed)
- **≥₹400 and ≤₹1,000:** Level 3 (Admin Support) can approve
- **>₹1,000:** Level 4 (Founder/Admin) required

**Updated Escalation Rules:**
- Level 1 agents submit all refund requests
- System auto-approves <₹400 instantly
- Level 3 handles mid-range refunds (₹400-₹1,000)
- Level 4 required for high-value refunds (>₹1,000)

4. **Request goes to queue** for Admin approval
5. **Admin Level 3** can approve ≤₹1,000
6. **Admin Level 4** must approve >₹1,000
7. **Refund processed to wallet only** (not bank account)
8. **Customer notified** via Navigate app

**Refund Evidence Required:**
- Ride cancellation proof (if ride-related)
- Screenshot of error (if technical issue)
- Gold Premium payment receipt (if membership issue)
- Offer/promo code proof (if cashback issue)

**Refund Rejection Reasons:**
- Insufficient evidence
- Issue not qualifying for refund (per policy)
- Customer fault (e.g., no-show)
- Beyond refund window (7 days)

---

## Gold Premium Application Progress

### What Support Agents Can See:

**Application Status:**
- Application submitted date
- Payment status (PENDING/PAID/FAILED)
- Current status (PENDING_PAYMENT, PENDING_APPROVAL, ACTIVE, REJECTED, EXPIRED)
- Number of vehicles in application
- Total amount paid
- Auto-approve date (if not expedited)
- Admin notes (if any)

**Validation Status:**
- Vehicle verification status for each vehicle
- DigiLocker fitness validation (PASS/FAIL)
- Insurance validation (PASS/FAIL)
- RC validation (PASS/FAIL)

**What Support CANNOT Do:**
❌ Push approval through
❌ Override fitness validation failure
❌ Bypass 15-day auto-approval wait
❌ Grant expedited approval without payment
❌ Modify application details
❌ Add/remove vehicles from application

**Support Agent Actions:**
✅ Explain application status to customer
✅ Guide customer to upload missing documents
✅ Submit re-verification request if documents failed
✅ Escalate to Admin if stuck (not to override, but to review genuine issues)

---

## Vehicle Delegation Support

### What Support Agents Can See:

**Delegation Details:**
- Owner and driver IDs (masked for privacy)
- Vehicle registration number
- Delegation time window
- Current status (PROPOSED, ACTIVE, COMPLETED, CANCELLED)
- Driver acceptance status
- Audit log entries (limited view)

**Support Actions:**
✅ Explain delegation status
✅ Help customer understand bilateral confirmation
✅ Clarify liability terms
✅ Assist with cancellation process (customer initiates, not agent)
✅ Submit investigation request if fraud suspected

**CANNOT:**
❌ Cancel delegation on behalf of customer
❌ Override driver rejection
❌ Modify delegation time window
❌ Approve delegation without driver acceptance
❌ Access full audit trail (only Admin)

---

## Sensitive Data Protection

### Data Masking Rules:

| Data Type | Support Level 1 | Support Level 2 | Admin Level 3 | Admin Level 4 |
|-----------|-----------------|-----------------|---------------|---------------|
| Full Name | ✅ Visible | ✅ Visible | ✅ Visible | ✅ Visible |
| Phone | ✅ Visible | ✅ Visible | ✅ Visible | ✅ Visible |
| Email | ✅ Visible | ✅ Visible | ✅ Visible | ✅ Visible |
| Card Last 4 | ✅ Visible | ✅ Visible | ✅ Visible | ✅ Full Number |
| Bank Last 4 | ✅ Visible | ✅ Visible | ✅ Visible | ✅ Full Number |
| PAN Last 4 | ✅ Visible | ✅ Visible | ✅ Visible | ✅ Full |
| Aadhaar | ❌ Hidden | ❌ Hidden | ❌ Hidden | ✅ Last 4 |
| DigiLocker Token | ❌ Hidden | ❌ Hidden | ❌ Hidden | ✅ Visible |
| Payment Gateway Txn | ❌ Masked | ❌ Masked | ✅ Visible | ✅ Visible |
| Driver Earnings | ❌ Hidden | ❌ Hidden | ✅ Net Only | ✅ Full Breakdown |
| Platform Commission | ❌ Hidden | ❌ Hidden | ❌ Hidden | ✅ Visible |

---

## Issue Resolution Categories

### Level 1 Support Can Handle:

1. **Account Issues**
   - Password reset (via Navigate app)
   - Email/phone update requests
   - Profile photo issues

2. **Ride Issues**
   - Explain ride cancellation charges
   - Guide on fare calculation
   - Help with ride history queries
   - Submit refund request for valid issues

3. **Wallet Issues**
   - Explain wallet balance
   - Guide on loading wallet
   - Track payment status
   - Submit refund for failed payments

4. **Gold Premium Issues**
   - Explain application process
   - Check application status
   - Guide on document upload
   - Explain pricing structure

5. **Delegation Issues**
   - Explain Power of Attorney process
   - Check delegation status
   - Guide on acceptance/rejection

6. **Promo Code Issues**
   - Verify promo code validity
   - Check usage status
   - Explain ride requirements
   - Track cashback status

### Escalation to Level 2:

- Technical errors not resolved
- Payment gateway issues
- KYC verification failures
- Complex ride disputes

### Escalation to Level 3:

- Fraud investigation
- Major financial discrepancies
- Legal/compliance issues
- Refunds >₹5,000

### Escalation to Level 4:

- Refunds >₹5,000
- System override requests
- Policy exceptions
- Critical security incidents

---

## Audit & Compliance

### All Support Actions Logged:

- Support agent ID
- Customer ID accessed
- OTP validation timestamp
- Session start/end time
- All queries performed
- All data viewed
- All actions taken (refund requests, escalations, notes)
- IP address and device info

### Compliance Rules:

1. **No data export**: Support agents cannot download customer data
2. **Session recording**: All support portal sessions recorded
3. **Screen monitoring**: Random screen captures for quality assurance
4. **Access review**: Monthly review of support agent access logs
5. **Violation penalties**: Immediate termination for data misuse

---

## Support Portal Features

### Dashboard:
- Active sessions
- Pending refund requests (queue)
- Escalated tickets
- Customer satisfaction ratings
- Response time metrics

### Customer Account View (after OTP):
- Profile summary
- Recent rides (paginated)
- Wallet transactions (paginated)
- Active memberships
- Active delegations
- Promo usage
- Support ticket history

### Actions:
- Add internal note
- Submit refund request
- Submit re-verification request
- Escalate to higher level
- Close session

### Restrictions:
- Cannot access multiple customer accounts simultaneously
- Cannot share OTP-authenticated sessions
- Session automatically expires after 30 minutes inactivity
- Must re-authenticate with new OTP for new customer

---

## Fraud Prevention

### Gold Premium Application Fraud:

**Red Flags:**
- Multiple failed payment attempts
- Same bank account for multiple owners
- Vehicles registered to different owners in same application
- Expedite payment from unverified source
- Document upload from different IP than owner

**Support Agent Cannot:**
- Override fraud flags
- Push approval despite red flags
- Disable fraud detection

**Support Agent Can:**
- Submit investigation request
- Add fraud notes
- Escalate to Admin Level 3

### Delegation Fraud:

**Red Flags:**
- Driver acceptance from suspicious IP/device
- Multiple rapid acceptance/rejections
- Delegation proposed for expired vehicle documents
- Owner and driver have same device fingerprint

**Support Agent Cannot:**
- Approve flagged delegation
- Disable security checks

**Support Agent Can:**
- Explain fraud flags to customer
- Submit legitimate case review to Admin

---

## Summary

**Key Principles:**
1. **Minimal Access**: Support agents see only what's needed
2. **Customer Authentication**: OTP via Navigate app (not SMS)
3. **No Direct Financial Actions**: All refunds require Admin approval
4. **No System Overrides**: Support cannot bypass validations
5. **Full Audit Trail**: Every action logged
6. **Fraud Prevention**: Multiple layers to prevent scams
7. **Session Security**: Time-limited, OTP-authenticated access

This ensures customers get help while maintaining security and preventing fraud, especially in Gold Premium applications where ₹2,500 expedite fees could be targeted by scammers.
