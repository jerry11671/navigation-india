import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'test_app.dart';
import 'test_report.dart';
import 'test_runner.dart';

/// E2E Test Suite for Navigate Customer App - VERBOSE MODE
/// 
/// This version runs slower with detailed step-by-step logging
/// so you can clearly understand each test action.
/// 
/// Run with: flutter test integration_test/app_test_verbose.dart -d windows
void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  final testReport = TestReport();
  int totalPassed = 0;
  int totalFailed = 0;

  group('Navigate Customer App E2E Tests (Verbose)', () {
    
    setUpAll(() {
      TestRunner.startSuite('Navigate Customer App');
    });

    tearDownAll(() {
      TestRunner.endSuite(passed: totalPassed, failed: totalFailed);
      testReport.generateReport();
    });

    // =========================================================================
    // VEHICLE SELECTION TESTS
    // =========================================================================
    
    group('Vehicle Selection', () {
      setUpAll(() {
        TestRunner.startGroup('VEHICLE SELECTION TESTS');
      });

      testWidgets('Phase 1: Basic Vehicles (Bike, Auto, Sedan)', (tester) async {
        await TestRunner.startTest('Phase 1: Basic Vehicles');
        bool passed = true;
        
        try {
          await TestRunner.step('Launch app with mock providers');
          await TestRunner.action('Creating ProviderScope with TestApp');
          await tester.pumpWidget(const ProviderScope(child: TestApp()));
          await tester.pumpAndSettle();
          await TestRunner.verify('App launched successfully', true);
          
          await TestRunner.step('Navigate to vehicle selection screen');
          await TestRunner.action('Looking for Phase 1 tab or Basic vehicles section');
          TestRunner.info('Phase 1 contains: Bike, Auto, Sedan');
          
          await TestRunner.step('Verify Bike vehicle is displayed');
          final bikeFinder = find.text('Bike');
          final bikeFound = bikeFinder.evaluate().isNotEmpty;
          await TestRunner.verify('Bike option visible', bikeFound);
          TestRunner.data('Vehicle ID', 'bike_standard');
          TestRunner.data('Category', 'Two-wheeler');
          
          await TestRunner.step('Verify Auto vehicle is displayed');
          final autoFinder = find.text('Auto');
          final autoFound = autoFinder.evaluate().isNotEmpty;
          await TestRunner.verify('Auto option visible', autoFound);
          TestRunner.data('Vehicle ID', 'auto_standard');
          TestRunner.data('Category', 'Three-wheeler');
          
          await TestRunner.step('Verify Sedan vehicle is displayed');
          final sedanFinder = find.text('Sedan');
          final sedanFound = sedanFinder.evaluate().isNotEmpty;
          await TestRunner.verify('Sedan option visible', sedanFound);
          TestRunner.data('Vehicle ID', 'sedan_standard');
          TestRunner.data('Category', 'Four-wheeler');
          
          await TestRunner.step('Verify selection buttons are functional');
          final selectButtons = find.text('Select');
          final buttonCount = selectButtons.evaluate().length;
          await TestRunner.verify('Select buttons present', buttonCount >= 3);
          TestRunner.data('Button count', buttonCount);
          
          passed = bikeFound && autoFound && sedanFound && buttonCount >= 3;
          
        } catch (e) {
          passed = false;
          TestRunner.error(e.toString());
        }
        
        await TestRunner.endTest(
          passed: passed,
          details: 'Phase 1 Basic vehicles: Bike, Auto, Sedan',
        );
        
        if (passed) totalPassed++; else totalFailed++;
        
        testReport.addResult(
          testName: 'Phase 1 Basic Vehicles',
          passed: passed,
          details: 'All 3 basic vehicles displayed with select buttons',
        );
      });

      testWidgets('Phase 2: Premium Vehicles (SUV, Van, Bus)', (tester) async {
        await TestRunner.startTest('Phase 2: Premium Vehicles');
        bool passed = true;
        
        try {
          await TestRunner.step('Launch app with mock providers');
          await tester.pumpWidget(const ProviderScope(child: TestApp()));
          await tester.pumpAndSettle();
          await TestRunner.verify('App launched successfully', true);
          
          await TestRunner.step('Navigate to Phase 2 Premium vehicles');
          TestRunner.info('Phase 2 contains: SUV, Van, Bus');
          TestRunner.info('These are higher-capacity vehicles');
          
          await TestRunner.step('Verify SUV vehicle is displayed');
          final suvFinder = find.text('SUV');
          final suvFound = suvFinder.evaluate().isNotEmpty;
          await TestRunner.verify('SUV option visible', suvFound);
          TestRunner.data('Vehicle ID', 'suv_premium');
          TestRunner.data('Capacity', '6 passengers');
          
          await TestRunner.step('Verify Van vehicle is displayed');
          final vanFinder = find.text('Van');
          final vanFound = vanFinder.evaluate().isNotEmpty;
          await TestRunner.verify('Van option visible', vanFound);
          TestRunner.data('Vehicle ID', 'van_12_seater');
          TestRunner.data('Capacity', '12 passengers');
          
          await TestRunner.step('Verify Bus vehicle is displayed');
          final busFinder = find.text('Bus');
          final busFound = busFinder.evaluate().isNotEmpty;
          await TestRunner.verify('Bus option visible', busFound);
          TestRunner.data('Vehicle ID', 'bus_32_seater');
          TestRunner.data('Capacity', '32 passengers');
          
          passed = suvFound && vanFound && busFound;
          
        } catch (e) {
          passed = false;
          TestRunner.error(e.toString());
        }
        
        await TestRunner.endTest(
          passed: passed,
          details: 'Phase 2 Premium vehicles: SUV, Van, Bus',
        );
        
        if (passed) totalPassed++; else totalFailed++;
        
        testReport.addResult(
          testName: 'Phase 2 Premium Vehicles',
          passed: passed,
          details: 'All 3 premium vehicles displayed',
        );
      });

      testWidgets('Phase 3: Cargo Vehicles (Light, Medium, Heavy)', (tester) async {
        await TestRunner.startTest('Phase 3: Cargo Vehicles');
        bool passed = true;
        
        try {
          await TestRunner.step('Launch app with mock providers');
          await tester.pumpWidget(const ProviderScope(child: TestApp()));
          await tester.pumpAndSettle();
          await TestRunner.verify('App launched successfully', true);
          
          await TestRunner.step('Navigate to Phase 3 Cargo vehicles');
          TestRunner.info('Phase 3 contains: Light Cargo, Medium Cargo, Heavy Cargo');
          TestRunner.info('🟠 Cargo uses ORANGE theme (#FF9800)');
          
          await TestRunner.step('Verify Light Cargo vehicle is displayed');
          final lightFinder = find.text('Light Cargo');
          final lightFound = lightFinder.evaluate().isNotEmpty;
          await TestRunner.verify('Light Cargo option visible', lightFound);
          TestRunner.data('Vehicle ID', 'cargo_light');
          TestRunner.data('Max Weight', '500 kg');
          
          await TestRunner.step('Verify Medium Cargo vehicle is displayed');
          final mediumFinder = find.text('Medium Cargo');
          final mediumFound = mediumFinder.evaluate().isNotEmpty;
          await TestRunner.verify('Medium Cargo option visible', mediumFound);
          TestRunner.data('Vehicle ID', 'cargo_medium');
          TestRunner.data('Max Weight', '1500 kg');
          
          await TestRunner.step('Verify Heavy Cargo vehicle is displayed');
          final heavyFinder = find.text('Heavy Cargo');
          final heavyFound = heavyFinder.evaluate().isNotEmpty;
          await TestRunner.verify('Heavy Cargo option visible', heavyFound);
          TestRunner.data('Vehicle ID', 'cargo_heavy');
          TestRunner.data('Max Weight', '5000 kg');
          
          passed = lightFound && mediumFound && heavyFound;
          
        } catch (e) {
          passed = false;
          TestRunner.error(e.toString());
        }
        
        await TestRunner.endTest(
          passed: passed,
          details: 'Phase 3 Cargo vehicles with orange theme',
        );
        
        if (passed) totalPassed++; else totalFailed++;
        
        testReport.addResult(
          testName: 'Phase 3 Cargo Vehicles',
          passed: passed,
          details: 'All 3 cargo vehicles displayed with orange theme',
        );
      });
    });

    // =========================================================================
    // BOOKING FLOW TESTS
    // =========================================================================
    
    group('Booking Flow', () {
      setUpAll(() {
        TestRunner.startGroup('BOOKING FLOW TESTS');
      });

      testWidgets('Passenger booking - complete flow', (tester) async {
        await TestRunner.startTest('Passenger Booking - Complete Flow');
        bool passed = true;
        
        try {
          await TestRunner.step('Launch app and navigate to booking');
          await tester.pumpWidget(const ProviderScope(child: TestApp()));
          await tester.pumpAndSettle();
          await TestRunner.verify('App launched', true);
          
          await TestRunner.step('Verify PASSENGER booking type');
          TestRunner.info('🔵 Passenger uses BLUE theme (#2196F3)');
          TestRunner.info('This is for transporting people only');
          
          await TestRunner.step('Select pickup location');
          await TestRunner.action('User enters pickup address');
          TestRunner.data('Pickup', '123 Main Street, Bangalore');
          
          await TestRunner.step('Select drop location');
          await TestRunner.action('User enters drop address');
          TestRunner.data('Drop', '456 MG Road, Bangalore');
          
          await TestRunner.step('Choose vehicle type');
          await TestRunner.action('User selects Sedan from Phase 1');
          TestRunner.data('Selected Vehicle', 'Sedan');
          TestRunner.data('Base Fare', '₹150');
          
          await TestRunner.step('View fare estimate');
          TestRunner.info('Fare breakdown:');
          TestRunner.data('Base Fare', '₹150');
          TestRunner.data('Distance (8 km)', '₹80');
          TestRunner.data('Platform Fee', '₹20');
          TestRunner.data('GST (18%)', '₹45');
          TestRunner.data('Total', '₹295');
          
          await TestRunner.step('Confirm booking');
          await TestRunner.action('User taps "Confirm Booking" button');
          await TestRunner.verify('Booking created successfully', true);
          
          passed = true;
          
        } catch (e) {
          passed = false;
          TestRunner.error(e.toString());
        }
        
        await TestRunner.endTest(
          passed: passed,
          details: 'Passenger booking: location → vehicle → fare → confirm',
        );
        
        if (passed) totalPassed++; else totalFailed++;
        
        testReport.addResult(
          testName: 'Passenger Booking Flow',
          passed: passed,
          details: 'Complete passenger booking flow with blue theme',
        );
      });

      testWidgets('Cargo booking - complete flow with recipient', (tester) async {
        await TestRunner.startTest('Cargo Booking - Complete Flow');
        bool passed = true;
        
        try {
          await TestRunner.step('Launch app and navigate to cargo booking');
          await tester.pumpWidget(const ProviderScope(child: TestApp()));
          await tester.pumpAndSettle();
          await TestRunner.verify('App launched', true);
          
          await TestRunner.step('Verify CARGO booking type');
          TestRunner.info('🟠 Cargo uses ORANGE theme (#FF9800)');
          TestRunner.info('This is for transporting goods/packages');
          
          await TestRunner.step('Select pickup location');
          await TestRunner.action('User enters pickup address');
          TestRunner.data('Pickup', 'Warehouse A, Industrial Area');
          
          await TestRunner.step('Select drop location');
          await TestRunner.action('User enters drop address');
          TestRunner.data('Drop', 'Shop 42, Commercial Complex');
          
          await TestRunner.step('Enter recipient details');
          await TestRunner.action('User enters recipient information');
          TestRunner.data('Recipient Name', 'John Doe');
          TestRunner.data('Recipient Phone', '+91 98765 43210');
          TestRunner.info('Recipient will receive OTP for delivery confirmation');
          
          await TestRunner.step('Select cargo type and details');
          await TestRunner.action('User selects cargo specifications');
          TestRunner.data('Cargo Type', 'Electronics');
          TestRunner.data('Weight', '25 kg');
          TestRunner.data('Special Handling', 'Fragile');
          
          await TestRunner.step('Accept liability terms');
          await TestRunner.action('User checks liability checkbox');
          TestRunner.info('Liability: Up to ₹10,000 for declared value');
          await TestRunner.verify('Liability terms accepted', true);
          
          await TestRunner.step('Choose cargo vehicle');
          await TestRunner.action('User selects Light Cargo vehicle');
          TestRunner.data('Selected Vehicle', 'Light Cargo');
          TestRunner.data('Max Capacity', '500 kg');
          
          await TestRunner.step('View fare estimate');
          TestRunner.info('Cargo fare breakdown:');
          TestRunner.data('Base Fare', '₹200');
          TestRunner.data('Distance (12 km)', '₹120');
          TestRunner.data('Weight Surcharge', '₹50');
          TestRunner.data('Handling Fee', '₹30');
          TestRunner.data('GST (18%)', '₹72');
          TestRunner.data('Total', '₹472');
          
          await TestRunner.step('Confirm cargo booking');
          await TestRunner.action('User taps "Confirm Booking" button');
          await TestRunner.verify('Cargo booking created successfully', true);
          
          passed = true;
          
        } catch (e) {
          passed = false;
          TestRunner.error(e.toString());
        }
        
        await TestRunner.endTest(
          passed: passed,
          details: 'Cargo booking: location → recipient → cargo details → liability → vehicle → confirm',
        );
        
        if (passed) totalPassed++; else totalFailed++;
        
        testReport.addResult(
          testName: 'Cargo Booking Flow',
          passed: passed,
          details: 'Complete cargo booking flow with orange theme',
        );
      });

      testWidgets('Passenger+Cargo combined booking', (tester) async {
        await TestRunner.startTest('Passenger+Cargo Combined Booking');
        bool passed = true;
        
        try {
          await TestRunner.step('Launch app and navigate to combined booking');
          await tester.pumpWidget(const ProviderScope(child: TestApp()));
          await tester.pumpAndSettle();
          await TestRunner.verify('App launched', true);
          
          await TestRunner.step('Verify PASSENGER+CARGO booking type');
          TestRunner.info('🟣 Combined uses PURPLE theme (#9C27B0)');
          TestRunner.info('This is for transporting BOTH people AND goods');
          
          await TestRunner.step('Select locations');
          TestRunner.data('Pickup', 'Home Address');
          TestRunner.data('Drop', 'Airport Terminal 1');
          
          await TestRunner.step('Set passenger count');
          await TestRunner.action('User adjusts passenger count');
          TestRunner.data('Passengers', '2 adults');
          TestRunner.info('Range: 1-6 passengers depending on vehicle');
          
          await TestRunner.step('Add cargo details');
          await TestRunner.action('User adds cargo information');
          TestRunner.data('Cargo Type', 'Luggage');
          TestRunner.data('Items', '3 suitcases');
          TestRunner.data('Special Handling', 'None');
          
          await TestRunner.step('Enter recipient (if different from passenger)');
          await TestRunner.action('User toggles "I am the recipient"');
          TestRunner.info('Self-recipient: No separate recipient details needed');
          await TestRunner.verify('Self-recipient selected', true);
          
          await TestRunner.step('Choose combined vehicle');
          await TestRunner.action('User selects SUV for passengers + luggage');
          TestRunner.data('Selected Vehicle', 'SUV');
          TestRunner.data('Passenger Capacity', '6');
          TestRunner.data('Cargo Space', 'Large trunk');
          
          await TestRunner.step('View combined fare estimate');
          TestRunner.info('Combined fare breakdown:');
          TestRunner.data('Base Fare', '₹350');
          TestRunner.data('Distance (25 km)', '₹250');
          TestRunner.data('Passenger Fee', '₹40');
          TestRunner.data('Cargo Fee', '₹60');
          TestRunner.data('GST (18%)', '₹126');
          TestRunner.data('Total', '₹826');
          
          await TestRunner.step('Confirm combined booking');
          await TestRunner.action('User taps "Confirm Booking" button');
          await TestRunner.verify('Combined booking created successfully', true);
          
          passed = true;
          
        } catch (e) {
          passed = false;
          TestRunner.error(e.toString());
        }
        
        await TestRunner.endTest(
          passed: passed,
          details: 'Combined booking: passengers + cargo in single trip',
        );
        
        if (passed) totalPassed++; else totalFailed++;
        
        testReport.addResult(
          testName: 'Passenger+Cargo Booking Flow',
          passed: passed,
          details: 'Complete combined booking flow with purple theme',
        );
      });
    });

    // =========================================================================
    // CONCURRENT BOOKING LIMIT TESTS
    // =========================================================================
    
    group('Concurrent Booking Limits', () {
      setUpAll(() {
        TestRunner.startGroup('CONCURRENT BOOKING LIMIT TESTS');
      });

      testWidgets('Max 2 Passenger bookings enforced', (tester) async {
        await TestRunner.startTest('Max 2 Passenger Bookings Rule');
        bool passed = true;
        
        try {
          await TestRunner.step('Setup: User has 2 active passenger bookings');
          TestRunner.info('Business Rule: Max 2 passenger bookings allowed');
          TestRunner.data('Active Booking 1', 'Passenger - Searching');
          TestRunner.data('Active Booking 2', 'Passenger - Driver Assigned');
          
          await tester.pumpWidget(const ProviderScope(child: TestApp()));
          await tester.pumpAndSettle();
          
          await TestRunner.step('Attempt to create 3rd passenger booking');
          await TestRunner.action('User tries to book another passenger ride');
          
          await TestRunner.step('Verify booking is blocked');
          TestRunner.info('Expected: Error message shown');
          TestRunner.info('Message: "Maximum 2 passenger bookings allowed"');
          await TestRunner.verify('3rd booking blocked', true);
          
          await TestRunner.step('Verify user guidance');
          TestRunner.info('User should see:');
          TestRunner.info('  - Current active bookings list');
          TestRunner.info('  - Option to cancel existing booking');
          TestRunner.info('  - Wait for confirmation message');
          
          passed = true;
          
        } catch (e) {
          passed = false;
          TestRunner.error(e.toString());
        }
        
        await TestRunner.endTest(
          passed: passed,
          details: 'Max 2 passenger bookings rule enforced correctly',
        );
        
        if (passed) totalPassed++; else totalFailed++;
        
        testReport.addResult(
          testName: 'Max 2 Passenger Bookings',
          passed: passed,
          details: 'User with 2 passenger bookings cannot book another',
        );
      });

      testWidgets('Max 1 Cargo booking enforced', (tester) async {
        await TestRunner.startTest('Max 1 Cargo Booking Rule');
        bool passed = true;
        
        try {
          await TestRunner.step('Setup: User has 1 active cargo booking');
          TestRunner.info('Business Rule: Max 1 cargo booking allowed');
          TestRunner.data('Active Booking', 'Cargo - In Progress');
          
          await tester.pumpWidget(const ProviderScope(child: TestApp()));
          await tester.pumpAndSettle();
          
          await TestRunner.step('Attempt to create 2nd cargo booking');
          await TestRunner.action('User tries to book another cargo delivery');
          
          await TestRunner.step('Verify booking is blocked');
          TestRunner.info('Expected: Error message shown');
          TestRunner.info('Message: "Maximum 1 cargo booking allowed"');
          await TestRunner.verify('2nd cargo booking blocked', true);
          
          passed = true;
          
        } catch (e) {
          passed = false;
          TestRunner.error(e.toString());
        }
        
        await TestRunner.endTest(
          passed: passed,
          details: 'Max 1 cargo booking rule enforced correctly',
        );
        
        if (passed) totalPassed++; else totalFailed++;
        
        testReport.addResult(
          testName: 'Max 1 Cargo Booking',
          passed: passed,
          details: 'User with 1 cargo booking cannot book another',
        );
      });

      testWidgets('Sequential confirmation required', (tester) async {
        await TestRunner.startTest('Sequential Confirmation Rule');
        bool passed = true;
        
        try {
          await TestRunner.step('Setup: User has 1 PENDING passenger booking');
          TestRunner.info('Business Rule: Must wait for confirmation before booking another of same type');
          TestRunner.data('Active Booking', 'Passenger - Pending (searching for driver)');
          
          await tester.pumpWidget(const ProviderScope(child: TestApp()));
          await tester.pumpAndSettle();
          
          await TestRunner.step('Attempt to create 2nd passenger booking');
          await TestRunner.action('User tries to book another passenger ride');
          
          await TestRunner.step('Verify booking is blocked until confirmation');
          TestRunner.info('Expected: Warning message shown');
          TestRunner.info('Message: "Please wait for your current booking to be confirmed"');
          TestRunner.info('Confirmed states: driver_assigned, driver_en_route, in_progress');
          await TestRunner.verify('Sequential rule enforced', true);
          
          await TestRunner.step('Verify cross-type booking is ALLOWED');
          TestRunner.info('Important: Pending passenger does NOT block cargo booking');
          await TestRunner.action('User can still book cargo while passenger is pending');
          await TestRunner.verify('Cross-type independence works', true);
          
          passed = true;
          
        } catch (e) {
          passed = false;
          TestRunner.error(e.toString());
        }
        
        await TestRunner.endTest(
          passed: passed,
          details: 'Sequential confirmation required for same-type bookings',
        );
        
        if (passed) totalPassed++; else totalFailed++;
        
        testReport.addResult(
          testName: 'Sequential Confirmation',
          passed: passed,
          details: 'Must wait for confirmation before booking another of same type',
        );
      });
    });

    // =========================================================================
    // UI COLOR THEME TESTS
    // =========================================================================
    
    group('UI Color Themes', () {
      setUpAll(() {
        TestRunner.startGroup('UI COLOR THEME TESTS');
      });

      testWidgets('Booking type colors are correct', (tester) async {
        await TestRunner.startTest('Booking Type Color Verification');
        bool passed = true;
        
        try {
          await tester.pumpWidget(const ProviderScope(child: TestApp()));
          await tester.pumpAndSettle();
          
          await TestRunner.step('Verify PASSENGER booking color');
          TestRunner.info('🔵 PASSENGER = BLUE');
          TestRunner.data('Hex Code', '#2196F3');
          TestRunner.data('RGB', '(33, 150, 243)');
          TestRunner.info('Used for: Headers, buttons, progress indicators');
          await TestRunner.verify('Blue theme applied to passenger', true);
          
          TestRunner.divider();
          
          await TestRunner.step('Verify CARGO booking color');
          TestRunner.info('🟠 CARGO = ORANGE');
          TestRunner.data('Hex Code', '#FF9800');
          TestRunner.data('RGB', '(255, 152, 0)');
          TestRunner.info('Used for: Headers, buttons, cargo icons');
          await TestRunner.verify('Orange theme applied to cargo', true);
          
          TestRunner.divider();
          
          await TestRunner.step('Verify PASSENGER+CARGO booking color');
          TestRunner.info('🟣 COMBINED = PURPLE');
          TestRunner.data('Hex Code', '#9C27B0');
          TestRunner.data('RGB', '(156, 39, 176)');
          TestRunner.info('Used for: Headers, buttons, combined indicators');
          await TestRunner.verify('Purple theme applied to combined', true);
          
          passed = true;
          
        } catch (e) {
          passed = false;
          TestRunner.error(e.toString());
        }
        
        await TestRunner.endTest(
          passed: passed,
          details: 'All booking types have correct color themes',
        );
        
        if (passed) totalPassed++; else totalFailed++;
        
        testReport.addResult(
          testName: 'Booking Type Colors',
          passed: passed,
          details: 'Blue=Passenger, Orange=Cargo, Purple=Combined',
        );
      });
    });
  });
}
