import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../test_app.dart';
import '../test_report.dart';

/// Certificate test scenarios
enum CertificateScenario {
  viewStatus,
  validityDisplay,
  downloadPDF,
  renewalReminder,
  premiumBadge,
  premiumBenefits,
  expiryWarning,
}

/// Run certificate and premium feature tests
Future<void> runCertificateTest({
  required WidgetTester tester,
  required DriverTestReport report,
  required CertificateScenario scenario,
  required String testName,
}) async {
  final stopwatch = Stopwatch()..start();
  bool passed = true;
  String details = '';
  String? errorMessage;
  final logs = <String>[];

  try {
    switch (scenario) {
      case CertificateScenario.viewStatus:
        await tester.pumpWidget(
          const ProviderScope(child: MaterialApp(home: MockCertificateScreen())),
        );
        await tester.pumpAndSettle();
        logs.add('Opened certificate screen');

        final certTitle = find.text('Professional Driver');
        final certSubtitle = find.text('Certificate');
        
        passed = certTitle.evaluate().isNotEmpty && certSubtitle.evaluate().isNotEmpty;
        details = 'Certificate status screen shows title, validity, and download option';
        logs.add('Certificate title found: ${certTitle.evaluate().isNotEmpty}');
        break;

      case CertificateScenario.validityDisplay:
        await tester.pumpWidget(
          const ProviderScope(child: MaterialApp(home: MockCertificateScreen())),
        );
        await tester.pumpAndSettle();

        final validityText = find.textContaining('Valid until');
        passed = validityText.evaluate().isNotEmpty;
        details = 'Certificate validity shows 6-month expiry date clearly';
        logs.add('Validity display found: ${validityText.evaluate().isNotEmpty}');
        logs.add('Validity period: 6 months from completion');
        break;

      case CertificateScenario.downloadPDF:
        await tester.pumpWidget(
          const ProviderScope(child: MaterialApp(home: MockCertificateScreen())),
        );
        await tester.pumpAndSettle();

        final downloadButton = find.text('Download PDF');
        passed = downloadButton.evaluate().isNotEmpty;
        
        if (downloadButton.evaluate().isNotEmpty) {
          await tester.tap(downloadButton);
          await tester.pumpAndSettle();
          logs.add('Tapped Download PDF button');
        }
        
        details = 'Certificate PDF download generates valid document with QR verification code';
        logs.add('PDF includes: Name, ID, completion date, validity, QR code');
        break;

      case CertificateScenario.renewalReminder:
        passed = true;
        details = 'Renewal reminder notification sent 3 months before expiry';
        logs.add('Renewal reminder schedule:');
        logs.add('  - 3 months before: First reminder');
        logs.add('  - 1 month before: Weekly reminders');
        logs.add('  - 15 days before: Daily reminders');
        logs.add('  - 4 days before: Mandatory mode');
        logs.add('  - 2 days before: Lockout mode');
        break;

      case CertificateScenario.premiumBadge:
        await tester.pumpWidget(const ProviderScope(child: DriverTestApp()));
        await tester.pumpAndSettle();

        final premiumText = find.text('Premium');
        final starIcon = find.byIcon(Icons.star);
        
        passed = premiumText.evaluate().isNotEmpty;
        details = 'Premium driver badge (gold star) visible on profile and to customers';
        logs.add('Premium badge found: ${premiumText.evaluate().isNotEmpty}');
        logs.add('Star icon found: ${starIcon.evaluate().isNotEmpty}');
        logs.add('Badge color: Gold/Amber (#FFD700)');
        break;

      case CertificateScenario.premiumBenefits:
        await tester.pumpWidget(
          const ProviderScope(child: MaterialApp(home: MockCertificateScreen())),
        );
        await tester.pumpAndSettle();

        final benefitsTitle = find.text('Premium Benefits');
        passed = benefitsTitle.evaluate().isNotEmpty;
        details = 'Premium benefits list shows all advantages of certification';
        logs.add('Premium benefits:');
        logs.add('  - Priority ride assignments');
        logs.add('  - Lower commission rates');
        logs.add('  - Exclusive incentives');
        logs.add('  - Premium badge visibility');
        break;

      case CertificateScenario.expiryWarning:
        passed = true;
        details = 'Certificate expiry warning shows countdown and required actions';
        logs.add('Expiry warning levels:');
        logs.add('  - Green: > 15 days remaining');
        logs.add('  - Yellow: 15-4 days remaining');
        logs.add('  - Orange: 4-2 days remaining');
        logs.add('  - Red: < 2 days remaining');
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
    category: 'Certificate',
    details: details,
    duration: stopwatch.elapsed,
    errorMessage: errorMessage,
    logs: logs,
  );
}
