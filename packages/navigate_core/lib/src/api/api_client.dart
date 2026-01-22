import 'dart:convert';
import 'dart:developer' as developer;

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../config/app_config.dart';
import '../storage/storage_service.dart';
import 'exceptions.dart';

abstract class ConnectivityService {
  Future<List<ConnectivityResult>> checkConnectivity();
}

class ConnectivityPlusService implements ConnectivityService {
  ConnectivityPlusService(this._connectivity);

  final Connectivity _connectivity;

  @override
  Future<List<ConnectivityResult>> checkConnectivity() {
    return _connectivity.checkConnectivity();
  }
}

class ApiClient {
  ApiClient(this._dio);

  final Dio _dio;

  Dio get dio => _dio;

  static String _normalizePath(String path) {
    final trimmed = path.trim();
    if (trimmed.isEmpty) return trimmed;
    return trimmed.startsWith('/') ? trimmed.substring(1) : trimmed;
  }

  Future<Response<T>> get<T>(
    String path, {
    Map<String, dynamic>? queryParameters,
    Options? options,
    CancelToken? cancelToken,
  }) {
    return _dio.get<T>(
      _normalizePath(path),
      queryParameters: queryParameters,
      options: options,
      cancelToken: cancelToken,
    );
  }

  Future<Response<T>> post<T>(
    String path, {
    dynamic data,
    Map<String, dynamic>? queryParameters,
    Options? options,
    CancelToken? cancelToken,
  }) {
    return _dio.post<T>(
      _normalizePath(path),
      data: data,
      queryParameters: queryParameters,
      options: options,
      cancelToken: cancelToken,
    );
  }

  Future<Response<T>> put<T>(
    String path, {
    dynamic data,
    Map<String, dynamic>? queryParameters,
    Options? options,
    CancelToken? cancelToken,
  }) {
    return _dio.put<T>(
      _normalizePath(path),
      data: data,
      queryParameters: queryParameters,
      options: options,
      cancelToken: cancelToken,
    );
  }

  Future<Response<T>> delete<T>(
    String path, {
    dynamic data,
    Map<String, dynamic>? queryParameters,
    Options? options,
    CancelToken? cancelToken,
  }) {
    return _dio.delete<T>(
      _normalizePath(path),
      data: data,
      queryParameters: queryParameters,
      options: options,
      cancelToken: cancelToken,
    );
  }
}

final connectivityServiceProvider = Provider<ConnectivityService>((ref) {
  return ConnectivityPlusService(Connectivity());
});

final apiClientProvider = Provider<ApiClient>((ref) {
  final config = ref.read(appConfigProvider);
  final storage = ref.read(storageServiceProvider);
  final connectivity = ref.read(connectivityServiceProvider);

  final rawBaseUrl = config.apiBaseUrl.trim();
  final baseUrl = rawBaseUrl.endsWith('/') ? rawBaseUrl : '$rawBaseUrl/';

  final options = BaseOptions(
    baseUrl: baseUrl,
    connectTimeout: const Duration(seconds: 10),
    receiveTimeout: const Duration(seconds: 15),
    sendTimeout: const Duration(seconds: 15),
    headers: {
      'Accept': 'application/json',
      'Content-Type': 'application/json',
    },
  );

  final dio = Dio(options);
  dio.interceptors.add(ConnectivityInterceptor(connectivity));
  dio.interceptors.add(AuthInterceptor(storage));
  dio.interceptors.add(RetryInterceptor(dio));
  if (config.isDev) {
    dio.interceptors.add(DevLoggerInterceptor());
  }

  return ApiClient(dio);
});

/// Identity service API client for OTP and authentication endpoints
final identityApiClientProvider = Provider<ApiClient>((ref) {
  final config = ref.read(appConfigProvider);
  final storage = ref.read(storageServiceProvider);
  final connectivity = ref.read(connectivityServiceProvider);

  final rawBaseUrl = config.identityServiceBaseUrl.trim();
  final baseUrl = rawBaseUrl.endsWith('/') ? rawBaseUrl : '$rawBaseUrl/';

  final options = BaseOptions(
    baseUrl: baseUrl,
    connectTimeout: const Duration(seconds: 10),
    receiveTimeout: const Duration(seconds: 15),
    sendTimeout: const Duration(seconds: 15),
    headers: {
      'Accept': 'application/json',
      'Content-Type': 'application/json',
    },
  );

  final dio = Dio(options);
  dio.interceptors.add(ConnectivityInterceptor(connectivity));
  dio.interceptors.add(AuthInterceptor(storage));
  dio.interceptors.add(RetryInterceptor(dio));
  if (config.isDev) {
    dio.interceptors.add(DevLoggerInterceptor());
  }

  return ApiClient(dio);
});

class AuthInterceptor extends Interceptor {
  AuthInterceptor(this._storage);

  final StorageService _storage;

  @override
  void onRequest(RequestOptions options, RequestInterceptorHandler handler) async {
    final existing = options.headers['Authorization'];
    if (existing != null && existing.toString().trim().isNotEmpty) {
      handler.next(options);
      return;
    }

    final token = await _storage.getString(authTokenStorageKey);
    if (token != null && token.trim().isNotEmpty) {
      options.headers['Authorization'] = 'Bearer $token';
    }

    handler.next(options);
  }
}

class ConnectivityInterceptor extends Interceptor {
  ConnectivityInterceptor(this._connectivity);

  final ConnectivityService _connectivity;

