import 'dart:async';
import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// System readiness status from SVP
class SystemReadiness {
  final bool ready;
  final int healthPercent;
  final int? etaSeconds;
  final Map<String, bool> criticalServices;
  final Map<String, bool> optionalServices;
  final String message;

  SystemReadiness({
    required this.ready,
    required this.healthPercent,
    this.etaSeconds,
    required this.criticalServices,
    required this.optionalServices,
    required this.message,
  });

  factory SystemReadiness.fromJson(Map<String, dynamic> json) {
    return SystemReadiness(
      ready: json['ready'] ?? false,
      healthPercent: json['health_percent'] ?? 0,
      etaSeconds: json['eta_seconds'],
      criticalServices: Map<String, bool>.from(json['critical_services'] ?? {}),
      optionalServices: Map<String, bool>.from(json['optional_services'] ?? {}),
      message: json['message'] ?? 'Unknown status',
    );
  }

  factory SystemReadiness.unavailable() {
    return SystemReadiness(
      ready: false,
      healthPercent: 0,
      etaSeconds: null,
      criticalServices: {},
      optionalServices: {},
      message: 'System unavailable - please wait',
    );
  }
}

/// Service to check if the backend system is ready for use
class SystemReadinessService {
  final Dio _dio;
  final String _svpBaseUrl;

  SystemReadinessService({
    required String svpBaseUrl,
    Dio? dio,
  })  : _svpBaseUrl = svpBaseUrl,
        _dio = dio ?? Dio(BaseOptions(
          connectTimeout: const Duration(seconds: 5),
          receiveTimeout: const Duration(seconds: 10),
        ));

  /// Check if the system is ready for use
  Future<SystemReadiness> checkReady() async {
    try {
      final response = await _dio.get('$_svpBaseUrl/system/ready');
      
      if (response.statusCode == 200) {
        return SystemReadiness.fromJson(response.data);
      }
      
      return SystemReadiness.unavailable();
    } on DioException catch (e) {
      // SVP itself is not available
      return SystemReadiness(
        ready: false,
        healthPercent: 0,
        etaSeconds: 30,
        criticalServices: {},
        optionalServices: {},
        message: 'Connecting to services...',
      );
    } catch (e) {
      return SystemReadiness.unavailable();
    }
  }

  /// Wait for system to become ready with polling
  Stream<SystemReadiness> waitForReady({
    Duration pollInterval = const Duration(seconds: 2),
    Duration timeout = const Duration(minutes: 2),
  }) async* {
    final stopwatch = Stopwatch()..start();

    while (stopwatch.elapsed < timeout) {
      final status = await checkReady();
      yield status;

      if (status.ready) {
        return;
      }

      await Future.delayed(pollInterval);
    }

    // Final check after timeout
    yield await checkReady();
  }
}

/// Riverpod provider for system readiness
final systemReadinessServiceProvider = Provider<SystemReadinessService>((ref) {
  // Get SVP URL from environment or config
  const svpUrl = String.fromEnvironment(
    'SVP_URL',
    defaultValue: 'http://localhost:8050',
  );
  
  return SystemReadinessService(svpBaseUrl: svpUrl);
});

/// Stream provider for system readiness status
final systemReadinessProvider = StreamProvider<SystemReadiness>((ref) {
  final service = ref.watch(systemReadinessServiceProvider);
  return service.waitForReady();
});

/// Simple provider for one-time readiness check
final systemReadyProvider = FutureProvider<bool>((ref) async {
  final service = ref.watch(systemReadinessServiceProvider);
  final status = await service.checkReady();
  return status.ready;
});
