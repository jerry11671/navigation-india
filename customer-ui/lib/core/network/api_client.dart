import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'api_config.dart';

/// Dio provider for API calls
final dioProvider = Provider<Dio>((ref) {
  final config = ref.watch(apiConfigProvider);
  
  final dio = Dio(BaseOptions(
    baseUrl: config.negotiatorBaseUrl,
    connectTimeout: config.connectTimeout,
    receiveTimeout: const Duration(seconds: 30),
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    },
  ));
  
  dio.interceptors.add(LogInterceptor(
    requestBody: true,
    responseBody: true,
  ));
  
  return dio;
});

/// Auth-aware Dio provider
final authDioProvider = Provider<Dio>((ref) {
  final config = ref.watch(apiConfigProvider);
  
  final dio = Dio(BaseOptions(
    baseUrl: config.apiBaseUrl,
    connectTimeout: config.connectTimeout,
    receiveTimeout: const Duration(seconds: 30),
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    },
  ));
  
  dio.interceptors.add(InterceptorsWrapper(
    onRequest: (options, handler) async {
      // TODO: Add auth token from secure storage
      // final token = await ref.read(authTokenProvider);
      // if (token != null) {
      //   options.headers['Authorization'] = 'Bearer $token';
      // }
      handler.next(options);
    },
    onError: (error, handler) {
      if (error.response?.statusCode == 401) {
        // TODO: Handle token refresh or logout
      }
      handler.next(error);
    },
  ));
  
  return dio;
});
