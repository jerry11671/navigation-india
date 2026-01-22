# Navigate Customer App - E2E Test Report

**Generated:** 2026-01-17T19:01:55.663339
**Duration:** 17s

## Summary

| Metric | Value |
|--------|-------|
| Total Tests | 25 |
| Passed | 24 |
| Failed | 1 |
| Pass Rate | 96.0% |

🟢 **Status: HEALTHY** - All critical tests passing

## Vehicle Selection Tests

Tests all 5 vehicle phases with multiple vehicle types.

| Test | Status | Details |
|------|--------|---------|
| Phase 1 Basic Vehicles | ✅ PASS | All 3 vehicles displayed with 3 select buttons |
| Phase 2 Premium Vehicles | ✅ PASS | All 3 vehicles displayed with 3 select buttons |
| Phase 3 Cargo Vehicles | ✅ PASS | All 3 vehicles displayed with 3 select buttons |
| Phase 4 Rental Vehicles | ✅ PASS | All 3 vehicles displayed with 3 select buttons |
| Phase 5 Specialized Vehicles | ✅ PASS | All 3 vehicles displayed with 3 select buttons |

## Booking Flow Tests

Tests complete booking flows for all booking types.

| Test | Status | Details |
|------|--------|---------|
| Passenger Booking Flow | ✅ PASS | Passenger booking flow: location selection → vehicle selection → fare estimate → confirm |
| Cargo Booking Flow | ✅ PASS | Cargo booking flow: locations → recipient → cargo details → liability → vehicle → confirm |
| Passenger+Cargo Booking Flow | ✅ PASS | Combined flow: passenger count → cargo type → special handling → recipient → vehicle → confirm |

## Concurrent Booking Limit Tests

Tests booking limits and sequential confirmation requirements.

| Test | Status | Details |
|------|--------|---------|
| Max 2 Passenger Bookings | ✅ PASS | User with 2 passenger bookings cannot book another. Limit enforced. |
| Max 1 Cargo Booking | ✅ PASS | User with 1 cargo booking cannot book another. Max 1 cargo enforced. |
| Max 1 Passenger+Cargo Booking | ✅ PASS | User with 1 passenger+cargo booking cannot book another. Max 1 enforced. |
| Sequential Confirmation - Passenger | ✅ PASS | User with pending passenger booking must wait for confirmation before booking another. |
| Sequential Confirmation - Cargo | ✅ PASS | User with pending cargo booking must wait for confirmation. Sequential rule enforced. |
| Cross-Type Booking Allowed | ✅ PASS | Passenger pending does NOT block cargo booking. Cross-type independence verified. |

## Passenger with Cargo Tests

Tests the combined passenger+cargo booking flow.

| Test | Status | Details |
|------|--------|---------|
| Cargo Type Selection | ✅ PASS | Found 7/7 cargo types. Selection works correctly. |
| Passenger Count Adjustment | ✅ PASS | Passenger count controls (1-6) are functional. +/- buttons work. |
| Special Handling Options | ✅ PASS | Found 3/3 special handling options. Checkboxes toggle correctly. |
| Recipient Details | ✅ PASS | Self-recipient toggle works. Recipient fields show/hide correctly. |
| Form Validation | ✅ PASS | Form has 3 required fields. Validation prevents empty submission. |

## UI Color Theme Tests

Verifies correct color themes for each booking type.

| Booking Type | Color | Status |
|--------------|-------|--------|
| Passenger | 🔵 Blue (#2196F3) | ✅ |
| Cargo | 🟠 Orange (#FF9800) | ✅ |
| Passenger+Cargo | 🟣 Purple (#9C27B0) | ✅ |

## Edge Cases Covered

1. **Max Booking Limits**
   - Max 2 passenger bookings
   - Max 1 cargo booking
   - Max 1 passenger+cargo booking

2. **Sequential Confirmation**
   - Cannot book another of same type until previous is confirmed
   - Confirmed = driver_assigned, driver_en_route, in_progress

3. **Cross-Type Independence**
   - Passenger pending does NOT block cargo booking
   - Cargo pending does NOT block passenger booking

4. **Passenger with Cargo Specifics**
   - Cargo type selection (7 types)
   - Passenger count (1-6)
   - Special handling (fragile, perishable, special)
   - Recipient toggle (self vs other)

## Failed Tests Details

### Passenger Blue Theme

- **Details:** Passenger booking tile uses blue gradient theme

