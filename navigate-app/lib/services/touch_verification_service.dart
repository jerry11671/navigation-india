import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:dio/dio.dart';
import 'package:nfc_manager/nfc_manager.dart';
import 'package:flutter_blue_plus/flutter_blue_plus.dart';
import 'package:geolocator/geolocator.dart';

/// Navigate Touch Verification Service
/// 
/// Apple-style proximity verification using NFC/Bluetooth/QR
/// Devices must physically touch or be in close proximity to verify.
/// 
/// Usage:
/// ```dart
/// final touchService = ref.read(touchVerificationProvider);
/// 
/// // Driver initiates touch for ride pickup
/// await touchService.initiateTouch(
///   sessionId: session.sessionId,
///   mode: TouchMode.nfc,
/// );
/// 
/// // Customer receives and completes
/// final result = await touchService.completeTouch(
///   sessionId: session.sessionId,
///   receivedPayload: driverPayload,
/// );
/// ```

// =============================================================================
// ENUMS
// =============================================================================

enum TouchMode {
  nfc,
  ble,
  ultrasound,
  qr,
  manual,
}

enum VerificationPurpose {
  ridePickup,
  rideDrop,
  cargoPickup,
  cargoDelivery,
  selfDriveHandover,
  selfDriveReturn,
  rentalStart,
  rentalEnd,
}

enum ParticipantRole {
  driver,
  customer,
  sender,
  recipient,
  owner,
  renter,
  operator,
}

enum TouchSessionStatus {
  pending,
  ready,
  verified,
  expired,
  failed,
}

// =============================================================================
// MODELS
// =============================================================================

class TouchSession {
  final String sessionId;
  final String bookingId;
  final VerificationPurpose purpose;
  final String initiatorId;
  final ParticipantRole initiatorRole;
  final String responderId;
  final ParticipantRole responderRole;
  final DateTime createdAt;
  final DateTime expiresAt;
  final TouchMode? mode;
  final bool initiatorReady;
  final bool responderReady;
  final bool verified;
  final DateTime? verifiedAt;
  final double? expectedLat;
  final double? expectedLng;
  final double maxDistanceMeters;

  TouchSession({
    required this.sessionId,
    required this.bookingId,
    required this.purpose,
    required this.initiatorId,
    required this.initiatorRole,
    required this.responderId,
    required this.responderRole,
    required this.createdAt,
    required this.expiresAt,
    this.mode,
    this.initiatorReady = false,
    this.responderReady = false,
    this.verified = false,
    this.verifiedAt,
    this.expectedLat,
    this.expectedLng,
    this.maxDistanceMeters = 50.0,
  });

  factory TouchSession.fromJson(Map<String, dynamic> json) {
    return TouchSession(
      sessionId: json['session_id'],
      bookingId: json['booking_id'],
      purpose: VerificationPurpose.values.firstWhere(
        (e) => e.name == _snakeToCamel(json['purpose']),
        orElse: () => VerificationPurpose.ridePickup,
      ),
      initiatorId: json['initiator_id'],
      initiatorRole: ParticipantRole.values.firstWhere(
        (e) => e.name == json['initiator_role'],
        orElse: () => ParticipantRole.driver,
      ),
      responderId: json['responder_id'],
      responderRole: ParticipantRole.values.firstWhere(
        (e) => e.name == json['responder_role'],
        orElse: () => ParticipantRole.customer,
      ),
      createdAt: DateTime.parse(json['created_at']),
      expiresAt: DateTime.parse(json['expires_at']),
      mode: json['mode'] != null
          ? TouchMode.values.firstWhere(
              (e) => e.name == json['mode'],
              orElse: () => TouchMode.nfc,
            )
          : null,
      initiatorReady: json['initiator_ready'] ?? false,
      responderReady: json['responder_ready'] ?? false,
      verified: json['verified'] ?? false,
      verifiedAt: json['verified_at'] != null
          ? DateTime.parse(json['verified_at'])
          : null,
      expectedLat: json['expected_location']?[0]?.toDouble(),
      expectedLng: json['expected_location']?[1]?.toDouble(),
      maxDistanceMeters: (json['max_distance_meters'] ?? 50.0).toDouble(),
    );
  }

