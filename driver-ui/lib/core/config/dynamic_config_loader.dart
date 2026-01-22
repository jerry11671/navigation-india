import 'dart:async';
import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Dynamic configuration loader that fetches endpoints from config server.
/// Falls back to .env values if config server is unavailable.
class DynamicConfigLoader {
  static const _cacheKey = 'navigate_dynamic_endpoints_driver';
  static const _configServerUrl = String.fromEnvironment(
    'CONFIG_SERVER_URL',
    defaultValue: 'http://localhost:8099',
  );
  static const _appToken = String.fromEnvironment(
    'APP_TOKEN',
    defaultValue: 'driver-app',
  );

  final Dio _dio;
  Map<String, String>? _cachedEndpoints;

  DynamicConfigLoader()
      : _dio = Dio(BaseOptions(
          connectTimeout: const Duration(seconds: 3),
          receiveTimeout: const Duration(seconds: 5),
        ));

  /// Load endpoints - tries config server first, falls back to cache/defaults
  Future<Map<String, String>> loadEndpoints({
    required String fallbackApiBaseUrl,
    required String fallbackIdentityUrl,
    required String fallbackNegotiatorUrl,
    required String fallbackSupportUrl,
    String? fallbackWebsocketUrl,
  }) async {
    // Try to load from config server
    try {
      final endpoints = await _fetchFromConfigServer();
      if (endpoints != null) {
        await _cacheEndpoints(endpoints);
        _cachedEndpoints = endpoints;
        debugPrint('✓ Loaded endpoints from config server');
        return endpoints;
      }
    } catch (e) {
      debugPrint('⚠️ Config server unavailable: $e');
    }

    // Try to load from cache
    try {
      final cached = await _loadCachedEndpoints();
      if (cached != null) {
        _cachedEndpoints = cached;
        debugPrint('✓ Loaded endpoints from cache');
        return cached;
      }
    } catch (e) {
      debugPrint('⚠️ Cache unavailable: $e');
    }

    // Fall back to provided defaults
    debugPrint('✓ Using fallback endpoints from .env');
    return {
      'api_base_url': fallbackApiBaseUrl,
      'identity_url': fallbackIdentityUrl,
      'negotiator_url': fallbackNegotiatorUrl,
      'support_url': fallbackSupportUrl,
      'websocket_url': fallbackWebsocketUrl ?? _deriveWsUrl(fallbackNegotiatorUrl),
    };
  }

  /// Refresh endpoints in background (call periodically)
  Future<void> refreshEndpoints() async {
    try {
      final endpoints = await _fetchFromConfigServer();
      if (endpoints != null) {
        await _cacheEndpoints(endpoints);
        _cachedEndpoints = endpoints;
        debugPrint('✓ Refreshed endpoints from config server');
      }
    } catch (e) {
      debugPrint('⚠️ Failed to refresh endpoints: $e');
    }
  }

  /// Get current endpoints (from memory cache)
  Map<String, String>? get currentEndpoints => _cachedEndpoints;

  Future<Map<String, String>?> _fetchFromConfigServer() async {
    final response = await _dio.get(
      '$_configServerUrl/config/driver/endpoints',
      options: Options(headers: {'X-App-Token': _appToken}),
    );

    if (response.statusCode == 200) {
      final data = response.data as Map<String, dynamic>;
      return {
        'api_base_url': data['api_base_url'] as String? ?? '',
        'identity_url': data['identity_url'] as String? ?? '',
        'negotiator_url': data['negotiator_url'] as String? ?? '',
        'support_url': data['support_url'] as String? ?? '',
        'websocket_url': data['websocket_url'] as String? ?? '',
      };
    }
    return null;
  }

  Future<Map<String, String>?> _loadCachedEndpoints() async {
    final prefs = await SharedPreferences.getInstance();
    final json = prefs.getString(_cacheKey);
    if (json != null) {
      final data = jsonDecode(json) as Map<String, dynamic>;
      // Check if cache is fresh (less than 1 hour old)
      final timestamp = data['_timestamp'] as int?;
      if (timestamp != null) {
        final age = DateTime.now().millisecondsSinceEpoch - timestamp;
        if (age < 3600000) {
          // 1 hour
          return Map<String, String>.from(data..remove('_timestamp'));
        }
      }
    }
    return null;
  }

  Future<void> _cacheEndpoints(Map<String, String> endpoints) async {
    final prefs = await SharedPreferences.getInstance();
    final data = Map<String, dynamic>.from(endpoints);
    data['_timestamp'] = DateTime.now().millisecondsSinceEpoch;
    await prefs.setString(_cacheKey, jsonEncode(data));
  }

  String _deriveWsUrl(String httpUrl) {
    return httpUrl
        .replaceFirst('http://', 'ws://')
        .replaceFirst('https://', 'wss://');
  }

  void dispose() {
    _dio.close();
  }
}

/// Singleton instance for app-wide use
DynamicConfigLoader? _instance;

DynamicConfigLoader getDynamicConfigLoader() {
  _instance ??= DynamicConfigLoader();
  return _instance!;
}
