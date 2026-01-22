import 'dart:async';
import 'dart:convert';
import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Dynamic configuration fetched from config server at runtime.
/// Eliminates hardcoded ports and enables service discovery.
class DynamicConfig {
  final String apiBaseUrl;
  final String? identityUrl;
  final String? negotiatorUrl;
  final String? supportUrl;
  final String? communicationsUrl;
  final String? websocketUrl;
  final Map<String, bool> featureFlags;
  final Map<String, dynamic> settings;
  final DateTime fetchedAt;

  const DynamicConfig({
    required this.apiBaseUrl,
    this.identityUrl,
    this.negotiatorUrl,
    this.supportUrl,
    this.communicationsUrl,
    this.websocketUrl,
    this.featureFlags = const {},
    this.settings = const {},
    required this.fetchedAt,
  });

  factory DynamicConfig.fromJson(Map<String, dynamic> json) {
    final endpoints = json['endpoints'] as Map<String, dynamic>? ?? {};
    final features = json['features'] as Map<String, dynamic>? ?? {};
    final settings = json['settings'] as Map<String, dynamic>? ?? {};

    return DynamicConfig(
      apiBaseUrl: endpoints['api_base_url'] as String? ?? '',
      identityUrl: endpoints['identity_url'] as String?,
      negotiatorUrl: endpoints['negotiator_url'] as String?,
      supportUrl: endpoints['support_url'] as String?,
      communicationsUrl: endpoints['communications_url'] as String?,
      websocketUrl: endpoints['websocket_url'] as String?,
      featureFlags: features.map((k, v) => MapEntry(k, v as bool)),
      settings: settings,
      fetchedAt: DateTime.now(),
    );
  }

  Map<String, dynamic> toJson() => {
        'endpoints': {
          'api_base_url': apiBaseUrl,
          'identity_url': identityUrl,
          'negotiator_url': negotiatorUrl,
          'support_url': supportUrl,
          'communications_url': communicationsUrl,
          'websocket_url': websocketUrl,
        },
        'features': featureFlags,
        'settings': settings,
        'fetched_at': fetchedAt.toIso8601String(),
      };

  /// Check if a feature is enabled
  bool isFeatureEnabled(String feature) => featureFlags[feature] ?? false;

  /// Get a setting value with type safety
  T? getSetting<T>(String key) => settings[key] as T?;

  /// Check if config is stale (older than 5 minutes)
  bool get isStale =>
      DateTime.now().difference(fetchedAt).inMinutes > 5;
}

/// Fallback configuration when config server is unreachable
class FallbackConfig {
  static DynamicConfig forEnvironment(String env) {
    switch (env) {
      case 'production':
        return DynamicConfig(
          apiBaseUrl: 'https://api.navigate.app/api/v1',
          websocketUrl: 'wss://api.navigate.app/ws',
          fetchedAt: DateTime.now(),
        );
      case 'staging':
        return DynamicConfig(
          apiBaseUrl: 'https://staging-api.navigate.app/api/v1',
          websocketUrl: 'wss://staging-api.navigate.app/ws',
          fetchedAt: DateTime.now(),
        );
      default: // development
        return DynamicConfig(
          apiBaseUrl: 'http://localhost:8000/api/v1',
          identityUrl: 'http://localhost:8030',
          negotiatorUrl: 'http://localhost:8006',
          supportUrl: 'http://localhost:8020',
          websocketUrl: 'ws://localhost:8006/ws',
          fetchedAt: DateTime.now(),
        );
    }
  }
}

/// Service for fetching and caching dynamic configuration
class ConfigService {
  final Dio _dio;
  final String _configServerUrl;
  final String _appToken;
  final String _appType;
  final String _environment;

  DynamicConfig? _cachedConfig;
  Timer? _refreshTimer;

  static const _cacheKey = 'navigate_dynamic_config';
  static const _refreshInterval = Duration(minutes: 5);

  ConfigService({
    required String configServerUrl,
    required String appToken,
    required String appType,
    String environment = 'development',
  })  : _configServerUrl = configServerUrl,
        _appToken = appToken,
        _appType = appType,
        _environment = environment,
        _dio = Dio(BaseOptions(
          connectTimeout: const Duration(seconds: 5),
          receiveTimeout: const Duration(seconds: 10),
        ));