  bool get isExpired => DateTime.now().isAfter(expiresAt);
  
  int get remainingSeconds => 
      expiresAt.difference(DateTime.now()).inSeconds.clamp(0, 60);
}

class TouchPayload {
  final String sessionId;
  final String participantId;
  final ParticipantRole role;
  final String challengeResponse;
  final int timestamp;
  final String deviceSignature;
  final double? lat;
  final double? lng;
  final String? nfcUid;
  final String? bleMac;

  TouchPayload({
    required this.sessionId,
    required this.participantId,
    required this.role,
    required this.challengeResponse,
    required this.timestamp,
    required this.deviceSignature,
    this.lat,
    this.lng,
    this.nfcUid,
    this.bleMac,
  });

  factory TouchPayload.fromJson(Map<String, dynamic> json) {
    return TouchPayload(
      sessionId: json['s'],
      participantId: json['p'],
      role: ParticipantRole.values.firstWhere(
        (e) => e.name == json['r'],
        orElse: () => ParticipantRole.customer,
      ),
      challengeResponse: json['c'],
      timestamp: json['t'],
      deviceSignature: json['d'],
      lat: json['l']?[0]?.toDouble(),
      lng: json['l']?[1]?.toDouble(),
      nfcUid: json['n'],
      bleMac: json['b'],
    );
  }

  Map<String, dynamic> toJson() => {
    's': sessionId,
    'p': participantId,
    'r': role.name,
    'c': challengeResponse,
    't': timestamp,
    'd': deviceSignature,
    'l': lat != null && lng != null ? [lat, lng] : null,
    'n': nfcUid,
    'b': bleMac,
  };

  String encode() => base64Encode(utf8.encode(jsonEncode(toJson())));
  
  static TouchPayload decode(String encoded) {
    final json = jsonDecode(utf8.decode(base64Decode(encoded)));
    return TouchPayload.fromJson(json);
  }
}

class TouchResult {
  final TouchSessionStatus status;
  final String? verificationId;
  final String? proofId;
  final String? error;
  final String? nextAction;
  final DateTime? verifiedAt;

  TouchResult({
    required this.status,
    this.verificationId,
    this.proofId,
    this.error,
    this.nextAction,
    this.verifiedAt,
  });

  factory TouchResult.fromJson(Map<String, dynamic> json) {
    return TouchResult(
      status: json['status'] == 'verified'
          ? TouchSessionStatus.verified
          : json['status'] == 'ready'
              ? TouchSessionStatus.ready
              : json['error'] != null
                  ? TouchSessionStatus.failed
                  : TouchSessionStatus.pending,
      verificationId: json['verification_id'],
      proofId: json['proof_id'],
      error: json['error'],
      nextAction: json['next_action'],
      verifiedAt: json['verified_at'] != null
          ? DateTime.parse(json['verified_at'])
          : null,
    );
  }

  bool get isVerified => status == TouchSessionStatus.verified;
  bool get hasFailed => status == TouchSessionStatus.failed;
}

class CargoRecipient {
  final String recipientId;
  final String phoneNumber;
  final String name;
  final String relationship;
  final String? alternatePhone;
  final String? deliveryInstructions;
  final bool otpFallbackAllowed;

  CargoRecipient({
    required this.recipientId,
    required this.phoneNumber,
    required this.name,
    required this.relationship,
    this.alternatePhone,
    this.deliveryInstructions,
    this.otpFallbackAllowed = false,
  });

  Map<String, dynamic> toJson() => {
    'recipient_phone': phoneNumber,
    'recipient_name': name,
    'relationship': relationship,
    'alternate_phone': alternatePhone,
    'delivery_instructions': deliveryInstructions,
    'otp_fallback': otpFallbackAllowed,
  };

  factory CargoRecipient.fromJson(Map<String, dynamic> json) {
    return CargoRecipient(
      recipientId: json['recipient_id'],
      phoneNumber: json['phone_number'],
      name: json['name'],
      relationship: json['relationship_to_sender'],
      alternatePhone: json['alternate_phone'],
      deliveryInstructions: json['delivery_instructions'],
      otpFallbackAllowed: json['otp_fallback_allowed'] ?? false,
    );
  }
}

// =============================================================================
// SERVICE
// =============================================================================

