/// E2E Test Runner Script
/// 
/// Run with: flutter test integration_test/run_tests.dart
/// 
/// This script runs all E2E tests and generates a comprehensive report.

import 'dart:io';

void main() async {
  print('═══════════════════════════════════════════════════════════════');
  print('  Navigate Customer App - E2E Test Suite');
  print('═══════════════════════════════════════════════════════════════');
  print('');
  print('Running tests...');
  print('');

  // Run integration tests
  final result = await Process.run(
    'flutter',
    ['test', 'integration_test/app_test.dart', '--reporter', 'expanded'],
    workingDirectory: Directory.current.path,
    runInShell: true,
  );

  print(result.stdout);
  
  if (result.stderr.toString().isNotEmpty) {
    print('Errors:');
    print(result.stderr);
  }

  print('');
  print('═══════════════════════════════════════════════════════════════');
  print('  Test run complete. Check integration_test/test_report.md');
  print('═══════════════════════════════════════════════════════════════');

  exit(result.exitCode);
}
