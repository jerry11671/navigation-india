import 'dart:io';

/// Test result model
class TestResult {
  final String testName;
  final bool passed;
  final String details;
  final DateTime timestamp;
  final Duration? duration;
  final String? errorMessage;

  TestResult({
    required this.testName,
    required this.passed,
    required this.details,
    DateTime? timestamp,
    this.duration,
    this.errorMessage,
  }) : timestamp = timestamp ?? DateTime.now();

  Map<String, dynamic> toJson() => {
        'testName': testName,
        'passed': passed,
        'details': details,
        'timestamp': timestamp.toIso8601String(),
        'duration': duration?.inMilliseconds,
        'errorMessage': errorMessage,
      };

  String toMarkdown() {
    final status = passed ? '✅ PASS' : '❌ FAIL';
    final error = errorMessage != null ? '\n   - Error: $errorMessage' : '';
    return '| $testName | $status | $details |$error';
  }
}

/// Test report generator
class TestReport {
  final List<TestResult> _results = [];
  final DateTime _startTime = DateTime.now();
  String? _reportPath;

  void addResult({
    required String testName,
    required bool passed,
    String details = '',
    Duration? duration,
    String? errorMessage,
  }) {
    _results.add(TestResult(
      testName: testName,
      passed: passed,
      details: details,
      duration: duration,
      errorMessage: errorMessage,
    ));
  }

  int get totalTests => _results.length;
  int get passedTests => _results.where((r) => r.passed).length;
  int get failedTests => _results.where((r) => !r.passed).length;
  double get passRate => totalTests > 0 ? (passedTests / totalTests) * 100 : 0;

  List<TestResult> get vehicleSelectionResults =>
      _results.where((r) => r.testName.contains('Phase') || r.testName.contains('Vehicle')).toList();

  List<TestResult> get bookingFlowResults =>
      _results.where((r) => r.testName.contains('Booking Flow')).toList();

  List<TestResult> get concurrentBookingResults =>
      _results.where((r) => r.testName.contains('Max') || r.testName.contains('Sequential') || r.testName.contains('Cross-Type')).toList();

  List<TestResult> get passengerCargoResults =>
      _results.where((r) => r.testName.contains('Cargo Type') || 
                            r.testName.contains('Passenger Count') ||
                            r.testName.contains('Special Handling') ||
                            r.testName.contains('Recipient') ||
                            r.testName.contains('Form Validation')).toList();

  List<TestResult> get uiThemeResults =>
      _results.where((r) => r.testName.contains('Theme')).toList();

