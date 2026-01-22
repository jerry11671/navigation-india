import 'dart:io';

/// Simple test result model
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
    this.details = '',
    DateTime? timestamp,
    this.duration,
    this.errorMessage,
  }) : timestamp = timestamp ?? DateTime.now();

  String toMarkdown() {
    final status = passed ? '✅ PASS' : '❌ FAIL';
    return '| $testName | $status | $details |';
  }
}

/// Simple test report generator
class TestReport {
  final List<TestResult> _results = [];
  final DateTime _startTime = DateTime.now();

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

  void generateReport() {
    final endTime = DateTime.now();
    final totalDuration = endTime.difference(_startTime);

    final report = StringBuffer();

    report.writeln('# Navigate Driver App - E2E Test Report');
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

    // All Results
    report.writeln('## Test Results');
    report.writeln();
    report.writeln('| Test | Status | Details |');
    report.writeln('|------|--------|---------|');
    for (final result in _results) {
      report.writeln(result.toMarkdown());
    }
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
      final file = File('integration_test/e2e_test_report.md');
      file.writeAsStringSync(report.toString());
      print('\n📄 Report saved to: ${file.absolute.path}');
    } catch (e) {
      print('\n⚠️ Could not save report to file: $e');
    }
  }
}
