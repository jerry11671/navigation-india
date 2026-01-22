import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:dio/dio.dart';
import 'package:navigate_core/navigate_core.dart';

class _LoggingInterceptor extends Interceptor {
  @override
  void onRequest(RequestOptions options, RequestInterceptorHandler handler) {
    print('═══════════════════════════════════════════════════════════');
    print('🌐 REQUEST: ${options.method} ${options.uri}');
    if (options.data != null) {
      print('📦 BODY: ${options.data}');
    }
    if (options.queryParameters.isNotEmpty) {
      print('🔍 QUERY: ${options.queryParameters}');
    }
    print('═══════════════════════════════════════════════════════════');
    handler.next(options);
  }

  @override
  void onResponse(Response response, ResponseInterceptorHandler handler) {
    print('═══════════════════════════════════════════════════════════');
    print('✅ RESPONSE: ${response.statusCode} ${response.requestOptions.uri}');
    print('📥 DATA: ${response.data}');
    print('═══════════════════════════════════════════════════════════');
    handler.next(response);
  }

  @override
  void onError(DioException err, ErrorInterceptorHandler handler) {
    print('═══════════════════════════════════════════════════════════');
    print('❌ ERROR: ${err.type} ${err.requestOptions.uri}');
    print('💥 MESSAGE: ${err.message}');
    if (err.response != null) {
      print('📥 RESPONSE: ${err.response?.data}');
    }
    print('═══════════════════════════════════════════════════════════');
    handler.next(err);
  }
}

final bookingProvider = StateNotifierProvider<BookingNotifier, BookingState>((ref) {
  final config = ref.watch(appConfigProvider);
  final dio = Dio(BaseOptions(
    baseUrl: config.apiBaseUrl,
    connectTimeout: const Duration(seconds: 30),
    receiveTimeout: const Duration(seconds: 30),
  ));
  dio.interceptors.add(_LoggingInterceptor());
  return BookingNotifier(dio);
});

class BookingState {
  final bool isLoading;
  final String? currentRideId;
  final Map<String, dynamic>? currentRide;
  final List<Map<String, dynamic>> bids;
  final Map<String, dynamic>? invoice;
  final String? error;

  BookingState({
    this.isLoading = false,
    this.currentRideId,
    this.currentRide,
    this.bids = const [],
    this.invoice,
    this.error,
  });

  BookingState copyWith({
    bool? isLoading,
    String? currentRideId,
    Map<String, dynamic>? currentRide,
    List<Map<String, dynamic>>? bids,
    Map<String, dynamic>? invoice,
    String? error,
  }) {
    return BookingState(
      isLoading: isLoading ?? this.isLoading,
      currentRideId: currentRideId ?? this.currentRideId,
      currentRide: currentRide ?? this.currentRide,
      bids: bids ?? this.bids,
      invoice: invoice ?? this.invoice,
      error: error,
    );
  }
}

class BookingNotifier extends StateNotifier<BookingState> {
  final Dio _dio;

  BookingNotifier(this._dio) : super(BookingState());

  Future<List<Map<String, dynamic>>> getVehicleTypes({String category = 'passenger'}) async {
    print('🚗 Fetching vehicle types for category: $category');
    try {
      final response = await _dio.get('/riders/vehicle-types/', queryParameters: {'category': category});
      final vehicles = List<Map<String, dynamic>>.from(response.data);
      print('✅ Got ${vehicles.length} vehicle types');
      return vehicles;
    } catch (e) {
      print('❌ Failed to get vehicle types: $e');
      return [];
    }
  }

  Future<String> createRide({
    required String pickup,
    required String drop,
    required String vehicleType,
    String vehicleTypeId = 'VT002',
    double distanceKm = 10,
    int durationMinutes = 25,
    String paymentMethod = 'wallet',
    Map<String, String> preferences = const {},
    double pickupLat = 12.9716,
    double pickupLon = 77.5946,
    double dropLat = 12.9352,
    double dropLon = 77.6245,
    double estimatedFare = 150.0,
  }) async {
    print('🚗 Creating private ride: $pickup → $drop');
    state = state.copyWith(isLoading: true, error: null);

    try {
      final response = await _dio.post('/api/v1/private-rides/create', data: {
        'pickup': {
          'lat': pickupLat,
          'lon': pickupLon,
          'address': pickup,
        },
        'drop': {
          'lat': dropLat,
          'lon': dropLon,
          'address': drop,
        },
        'vehicle_type': vehicleType,
        'estimated_fare': estimatedFare,
        'estimated_distance_km': distanceKm,
        'estimated_duration_minutes': durationMinutes,
        'payment_method': paymentMethod,
      });

      final rideId = response.data['ride_id'] as String;
      final ride = Map<String, dynamic>.from(response.data);
      
      state = state.copyWith(
        isLoading: false,
        currentRideId: rideId,
        currentRide: ride,
      );

      print('✅ Private ride created: $rideId');
      print('📋 Status: ${ride['status']}');
      
      return rideId;
    } catch (e) {
      print('❌ Failed to create ride: $e');
      state = state.copyWith(isLoading: false, error: e.toString());
      rethrow;
    }
  }


