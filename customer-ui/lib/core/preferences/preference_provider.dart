import 'dart:async';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_core/navigate_core.dart';

import '../network/api_config.dart';

bool _parseStoredBool(String? raw) {
  final normalized = (raw ?? '').trim().toLowerCase();
  return normalized == 'true' || normalized == '1';
}

bool _parseJsonBool(dynamic value) {
  if (value == null) return false;
  if (value is bool) return value;
  final normalized = value.toString().trim().toLowerCase();
  return normalized == 'true' || normalized == '1';
}

String _normalizePath(String path) {
  final trimmed = path.trim();
  if (trimmed.isEmpty) return trimmed;
  return trimmed.startsWith('/') ? trimmed.substring(1) : trimmed;
}

class PreferenceController extends StateNotifier<bool> {
  PreferenceController({
    required ApiClient apiClient,
    required StorageService storage,
    required ApiConfig config,
  })  : _apiClient = apiClient,
        _storage = storage,
        _config = config,
        super(false) {
    unawaited(_restore());
  }

  final ApiClient _apiClient;
  final StorageService _storage;
  final ApiConfig _config;

  int _revision = 0;
  bool _disposed = false;

  String get _autoBidPath {
    final base = _config.endpoints['prefs'] ?? '/preferences';
    return '$base/auto-bid';
  }

  Future<void> _restore() async {
    try {
      final raw = await _storage.getString(autoBidEnabledStorageKey);
      if (_disposed) return;
      state = _parseStoredBool(raw);
    } catch (_) {
      if (_disposed) return;
      state = false;
    }

    unawaited(refresh());
  }

  Future<void> refresh() async {
    try {
      final response = await _apiClient.get<Map<String, dynamic>>(_autoBidPath);
      final payload = response.data;
      if (_disposed) return;
      if (payload == null) return;

      final enabled = _parseJsonBool(payload['auto_bid_enabled']);
      state = enabled;
      await _storage.setString(
        autoBidEnabledStorageKey,
        enabled ? 'true' : 'false',
      );
    } catch (_) {
      return;
    }
  }

  Future<void> updateAutoBid(bool enabled) async {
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
      await _apiClient.dio.patch<Map<String, dynamic>>(
        _normalizePath(_autoBidPath),
        data: {
          'auto_bid_enabled': enabled,
        },
      );
    } on DioException catch (e) {
      if (_disposed) return;
      if (revision != _revision) return;

      final statusCode = e.response?.statusCode;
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

final preferenceProvider = StateNotifierProvider<PreferenceController, bool>((ref) {
  final apiClient = ref.read(apiClientProvider);
  final storage = ref.read(storageServiceProvider);
  final config = ref.read(apiConfigProvider);
  return PreferenceController(apiClient: apiClient, storage: storage, config: config);
});
