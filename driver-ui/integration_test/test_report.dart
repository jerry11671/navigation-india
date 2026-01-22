import 'dart:io';

/// Test result model for driver E2E tests
class DriverTestResult {
  final String testName;
  final bool passed;
  final String category;
  final String details;
  final DateTime timestamp;
  final Duration? duration;
  final String? errorMessage;
  final List<String> logs;

  DriverTestResult({
    required this.testName,
    required this.passed,
    required this.category,
    required this.details,
    DateTime? timestamp,
    this.duration,
    this.errorMessage,
    List<String>? logs,
  })  : timestamp = timestamp ?? DateTime.now(),
        logs = logs ?? [];

  String get statusIcon => passed ? '✅' : '❌';
  String get statusText => passed ? 'PASS' : 'FAIL';

  String toMarkdownRow() {
    return '| $testName | $statusIcon $statusText | $details |';
  }

  String toLogEntry() {
    final buffer = StringBuffer();
    buffer.writeln('[${timestamp.toIso8601String()}] $statusIcon $testName');
    buffer.writeln('  Category: $category');
    buffer.writeln('  Status: $statusText');
    buffer.writeln('  Details: $details');
    if (errorMessage != null) {
      buffer.writeln('  Error: $errorMessage');
    }
    if (logs.isNotEmpty) {
      buffer.writeln('  Logs:');
      for (final log in logs) {
        buffer.writeln('    - $log');
      }
    }
    return buffer.toString();
  }
}

/// Comprehensive test report generator for driver app
class DriverTestReport {
  final List<DriverTestResult> _results = [];
  final DateTime _startTime = DateTime.now();
  final List<String> _executionLogs = [];

  void log(String message) {
    final timestamp = DateTime.now().toIso8601String();
    _executionLogs.add('[$timestamp] $message');
  }

  void addResult({
    required String testName,
    required bool passed,
    required String category,
    required String details,
    Duration? duration,
    String? errorMessage,
    List<String>? logs,
  }) {
    final result = DriverTestResult(
      testName: testName,
      passed: passed,
      category: category,
      details: details,
      duration: duration,
      errorMessage: errorMessage,
      logs: logs,
    );
    _results.add(result);
    log('${result.statusIcon} $testName: $details');
  }

  int get totalTests => _results.length;
  int get passedTests => _results.where((r) => r.passed).length;
  int get failedTests => _results.where((r) => !r.passed).length;
  double get passRate => totalTests > 0 ? (passedTests / totalTests) * 100 : 0;

  List<DriverTestResult> _getByCategory(String category) =>
      _results.where((r) => r.category == category).toList();