  Future<Map<String, dynamic>> getRideStatus(String rideId) async {
    try {
      final response = await _dio.get('/api/v1/private-rides/$rideId');
      final ride = Map<String, dynamic>.from(response.data);
      state = state.copyWith(currentRide: ride);
      return ride;
    } catch (e) {
      print('❌ Failed to get ride status: $e');
      return {'status': 'error', 'error': e.toString()};
    }
  }

  Future<List<Map<String, dynamic>>> getBids(String rideId) async {
    print('💰 Fetching bids for ride: $rideId');
    try {
      final response = await _dio.get('/api/v1/private-rides/bids/$rideId');
      final bids = List<Map<String, dynamic>>.from(response.data['bids'] ?? []);
      state = state.copyWith(bids: bids);
      print('✅ Got ${bids.length} bids');
      return bids;
    } catch (e) {
      print('❌ Failed to get bids: $e');
      return [];
    }
  }

  Future<Map<String, dynamic>> acceptBid(String bidId) async {
    print('✅ Accepting bid: $bidId');
    state = state.copyWith(isLoading: true);
    try {
      final response = await _dio.post('/api/v1/private-rides/accept-bid', data: {'bid_id': bidId});
      final result = Map<String, dynamic>.from(response.data);
      
      state = state.copyWith(
        isLoading: false,
        currentRide: result,
      );
      
      print('✅ Bid accepted, driver assigned');
      print('🔐 OTP: ${result['otp']}');
      print('💰 Payment collected: ${result['payment_collected']}');
      
      return result;
    } catch (e) {
      print('❌ Failed to accept bid: $e');
      state = state.copyWith(isLoading: false, error: e.toString());
      rethrow;
    }
  }

  /// Send counter offer to driver's bid
  /// counterPrice should be between rider's initial fare and driver's bid amount
  Future<Map<String, dynamic>> sendCounterOffer(String bidId, double counterPrice) async {
    print('💰 Sending counter offer: ₹$counterPrice for bid $bidId');
    state = state.copyWith(isLoading: true);
    try {
      final response = await _dio.post('/riders/bids/counter-offer/', data: {
        'bid_id': bidId,
        'counter_price': counterPrice,
      });
      final counterOffer = Map<String, dynamic>.from(response.data['counter_offer']);
      state = state.copyWith(isLoading: false);
      print('✅ Counter offer sent');
      return counterOffer;
    } catch (e) {
      print('❌ Failed to send counter offer: $e');
      state = state.copyWith(isLoading: false, error: e.toString());
      rethrow;
    }
  }

  Future<void> cancelRide(String rideId, {String reason = 'User cancelled'}) async {
    print('❌ Cancelling ride: $rideId');
    try {
      await _dio.post('/api/v1/private-rides/cancel', data: {
        'ride_id': rideId,
      });
      state = BookingState();
      print('✅ Ride cancelled');
    } catch (e) {
      print('❌ Failed to cancel ride: $e');
      rethrow;
    }
  }

  /// Verify OTP when driver arrives (passenger provides OTP to driver)
  Future<Map<String, dynamic>> verifyOTP(String rideId, String otp) async {
    print('🔐 Verifying OTP for ride: $rideId');
    try {
      final response = await _dio.post('/api/v1/private-rides/verify-otp', data: {
        'ride_id': rideId,
        'otp': otp,
      });
      final result = Map<String, dynamic>.from(response.data);
      state = state.copyWith(currentRide: result);
      print('✅ OTP verified, ride started');
      return result;
    } catch (e) {
      print('❌ Failed to verify OTP: $e');
      rethrow;
    }
  }

  Future<Map<String, dynamic>> getInvoice(String invoiceId) async {
    print('📄 Fetching invoice: $invoiceId');
    try {
      final response = await _dio.get('/invoices/$invoiceId');
      final invoice = Map<String, dynamic>.from(response.data);
      state = state.copyWith(invoice: invoice);
      return invoice;
    } catch (e) {
      print('❌ Failed to get invoice: $e');
      rethrow;
    }
  }

  void reset() {
    state = BookingState();
  }
}
