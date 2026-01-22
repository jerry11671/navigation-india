import 'dart:async';
import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../config/app_config.dart';
import '../storage/storage_service.dart';

const autoBidEnabledStorageKey = 'preferences.auto_bid_enabled';

Map<String, dynamic>? _decodeJwtClaims(String token) {
  final trimmed = token.trim();
  if (trimmed.isEmpty) return null;

  final raw = trimmed.toLowerCase().startsWith('bearer ')
      ? trimmed.substring(7).trim()
      : trimmed;

  final parts = raw.split('.');
  if (parts.length < 2) return null;

  try {
    final payload = base64Url.normalize(parts[1]);
    final decoded = utf8.decode(base64Url.decode(payload));
    final parsed = json.decode(decoded);

    if (parsed is Map<String, dynamic>) return parsed;
    if (parsed is Map) return parsed.cast<String, dynamic>();
  } catch (_) {
    return null;
  }

  return null;
}

String? _extractEntitlement(Map<String, dynamic> claims) {
  final entitlementValue = claims['entitlement'] ??
      claims['tier'] ??
      claims['subscription_tier'] ??
      claims['subscriptionTier'];

  if (entitlementValue == null) return null;

  try {
    if (entitlementValue is String) {
      final trimmed = entitlementValue.trim();
      return trimmed.isEmpty ? null : trimmed;
    }

    if (entitlementValue is Map) {
      final nested = entitlementValue['entitlement'] ?? entitlementValue['tier'];
      if (nested is String) {
        final nestedTrimmed = nested.trim();
        return nestedTrimmed.isEmpty ? null : nestedTrimmed;
      }
    }
  } catch (_) {
    return null;
  }

  final fallback = entitlementValue.toString().trim();
  return fallback.isEmpty ? null : fallback;
}

final isPremiumEntitledProvider = FutureProvider<bool>((ref) async {
  final storage = ref.read(storageServiceProvider);
  final token = await storage.getString(authTokenStorageKey);
  if (token == null || token.trim().isEmpty) return false;

  final claims = _decodeJwtClaims(token);
  if (claims == null) return false;

  final entitlement = _extractEntitlement(claims);
  return (entitlement ?? '').trim().toUpperCase() == 'PREMIUM';
});

Future<Map<String, dynamic>> _patchAutoBidPreferences(Map<String, dynamic> args) async {
  final baseUrl = (args['baseUrl'] as String?)?.trim() ?? '';
  final token = (args['token'] as String?)?.trim() ?? '';
  final enabled = args['enabled'] == true;

  final normalizedToken = token.toLowerCase().startsWith('bearer ')
      ? token.substring(7).trim()
      : token;

  if (baseUrl.isEmpty || normalizedToken.isEmpty) {
    return {
      'ok': false,
      'statusCode': null,
      'message': 'missing_config',
    };
  }

  final dio = Dio(
    BaseOptions(
      baseUrl: baseUrl,
      connectTimeout: const Duration(seconds: 8),
      receiveTimeout: const Duration(seconds: 10),
      sendTimeout: const Duration(seconds: 10),
      headers: {
        'Accept': 'application/json',
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $normalizedToken',
      },
    ),
  );

  try {
    final response = await dio.patch<Map<String, dynamic>>(
      'preferences/auto-bid',
      data: {
        'auto_bid_enabled': enabled,
      },
    );

    final statusCode = response.statusCode;
    return {
      'ok': statusCode != null && statusCode >= 200 && statusCode < 300,
      'statusCode': statusCode,
    };
  } on DioException catch (e) {
    return {
      'ok': false,
      'statusCode': e.response?.statusCode,
      'message': e.message,
    };
  } catch (e) {
    return {
      'ok': false,
      'statusCode': null,
      'message': e.toString(),
    };
  }
}

class AutoBidController extends StateNotifier<bool> {
  AutoBidController({required StorageService storage, required AppConfig config})
      : _storage = storage,
        _config = config,
        super(false) {
    unawaited(_restore());
  }

  final StorageService _storage;
  final AppConfig _config;

  int _revision = 0;
  bool _disposed = false;

  Future<void> _restore() async {
    try {
      final raw = await _storage.getString(autoBidEnabledStorageKey);
      if (_disposed) return;

      final normalized = (raw ?? '').trim().toLowerCase();
      if (normalized == 'true' || normalized == '1') {
        state = true;
      } else if (normalized == 'false' || normalized == '0') {
        state = false;
      }
    } catch (_) {
      if (_disposed) return;
      state = false;
    }
  }

  Future<void> toggle() => setEnabled(!state);

  Future<void> setEnabled(bool enabled) async {
    if (state == enabled) return;

    state = enabled;

    final revision = ++_revision;

    unawaited(
      _storage.setString(
        autoBidEnabledStorageKey,
        enabled ? 'true' : 'false',
      ),
    );

    unawaited(_syncRemote(enabled: enabled, revision: revision));
  }

  Future<void> _syncRemote({required bool enabled, required int revision}) async {
    try {
      final token = await _storage.getString(authTokenStorageKey);
      if (_disposed) return;
      if (revision != _revision) return;

      if (token == null || token.trim().isEmpty) return;

      final rawBaseUrl = _config.apiBaseUrl.trim();
      if (rawBaseUrl.isEmpty) return;

      final baseUrl = rawBaseUrl.endsWith('/') ? rawBaseUrl : '$rawBaseUrl/';

      final result = await compute(
        _patchAutoBidPreferences,
        {
          'baseUrl': baseUrl,
          'token': token,
          'enabled': enabled,
        },
      );

      if (_disposed) return;
      if (revision != _revision) return;

      if (result['ok'] == true) return;

      final statusCode = result['statusCode'] as int?;
      if (statusCode == 403 && enabled) {
        state = false;
        await _storage.setString(autoBidEnabledStorageKey, 'false');
      }
    } catch (_) {
      return;
    }
  }

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }
}

final autoBidProvider = StateNotifierProvider<AutoBidController, bool>((ref) {
  final storage = ref.read(storageServiceProvider);
  final config = ref.read(appConfigProvider);
  return AutoBidController(storage: storage, config: config);
});
