import 'dart:async';

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/scheduler.dart';

import '../config/app_config.dart';

enum PerformanceMetricType {
  uiLoadTime,
  apiResponseTime,
  dbQueryTime,
  assetLoadTime,
  fontLoadTime,
  aiInferenceTime,
  networkLatency,
  frameRenderTime,
  memoryUsage,
  cpuUsage,
}

extension PerformanceMetricTypeExtension on PerformanceMetricType {
  String get apiValue {
    switch (this) {
      case PerformanceMetricType.uiLoadTime:
        return 'ui_load_time';
      case PerformanceMetricType.apiResponseTime:
        return 'api_response_time';
      case PerformanceMetricType.dbQueryTime:
        return 'db_query_time';
      case PerformanceMetricType.assetLoadTime:
        return 'asset_load_time';
      case PerformanceMetricType.fontLoadTime:
        return 'font_load_time';
      case PerformanceMetricType.aiInferenceTime:
        return 'ai_inference_time';
      case PerformanceMetricType.networkLatency:
        return 'network_latency';
      case PerformanceMetricType.frameRenderTime:
        return 'frame_render_time';
      case PerformanceMetricType.memoryUsage:
        return 'memory_usage';
      case PerformanceMetricType.cpuUsage:
        return 'cpu_usage';
    }
  }
}

class PerformanceMetric {
  final PerformanceMetricType type;
  final double value;
  final String unit;
  final String? endpoint;
  final DateTime timestamp;

  PerformanceMetric({
    required this.type,
    required this.value,
    this.unit = 'ms',
    this.endpoint,
    DateTime? timestamp,
  }) : timestamp = timestamp ?? DateTime.now();

  Map<String, dynamic> toJson() => {
        'metric_type': type.apiValue,
        'value': value,
        'unit': unit,
        'endpoint': endpoint,
        'timestamp': timestamp.toUtc().toIso8601String(),
      };
}

class PerformanceReportingService {
  PerformanceReportingService({
    required this.appName,
    required this.svpBaseUrl,
    Dio? dio,
  }) : _dio = dio ?? Dio();

  final String appName;
  final String svpBaseUrl;
  final Dio _dio;

  final List<PerformanceMetric> _pendingMetrics = [];
  Timer? _flushTimer;
  bool _isInitialized = false;
  
  DateTime? _appStartTime;
  final Map<String, DateTime> _screenLoadStartTimes = {};
  
  static const int _maxPendingMetrics = 200;
  static const Duration _flushInterval = Duration(seconds: 15);

  void initialize() {
    if (_isInitialized) return;
    _isInitialized = true;
    _appStartTime = DateTime.now();

    // Start periodic flush
    _flushTimer = Timer.periodic(_flushInterval, (_) => _flushPendingMetrics());

    // Monitor frame rendering performance
    _startFrameMonitoring();

    debugPrint('⚡ PerformanceReportingService initialized for $appName');
  }

  void dispose() {
    _flushTimer?.cancel();
    _flushPendingMetrics();
  }

  void _startFrameMonitoring() {
    // Sample frame times periodically
    Timer.periodic(const Duration(seconds: 30), (_) {
      _sampleFrameTime();
    });
  }

  void _sampleFrameTime() {
    final binding = SchedulerBinding.instance;
    final lastFrameDuration = binding.currentFrameTimeStamp;
    
    // Approximate frame time based on scheduler
    // In production, use WidgetsBinding.instance.addTimingsCallback for accurate data
    if (lastFrameDuration != Duration.zero) {
      final frameMs = lastFrameDuration.inMicroseconds / 1000.0;
      if (frameMs > 0 && frameMs < 1000) {
        recordMetric(
          type: PerformanceMetricType.frameRenderTime,
          value: frameMs,
        );
      }
    }
  }

  void recordAppStartupTime() {
    if (_appStartTime == null) return;
    
    final startupTime = DateTime.now().difference(_appStartTime!).inMilliseconds.toDouble();
    recordMetric(
      type: PerformanceMetricType.uiLoadTime,
      value: startupTime,
      endpoint: 'app_startup',
    );
    
    debugPrint('📊 App startup time: ${startupTime.toStringAsFixed(0)}ms');
  }

  void startScreenLoad(String screenName) {
    _screenLoadStartTimes[screenName] = DateTime.now();
  }