class TouchVerificationService {
  final Dio _dio;
  final String _baseUrl;
  
  // NFC
  bool _nfcAvailable = false;
  StreamSubscription? _nfcSubscription;
  
  // BLE
  bool _bleAvailable = false;
  StreamSubscription? _bleSubscription;
  
  // Callbacks
  Function(TouchPayload)? onPayloadReceived;
  Function(String)? onError;
  Function(TouchResult)? onVerificationComplete;

  TouchVerificationService({
    required Dio dio,
    required String baseUrl,
  })  : _dio = dio,
        _baseUrl = baseUrl;

  // ===========================================================================
  // INITIALIZATION
  // ===========================================================================

  Future<void> initialize() async {
    // Check NFC availability
    _nfcAvailable = await NfcManager.instance.isAvailable();
    debugPrint('NFC available: $_nfcAvailable');
    
    // Check BLE availability
    _bleAvailable = await FlutterBluePlus.isSupported;
    debugPrint('BLE available: $_bleAvailable');
  }

  Future<List<TouchMode>> getAvailableModes() async {
    final modes = <TouchMode>[];
    
    if (_nfcAvailable) modes.add(TouchMode.nfc);
    if (_bleAvailable) modes.add(TouchMode.ble);
    modes.add(TouchMode.qr); // Always available
    modes.add(TouchMode.manual); // Always available
    
    return modes;
  }

  // ===========================================================================
  // SESSION MANAGEMENT
  // ===========================================================================

  /// Get current touch session for a booking
  Future<TouchSession?> getSession(String bookingId, VerificationPurpose purpose) async {
    try {
      final response = await _dio.get(
        '$_baseUrl/touch/session',
        queryParameters: {
          'booking_id': bookingId,
          'purpose': _camelToSnake(purpose.name),
        },
      );
      
      if (response.data != null) {
        return TouchSession.fromJson(response.data);
      }
      return null;
    } catch (e) {
      debugPrint('Error getting session: $e');
      return null;
    }
  }

  /// Create ride pickup session (driver calls this)
  Future<TouchSession> createRidePickupSession({
    required String bookingId,
    required String driverId,
    required String customerId,
    required double pickupLat,
    required double pickupLng,
  }) async {
    final response = await _dio.post(
      '$_baseUrl/touch/session/ride-pickup',
      data: {
        'booking_id': bookingId,
        'driver_id': driverId,
        'customer_id': customerId,
        'pickup_location': [pickupLat, pickupLng],
      },
    );
    
    return TouchSession.fromJson(response.data);
  }

  /// Create ride drop session (customer calls this)
  Future<TouchSession> createRideDropSession({
    required String bookingId,
    required String driverId,
    required String customerId,
    required double dropLat,
    required double dropLng,
  }) async {
    final response = await _dio.post(
      '$_baseUrl/touch/session/ride-drop',
      data: {
        'booking_id': bookingId,
        'driver_id': driverId,
        'customer_id': customerId,
        'drop_location': [dropLat, dropLng],
      },
    );
    
    return TouchSession.fromJson(response.data);
  }

  /// Create cargo pickup session (sender calls this)
  Future<TouchSession> createCargoPickupSession({
    required String bookingId,
    required String driverId,
    required String senderId,
    required double pickupLat,
    required double pickupLng,
    required CargoRecipient recipient,
  }) async {
    final response = await _dio.post(
      '$_baseUrl/touch/session/cargo-pickup',
      data: {
        'booking_id': bookingId,
        'driver_id': driverId,
        'sender_id': senderId,
        'pickup_location': [pickupLat, pickupLng],
        'recipient': recipient.toJson(),
      },
    );
    
    return TouchSession.fromJson(response.data);
  }

  /// Create cargo delivery session (driver calls this)
  Future<TouchSession> createCargoDeliverySession({
    required String bookingId,
    required String driverId,
    required String recipientId,
    required double deliveryLat,
    required double deliveryLng,
  }) async {
    final response = await _dio.post(
      '$_baseUrl/touch/session/cargo-delivery',
      data: {
        'booking_id': bookingId,
        'driver_id': driverId,
        'recipient_id': recipientId,
        'delivery_location': [deliveryLat, deliveryLng],
      },
    );
    
    return TouchSession.fromJson(response.data);
  }

