import 'dart:io';

/// Test Runner with Clear Step-by-Step Logging
/// 
/// This provides detailed, human-readable output for each test step
/// with delays between steps so you can follow along.

class TestRunner {
  static int _stepNumber = 0;
  static int _testNumber = 0;
  static final List<String> _logs = [];
  static final Stopwatch _totalTime = Stopwatch();
  static final Stopwatch _stepTime = Stopwatch();
  
  /// Delay between steps (milliseconds) - 3 seconds for clear observation
  static const int stepDelay = 3000;
  
  /// Delay between tests (milliseconds)
  static const int testDelay = 2000;

  /// Start the test suite
  static void startSuite(String suiteName) {
    _totalTime.start();
    _printHeader('🚀 STARTING TEST SUITE: $suiteName');
    _log('Suite started at: ${DateTime.now()}');
    print('');
  }

  /// End the test suite
  static void endSuite({required int passed, required int failed}) {
    _totalTime.stop();
    print('');
    _printHeader('📊 TEST SUITE COMPLETE');
    print('');
    print('  ┌─────────────────────────────────────┐');
    print('  │         FINAL RESULTS               │');
    print('  ├─────────────────────────────────────┤');
    print('  │  ✅ Passed: ${passed.toString().padLeft(3)}                     │');
    print('  │  ❌ Failed: ${failed.toString().padLeft(3)}                     │');
    print('  │  📝 Total:  ${(passed + failed).toString().padLeft(3)}                     │');
    print('  │  ⏱️  Time:   ${_formatDuration(_totalTime.elapsed).padLeft(10)}             │');
    print('  └─────────────────────────────────────┘');
    print('');
    
    if (failed == 0) {
      print('  🎉 ALL TESTS PASSED! 🎉');
    } else {
      print('  ⚠️  Some tests failed. Check logs above.');
    }
    print('');
  }

  /// Start a test group
  static void startGroup(String groupName) {
    _testNumber = 0;
    print('');
    print('╔════════════════════════════════════════════════════════════════╗');
    print('║  📁 GROUP: $groupName');
    print('╚════════════════════════════════════════════════════════════════╝');
    print('');
  }

  /// Start a new test
  static Future<void> startTest(String testName) async {
    _testNumber++;
    _stepNumber = 0;
    _stepTime.reset();
    _stepTime.start();
    
    print('');
    print('┌────────────────────────────────────────────────────────────────┐');
    print('│  🧪 TEST $_testNumber: $testName');
    print('└────────────────────────────────────────────────────────────────┘');
    print('');
    
    await Future.delayed(const Duration(milliseconds: 300));
  }

  /// Log a test step with description
  static Future<void> step(String description, {bool highlight = false}) async {
    _stepNumber++;
    
    final prefix = highlight ? '  ⭐' : '  📍';
    final stepStr = 'Step $_stepNumber:';
    
    print('$prefix $stepStr $description');
    _log('[$stepStr] $description');
    
    await Future.delayed(Duration(milliseconds: stepDelay));
  }

  /// Log an action being performed
  static Future<void> action(String action) async {
    print('     ▶️  $action');
    _log('  [ACTION] $action');
    
    await Future.delayed(Duration(milliseconds: stepDelay ~/ 2));
  }

  /// Log a verification/assertion
  static Future<void> verify(String verification, bool passed) async {
    final icon = passed ? '✅' : '❌';
    print('     $icon $verification');
    _log('  [VERIFY] $verification: ${passed ? "PASS" : "FAIL"}');
    
    await Future.delayed(Duration(milliseconds: stepDelay ~/ 2));
  }

  /// Log information
  static void info(String message) {
    print('     ℹ️  $message');
    _log('  [INFO] $message');
  }

  /// Log a warning
  static void warning(String message) {
    print('     ⚠️  $message');
    _log('  [WARN] $message');
  }

  /// Log an error
  static void error(String message) {
    print('     🔴 ERROR: $message');
    _log('  [ERROR] $message');
  }

  /// Log data/values
  static void data(String label, dynamic value) {
    print('     📊 $label: $value');
    _log('  [DATA] $label: $value');
  }

  /// End a test with result
  static Future<void> endTest({required bool passed, String? details}) async {
    _stepTime.stop();
    
    print('');
    if (passed) {
      print('  ╔═══════════════════════════════════════╗');
      print('  ║  ✅ TEST PASSED                       ║');
      print('  ╚═══════════════════════════════════════╝');
    } else {
      print('  ╔═══════════════════════════════════════╗');
      print('  ║  ❌ TEST FAILED                       ║');
      print('  ╚═══════════════════════════════════════╝');
    }
    
    if (details != null) {
      print('  📝 Details: $details');
    }
    print('  ⏱️  Duration: ${_formatDuration(_stepTime.elapsed)}');
    print('');
    
    await Future.delayed(Duration(milliseconds: testDelay));
  }

  /// Print a section divider
  static void divider() {
    print('  ────────────────────────────────────────');
  }

  /// Print a header
  static void _printHeader(String text) {
    print('');
    print('═' * 68);
    print('  $text');
    print('═' * 68);
  }

  /// Format duration for display
  static String _formatDuration(Duration d) {
    if (d.inMinutes > 0) {
      return '${d.inMinutes}m ${d.inSeconds % 60}s';
    } else if (d.inSeconds > 0) {
      return '${d.inSeconds}.${(d.inMilliseconds % 1000) ~/ 100}s';
    } else {
      return '${d.inMilliseconds}ms';
    }
  }

  /// Add to internal log
  static void _log(String message) {
    _logs.add('[${DateTime.now().toIso8601String()}] $message');
  }

  /// Get all logs
  static List<String> getLogs() => List.unmodifiable(_logs);

  /// Save logs to file
  static Future<void> saveLogs(String filePath) async {
    final file = File(filePath);
    await file.writeAsString(_logs.join('\n'));
    print('📄 Logs saved to: $filePath');
  }
}

/// Example usage in tests:
/// 
/// ```dart
/// testWidgets('Passenger Booking Flow', (tester) async {
///   await TestRunner.startTest('Passenger Booking Flow');
///   
///   await TestRunner.step('Launch app and wait for home screen');
///   await tester.pumpWidget(const MyApp());
///   await tester.pumpAndSettle();
///   
///   await TestRunner.step('Navigate to booking screen');
///   await TestRunner.action('Tapping "Book Now" button');
///   await tester.tap(find.text('Book Now'));
///   await tester.pumpAndSettle();
///   
///   await TestRunner.step('Select pickup location');
///   await TestRunner.action('Entering pickup address');
///   await tester.enterText(find.byKey(Key('pickup')), '123 Main St');
///   
///   await TestRunner.step('Verify booking type is Passenger');
///   final hasBlueTheme = find.byWidgetPredicate(...);
///   await TestRunner.verify('Blue theme applied', hasBlueTheme.evaluate().isNotEmpty);
///   TestRunner.data('Theme color', '#2196F3 (Blue)');
///   
///   await TestRunner.endTest(passed: true, details: 'All verifications passed');
/// });
/// ```
