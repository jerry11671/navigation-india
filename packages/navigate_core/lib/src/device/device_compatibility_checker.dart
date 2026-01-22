import 'dart:io';
import 'package:device_info_plus/device_info_plus.dart';
import 'package:flutter/foundation.dart';

/// Device compatibility requirements for Navigate autonomous system
class DeviceCompatibilityChecker {
  static const int minAndroidSdkVersion = 26; // Android 8.0 Oreo (2017)
  static const int minIosVersion = 14; // iOS 14.0 (2020)
  
  static DeviceCompatibilityChecker? _instance;
  static DeviceCompatibilityChecker get instance {
    _instance ??= DeviceCompatibilityChecker._();
    return _instance!;
  }
  
  DeviceCompatibilityChecker._();
  
  final DeviceInfoPlugin _deviceInfo = DeviceInfoPlugin();
  
  Future<DeviceCompatibilityResult> checkCompatibility() async {
    if (kIsWeb) {
      return DeviceCompatibilityResult(
        isCompatible: true,
        platform: 'Web',
        deviceModel: 'Browser',
      );
    }
    
    if (Platform.isAndroid) {
      return await _checkAndroidCompatibility();
    } else if (Platform.isIOS) {
      return await _checkIosCompatibility();
    }
    
    return DeviceCompatibilityResult(
      isCompatible: false,
      platform: Platform.operatingSystem,
      deviceModel: 'Unknown',
      incompatibilityReason: 'Platform not supported. Navigate is available for Android 8.0+ and iOS 14.0+ devices only.',
    );
  }
  
  Future<DeviceCompatibilityResult> _checkAndroidCompatibility() async {
    final androidInfo = await _deviceInfo.androidInfo;
    final sdkInt = androidInfo.version.sdkInt;
    final model = androidInfo.model;
    final manufacturer = androidInfo.manufacturer;
    
    final isCompatible = sdkInt >= minAndroidSdkVersion;
    
    return DeviceCompatibilityResult(
      isCompatible: isCompatible,
      platform: 'Android',
      deviceModel: '$manufacturer $model',
      osVersion: 'Android ${androidInfo.version.release} (SDK $sdkInt)',
      incompatibilityReason: isCompatible 
        ? null 
        : 'Navigate requires Android 8.0 (Oreo) or higher.\n\nYour device: Android ${androidInfo.version.release}\nRequired: Android 8.0+\n\nPlease upgrade your device to use Navigate.',
      minimumRequirement: 'Android 8.0 (Oreo) or higher',
    );
  }
  
  Future<DeviceCompatibilityResult> _checkIosCompatibility() async {
    final iosInfo = await _deviceInfo.iosInfo;
    final systemVersion = iosInfo.systemVersion;
    final model = iosInfo.model;
    
    final versionParts = systemVersion.split('.');
    final majorVersion = int.tryParse(versionParts.first) ?? 0;
    
    final isCompatible = majorVersion >= minIosVersion;
    
    return DeviceCompatibilityResult(
      isCompatible: isCompatible,
      platform: 'iOS',
      deviceModel: model,
      osVersion: 'iOS $systemVersion',
      incompatibilityReason: isCompatible
        ? null
        : 'Navigate requires iOS 14.0 or higher.\n\nYour device: iOS $systemVersion\nRequired: iOS 14.0+\n\nPlease upgrade your device to use Navigate.',
      minimumRequirement: 'iOS 14.0 or higher',
    );
  }
}

class DeviceCompatibilityResult {
  final bool isCompatible;
  final String platform;
  final String deviceModel;
  final String? osVersion;
  final String? incompatibilityReason;
  final String? minimumRequirement;
  
  DeviceCompatibilityResult({
    required this.isCompatible,
    required this.platform,
    required this.deviceModel,
    this.osVersion,
    this.incompatibilityReason,
    this.minimumRequirement,
  });
}