  void endScreenLoad(String screenName) {
    final startTime = _screenLoadStartTimes.remove(screenName);
    if (startTime == null) return;

    final loadTime = DateTime.now().difference(startTime).inMilliseconds.toDouble();
    recordMetric(
      type: PerformanceMetricType.uiLoadTime,
      value: loadTime,
      endpoint: 'screen:$screenName',
    );

    if (loadTime > 2000) {
      debugPrint('⚠️ Slow screen load: $screenName took ${loadTime.toStringAsFixed(0)}ms');
    }
  }

  void recordApiResponseTime(String endpoint, double durationMs) {
    recordMetric(
      type: PerformanceMetricType.apiResponseTime,
      value: durationMs,
      endpoint: endpoint,
    );

    if (durationMs > 2000) {
      debugPrint('⚠️ Slow API response: $endpoint took ${durationMs.toStringAsFixed(0)}ms');
    }
  }

  void recordAssetLoadTime(String assetName, double durationMs) {
    recordMetric(
      type: PerformanceMetricType.assetLoadTime,
      value: durationMs,
      endpoint: assetName,
    );
  }

  void recordFontLoadTime(String fontFamily, double durationMs) {
    recordMetric(
      type: PerformanceMetricType.fontLoadTime,
      value: durationMs,
      endpoint: fontFamily,
    );
  }

  void recordNetworkLatency(String host, double latencyMs) {
    recordMetric(
      type: PerformanceMetricType.networkLatency,
      value: latencyMs,
      endpoint: host,
    );
  }

  void recordMetric({
    required PerformanceMetricType type,
    required double value,
    String unit = 'ms',
    String? endpoint,
  }) {
    final metric = PerformanceMetric(
      type: type,
      value: value,
      unit: unit,
      endpoint: endpoint,
    );

    _pendingMetrics.add(metric);

    // Trim if too many pending
    if (_pendingMetrics.length > _maxPendingMetrics) {
      _pendingMetrics.removeRange(0, _pendingMetrics.length - _maxPendingMetrics);
    }
  }

  Future<void> _flushPendingMetrics() async {
    if (_pendingMetrics.isEmpty) return;
    if (svpBaseUrl.isEmpty) {
      debugPrint('⚠️ SVP base URL not configured, skipping performance reporting');
      return;
    }

    final metricsToSend = List<PerformanceMetric>.from(_pendingMetrics);
    _pendingMetrics.clear();

    for (final metric in metricsToSend) {
      try {
        await _dio.post(
          '$svpBaseUrl/performance/metric',
          queryParameters: {
            'metric_type': metric.type.apiValue,
            'value': metric.value,
            'source': appName,
            'unit': metric.unit,
            if (metric.endpoint != null) 'endpoint': metric.endpoint,
          },
          options: Options(
            sendTimeout: const Duration(seconds: 5),
            receiveTimeout: const Duration(seconds: 5),
          ),
        );
      } catch (e) {
        // Don't report errors about performance reporting
        debugPrint('Failed to send performance metric: $e');
        // Re-add to pending if not too many
        if (_pendingMetrics.length < _maxPendingMetrics) {
          _pendingMetrics.add(metric);
        }
      }
    }
  }
}

class PerformanceTrackingInterceptor extends Interceptor {
  PerformanceTrackingInterceptor(this._performanceService);

  final PerformanceReportingService _performanceService;
  final Map<String, DateTime> _requestStartTimes = {};

  @override
  void onRequest(RequestOptions options, RequestInterceptorHandler handler) {
    _requestStartTimes[options.hashCode.toString()] = DateTime.now();
    handler.next(options);
  }

  @override
  void onResponse(Response response, ResponseInterceptorHandler handler) {
    _recordTiming(response.requestOptions);
    handler.next(response);
  }

  @override
  void onError(DioException err, ErrorInterceptorHandler handler) {
    _recordTiming(err.requestOptions);
    handler.next(err);
  }

  void _recordTiming(RequestOptions options) {
    final startTime = _requestStartTimes.remove(options.hashCode.toString());
    if (startTime == null) return;

    final duration = DateTime.now().difference(startTime).inMilliseconds.toDouble();
    _performanceService.recordApiResponseTime(options.path, duration);
  }
}

PerformanceReportingService createPerformanceReportingService({
  required String appName,
  required AppConfig config,
  Dio? dio,
}) {
  return PerformanceReportingService(
    appName: appName,
    svpBaseUrl: config.svpBaseUrl,
    dio: dio,
  );
}
