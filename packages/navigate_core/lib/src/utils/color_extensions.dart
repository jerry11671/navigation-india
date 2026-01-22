import 'package:flutter/material.dart';

/// Extension to replace deprecated withOpacity with withValues
extension ColorOpacityExtension on Color {
  /// Create a color with the given opacity using withValues (new Flutter 3.32+)
  Color withOpacityCompat(double opacity) {
    return withValues(alpha: opacity);
  }
}
