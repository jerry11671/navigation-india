# Vehicle Delegation System - 50+ Edge Cases & Handling

## Category 1: Membership & Eligibility (10 cases)

### EC-001: Owner applies with only 1 vehicle
**Scenario:** Owner has only 1 vehicle registered, tries to apply for Gold Premium
**Validation:** Reject application with error "Minimum 2 vehicles required for Gold Premium membership"
**Handling:** Frontend prevents submission; backend validates on application creation

### EC-002: Owner's Gold membership expires during active delegation
**Scenario:** Gold membership expires while vehicle is actively delegated
**Validation:** Send 7-day advance warning to owner; grace period of 7 days
**Handling:** During grace period, existing delegations remain active but new delegations blocked; after grace period, force-end all delegations with 24-hour notice

### EC-003: Owner adds 3 vehicles to application but only pays for 2
**Scenario:** Owner selects 3 vehicles in application form but only completes payment for 2
**Validation:** Lock application until full payment received
**Handling:** Calculate total: 3 vehicles × ₹250 = ₹750; reject partial payments; show pending amount

### EC-004: Owner tries to expedite only 2 out of 3 vehicles in application
**Scenario:** Owner wants some vehicles expedited, others on 15-day timeline
**Validation:** Expedite is all-or-nothing per application
**Handling:** Show clear message: "Expedite fee applies to all vehicles in this application: 3 × ₹2,500 = ₹7,500"

### EC-005: Owner renews membership but removes vehicles
**Scenario:** Owner had 4 vehicles, now only has 2, renews membership
**Validation:** Calculate renewal based on current active vehicle count
**Handling:** Renewal fee = active_vehicles × ₹25; show breakdown before payment

### EC-006: Owner tries to renew before expiry
**Scenario:** Owner attempts to renew membership 2 months before expiry
**Validation:** Allow early renewal but start new period from current expiry date, not today
**Handling:** Show message: "Renewal will extend membership from [expiry_date] to [new_expiry_date]"

### EC-007: Owner's payment fails during auto-renewal
**Scenario:** Auto-renewal attempted but payment method declined
**Validation:** Retry 3 times over 7 days; if all fail, move to 15-day approval wait
**Handling:** Send email/SMS notifications; provide manual renewal option

### EC-008: Owner deletes vehicle that's currently delegated
**Scenario:** Owner tries to delete/deactivate vehicle while delegation is active
**Validation:** Block deletion; show error with delegation details
**Handling:** Require owner to end delegation first, wait for completion, then allow deletion

### EC-009: Multiple owners apply simultaneously for same pricing tier
**Scenario:** 100 owners apply for Gold membership on day 1 of launch
**Validation:** Queue applications; process in FIFO order
**Handling:** Show position in queue; estimated approval date; expedite option always available

### EC-010: Owner account suspended during membership period
**Scenario:** Owner account flagged for fraud/violations during active Gold membership
**Validation:** Immediately suspend all delegations; freeze membership
**Handling:** Admin investigation required; if cleared, reactivate; if confirmed fraud, terminate membership without refund (per policy)

---

## Category 2: Bilateral Confirmation (10 cases)

### EC-011: Driver never responds to delegation proposal
**Scenario:** Owner proposes delegation, driver doesn't accept or reject
**Validation:** Auto-expire proposal after 48 hours
**Handling:** Send reminders at 24h, 36h, 47h; after expiry, notify owner; owner can re-propose

### EC-012: Driver accepts delegation but doesn't show up
**Scenario:** Driver accepts, delegation becomes active, but driver never uses vehicle
**Validation:** Track if driver goes online with delegated vehicle
**Handling:** If driver doesn't activate within 2 hours of start time, send alert to owner; allow owner to cancel; mark driver with "no-show" penalty

### EC-013: Driver rejects delegation after initial acceptance
**Scenario:** Driver accepts, then cancels before delegation start time
**Validation:** Allow cancellation up to 12 hours before start time
**Handling:** Within 12h: penalty to driver; notify owner immediately; owner can delegate to another driver

### EC-014: Owner cancels delegation after driver acceptance
**Scenario:** Owner cancels delegation 1 hour before start time
**Validation:** Allow owner cancellation but with penalty if <24 hours notice
**Handling:** <24h: Owner pays ₹500 compensation to driver; ≥24h: No penalty; notify driver immediately

### EC-015: Driver accepts from wrong device/location
**Scenario:** Driver acceptance comes from suspicious IP/device
**Validation:** Flag for review; require additional verification
**Handling:** Request driver to upload selfie with ID; verify device fingerprint; admin approval required