  /// Add cargo recipient (sender calls this when booking)
  Future<CargoRecipient> addCargoRecipient({
    required String bookingId,
    required String senderId,
    required String recipientPhone,
    required String recipientName,
    String relationship = 'other',
    String? alternatePhone,
    String? deliveryInstructions,
    bool otpFallback = false,
  }) async {
    final response = await _dio.post(
      '$_baseUrl/touch/cargo-recipient',
      data: {
        'booking_id': bookingId,
        'sender_id': senderId,
        'recipient_phone': recipientPhone,
        'recipient_name': recipientName,
        'relationship': relationship,
        'alternate_phone': alternatePhone,
        'delivery_instructions': deliveryInstructions,
        'otp_fallback': otpFallback,
      },
    );
    
    return CargoRecipient.fromJson(response.data);
  }

  // ===========================================================================
  // TOUCH VERIFICATION
  // ===========================================================================

  /// Initiate touch verification
  Future<TouchResult> initiateTouch({
    required String sessionId,
    required String participantId,
    required TouchMode mode,
  }) async {
    // Get current location
    final position = await _getCurrentLocation();
    
    // Get device info
    final deviceInfo = await _getDeviceInfo();
    
    final response = await _dio.post(
      '$_baseUrl/touch/initiate',
      data: {
        'session_id': sessionId,
        'participant_id': participantId,
        'mode': mode.name,
        'device_info': deviceInfo,
        'location': [position.latitude, position.longitude],
      },
    );
    
    final result = TouchResult.fromJson(response.data);
    
    if (result.status == TouchSessionStatus.ready) {
      // Start broadcasting/listening based on mode
      final payload = response.data['payload'] as String;
      await _startTouchMode(mode, payload, sessionId, participantId);
    }
    
    return result;
  }

  /// Complete touch verification after receiving payload
  Future<TouchResult> completeTouch({
    required String sessionId,
    required String participantId,
    required String receivedPayload,
    required String ownPayload,
  }) async {
    final position = await _getCurrentLocation();
    
    final response = await _dio.post(
      '$_baseUrl/touch/complete',
      data: {
        'session_id': sessionId,
        'participant_id': participantId,
        'received_payload': receivedPayload,
        'own_payload': ownPayload,
        'location': [position.latitude, position.longitude],
      },
    );
    
    final result = TouchResult.fromJson(response.data);
    
    // Stop touch mode
    await _stopTouchMode();
    
    // Notify callback
    onVerificationComplete?.call(result);
    
    return result;
  }

  // ===========================================================================
  // NFC HANDLING
  // ===========================================================================

  Future<void> _startNfc(String payload, String sessionId, String participantId) async {
    if (!_nfcAvailable) {
      onError?.call('NFC not available on this device');
      return;
    }

    // Start NFC session
    await NfcManager.instance.startSession(
      onDiscovered: (NfcTag tag) async {
        try {
          // Try to read NDEF
          final ndef = Ndef.from(tag);
          if (ndef != null) {
            final message = await ndef.read();
            if (message != null && message.records.isNotEmpty) {
              final record = message.records.first;
              final receivedPayload = utf8.decode(record.payload);
              
              // Parse and validate
              if (receivedPayload.contains('navigate_touch')) {
                final data = jsonDecode(receivedPayload);
                final touchPayload = TouchPayload.decode(data['payload']);
                onPayloadReceived?.call(touchPayload);
              }
            }
          }

          // Write our payload
          if (ndef != null && ndef.isWritable) {
            final ndefMessage = NdefMessage([
              NdefRecord.createText(jsonEncode({
                'type': 'navigate_touch',
                'payload': payload,
                'session': sessionId,
              })),
            ]);
            await ndef.write(ndefMessage);
          }
        } catch (e) {
          debugPrint('NFC error: $e');
          onError?.call('NFC communication failed');
        }
      },
      onError: (error) async {
        debugPrint('NFC session error: $error');
        onError?.call(error.message);
      },
    );
  }

  Future<void> _stopNfc() async {
    await NfcManager.instance.stopSession();
  }

  // ===========================================================================
  // BLE HANDLING
  // ===========================================================================

