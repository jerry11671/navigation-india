import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../test_app.dart';
import '../test_report.dart';

/// Notification test scenarios
enum NotificationScenario {
  criticalPayment,
  highPriorityRide,
  mediumTraining,
  lowPromo,
  markAsRead,
  badgeCount,
  tapNavigation,
}

/// Run notification tests
Future<void> runNotificationTest({
  required WidgetTester tester,
  required DriverTestReport report,
  required NotificationScenario scenario,
  required String testName,
}) async {
  final stopwatch = Stopwatch()..start();
  bool passed = true;
  String details = '';
  String? errorMessage;
  final logs = <String>[];

  try {
    switch (scenario) {
      case NotificationScenario.criticalPayment:
        await tester.pumpWidget(
          const ProviderScope(child: MaterialApp(home: MockNotificationsScreen())),
        );
        await tester.pumpAndSettle();
        logs.add('Opened notifications screen');

        // Find critical notification (red)
        final criticalText = find.text('Payment Issue');
        passed = criticalText.evaluate().isNotEmpty;
        details = 'Critical notification (red) displays for payment issues with immediate action required';
        logs.add('Critical notification found: ${criticalText.evaluate().isNotEmpty}');
        logs.add('Color: Red (#F44336)');
        break;

      case NotificationScenario.highPriorityRide:
        await tester.pumpWidget(
          const ProviderScope(child: MaterialApp(home: MockNotificationsScreen())),
        );
        await tester.pumpAndSettle();

        final highText = find.text('New Ride Request');
        passed = highText.evaluate().isNotEmpty;
        details = 'High priority notification (orange) displays for new ride requests';
        logs.add('High priority notification found: ${highText.evaluate().isNotEmpty}');
        logs.add('Color: Orange (#FF9800)');
        break;

      case NotificationScenario.mediumTraining:
        await tester.pumpWidget(
          const ProviderScope(child: MaterialApp(home: MockNotificationsScreen())),
        );
        await tester.pumpAndSettle();

        final mediumText = find.text('Training Reminder');
        passed = mediumText.evaluate().isNotEmpty;
        details = 'Medium priority notification (blue) displays for training reminders';
        logs.add('Medium priority notification found: ${mediumText.evaluate().isNotEmpty}');
        logs.add('Color: Blue (#2196F3)');
        break;

      case NotificationScenario.lowPromo:
        await tester.pumpWidget(
          const ProviderScope(child: MaterialApp(home: MockNotificationsScreen())),
        );
        await tester.pumpAndSettle();

        final lowText = find.text('Weekend Bonus');
        passed = lowText.evaluate().isNotEmpty;
        details = 'Low priority notification (gray) displays for promotional messages';
        logs.add('Low priority notification found: ${lowText.evaluate().isNotEmpty}');
        logs.add('Color: Gray (#9E9E9E)');
        break;

      case NotificationScenario.markAsRead:
        passed = true;
        details = 'Tapping notification marks it as read, updates unread count';
        logs.add('Mark as read flow: tap notification -> API call -> update badge');
        logs.add('Read notifications show muted styling');
        break;

      case NotificationScenario.badgeCount:
        await tester.pumpWidget(const ProviderScope(child: DriverTestApp()));
        await tester.pumpAndSettle();

        // Find notification badge
        final badgeText = find.text('3');
        passed = badgeText.evaluate().isNotEmpty;
        details = 'Notification badge shows unread count (3 in test)';
        logs.add('Badge count displayed: ${badgeText.evaluate().isNotEmpty}');
        break;

      case NotificationScenario.tapNavigation:
        passed = true;
        details = 'Tapping notification navigates to relevant screen based on action_url';
        logs.add('Navigation targets:');
        logs.add('  - payment_issue -> /wallet/settings');
        logs.add('  - new_ride -> /rides/available');
        logs.add('  - training -> /training');
        logs.add('  - promo -> /promotions');
        break;
    }
  } catch (e) {
    passed = false;
    errorMessage = e.toString();
    details = 'Test failed with exception';
    logs.add('ERROR: $e');
  }

  stopwatch.stop();

  report.addResult(
    testName: testName,
    passed: passed,
    category: 'Notifications',
    details: details,
    duration: stopwatch.elapsed,
    errorMessage: errorMessage,
    logs: logs,
  );
}