### EC-016: Owner and driver both claim they didn't initiate
**Scenario:** Post-incident, both parties deny the delegation existed
**Validation:** Immutable audit trail with signatures, IPs, timestamps
**Handling:** Present audit log: owner proposal signature, driver acceptance signature, device info, GPS coordinates at acceptance time; legal evidence

### EC-017: Driver accepts multiple delegations with overlapping times
**Scenario:** Driver accepts delegation for Vehicle A (9am-5pm) and Vehicle B (2pm-8pm)
**Validation:** Check for time conflicts before allowing acceptance
**Handling:** Show error: "You have already accepted delegation for Vehicle A during this period"; block second acceptance

### EC-018: Driver account deactivated after acceptance but before start
**Scenario:** Driver accepts delegation, then account is suspended for violations
**Validation:** Auto-cancel delegation; notify owner immediately
**Handling:** Owner can delegate to another driver; no penalty to owner; driver responsible for suspension consequences

### EC-019: Driver tries to sub-delegate vehicle to another driver
**Scenario:** Delegated driver tries to create a delegation for same vehicle
**Validation:** Block sub-delegation entirely
**Handling:** Show error: "You cannot delegate a vehicle that is delegated to you. Only the owner can create delegations."

### EC-020: Owner modifies delegation terms after driver acceptance
**Scenario:** Owner tries to change delegation end time from 5pm to 9pm after driver accepted
**Validation:** Treat as new delegation proposal
**Handling:** Cancel existing accepted delegation; create new proposal with new terms; driver must re-accept; show notification to driver about modified terms

---

## Category 3: Time Window Conflicts (10 cases)

### EC-021: Delegation start time has passed
**Scenario:** Driver tries to accept delegation that was supposed to start 2 hours ago
**Validation:** Auto-expire proposal if start time has passed
**Handling:** Show message to driver: "This delegation has expired"; notify owner

### EC-022: Vehicle already delegated during proposed time
**Scenario:** Owner tries to delegate Vehicle A to Driver B, but it's already delegated to Driver C for overlapping time
**Validation:** Check for existing active/accepted delegations before allowing proposal
**Handling:** Show calendar view of existing delegations; suggest alternate time slots

### EC-023: Driver has active ride when delegation is supposed to start
**Scenario:** Delegation starts at 9am, but driver is on a ride until 9:15am with another vehicle
**Validation:** Check driver's current ride status at delegation activation time
**Handling:** Delay activation until ride completes; send notification to owner about delay; auto-cancel if delay >30 minutes

### EC-024: Vehicle booking extends beyond delegation end time
**Scenario:** Driver accepts ride at 4:45pm, delegation ends at 5pm, ride will complete at 5:30pm
**Validation:** Warn driver when accepting ride; allow but notify owner
**Handling:** Show popup: "This ride extends 30 min beyond delegation. Owner will be notified."; charge driver for extended usage at premium rate

### EC-025: System time zone mismatch
**Scenario:** Owner in Bangalore (IST) delegates to driver in Assam (IST) but system shows UTC
**Validation:** Store all times in UTC; display in user's local timezone
**Handling:** Show both owner and driver the delegation time in their local timezone; confirm: "Delegation start: 9:00 AM IST (Your timezone)"

