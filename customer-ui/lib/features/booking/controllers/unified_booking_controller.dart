import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:dio/dio.dart';

import '../../../core/network/api_client.dart';
import '../models/vehicle_model.dart';

/// Unified Booking Controller
/// Manages vehicle listing, fare estimation, and booking creation

// =============================================================================
// PROVIDERS
// =============================================================================

/// Vehicles list provider
final vehiclesProvider = FutureProvider.autoDispose<List<VehicleModel>>((ref) async {
  final service = ref.watch(unifiedBookingServiceProvider);
  return service.getVehicles();
});

/// Vehicles by phase provider
final vehiclesByPhaseProvider = FutureProvider.autoDispose.family<List<VehicleModel>, int>((ref, phase) async {
  final service = ref.watch(unifiedBookingServiceProvider);
  return service.getVehicles(phase: phase);
});

/// Fare estimate provider
final fareEstimateProvider = StateNotifierProvider.autoDispose<FareEstimateNotifier, AsyncValue<FareEstimate?>>((ref) {
  final service = ref.watch(unifiedBookingServiceProvider);
  return FareEstimateNotifier(service);
});

/// KYC status provider
final kycStatusProvider = FutureProvider.autoDispose<KycStatus>((ref) async {
  final service = ref.watch(unifiedBookingServiceProvider);
  return service.getKycStatus();
});

/// Booking creation provider
final createBookingProvider = StateNotifierProvider.autoDispose<CreateBookingNotifier, AsyncValue<BookingResponse?>>((ref) {
  final service = ref.watch(unifiedBookingServiceProvider);
  return CreateBookingNotifier(service);
});

// =============================================================================
// SERVICE
// =============================================================================

final unifiedBookingServiceProvider = Provider<UnifiedBookingService>((ref) {
  final dio = ref.watch(dioProvider);
  return UnifiedBookingService(dio);
});

class UnifiedBookingService {
  final Dio _dio;
  
  UnifiedBookingService(this._dio);

  /// Get all vehicles, optionally filtered by phase
  Future<List<VehicleModel>> getVehicles({int? phase}) async {
    try {
      final response = await _dio.get(
        '/booking/vehicles',
        queryParameters: phase != null ? {'phase': phase} : null,
      );
      
      final List<dynamic> data = response.data as List<dynamic>;
      return data.map((json) => VehicleModel.fromJson(json as Map<String, dynamic>)).toList();
    } catch (e) {
      throw Exception('Failed to load vehicles: $e');
    }
  }

  /// Get fare estimate
  Future<FareEstimate> estimateFare({
    required String vehicleId,
    required double pickupLat,
    required double pickupLng,
    double? dropLat,
    double? dropLng,
    double? distanceKm,
    double? durationHours,
    double? cargoValue,
  }) async {
    try {
      final response = await _dio.post(
        '/booking/fare-estimate',
        data: {
          'vehicle_id': vehicleId,
          'pickup_location': {'lat': pickupLat, 'lng': pickupLng},
          if (dropLat != null && dropLng != null)
            'drop_location': {'lat': dropLat, 'lng': dropLng},
          if (distanceKm != null) 'distance_km': distanceKm,
          if (durationHours != null) 'duration_hours': durationHours,
          if (cargoValue != null) 'cargo_value': cargoValue,
        },
      );
      
      return FareEstimate.fromJson(response.data as Map<String, dynamic>);
    } catch (e) {
      throw Exception('Failed to estimate fare: $e');
    }
  }

  /// Get KYC status
  Future<KycStatus> getKycStatus() async {
    try {
      final response = await _dio.get('/booking/kyc-status/current');
      return KycStatus.fromJson(response.data as Map<String, dynamic>);
    } catch (e) {
      throw Exception('Failed to get KYC status: $e');
    }
  }

  /// Create booking
  Future<BookingResponse> createBooking({
    required String vehicleId,
    required double pickupLat,
    required double pickupLng,
    double? dropLat,
    double? dropLng,
    String? cargoDescription,
    double? cargoValue,
    double? cargoWeightKg,
    CargoRecipient? recipient,
    int? rentalHours,
    int? rentalDays,
    String? siteAddress,
    String? sitePermitNumber,
    required String paymentMethod,
  }) async {
    try {
      final response = await _dio.post(
        '/booking/create',
        data: {
          'vehicle_id': vehicleId,
          'pickup_location': {'lat': pickupLat, 'lng': pickupLng},
          if (dropLat != null && dropLng != null)
            'drop_location': {'lat': dropLat, 'lng': dropLng},
          if (cargoDescription != null) 'cargo_description': cargoDescription,
          if (cargoValue != null) 'cargo_value': cargoValue,
          if (cargoWeightKg != null) 'cargo_weight_kg': cargoWeightKg,
          if (recipient != null) 'recipient': recipient.toJson(),
          if (rentalHours != null) 'rental_hours': rentalHours,
          if (rentalDays != null) 'rental_days': rentalDays,
          if (siteAddress != null) 'site_address': siteAddress,
          if (sitePermitNumber != null) 'site_permit_number': sitePermitNumber,
          'payment_method': paymentMethod,
        },
      );
      
      return BookingResponse.fromJson(response.data as Map<String, dynamic>);
    } catch (e) {
      throw Exception('Failed to create booking: $e');
    }
  }

