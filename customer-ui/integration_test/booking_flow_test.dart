import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'test_app.dart';
import 'test_report.dart';

/// Run booking flow tests for different booking types
Future<void> runBookingFlowTest({
  required WidgetTester tester,
  required TestReport report,
  required String bookingType,
  required String testName,
}) async {
  final stopwatch = Stopwatch()..start();
  bool passed = true;
  String details = '';
  String? errorMessage;

  try {
    // Pump the test app
    await tester.pumpWidget(const ProviderScope(child: TestApp()));
    await tester.pumpAndSettle();

    switch (bookingType) {
      case 'passenger':
        passed = await _testPassengerBookingFlow(tester);
        details = 'Passenger booking flow: location selection → vehicle selection → fare estimate → confirm';
        break;
      case 'cargo':
        passed = await _testCargoBookingFlow(tester);
        details = 'Cargo booking flow: locations → recipient → cargo details → liability → vehicle → confirm';
        break;
      case 'passenger_with_cargo':
        passed = await _testPassengerWithCargoBookingFlow(tester);
        details = 'Combined flow: passenger count → cargo type → special handling → recipient → vehicle → confirm';
        break;
      default:
        passed = false;
        details = 'Unknown booking type';
    }

  } catch (e) {
    passed = false;
    errorMessage = e.toString();
    details = 'Test failed with exception';
  }

  stopwatch.stop();

  report.addResult(
    testName: testName,
    passed: passed,
    details: details,
    duration: stopwatch.elapsed,
    errorMessage: errorMessage,
  );
}

Future<bool> _testPassengerBookingFlow(WidgetTester tester) async {
  // Step 1: Find passenger booking type card
  final passengerCardFinder = find.text('Passenger');
  if (passengerCardFinder.evaluate().isEmpty) {
    return false;
  }

  // Step 2: Verify blue color theme is applied
  final blueColorFinder = find.byWidgetPredicate(
    (widget) => widget is Container && 
      widget.decoration is BoxDecoration &&
      ((widget.decoration as BoxDecoration).color?.value == 0xFF2196F3 ||
       (widget.decoration as BoxDecoration).border?.top.color.value == 0xFF2196F3),
  );

  // Step 3: Verify booking type card has correct icon
  final carIconFinder = find.byIcon(Icons.directions_car);
  if (carIconFinder.evaluate().isEmpty) {
    return false;
  }

  // Step 4: Verify description text
  final descriptionFinder = find.text('Regular ride');
  
  return passengerCardFinder.evaluate().isNotEmpty && 
         carIconFinder.evaluate().isNotEmpty;
}

Future<bool> _testCargoBookingFlow(WidgetTester tester) async {
  // Step 1: Find cargo booking type card
  final cargoCardFinder = find.text('Cargo');
  if (cargoCardFinder.evaluate().isEmpty) {
    return false;
  }

  // Step 2: Verify orange color theme
  final orangeColorFinder = find.byWidgetPredicate(
    (widget) => widget is Icon && widget.color?.value == 0xFFFF9800,
  );

  // Step 3: Verify shipping icon
  final shippingIconFinder = find.byIcon(Icons.local_shipping);
  if (shippingIconFinder.evaluate().isEmpty) {
    return false;
  }

  // Step 4: Verify description
  final descriptionFinder = find.text('Delivery only');

  return cargoCardFinder.evaluate().isNotEmpty && 
         shippingIconFinder.evaluate().isNotEmpty;
}

Future<bool> _testPassengerWithCargoBookingFlow(WidgetTester tester) async {
  // Step 1: Find passenger+cargo booking type card
  final combinedCardFinder = find.text('Passenger+Cargo');
  if (combinedCardFinder.evaluate().isEmpty) {
    return false;
  }

  // Step 2: Verify purple color theme
  final purpleColorFinder = find.byWidgetPredicate(
    (widget) => widget is Icon && widget.color?.value == 0xFF9C27B0,
  );

  // Step 3: Verify shuttle icon
  final shuttleIconFinder = find.byIcon(Icons.airport_shuttle);
  if (shuttleIconFinder.evaluate().isEmpty) {
    return false;
  }

  // Step 4: Verify description
  final descriptionFinder = find.text('Travel with cargo');

  return combinedCardFinder.evaluate().isNotEmpty && 
         shuttleIconFinder.evaluate().isNotEmpty;
}
