import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

void main() {
  test('AppTheme.driver uses the Electric Teal accent', () {
    final theme = AppTheme.driver();
    expect(theme.colors.accent, const Color(0xFF00FFD1));
    expect(theme.colors.accent, AppTheme.driverAccent);
  });
}
