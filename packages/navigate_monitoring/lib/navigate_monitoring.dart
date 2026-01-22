/// Navigate Custom Monitoring Client for Flutter/Dart
/// Replaces Sentry SDK with custom implementation
/// 
/// Features:
/// - Automatic error tracking with stack traces
/// - Breadcrumb trail (user action history)
/// - Performance monitoring
/// - Custom metrics
/// - User context tracking
/// - Network request logging
library navigate_monitoring;

import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:flutter/foundation.dart';
import 'package:device_info_plus/device_info_plus.dart';
import 'package:package_info_plus/package_info_plus.dart';

/// Breadcrumb level
enum BreadcrumbLevel {
  debug,
  info,
  warning,
  error,
}

/// Breadcrumb for user action trail
class Breadcrumb {
  final String category;
  final String message;
  final BreadcrumbLevel level;
  final Map<String, dynamic>? data;
  final DateTime timestamp;

  Breadcrumb({
    required this.category,
    required this.message,
    this.level = BreadcrumbLevel.info,
    this.data,
  }) : timestamp = DateTime.now();

  Map<String, dynamic> toJson() => {
        'category': category,
        'message': message,
        'level': level.name,
        'data': data,
        'timestamp': timestamp.toIso8601String(),
      };
}

/// User context
class UserContext {
  final String? userId;
  final String? email;
  final String? username;
  final Map<String, dynamic>? extras;

  UserContext({
    this.userId,
    this.email,
    this.username,
    this.extras,
  });

  Map<String, dynamic> toJson() => {
        'user_id': userId,
        'email': email,
        'username': username,
        'extras': extras,
      };
}

/// Navigate Monitoring Client (Sentry replacement)
class NavigateMonitoring {
  static NavigateMonitoring? _instance;
  
  final String _errorTrackingUrl;
  final String _monitoringUrl;
  final String _serviceName;
  final bool _enabled;
  
  final List<Breadcrumb> _breadcrumbs = [];
  final int _maxBreadcrumbs = 50;
  
  UserContext? _userContext;
  Map<String, dynamic>? _deviceInfo;
  Map<String, dynamic>? _appInfo;

  NavigateMonitoring._({
    required String errorTrackingUrl,
    required String monitoringUrl,
    required String serviceName,
    bool enabled = true,
  })  : _errorTrackingUrl = errorTrackingUrl,
        _monitoringUrl = monitoringUrl,
        _serviceName = serviceName,
        _enabled = enabled;

  /// Initialize monitoring (call in main.dart)
  static Future<void> init({
    required String errorTrackingUrl,
    required String monitoringUrl,
    required String serviceName,
    bool enabled = true,
  }) async {
    _instance = NavigateMonitoring._(
      errorTrackingUrl: errorTrackingUrl,
      monitoringUrl: monitoringUrl,
      serviceName: serviceName,
      enabled: enabled,
    );

    await _instance!._initDeviceInfo();
    
    // Set up global error handlers
    FlutterError.onError = (FlutterErrorDetails details) {
      _instance!.reportError(
        details.exception,
        stackTrace: details.stack,
        context: {'library': details.library, 'context': details.context.toString()},
      );
    };

    // Catch async errors
    PlatformDispatcher.instance.onError = (error, stack) {
      _instance!.reportError(error, stackTrace: stack);
      return true;
    };
  }

  /// Get singleton instance
  static NavigateMonitoring get instance {
    if (_instance == null) {
      throw StateError('NavigateMonitoring not initialized. Call NavigateMonitoring.init() first.');
    }
    return _instance!;
  }

  /// Initialize device and app info
  Future<void> _initDeviceInfo() async {
    try {
      final deviceInfo = DeviceInfoPlugin();
      final packageInfo = await PackageInfo.fromPlatform();

      if (defaultTargetPlatform == TargetPlatform.android) {
        final androidInfo = await deviceInfo.androidInfo;
        _deviceInfo = {
          'platform': 'android',
          'model': androidInfo.model,
          'version': androidInfo.version.release,
          'sdk': androidInfo.version.sdkInt,
          'manufacturer': androidInfo.manufacturer,
        };
      } else if (defaultTargetPlatform == TargetPlatform.iOS) {
        final iosInfo = await deviceInfo.iosInfo;
        _deviceInfo = {
          'platform': 'ios',
          'model': iosInfo.model,
          'version': iosInfo.systemVersion,
          'name': iosInfo.name,
        };
      }

      _appInfo = {
        'version': packageInfo.version,
        'build_number': packageInfo.buildNumber,
        'package_name': packageInfo.packageName,
        'app_name': packageInfo.appName,
      };
    } catch (e) {
      debugPrint('Failed to init device info: $e');
    }
  }

  /// Set user context
  void setUser(UserContext user) {
    _userContext = user;
    addBreadcrumb(
      category: 'user',
      message: 'User identified: ${user.userId}',
      level: BreadcrumbLevel.info,
    );
  }

  /// Clear user context (on logout)
  void clearUser() {
    addBreadcrumb(
      category: 'user',
      message: 'User logged out',
      level: BreadcrumbLevel.info,
    );
    _userContext = null;
  }

