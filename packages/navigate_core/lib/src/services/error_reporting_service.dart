import 'dart:async';

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../config/app_config.dart';

enum ErrorSeverity {
  debug,
  info,
  warning,
  error,
  critical,
}

enum ErrorType {
  network,
  auth,
  ui,
  runtime,
  navigation,
  state,
}

class ErrorReport {
  final String app;
  final ErrorType errorType;
  final String message;
  final String? stackTrace;
  final String? userId;
  final Map<String, dynamic>? deviceInfo;
  final Map<String, dynamic>? context;
  final ErrorSeverity severity;
  final DateTime timestamp;

  ErrorReport({
    required this.app,
    required this.errorType,
    required this.message,
    this.stackTrace,
    this.userId,
    this.deviceInfo,
    this.context,
    this.severity = ErrorSeverity.error,
    DateTime? timestamp,
  }) : timestamp = timestamp ?? DateTime.now();

  Map<String, dynamic> toJson() => {
        'app': app,
        'error_type': errorType.name,
        'message': message,
        'stack_trace': stackTrace,
        'user_id': userId,
        'device_info': deviceInfo,
        'context': context,
        'severity': severity.name,
        'timestamp': timestamp.toUtc().toIso8601String(),
      };
}

class ErrorReportingService {
  ErrorReportingService({
    required this.appName,
    required this.svpBaseUrl,
    Dio? dio,
  }) : _dio = dio ?? Dio();

  final String appName;
  final String svpBaseUrl;
  final Dio _dio;

  final List<ErrorReport> _pendingReports = [];
  Timer? _flushTimer;
  bool _isInitialized = false;

  static const int _maxPendingReports = 100;
  static const Duration _flushInterval = Duration(seconds: 10);

  void initialize() {
    if (_isInitialized) return;
    _isInitialized = true;

    // Start periodic flush
    _flushTimer = Timer.periodic(_flushInterval, (_) => _flushPendingReports());

    // Set up Flutter error handling
    FlutterError.onError = (details) {
      reportFlutterError(details);
      // Also print to console in debug mode
      if (kDebugMode) {
        FlutterError.presentError(details);
      }
    };

    // Handle async errors
    PlatformDispatcher.instance.onError = (error, stack) {
      reportError(
        errorType: ErrorType.runtime,
        message: error.toString(),
        stackTrace: stack.toString(),
        severity: ErrorSeverity.error,
      );
      return true;
    };

    debugPrint('📊 ErrorReportingService initialized for $appName');
  }

  void dispose() {
    _flushTimer?.cancel();
    _flushPendingReports();
  }

  void reportFlutterError(FlutterErrorDetails details) {
    final severity = details.silent ? ErrorSeverity.warning : ErrorSeverity.error;

    reportError(
      errorType: ErrorType.ui,
      message: details.exceptionAsString(),
      stackTrace: details.stack?.toString(),
      severity: severity,
      context: {
        'library': details.library,
        'context': details.context?.toString(),
        'silent': details.silent,
      },
    );
  }

  void reportNetworkError({
    required String message,
    String? endpoint,
    int? statusCode,
    String? stackTrace,
    ErrorSeverity severity = ErrorSeverity.error,
  }) {
    reportError(
      errorType: ErrorType.network,
      message: message,
      stackTrace: stackTrace,
      severity: severity,
      context: {
        'endpoint': endpoint,
        'status_code': statusCode,
      },
    );
  }

  void reportAuthError({
    required String message,
    String? stackTrace,
    ErrorSeverity severity = ErrorSeverity.error,
    Map<String, dynamic>? context,
  }) {
    reportError(
      errorType: ErrorType.auth,
      message: message,
      stackTrace: stackTrace,
      severity: severity,
      context: context,
    );
  }

  void reportError({
    required ErrorType errorType,
    required String message,
    String? stackTrace,
    String? userId,
    ErrorSeverity severity = ErrorSeverity.error,
    Map<String, dynamic>? context,
  }) {
    final report = ErrorReport(
      app: appName,
      errorType: errorType,
      message: message,
      stackTrace: stackTrace,
      userId: userId,
      deviceInfo: _getDeviceInfo(),
      context: context,
      severity: severity,
    );

    _pendingReports.add(report);

    // Trim if too many pending
    if (_pendingReports.length > _maxPendingReports) {
      _pendingReports.removeRange(0, _pendingReports.length - _maxPendingReports);
    }

    // Check if this is a code bug that needs CTO notification
    if (_isCodeBug(message, stackTrace)) {
      _reportCodeBug(report);
    }

    // Immediately flush critical errors
    if (severity == ErrorSeverity.critical) {
      _flushPendingReports();
    }

    // Log to console
    _logError(report);
  }

