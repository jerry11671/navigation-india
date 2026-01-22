import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../api/api_client.dart';
import '../storage/storage_service.dart';

enum AuthStatus {
  loading,
  authenticated,
  unauthenticated,
}

abstract class AuthRepository {
  Stream<AuthStatus> get authStatusStream;

  Future<void> login({required String email, required String password});
  Future<void> logout();
}

class AuthController extends StateNotifier<AuthStatus> implements AuthRepository {
  AuthController({required ApiClient apiClient, required StorageService storage})
      : _apiClient = apiClient,
        _storage = storage,
        _controller = StreamController<AuthStatus>.broadcast(),
        super(AuthStatus.loading) {
    _controller.add(state);
    _restore();
  }

  final ApiClient _apiClient;
  final StorageService _storage;
  final StreamController<AuthStatus> _controller;

  @override
  Stream<AuthStatus> get authStatusStream => _controller.stream;

  void _setStatus(AuthStatus value) {
    state = value;
    if (!_controller.isClosed) {
      _controller.add(value);
    }
  }

  Future<void> _restore() async {
    try {
      final token = await _storage.getString(authTokenStorageKey);
      _setStatus(
        token != null && token.trim().isNotEmpty
            ? AuthStatus.authenticated
            : AuthStatus.unauthenticated,
      );
    } catch (_) {
      _setStatus(AuthStatus.unauthenticated);
    }
  }

  Future<void> saveToken(String token) async {
    await _storage.setString(authTokenStorageKey, token);
  }

  @override
  Future<void> login({required String email, required String password}) async {
    _setStatus(AuthStatus.loading);

    final response = await _apiClient.post<Map<String, dynamic>>(
      '/admin/login/',
      data: {
        'identifier': email,
        'password': password,
      },
    );

    final payload = response.data;
    if (payload == null) {
      _setStatus(AuthStatus.unauthenticated);
      throw StateError('Login failed: empty response');
    }

    final data = payload['data'];
    final tokenValue =
        (data is Map<String, dynamic> ? data['token'] : null) ??
        payload['token'] ??
        payload['accessToken'] ??
        payload['access_token'];
    final token = tokenValue?.toString();
    if (token == null || token.trim().isEmpty) {
      _setStatus(AuthStatus.unauthenticated);
      throw StateError('Login failed: token missing');
    }

    await saveToken(token);
    _setStatus(AuthStatus.authenticated);
  }

  @override
  Future<void> logout() async {
    _setStatus(AuthStatus.loading);
    await _storage.clearAll();
    _setStatus(AuthStatus.unauthenticated);
  }

  @override
  void dispose() {
    _controller.close();
    super.dispose();
  }
}

final authStatusProvider = StateNotifierProvider<AuthController, AuthStatus>((ref) {
  final apiClient = ref.read(apiClientProvider);
  final storage = ref.read(storageServiceProvider);
  return AuthController(apiClient: apiClient, storage: storage);
});

final authRepositoryProvider = Provider<AuthRepository>((ref) {
  return ref.watch(authStatusProvider.notifier);
});