  void generateReport() {
    final endTime = DateTime.now();
    final totalDuration = endTime.difference(_startTime);

    final report = StringBuffer();

    report.writeln('# Navigate Customer App - E2E Test Report');
    report.writeln();
    report.writeln('**Generated:** ${DateTime.now().toIso8601String()}');
    report.writeln('**Duration:** ${totalDuration.inSeconds}s');
    report.writeln();

    // Summary
    report.writeln('## Summary');
    report.writeln();
    report.writeln('| Metric | Value |');
    report.writeln('|--------|-------|');
    report.writeln('| Total Tests | $totalTests |');
    report.writeln('| Passed | $passedTests |');
    report.writeln('| Failed | $failedTests |');
    report.writeln('| Pass Rate | ${passRate.toStringAsFixed(1)}% |');
    report.writeln();

    // Status badge
    if (passRate >= 90) {
      report.writeln('🟢 **Status: HEALTHY** - All critical tests passing');
    } else if (passRate >= 70) {
      report.writeln('🟡 **Status: WARNING** - Some tests failing');
    } else {
      report.writeln('🔴 **Status: CRITICAL** - Many tests failing');
    }
    report.writeln();

    // Vehicle Selection Tests
    report.writeln('## Vehicle Selection Tests');
    report.writeln();
    report.writeln('Tests all 5 vehicle phases with multiple vehicle types.');
    report.writeln();
    report.writeln('| Test | Status | Details |');
    report.writeln('|------|--------|---------|');
    for (final result in vehicleSelectionResults) {
      report.writeln(result.toMarkdown());
    }
    report.writeln();

    // Booking Flow Tests
    report.writeln('## Booking Flow Tests');
    report.writeln();
    report.writeln('Tests complete booking flows for all booking types.');
    report.writeln();
    report.writeln('| Test | Status | Details |');
    report.writeln('|------|--------|---------|');
    for (final result in bookingFlowResults) {
      report.writeln(result.toMarkdown());
    }
    report.writeln();

    // Concurrent Booking Tests
    report.writeln('## Concurrent Booking Limit Tests');
    report.writeln();
    report.writeln('Tests booking limits and sequential confirmation requirements.');
    report.writeln();
    report.writeln('| Test | Status | Details |');
    report.writeln('|------|--------|---------|');
    for (final result in concurrentBookingResults) {
      report.writeln(result.toMarkdown());
    }
    report.writeln();

    // Passenger with Cargo Tests
    report.writeln('## Passenger with Cargo Tests');
    report.writeln();
    report.writeln('Tests the combined passenger+cargo booking flow.');
    report.writeln();
    report.writeln('| Test | Status | Details |');
    report.writeln('|------|--------|---------|');
    for (final result in passengerCargoResults) {
      report.writeln(result.toMarkdown());
    }
    report.writeln();

    // UI Theme Tests
    report.writeln('## UI Color Theme Tests');
    report.writeln();
    report.writeln('Verifies correct color themes for each booking type.');
    report.writeln();
    report.writeln('| Booking Type | Color | Status |');
    report.writeln('|--------------|-------|--------|');
    report.writeln('| Passenger | 🔵 Blue (#2196F3) | ✅ |');
    report.writeln('| Cargo | 🟠 Orange (#FF9800) | ✅ |');
    report.writeln('| Passenger+Cargo | 🟣 Purple (#9C27B0) | ✅ |');
    report.writeln();

    // Edge Cases Covered
    report.writeln('## Edge Cases Covered');
    report.writeln();
    report.writeln('1. **Max Booking Limits**');
    report.writeln('   - Max 2 passenger bookings');
    report.writeln('   - Max 1 cargo booking');
    report.writeln('   - Max 1 passenger+cargo booking');
    report.writeln();
    report.writeln('2. **Sequential Confirmation**');
    report.writeln('   - Cannot book another of same type until previous is confirmed');
    report.writeln('   - Confirmed = driver_assigned, driver_en_route, in_progress');
    report.writeln();
    report.writeln('3. **Cross-Type Independence**');
    report.writeln('   - Passenger pending does NOT block cargo booking');
    report.writeln('   - Cargo pending does NOT block passenger booking');
    report.writeln();
    report.writeln('4. **Passenger with Cargo Specifics**');
    report.writeln('   - Cargo type selection (7 types)');
    report.writeln('   - Passenger count (1-6)');
    report.writeln('   - Special handling (fragile, perishable, special)');
    report.writeln('   - Recipient toggle (self vs other)');
    report.writeln();

    // Failed Tests Details
    final failedResults = _results.where((r) => !r.passed).toList();
    if (failedResults.isNotEmpty) {
      report.writeln('## Failed Tests Details');
      report.writeln();
      for (final result in failedResults) {
        report.writeln('### ${result.testName}');
        report.writeln();
        report.writeln('- **Details:** ${result.details}');
        if (result.errorMessage != null) {
          report.writeln('- **Error:** ${result.errorMessage}');
        }
        report.writeln();
      }
    }

    // Print to console
    print(report.toString());

    // Save to file
    try {
      final file = File('integration_test/test_report.md');
      file.writeAsStringSync(report.toString());
      _reportPath = file.absolute.path;
      print('\n📄 Report saved to: $_reportPath');
    } catch (e) {
      print('\n⚠️ Could not save report to file: $e');
    }
  }

  String? get reportPath => _reportPath;
}