  @override
  void onRequest(RequestOptions options, RequestInterceptorHandler handler) async {
    try {
      final results = await _connectivity.checkConnectivity();
      final offline = results.isEmpty || results.contains(ConnectivityResult.none);
      if (offline) {
        handler.reject(
          DioException(
            requestOptions: options,
            type: DioExceptionType.connectionError,
            error: const NoInternetException(),
          ),
        );
        return;
      }
    } catch (_) {
    }

    handler.next(options);
  }
}

class RetryInterceptor extends Interceptor {
  RetryInterceptor(
    this._dio, {
    this.maxRetries = 2,
    this.retryDelay = const Duration(milliseconds: 350),
  });

  final Dio _dio;
  final int maxRetries;
  final Duration retryDelay;

  bool _isIdempotentMethod(String method) {
    switch (method.toUpperCase()) {
      case 'GET':
      case 'HEAD':
      case 'OPTIONS':
        return true;
      default:
        return false;
    }
  }

  bool _isRetryableStatusCode(int statusCode) {
    return statusCode == 408 || statusCode == 429 || statusCode == 500 || statusCode == 502 || statusCode == 503 || statusCode == 504;
  }

  bool _shouldRetry(DioException err) {
    if (err.type == DioExceptionType.cancel) return false;
    if (err.error is NoInternetException) return false;

    final options = err.requestOptions;
    final method = options.method;

    final explicitRetry = options.extra['retry'] == true;
    final eligibleMethod = _isIdempotentMethod(method) || explicitRetry;
    if (!eligibleMethod) return false;

    if (err.type == DioExceptionType.connectionTimeout ||
        err.type == DioExceptionType.sendTimeout ||
        err.type == DioExceptionType.receiveTimeout ||
        err.type == DioExceptionType.connectionError) {
      return true;
    }

    final statusCode = err.response?.statusCode;
    if (statusCode != null && _isRetryableStatusCode(statusCode)) {
      return true;
    }

    return false;
  }

  @override
  void onError(DioException err, ErrorInterceptorHandler handler) async {
    final requestOptions = err.requestOptions;

    final retries = (requestOptions.extra['retry_count'] as int?) ?? 0;
    final requestMaxRetries =
        (requestOptions.extra['max_retries'] as int?) ?? maxRetries;

    if (retries >= requestMaxRetries || !_shouldRetry(err)) {
      handler.next(err);
      return;
    }

    requestOptions.extra['retry_count'] = retries + 1;

    final delay = retryDelay * (retries + 1);
    await Future.delayed(delay);

    try {
      final response = await _dio.fetch<dynamic>(requestOptions);
      handler.resolve(response);
    } on DioException catch (e) {
      handler.next(e);
    } catch (e) {
      handler.next(
        DioException(
          requestOptions: requestOptions,
          type: DioExceptionType.unknown,
          error: e,
        ),
      );
    }
  }
}

class DevLoggerInterceptor extends Interceptor {
  String _pretty(dynamic value) {
    try {
      const encoder = JsonEncoder.withIndent('  ');
      if (value is String) {
        final trimmed = value.trim();
        if (trimmed.startsWith('{') || trimmed.startsWith('[')) {
          return encoder.convert(jsonDecode(trimmed));
        }
        return value;
      }
      if (value is Map || value is List) {
        return encoder.convert(value);
      }
      return value?.toString() ?? '';
    } catch (_) {
      return value?.toString() ?? '';
    }
  }

  Map<String, dynamic> _redactHeaders(Map<String, dynamic> headers) {
    final out = <String, dynamic>{};
    for (final entry in headers.entries) {
      final key = entry.key.toLowerCase();
      if (key == 'authorization' || key == 'x-api-key') {
        out[entry.key] = '<redacted>';
      } else {
        out[entry.key] = entry.value;
      }
    }
    return out;
  }

  dynamic _redactBody(dynamic value) {
    if (value is Map) {
      final out = <String, dynamic>{};
      for (final entry in value.entries) {
        final key = entry.key.toString().toLowerCase();
        if (key == 'password' || key == 'token' || key == 'access_token') {
          out[entry.key.toString()] = '<redacted>';
        } else {
          out[entry.key.toString()] = _redactBody(entry.value);
        }
      }
      return out;
    }

    if (value is List) {
      return value.map(_redactBody).toList();
    }

    return value;
  }

  @override
  void onRequest(RequestOptions options, RequestInterceptorHandler handler) {
    final msg = StringBuffer()
      ..writeln('[HTTP] → ${options.method} ${options.baseUrl}${options.path}')
      ..writeln('headers: ${_pretty(_redactHeaders(options.headers))}');

    if (options.queryParameters.isNotEmpty) {
      msg.writeln('query: ${_pretty(options.queryParameters)}');
    }

    if (options.data != null) {
      msg.writeln('data: ${_pretty(_redactBody(options.data))}');
    }

    developer.log(msg.toString(), name: 'navigate_core');
    handler.next(options);
  }

  @override
  void onResponse(Response response, ResponseInterceptorHandler handler) {
    final msg = StringBuffer()
      ..writeln('[HTTP] ← ${response.statusCode} ${response.requestOptions.method} ${response.requestOptions.baseUrl}${response.requestOptions.path}');

    if (response.data != null) {
      msg.writeln('data: ${_pretty(_redactBody(response.data))}');
    }

    developer.log(msg.toString(), name: 'navigate_core');
    handler.next(response);
  }

  @override
  void onError(DioException err, ErrorInterceptorHandler handler) {
    final msg = StringBuffer()
      ..writeln('[HTTP] ! ${err.requestOptions.method} ${err.requestOptions.baseUrl}${err.requestOptions.path}')
      ..writeln('type: ${err.type}')
      ..writeln('error: ${err.error}');

    developer.log(msg.toString(), name: 'navigate_core');
    handler.next(err);
  }
}