### EC-026: Daylight Saving Time change during delegation
**Scenario:** Delegation crosses DST boundary (though India doesn't have DST, future-proofing)
**Validation:** Use UTC internally; handle timezone transitions
**Handling:** If DST implemented in future, show warnings about time changes

### EC-027: Driver tries to extend delegation time mid-delegation
**Scenario:** Driver requests to extend delegation from 5pm to 7pm at 4:30pm
**Validation:** Require owner approval for any extension
**Handling:** Send push notification to owner; owner has 15 minutes to approve/reject; if approved, create addendum to POA with new end time

### EC-028: Overlapping delegations for same driver, different vehicles
**Scenario:** Driver is delegated Vehicle A (9am-5pm) and Vehicle B (5pm-10pm) same day
**Validation:** Allow if no time overlap
**Handling:** Ensure driver confirms completion of first delegation before starting second; auto-switch vehicle context in driver app

### EC-029: Owner creates recurring delegation
**Scenario:** Owner wants to delegate to same driver every Monday 9am-5pm
**Validation:** Create separate POA record for each occurrence
**Handling:** Allow bulk creation but require driver acceptance for each week; driver can accept all or select specific weeks

### EC-030: Delegation auto-ends but driver is mid-ride
**Scenario:** Delegation ends at 5pm but driver started ride at 4:55pm, ride completes at 5:10pm
**Validation:** Allow ride completion with grace period
**Handling:** Grace period = 30 minutes; if ride extends beyond grace, charge driver overage fee; notify owner

---

## Category 4: Vehicle & Insurance Issues (10 cases)

### EC-031: Vehicle insurance expires during delegation
**Scenario:** Vehicle insurance expires on day 5 of a 7-day delegation
**Validation:** Check insurance validity before each delegation start
**Handling:** 7-day advance warning to owner; if not renewed, auto-cancel delegation; notify driver 24 hours before cancellation

### EC-032: Vehicle involved in accident during delegation
**Scenario:** Delegated driver has accident; who is liable?
**Validation:** POA clearly states driver is responsible during delegation period
**Handling:** Audit trail shows active delegation; driver's liability acknowledged in acceptance; driver must file insurance claim; owner notified immediately

### EC-033: Vehicle reported stolen during delegation
**Scenario:** Vehicle reported stolen while delegated to driver
**Validation:** Check delegation status; verify driver and owner identities
**Handling:** If delegation active: contact driver immediately; GPS tracking; police involvement; if driver involved, legal action; if theft by third party during driver's possession, driver liable per POA terms

### EC-034: Multiple vehicles with same registration number
**Scenario:** Data entry error or fraud - two vehicles with same plate number
**Validation:** Unique constraint on registration_number
**Handling:** Database prevents duplicate; if detected, flag both vehicles for admin review; suspend both until resolved

### EC-035: Vehicle fails fitness test during delegation
**Scenario:** Vehicle pulled over by RTO, fails fitness inspection
**Validation:** Track fitness certificate expiry proactively
**Handling:** 30-day advance warning to owner; if not renewed, block new delegations; existing delegations complete but no renewals allowed

### EC-036: Vehicle impounded by police during delegation
**Scenario:** Vehicle seized for traffic violations while delegated driver is using it
**Validation:** Audit trail proves delegation was active
**Handling:** Driver responsible for fines/violations during delegation; owner notified; POA serves as proof of delegation; driver must resolve to release vehicle

### EC-037: Owner sells vehicle during active delegation
**Scenario:** Owner transfers ownership to new owner mid-delegation
**Validation:** Block vehicle ownership transfer if active delegation exists
**Handling:** Show error: "Active delegation exists until [date]. Complete delegation before transferring ownership."; or allow with buyer's consent and delegation transfer

### EC-038: Vehicle registration number typo discovered after delegations
**Scenario:** Vehicle registered as "KA01AB1234" but actual plate is "KA01AB1243"
**Validation:** Allow admin correction with audit trail
**Handling:** Admin verifies correct number; update with reason; maintain history; notify owner and all past delegated drivers

### EC-039: Vehicle RC transfer pending
**Scenario:** Owner applied for RC transfer, delegation created during pending period
**Validation:** Check RC status before allowing delegation
**Handling:** Block delegation if RC status is "TRANSFER_PENDING"; show message: "RC transfer in progress. Delegations not allowed until completed."

### EC-040: Vehicle used for unauthorized purpose
**Scenario:** Delegated driver uses passenger vehicle for cargo transport
**Validation:** Monitor ride types against vehicle category
**Handling:** Flag unusual activity; if confirmed, penalty to driver; notify owner; possible delegation termination

---

## Category 5: Financial & Payment Issues (10 cases)

### EC-041: Owner's wallet insufficient for expedite fee
**Scenario:** Owner tries to expedite 3 vehicles (₹7,500) but wallet has only ₹5,000
**Validation:** Check wallet balance before initiating payment
**Handling:** Show required amount and current balance; prompt to load wallet; hold application until payment complete

### EC-042: Payment gateway fails after deduction
**Scenario:** Money deducted from owner's account but not credited to wallet
**Validation:** Payment reconciliation system
**Handling:** Auto-retry status check 3 times; if still pending after 24h, manual investigation; refund or credit within 48h; notify owner

### EC-043: Owner tries to get refund after auto-approval
**Scenario:** Owner paid expedite fee but then requests refund
**Validation:** No refunds policy (per company policy)
**Handling:** Show clear message during payment: "No refunds on membership fees"; reject refund request; point to T&C

### EC-044: Commission calculation error on owner's earnings
**Scenario:** System charges 2% commission but config says 0%
**Validation:** Fetch latest commission config before each transaction
**Handling:** If overcharged, auto-refund difference within 24h; audit log entry; alert admin

### EC-045: Driver earns during delegation, owner expects share
**Scenario:** Owner thinks they get a cut of driver's earnings
**Validation:** Clarify: Commission charged TO owner, not FROM driver's earnings
**Handling:** Clear documentation; show in owner dashboard: "Gold Premium commission: ₹X charged on your daily earnings (not driver's earnings)"

### EC-046: Owner wants to transfer membership to another owner
**Scenario:** Owner selling all vehicles, wants to transfer Gold membership
**Validation:** Memberships are non-transferable
**Handling:** Reject transfer request; allow owner to cancel membership (no refund); new owner must apply fresh

### EC-047: Partial refund request for unused vehicle slots
**Scenario:** Owner paid for 4 vehicles but only uses 2
**Validation:** No refunds policy
**Handling:** Suggest owner can add vehicles anytime during membership period; no partial refunds

### EC-048: Driver damages vehicle, owner wants compensation
**Scenario:** Delegated driver causes damage, owner claims ₹50,000
**Validation:** Insurance claim process, not platform liability
**Handling:** Direct to insurance; POA audit trail serves as proof; platform facilitates documentation but doesn't pay compensation

### EC-049: Currency rounding errors in commission calculation
**Scenario:** Commission of ₹123.456789 calculated
**Validation:** Round to 2 decimal places
**Handling:** Use ROUND(amount, 2); always round half-up (₹123.46); log exact amount and rounded amount for audit

### EC-050: Mass payment failure during renewal season
**Scenario:** 1,000 owners' memberships expire same day, renewal payment gateway crashes
**Validation:** Queue-based processing with retries
**Handling:** Process in batches of 100; retry failed payments 3 times with exponential backoff; extend grace period by 7 days if gateway issues confirmed

---

## Category 6: Data Integrity & Audit (5 cases)

### EC-051: Audit log storage reaches capacity
**Scenario:** 7 years of logs consume significant database space
**Validation:** Archive old logs to cold storage
**Handling:** After 3 years, move to archive table; after 7 years, export to S3/long-term storage; maintain index for queries

### EC-052: Owner claims they never proposed delegation
**Scenario:** Post-accident, owner denies creating delegation
**Validation:** Immutable audit trail with cryptographic signatures
**Handling:** Show: proposal timestamp, IP address, device fingerprint, GPS location, digital signature hash; legal evidence

### EC-053: Driver claims acceptance was hacked
**Scenario:** Driver says someone else accepted delegation using their account
**Validation:** Check device fingerprint, IP, unusual login patterns
**Handling:** If suspicious activity detected: flag for investigation; if confirmed hack, nullify delegation; security review; if not confirmed, POA stands

### EC-054: System clock skew causes timestamp issues
**Scenario:** Server clock drifts, timestamps become inaccurate
**Validation:** NTP sync on all servers; monitor clock drift
**Handling:** Alert if drift >1 second; auto-sync via NTP; log all timestamp sources; use UTC everywhere

### EC-055: Database corruption in POA records
**Scenario:** Power failure corrupts POA table
**Validation:** Database replication and backups
**Handling:** Restore from last good backup; verify audit logs; notify affected owners/drivers; manual reconciliation if needed

---

## Category 7: Concurrency & Race Conditions (5 cases)

### EC-056: Two drivers accept same delegation simultaneously
**Scenario:** Driver A and Driver B click accept at exact same moment
**Validation:** Database unique constraint + optimistic locking
**Handling:** First transaction wins; second gets error "Delegation already accepted by another driver"

### EC-057: Owner deletes delegation while driver is accepting
**Scenario:** Owner cancels proposal same moment driver accepts
**Validation:** Transaction isolation; check delegation status in acceptance transaction
**Handling:** If cancelled first, acceptance fails; if accepted first, cancellation fails with error

### EC-058: Vehicle status changes during delegation creation
**Scenario:** Admin suspends vehicle same moment owner creates delegation
**Validation:** Lock vehicle record during delegation creation
**Handling:** Atomic check-and-create; if vehicle suspended, delegation creation fails

### EC-059: Gold membership expires during delegation proposal
**Scenario:** Membership expires while owner is filling delegation form
**Validation:** Re-check membership status on submission
**Handling:** Show error: "Your Gold membership has expired. Please renew to create delegations."

### EC-060: Multiple admins approve same application simultaneously
**Scenario:** Two admins click approve on same Gold membership application
**Validation:** Optimistic locking on membership status
**Handling:** First approval wins; second gets error "Application already processed by Admin X at [timestamp]"

---

## Summary of Handling Strategies

1. **Prevention**: Validate at input (frontend + backend)
2. **Detection**: Real-time monitoring and alerts
3. **Documentation**: Immutable audit trails with 7-year retention
4. **Automation**: Auto-resolve where possible (expiry, reminders)
5. **Escalation**: Admin review for edge cases
6. **Legal Protection**: Bilateral confirmations, signatures, GPS, device fingerprints
7. **Financial Safety**: No refunds policy, clear commission model
8. **Communication**: Proactive notifications to all parties
9. **Compliance**: Insurance, RC, fitness certificate tracking
10. **Graceful Degradation**: Grace periods, retry logic, manual overrides