  /// Initialize config service and fetch initial configuration
  Future<DynamicConfig> initialize() async {
    // Try to load cached config first
    _cachedConfig = await _loadCachedConfig();

    // Fetch fresh config
    try {
      _cachedConfig = await fetchConfig();
      await _cacheConfig(_cachedConfig!);
    } catch (e) {
      print('⚠️ Failed to fetch config: $e');
      // Use cached or fallback
      _cachedConfig ??= FallbackConfig.forEnvironment(_environment);
    }

    // Start background refresh
    _startRefreshTimer();

    return _cachedConfig!;
  }

  /// Fetch configuration from config server
  Future<DynamicConfig> fetchConfig() async {
    final response = await _dio.get(
      '$_configServerUrl/config/$_appType',
      options: Options(headers: {'X-App-Token': _appToken}),
    );

    if (response.statusCode == 200) {
      return DynamicConfig.fromJson(response.data as Map<String, dynamic>);
    }

    throw Exception('Failed to fetch config: ${response.statusCode}');
  }

  /// Refresh only endpoints (lightweight)
  Future<void> refreshEndpoints() async {
    try {
      final response = await _dio.get(
        '$_configServerUrl/config/$_appType/endpoints',
        options: Options(headers: {'X-App-Token': _appToken}),
      );

      if (response.statusCode == 200) {
        final endpoints = response.data as Map<String, dynamic>;
        _cachedConfig = DynamicConfig(
          apiBaseUrl: endpoints['api_base_url'] as String? ?? _cachedConfig!.apiBaseUrl,
          identityUrl: endpoints['identity_url'] as String?,
          negotiatorUrl: endpoints['negotiator_url'] as String?,
          supportUrl: endpoints['support_url'] as String?,
          websocketUrl: endpoints['websocket_url'] as String?,
          featureFlags: _cachedConfig!.featureFlags,
          settings: _cachedConfig!.settings,
          fetchedAt: DateTime.now(),
        );
        await _cacheConfig(_cachedConfig!);
      }
    } catch (e) {
      print('⚠️ Failed to refresh endpoints: $e');
    }
  }

  /// Get current configuration
  DynamicConfig get config =>
      _cachedConfig ?? FallbackConfig.forEnvironment(_environment);

  void _startRefreshTimer() {
    _refreshTimer?.cancel();
    _refreshTimer = Timer.periodic(_refreshInterval, (_) => refreshEndpoints());
  }

  Future<DynamicConfig?> _loadCachedConfig() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final json = prefs.getString(_cacheKey);
      if (json != null) {
        final data = jsonDecode(json) as Map<String, dynamic>;
        final config = DynamicConfig.fromJson(data);
        // Only use cache if not too old (1 hour max)
        if (DateTime.now().difference(config.fetchedAt).inHours < 1) {
          return config;
        }
      }
    } catch (e) {
      print('⚠️ Failed to load cached config: $e');
    }
    return null;
  }

  Future<void> _cacheConfig(DynamicConfig config) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_cacheKey, jsonEncode(config.toJson()));
    } catch (e) {
      print('⚠️ Failed to cache config: $e');
    }
  }

  void dispose() {
    _refreshTimer?.cancel();
    _dio.close();
  }
}

/// Riverpod provider for dynamic configuration
final configServiceProvider = Provider<ConfigService>((ref) {
  final service = ConfigService(
    configServerUrl: const String.fromEnvironment(
      'CONFIG_SERVER_URL',
      defaultValue: 'http://localhost:8099',
    ),
    appToken: const String.fromEnvironment(
      'APP_TOKEN',
      defaultValue: 'customer-app',
    ),
    appType: const String.fromEnvironment(
      'APP_TYPE',
      defaultValue: 'customer',
    ),
    environment: const String.fromEnvironment(
      'ENVIRONMENT',
      defaultValue: 'development',
    ),
  );

  ref.onDispose(() => service.dispose());
  return service;
});

/// Provider for the current dynamic config
final dynamicConfigProvider = FutureProvider<DynamicConfig>((ref) async {
  final service = ref.watch(configServiceProvider);
  return service.initialize();
});

/// Provider for checking if a feature is enabled
final featureFlagProvider = Provider.family<bool, String>((ref, feature) {
  final configAsync = ref.watch(dynamicConfigProvider);
  return configAsync.whenOrNull(
    data: (config) => config.isFeatureEnabled(feature),
  ) ?? false;
});
