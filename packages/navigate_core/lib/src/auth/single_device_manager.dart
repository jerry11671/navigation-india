import 'dart:async';
import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';

/// Manages single-device login enforcement
/// Only one device can be logged in per user at a time
class SingleDeviceManager {
  final Dio _dio;
  final String _baseUrl;
  
  SingleDeviceManager({
    required Dio dio,
    required String baseUrl,
  }) : _dio = dio, _baseUrl = baseUrl;

  /// Check if user is already logged in on another device
  /// Returns device info if logged in elsewhere, null if not
  Future<ExistingDeviceInfo?> checkExistingLogin(int userId) async {
    try {
      final response = await _dio.get(
        '$_baseUrl/auth/check-device',
        queryParameters: {'user_id': userId},
      );

      if (response.data['has_active_session'] == true) {
        return ExistingDeviceInfo.fromJson(response.data['device_info']);
      }

      return null;
    } catch (e) {
      debugPrint('Error checking existing login: $e');
      rethrow;
    }
  }

  /// Generate OTP for device switch confirmation
  /// Sends OTP to user's phone via push notification
  Future<String> generateDeviceSwitchOtp(int userId, String newDeviceId) async {
    try {
      final response = await _dio.post(
        '$_baseUrl/auth/generate-device-switch-otp',
        data: {
          'user_id': userId,
          'new_device_id': newDeviceId,
          'timestamp': DateTime.now().toIso8601String(),
        },
      );

      return response.data['otp_id'];
    } catch (e) {
      debugPrint('Error generating device switch OTP: $e');
      rethrow;
    }
  }

  /// Verify OTP and complete device switch
  /// This will logout the old device and login the new one
  Future<DeviceSwitchResult> verifyAndSwitchDevice({
    required int userId,
    required String newDeviceId,
    required String otpId,
    required String otpCode,
  }) async {
    try {
      final response = await _dio.post(
        '$_baseUrl/auth/verify-device-switch',
        data: {
          'user_id': userId,
          'new_device_id': newDeviceId,
          'otp_id': otpId,
          'otp_code': otpCode,
        },
      );

      return DeviceSwitchResult(
        success: response.data['success'] ?? false,
        accessToken: response.data['access_token'],
        refreshToken: response.data['refresh_token'],
        message: response.data['message'],
      );
    } catch (e) {
      debugPrint('Error verifying device switch: $e');
      rethrow;
    }
  }

  /// Force logout from old device (emergency use)
  Future<void> forceLogoutOldDevice(int userId) async {
    try {
      await _dio.post(
        '$_baseUrl/auth/force-logout',
        data: {'user_id': userId},
      );
    } catch (e) {
      debugPrint('Error forcing logout: $e');
      rethrow;
    }
  }

  /// Register current device for push notifications
  Future<void> registerDeviceForPush({
    required int userId,
    required String deviceId,
    required String fcmToken,
  }) async {
    try {
      await _dio.post(
        '$_baseUrl/auth/register-device',
        data: {
          'user_id': userId,
          'device_id': deviceId,
          'fcm_token': fcmToken,
          'platform': defaultTargetPlatform.toString(),
        },
      );
    } catch (e) {
      debugPrint('Error registering device: $e');
      rethrow;
    }
  }
}

class ExistingDeviceInfo {
  final String deviceId;
  final String deviceModel;
  final String platform;
  final DateTime lastActiveAt;

  ExistingDeviceInfo({
    required this.deviceId,
    required this.deviceModel,
    required this.platform,
    required this.lastActiveAt,
  });

  factory ExistingDeviceInfo.fromJson(Map<String, dynamic> json) {
    return ExistingDeviceInfo(
      deviceId: json['device_id'] ?? '',
      deviceModel: json['device_model'] ?? 'Unknown Device',
      platform: json['platform'] ?? 'Unknown',
      lastActiveAt: DateTime.parse(json['last_active_at'] ?? DateTime.now().toIso8601String()),
    );
  }
}

class DeviceSwitchResult {
  final bool success;
  final String? accessToken;
  final String? refreshToken;
  final String? message;

  DeviceSwitchResult({
    required this.success,
    this.accessToken,
    this.refreshToken,
    this.message,
  });
}