  Future<void> _startBle(String payload, String sessionId, String participantId) async {
    if (!_bleAvailable) {
      onError?.call('Bluetooth not available');
      return;
    }

    // Navigate Touch Service UUID
    const serviceUuid = '00001234-0000-1000-8000-00805f9b34fb';
    
    // Start scanning
    await FlutterBluePlus.startScan(
      withServices: [Guid(serviceUuid)],
      timeout: const Duration(seconds: 60),
    );

    _bleSubscription = FlutterBluePlus.scanResults.listen((results) {
      for (final result in results) {
        // Check for Navigate service
        for (final service in result.advertisementData.serviceUuids) {
          if (service.toString() == serviceUuid) {
            // Found another Navigate device
            _handleBleDevice(result.device, payload);
          }
        }
      }
    });

    // Also advertise ourselves
    // Note: Advertising requires platform-specific implementation
  }

  Future<void> _handleBleDevice(BluetoothDevice device, String ourPayload) async {
    try {
      await device.connect(timeout: const Duration(seconds: 10));
      
      final services = await device.discoverServices();
      for (final service in services) {
        if (service.uuid.toString() == '00001234-0000-1000-8000-00805f9b34fb') {
          for (final char in service.characteristics) {
            if (char.uuid.toString() == '00001235-0000-1000-8000-00805f9b34fb') {
              // Read their payload
              final value = await char.read();
              final data = jsonDecode(utf8.decode(value));
              final touchPayload = TouchPayload.decode(data['payload']);
              onPayloadReceived?.call(touchPayload);
              
              // Write our payload
              await char.write(utf8.encode(jsonEncode({
                'payload': ourPayload,
              })));
            }
          }
        }
      }
      
      await device.disconnect();
    } catch (e) {
      debugPrint('BLE error: $e');
    }
  }

  Future<void> _stopBle() async {
    await FlutterBluePlus.stopScan();
    await _bleSubscription?.cancel();
    _bleSubscription = null;
  }

  // ===========================================================================
  // QR CODE HANDLING
  // ===========================================================================

  /// Generate QR code data for display
  Future<String> generateQrCode({
    required String sessionId,
    required String participantId,
  }) async {
    final response = await _dio.post(
      '$_baseUrl/touch/qr/generate',
      data: {
        'session_id': sessionId,
        'participant_id': participantId,
      },
    );
    
    return response.data['qr_data'] as String;
  }

  /// Verify scanned QR code
  Future<TouchResult> verifyQrScan({
    required String sessionId,
    required String scannerId,
    required String scannedData,
  }) async {
    final response = await _dio.post(
      '$_baseUrl/touch/qr/verify',
      data: {
        'session_id': sessionId,
        'scanner_id': scannerId,
        'scanned_data': scannedData,
      },
    );
    
    return TouchResult.fromJson(response.data);
  }

  // ===========================================================================
  // HELPERS
  // ===========================================================================

  Future<void> _startTouchMode(
    TouchMode mode,
    String payload,
    String sessionId,
    String participantId,
  ) async {
    switch (mode) {
      case TouchMode.nfc:
        await _startNfc(payload, sessionId, participantId);
        break;
      case TouchMode.ble:
        await _startBle(payload, sessionId, participantId);
        break;
      case TouchMode.qr:
        // QR is handled separately via generateQrCode
        break;
      case TouchMode.ultrasound:
        // Ultrasound requires native implementation
        break;
      case TouchMode.manual:
        // Manual code is handled separately
        break;
    }
  }

  Future<void> _stopTouchMode() async {
    await _stopNfc();
    await _stopBle();
  }

  Future<Position> _getCurrentLocation() async {
    final permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) {
      await Geolocator.requestPermission();
    }
    
    return await Geolocator.getCurrentPosition(
      desiredAccuracy: LocationAccuracy.high,
    );
  }

  Future<Map<String, dynamic>> _getDeviceInfo() async {
    // Get device-specific info
    return {
      'device_id': 'device_${DateTime.now().millisecondsSinceEpoch}',
      'app_version': '1.0.0',
      'os': defaultTargetPlatform.name,
      'nfc_uid': _nfcAvailable ? 'nfc_available' : null,
      'ble_mac': _bleAvailable ? 'ble_available' : null,
    };
  }

  void dispose() {
    _stopTouchMode();
  }
}