  /// Add cargo recipient
  Future<CargoRecipient> addCargoRecipient({
    required String bookingId,
    required CargoRecipient recipient,
  }) async {
    try {
      final response = await _dio.post(
        '/booking/cargo/recipient',
        data: {
          'booking_id': bookingId,
          'recipient': recipient.toJson(),
        },
      );
      
      return CargoRecipient.fromJson(response.data as Map<String, dynamic>);
    } catch (e) {
      throw Exception('Failed to add recipient: $e');
    }
  }

  /// Check compliance
  Future<Map<String, dynamic>> checkCompliance({
    required String bookingId,
    required String vehicleId,
    double? cargoValue,
    double? cargoWeightKg,
    String? pickupState,
    String? dropState,
  }) async {
    try {
      final response = await _dio.post(
        '/booking/compliance/check',
        data: {
          'booking_id': bookingId,
          'vehicle_id': vehicleId,
          if (cargoValue != null) 'cargo_value': cargoValue,
          if (cargoWeightKg != null) 'cargo_weight_kg': cargoWeightKg,
          if (pickupState != null) 'pickup_state': pickupState,
          if (dropState != null) 'drop_state': dropState,
        },
      );
      
      return response.data as Map<String, dynamic>;
    } catch (e) {
      throw Exception('Failed to check compliance: $e');
    }
  }
}

// =============================================================================
// STATE NOTIFIERS
// =============================================================================

class FareEstimateNotifier extends StateNotifier<AsyncValue<FareEstimate?>> {
  final UnifiedBookingService _service;
  
  FareEstimateNotifier(this._service) : super(const AsyncValue.data(null));

  Future<void> estimate({
    required String vehicleId,
    required double pickupLat,
    required double pickupLng,
    double? dropLat,
    double? dropLng,
    double? distanceKm,
    double? cargoValue,
  }) async {
    state = const AsyncValue.loading();
    
    try {
      final estimate = await _service.estimateFare(
        vehicleId: vehicleId,
        pickupLat: pickupLat,
        pickupLng: pickupLng,
        dropLat: dropLat,
        dropLng: dropLng,
        distanceKm: distanceKm,
        cargoValue: cargoValue,
      );
      state = AsyncValue.data(estimate);
    } catch (e, st) {
      state = AsyncValue.error(e, st);
    }
  }

  void clear() {
    state = const AsyncValue.data(null);
  }
}

class CreateBookingNotifier extends StateNotifier<AsyncValue<BookingResponse?>> {
  final UnifiedBookingService _service;
  
  CreateBookingNotifier(this._service) : super(const AsyncValue.data(null));

  Future<BookingResponse?> create({
    required String vehicleId,
    required double pickupLat,
    required double pickupLng,
    double? dropLat,
    double? dropLng,
    String? cargoDescription,
    double? cargoValue,
    double? cargoWeightKg,
    CargoRecipient? recipient,
    int? rentalHours,
    int? rentalDays,
    String? siteAddress,
    String? sitePermitNumber,
    required String paymentMethod,
  }) async {
    state = const AsyncValue.loading();
    
    try {
      final response = await _service.createBooking(
        vehicleId: vehicleId,
        pickupLat: pickupLat,
        pickupLng: pickupLng,
        dropLat: dropLat,
        dropLng: dropLng,
        cargoDescription: cargoDescription,
        cargoValue: cargoValue,
        cargoWeightKg: cargoWeightKg,
        recipient: recipient,
        rentalHours: rentalHours,
        rentalDays: rentalDays,
        siteAddress: siteAddress,
        sitePermitNumber: sitePermitNumber,
        paymentMethod: paymentMethod,
      );
      state = AsyncValue.data(response);
      return response;
    } catch (e, st) {
      state = AsyncValue.error(e, st);
      return null;
    }
  }

  void clear() {
    state = const AsyncValue.data(null);
  }
}