  bool _isCodeBug(String message, String? stackTrace) {
    final patterns = [
      RegExp(r'Null check operator used on a null value', caseSensitive: false),
      RegExp(r"type 'Null' is not a subtype of type", caseSensitive: false),
      RegExp(r'NoSuchMethodError', caseSensitive: false),
      RegExp(r'RenderFlex overflowed', caseSensitive: false),
      RegExp(r"setState\(\) called after dispose\(\)", caseSensitive: false),
      RegExp(r'ProviderNotFoundException', caseSensitive: false),
      RegExp(r'Bad state: No ProviderScope found', caseSensitive: false),
      RegExp(r"Looking up a deactivated widget's ancestor", caseSensitive: false),
      RegExp(r'FormatException:', caseSensitive: false),
      RegExp(r"The method '.+' was called on null", caseSensitive: false),
      RegExp(r"The getter '.+' was called on null", caseSensitive: false),
    ];

    final fullText = '$message\n${stackTrace ?? ''}';
    return patterns.any((pattern) => pattern.hasMatch(fullText));
  }

  Future<void> _reportCodeBug(ErrorReport report) async {
    if (svpBaseUrl.isEmpty) return;

    try {
      await _dio.post(
        '$svpBaseUrl/ui/code-bug',
        data: {
          'app': report.app,
          'error_message': report.message,
          'stack_trace': report.stackTrace,
          'error_type': report.errorType.name,
          'user_id': report.userId,
          'device_info': report.deviceInfo,
        },
        options: Options(
          headers: {'Content-Type': 'application/json'},
          sendTimeout: const Duration(seconds: 5),
          receiveTimeout: const Duration(seconds: 5),
        ),
      );
      debugPrint('🐛 Code bug reported to SVP for CTO notification');
    } catch (e) {
      debugPrint('Failed to report code bug to SVP: $e');
    }
  }

  void _logError(ErrorReport report) {
    final prefix = switch (report.severity) {
      ErrorSeverity.debug => '🔍',
      ErrorSeverity.info => 'ℹ️',
      ErrorSeverity.warning => '⚠️',
      ErrorSeverity.error => '❌',
      ErrorSeverity.critical => '🚨',
    };

    debugPrint('$prefix [${report.errorType.name}] ${report.message}');
    if (report.stackTrace != null && kDebugMode) {
      debugPrint(report.stackTrace!);
    }
  }

  Future<void> _flushPendingReports() async {
    if (_pendingReports.isEmpty) return;
    if (svpBaseUrl.isEmpty) {
      debugPrint('⚠️ SVP base URL not configured, skipping error reporting');
      return;
    }

    final reportsToSend = List<ErrorReport>.from(_pendingReports);
    _pendingReports.clear();

    for (final report in reportsToSend) {
      try {
        await _dio.post(
          '$svpBaseUrl/ui/error',
          data: report.toJson(),
          options: Options(
            headers: {'Content-Type': 'application/json'},
            sendTimeout: const Duration(seconds: 5),
            receiveTimeout: const Duration(seconds: 5),
          ),
        );
      } catch (e) {
        // Don't report errors about error reporting to avoid infinite loops
        debugPrint('Failed to send error report: $e');
        // Re-add to pending if not too many
        if (_pendingReports.length < _maxPendingReports) {
          _pendingReports.add(report);
        }
      }
    }
  }

  Map<String, dynamic> _getDeviceInfo() {
    return {
      'platform': kIsWeb ? 'web' : defaultTargetPlatform.name,
      'is_debug': kDebugMode,
      'is_profile': kProfileMode,
      'is_release': kReleaseMode,
    };
  }
}

String _deriveSvpBaseUrl(String apiBaseUrl) {
  final trimmed = apiBaseUrl.trim();
  if (trimmed.isEmpty) return '';

  try {
    final parsed = Uri.parse(trimmed);
    if (!parsed.hasScheme || parsed.host.isEmpty) return '';
    return parsed.replace(port: 8050, path: '').toString();
  } catch (_) {
    return '';
  }
}

ErrorReportingService createErrorReportingService({
  required String appName,
  required AppConfig config,
  Dio? dio,
}) {
  final svpUrl = config.svpBaseUrl.isNotEmpty 
      ? config.svpBaseUrl 
      : _deriveSvpBaseUrl(config.apiBaseUrl);
  return ErrorReportingService(
    appName: appName,
    svpBaseUrl: svpUrl,
    dio: dio,
  );
}

class ErrorReportingInterceptor extends Interceptor {
  ErrorReportingInterceptor(this._errorReporter);

  final ErrorReportingService _errorReporter;

  @override
  void onError(DioException err, ErrorInterceptorHandler handler) {
    _errorReporter.reportNetworkError(
      message: err.message ?? err.toString(),
      endpoint: err.requestOptions.path,
      statusCode: err.response?.statusCode,
      stackTrace: err.stackTrace.toString(),
      severity: _getSeverity(err),
    );
    handler.next(err);
  }

  ErrorSeverity _getSeverity(DioException err) {
    if (err.type == DioExceptionType.connectionError ||
        err.type == DioExceptionType.connectionTimeout) {
      return ErrorSeverity.error;
    }
    final statusCode = err.response?.statusCode;
    if (statusCode != null) {
      if (statusCode >= 500) return ErrorSeverity.critical;
      if (statusCode >= 400) return ErrorSeverity.warning;
    }
    return ErrorSeverity.error;
  }
}

final errorReportingServiceProvider = Provider<ErrorReportingService>((ref) {
  final config = ref.watch(appConfigProvider);
  return createErrorReportingService(
    appName: 'app',
    config: config,
  );
});