// =============================================================================
// PROVIDER
// =============================================================================

final touchVerificationProvider = Provider<TouchVerificationService>((ref) {
  final dio = Dio(BaseOptions(
    connectTimeout: const Duration(seconds: 30),
    receiveTimeout: const Duration(seconds: 30),
  ));
  
  // Get base URL from config
  const baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'https://api.navigate.app/v1',
  );
  
  final service = TouchVerificationService(dio: dio, baseUrl: baseUrl);
  service.initialize();
  
  ref.onDispose(() => service.dispose());
  
  return service;
});

// =============================================================================
// STATE NOTIFIER FOR UI
// =============================================================================

class TouchVerificationState {
  final TouchSession? session;
  final TouchSessionStatus status;
  final TouchMode? activeMode;
  final String? payload;
  final String? error;
  final bool isLoading;
  final int remainingSeconds;

  TouchVerificationState({
    this.session,
    this.status = TouchSessionStatus.pending,
    this.activeMode,
    this.payload,
    this.error,
    this.isLoading = false,
    this.remainingSeconds = 60,
  });

  TouchVerificationState copyWith({
    TouchSession? session,
    TouchSessionStatus? status,
    TouchMode? activeMode,
    String? payload,
    String? error,
    bool? isLoading,
    int? remainingSeconds,
  }) {
    return TouchVerificationState(
      session: session ?? this.session,
      status: status ?? this.status,
      activeMode: activeMode ?? this.activeMode,
      payload: payload ?? this.payload,
      error: error ?? this.error,
      isLoading: isLoading ?? this.isLoading,
      remainingSeconds: remainingSeconds ?? this.remainingSeconds,
    );
  }
}

class TouchVerificationNotifier extends StateNotifier<TouchVerificationState> {
  final TouchVerificationService _service;
  Timer? _countdownTimer;

  TouchVerificationNotifier(this._service) : super(TouchVerificationState()) {
    _service.onPayloadReceived = _onPayloadReceived;
    _service.onError = _onError;
    _service.onVerificationComplete = _onVerificationComplete;
  }

  Future<void> startSession(TouchSession session, TouchMode mode, String participantId) async {
    state = state.copyWith(
      session: session,
      activeMode: mode,
      isLoading: true,
      remainingSeconds: session.remainingSeconds,
    );

    // Start countdown
    _startCountdown();

    try {
      final result = await _service.initiateTouch(
        sessionId: session.sessionId,
        participantId: participantId,
        mode: mode,
      );

      state = state.copyWith(
        status: result.status,
        isLoading: false,
      );
    } catch (e) {
      state = state.copyWith(
        error: e.toString(),
        isLoading: false,
        status: TouchSessionStatus.failed,
      );
    }
  }

  void _startCountdown() {
    _countdownTimer?.cancel();
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (state.remainingSeconds <= 0) {
        timer.cancel();
        state = state.copyWith(status: TouchSessionStatus.expired);
      } else {
        state = state.copyWith(remainingSeconds: state.remainingSeconds - 1);
      }
    });
  }

  void _onPayloadReceived(TouchPayload payload) {
    state = state.copyWith(payload: payload.encode());
  }

  void _onError(String error) {
    state = state.copyWith(error: error);
  }

  void _onVerificationComplete(TouchResult result) {
    _countdownTimer?.cancel();
    state = state.copyWith(
      status: result.status,
      error: result.error,
    );
  }

  @override
  void dispose() {
    _countdownTimer?.cancel();
    _service.dispose();
    super.dispose();
  }
}

final touchVerificationStateProvider =
    StateNotifierProvider<TouchVerificationNotifier, TouchVerificationState>((ref) {
  final service = ref.watch(touchVerificationProvider);
  return TouchVerificationNotifier(service);
});

// =============================================================================
// HELPERS
// =============================================================================

String _camelToSnake(String input) {
  return input.replaceAllMapped(
    RegExp(r'[A-Z]'),
    (match) => '_${match.group(0)!.toLowerCase()}',
  );
}

String _snakeToCamel(String input) {
  return input.replaceAllMapped(
    RegExp(r'_([a-z])'),
    (match) => match.group(1)!.toUpperCase(),
  );
}