  /// Add breadcrumb
  void addBreadcrumb({
    required String category,
    required String message,
    BreadcrumbLevel level = BreadcrumbLevel.info,
    Map<String, dynamic>? data,
  }) {
    if (!_enabled) return;

    _breadcrumbs.add(Breadcrumb(
      category: category,
      message: message,
      level: level,
      data: data,
    ));

    // Keep only last 50 breadcrumbs
    if (_breadcrumbs.length > _maxBreadcrumbs) {
      _breadcrumbs.removeAt(0);
    }
  }

  /// Report error
  Future<void> reportError(
    dynamic error, {
    StackTrace? stackTrace,
    Map<String, dynamic>? context,
  }) async {
    if (!_enabled) return;

    try {
      final payload = {
        'service': _serviceName,
        'error_type': error.runtimeType.toString(),
        'message': error.toString(),
        'stack_trace': stackTrace?.toString() ?? '',
        'user_id': _userContext?.userId,
        'request_data': context,
        'context': {
          'breadcrumbs': _breadcrumbs.map((b) => b.toJson()).toList(),
          'user': _userContext?.toJson(),
          'device': _deviceInfo,
          'app': _appInfo,
          ...?context,
        },
      };

      await http.post(
        Uri.parse('$_errorTrackingUrl/errors/report'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode(payload),
      ).timeout(const Duration(seconds: 5));
    } catch (e) {
      debugPrint('Failed to report error: $e');
    }
  }

  /// Record metric
  Future<void> recordMetric({
    required String metricName,
    required double value,
    String metricType = 'gauge',
    Map<String, String>? labels,
  }) async {
    if (!_enabled) return;

    try {
      final payload = {
        'service': _serviceName,
        'metric_name': metricName,
        'metric_type': metricType,
        'value': value,
        'labels': labels ?? {},
        'timestamp': DateTime.now().toIso8601String(),
      };

      await http.post(
        Uri.parse('$_monitoringUrl/metrics/record'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode(payload),
      ).timeout(const Duration(seconds: 5));
    } catch (e) {
      debugPrint('Failed to record metric: $e');
    }
  }

  /// Track screen view
  void trackScreenView(String screenName) {
    addBreadcrumb(
      category: 'navigation',
      message: 'Navigated to $screenName',
      level: BreadcrumbLevel.info,
      data: {'screen': screenName},
    );

    recordMetric(
      metricName: 'screen_views',
      value: 1.0,
      metricType: 'counter',
      labels: {'screen': screenName},
    );
  }

  /// Track button click
  void trackButtonClick(String buttonName, {String? screen}) {
    addBreadcrumb(
      category: 'user_action',
      message: 'Clicked $buttonName',
      level: BreadcrumbLevel.info,
      data: {'button': buttonName, 'screen': screen},
    );
  }

  /// Track API call
  void trackApiCall(String endpoint, String method, {int? statusCode}) {
    addBreadcrumb(
      category: 'http',
      message: '$method $endpoint',
      level: statusCode != null && statusCode >= 400
          ? BreadcrumbLevel.error
          : BreadcrumbLevel.info,
      data: {
        'endpoint': endpoint,
        'method': method,
        'status_code': statusCode,
      },
    );
  }

  /// Track performance (like Sentry transactions)
  Future<T> trackPerformance<T>({
    required String operationName,
    required Future<T> Function() operation,
    Map<String, dynamic>? context,
  }) async {
    final startTime = DateTime.now();
    addBreadcrumb(
      category: 'performance',
      message: 'Started $operationName',
      level: BreadcrumbLevel.debug,
    );

    try {
      final result = await operation();
      final duration = DateTime.now().difference(startTime);

      await recordMetric(
        metricName: '${operationName}_duration_ms',
        value: duration.inMilliseconds.toDouble(),
        metricType: 'histogram',
      );

      await recordMetric(
        metricName: '${operationName}_success',
        value: 1.0,
        metricType: 'counter',
      );

      return result;
    } catch (e, stack) {
      final duration = DateTime.now().difference(startTime);

      await recordMetric(
        metricName: '${operationName}_duration_ms',
        value: duration.inMilliseconds.toDouble(),
        metricType: 'histogram',
      );

      await recordMetric(
        metricName: '${operationName}_failed',
        value: 1.0,
        metricType: 'counter',
      );

      await reportError(e, stackTrace: stack, context: {
        'operation': operationName,
        ...?context,
      });

      rethrow;
    }
  }
}

/// Mixin for easy monitoring in widgets
mixin MonitoringMixin {
  NavigateMonitoring get monitoring => NavigateMonitoring.instance;

  void trackScreen(String screenName) {
    monitoring.trackScreenView(screenName);
  }

  void trackClick(String buttonName) {
    monitoring.trackButtonClick(buttonName);
  }

  Future<T> trackOperation<T>({
    required String name,
    required Future<T> Function() operation,
  }) {
    return monitoring.trackPerformance(
      operationName: name,
      operation: operation,
    );
  }
}