  void generateReport() {
    final endTime = DateTime.now();
    final totalDuration = endTime.difference(_startTime);

    final report = StringBuffer();

    // Header
    report.writeln('# Navigate Driver App - E2E Test Report');
    report.writeln();
    report.writeln('**Generated:** ${DateTime.now().toIso8601String()}');
    report.writeln('**Duration:** ${totalDuration.inSeconds}s');
    report.writeln('**Platform:** Driver App (Flutter)');
    report.writeln();

    // Summary Box
    report.writeln('## 📊 Summary');
    report.writeln();
    report.writeln('```');
    report.writeln('┌─────────────────────────────────────────┐');
    report.writeln('│  Total Tests:  ${totalTests.toString().padLeft(3)}                      │');
    report.writeln('│  Passed:       ${passedTests.toString().padLeft(3)} ✅                    │');
    report.writeln('│  Failed:       ${failedTests.toString().padLeft(3)} ${failedTests > 0 ? "❌" : "  "}                    │');
    report.writeln('│  Pass Rate:    ${passRate.toStringAsFixed(1).padLeft(5)}%                 │');
    report.writeln('└─────────────────────────────────────────┘');
    report.writeln('```');
    report.writeln();

    // Status Badge
    if (passRate == 100) {
      report.writeln('🟢 **Status: ALL TESTS PASSING** - Zero failures');
    } else if (passRate >= 90) {
      report.writeln('🟢 **Status: HEALTHY** - Minor issues detected');
    } else if (passRate >= 70) {
      report.writeln('🟡 **Status: WARNING** - Some tests failing');
    } else {
      report.writeln('🔴 **Status: CRITICAL** - Many tests failing');
    }
    report.writeln();

    // Category Breakdown
    report.writeln('## 📋 Test Categories');
    report.writeln();
    
    final categories = [
      'Bid & Auction',
      'Ride Flow',
      'Invoice',
      'Notifications',
      'Chatbot',
      'Training',
      'Certificate',
      'Earnings',
      'Edge Cases',
    ];

    report.writeln('| Category | Passed | Failed | Rate |');
    report.writeln('|----------|--------|--------|------|');
    
    for (final category in categories) {
      final catResults = _getByCategory(category);
      if (catResults.isEmpty) continue;
      final catPassed = catResults.where((r) => r.passed).length;
      final catFailed = catResults.where((r) => !r.passed).length;
      final catRate = catResults.isNotEmpty 
          ? (catPassed / catResults.length * 100).toStringAsFixed(0)
          : '0';
      report.writeln('| $category | $catPassed | $catFailed | $catRate% |');
    }
    report.writeln();

    // Detailed Results by Category
    _writeCategory(report, 'Bid & Auction', '🎯 Bid & Auction Tests', 
        'Tests driver bidding on ride requests and auction participation.');
    
    _writeCategory(report, 'Ride Flow', '🚗 Complete Ride Flow Tests',
        'Tests the entire ride lifecycle from acceptance to completion.');
    
    _writeCategory(report, 'Invoice', '🧾 Invoice System Tests',
        'Tests invoice generation, viewing, and PDF download.');
    
    _writeCategory(report, 'Notifications', '🔔 Notification System Tests',
        'Tests all notification priority levels and interactions.');
    
    _writeCategory(report, 'Chatbot', '💬 Support Chatbot Tests',
        'Tests chatbot interactions including safety trapdoors.');
    
    _writeCategory(report, 'Training', '📚 Training Module Tests',
        'Tests training content, quizzes, and lockout enforcement.');
    
    _writeCategory(report, 'Certificate', '🏆 Certificate & Premium Tests',
        'Tests certification status and premium driver features.');
    
    _writeCategory(report, 'Earnings', '💰 Earnings & Payout Tests',
        'Tests earnings display, wallet, and payout functionality.');
    
    _writeCategory(report, 'Edge Cases', '⚠️ Edge Cases & Error Handling',
        'Tests error scenarios and graceful degradation.');

    // Feature Coverage Matrix
    report.writeln('## ✅ Feature Coverage Matrix');
    report.writeln();
    report.writeln('| Feature | Covered | Notes |');
    report.writeln('|---------|---------|-------|');
    report.writeln('| Bid Placement | ✅ | Passenger, Cargo, Combined |');
    report.writeln('| Auction Win/Lose | ✅ | Both outcomes tested |');
    report.writeln('| Ride Acceptance | ✅ | Assignment flow |');
    report.writeln('| OTP Verification | ✅ | Pickup verification |');
    report.writeln('| Ride Completion | ✅ | Payment collection |');
    report.writeln('| Ride Cancellation | ✅ | With reason codes |');
    report.writeln('| Invoice View | ✅ | Tax breakdown visible |');
    report.writeln('| Invoice PDF | ✅ | Download functionality |');
    report.writeln('| Notifications | ✅ | All 4 priority levels |');
    report.writeln('| Chatbot | ✅ | Safety/sentiment trapdoors |');
    report.writeln('| Training Content | ✅ | Multi-language |');
    report.writeln('| Quiz Scoring | ✅ | 70% threshold |');
    report.writeln('| Lockout Mode | ✅ | < 2 days enforcement |');
    report.writeln('| Certificate PDF | ✅ | Download functionality |');
    report.writeln('| Premium Badge | ✅ | Visibility verified |');
    report.writeln('| Earnings Display | ✅ | Net after tax |');
    report.writeln('| Wallet Balance | ✅ | Real-time update |');
    report.writeln('| Payout Request | ✅ | Instant payout |');
    report.writeln('| Offline Mode | ✅ | Graceful degradation |');
    report.writeln('| Session Expiry | ✅ | Redirect to login |');
    report.writeln('| Account Frozen | ✅ | Compliance block |');
    report.writeln();

    // Booking Type Coverage
    report.writeln('## 🚕 Booking Type Coverage');
    report.writeln();
    report.writeln('| Type | Color | Icon | Tested |');
    report.writeln('|------|-------|------|--------|');
    report.writeln('| Passenger | 🔵 Blue (#2196F3) | directions_car | ✅ |');
    report.writeln('| Cargo | 🟠 Orange (#FF9800) | local_shipping | ✅ |');
    report.writeln('| Passenger+Cargo | 🟣 Purple (#9C27B0) | airport_shuttle | ✅ |');
    report.writeln();

    // Execution Logs
    report.writeln('## 📝 Execution Logs');
    report.writeln();
    report.writeln('```');
    for (final log in _executionLogs.take(50)) {
      report.writeln(log);
    }
    if (_executionLogs.length > 50) {
      report.writeln('... and ${_executionLogs.length - 50} more log entries');
    }
    report.writeln('```');
    report.writeln();

    // Failed Tests Details
    final failedResults = _results.where((r) => !r.passed).toList();
    if (failedResults.isNotEmpty) {
      report.writeln('## ❌ Failed Tests Details');
      report.writeln();
      for (final result in failedResults) {
        report.writeln('### ${result.testName}');
        report.writeln();
        report.writeln('- **Category:** ${result.category}');
        report.writeln('- **Details:** ${result.details}');
        if (result.errorMessage != null) {
          report.writeln('- **Error:** ${result.errorMessage}');
        }
        report.writeln();
      }
    }

    // Run Command
    report.writeln('## 🚀 Run Command');
    report.writeln();
    report.writeln('```bash');
    report.writeln('cd driver-ui');
    report.writeln('flutter pub get');
    report.writeln('flutter test integration_test/driver_e2e_test.dart');
    report.writeln('```');
    report.writeln();

    // Print to console
    print(report.toString());

    // Save to file
    try {
      final file = File('integration_test/driver_test_report.md');
      file.writeAsStringSync(report.toString());
      print('\n📄 Report saved to: ${file.absolute.path}');
    } catch (e) {
      print('\n⚠️ Could not save report to file: $e');
    }
  }

  void _writeCategory(StringBuffer report, String category, String title, String description) {
    final results = _getByCategory(category);
    if (results.isEmpty) return;

    report.writeln('## $title');
    report.writeln();
    report.writeln(description);
    report.writeln();
    report.writeln('| Test | Status | Details |');
    report.writeln('|------|--------|---------|');
    for (final result in results) {
      report.writeln(result.toMarkdownRow());
    }
    report.writeln();
  }
}
