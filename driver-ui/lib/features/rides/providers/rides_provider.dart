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

final ridesProvider = StateNotifierProvider<RidesNotifier, RidesState>((ref) {
  final config = ref.watch(appConfigProvider);
  final dio = Dio(BaseOptions(
    baseUrl: config.apiBaseUrl,
    connectTimeout: const Duration(seconds: 30),
    receiveTimeout: const Duration(seconds: 30),
  ));
  dio.interceptors.add(_LoggingInterceptor());
  return RidesNotifier(dio);
});

class RidesState {
  final bool isLoading;
  final List<Map<String, dynamic>> availableRides;
  final Map<String, dynamic>? currentRide;
  final Map<String, dynamic>? activeBid;
  final Map<String, dynamic>? counterOffer;
  final String? error;

  RidesState({
    this.isLoading = false,
    this.availableRides = const [],
    this.currentRide,
    this.activeBid,
    this.counterOffer,
    this.error,
  });

  RidesState copyWith({
    bool? isLoading,
    List<Map<String, dynamic>>? availableRides,
    Map<String, dynamic>? currentRide,
    Map<String, dynamic>? activeBid,
    Map<String, dynamic>? counterOffer,
    String? error,
  }) {
    return RidesState(
      isLoading: isLoading ?? this.isLoading,
      availableRides: availableRides ?? this.availableRides,
      currentRide: currentRide ?? this.currentRide,
      activeBid: activeBid ?? this.activeBid,
      counterOffer: counterOffer ?? this.counterOffer,
      error: error,
    );
  }
}

class RidesNotifier extends StateNotifier<RidesState> {
  final Dio _dio;

  RidesNotifier(this._dio) : super(RidesState());

  Future<List<Map<String, dynamic>>> getAvailableRides({String? city}) async {
    print('🚗 Fetching available rides...');
    state = state.copyWith(isLoading: true);
    try {
      final response = await _dio.get('/api/v1/private-rides/available');
      final rides = List<Map<String, dynamic>>.from(response.data['rides'] ?? []);
      state = state.copyWith(isLoading: false, availableRides: rides);
      print('✅ Got ${rides.length} available rides');
      return rides;
    } catch (e) {
      print('❌ Failed to get available rides: $e');
      state = state.copyWith(isLoading: false, error: e.toString());
      return [];
    }
  }

  Future<Map<String, dynamic>> getRideDetails(String rideId) async {
    print('📋 Fetching ride details: $rideId');
    try {
      final response = await _dio.get('/api/v1/private-rides/$rideId');
      final ride = Map<String, dynamic>.from(response.data);
      state = state.copyWith(currentRide: ride);
      return ride;
    } catch (e) {
      print('❌ Failed to get ride details: $e');
      return {};
    }
  }

  Future<Map<String, dynamic>> submitBid(String rideId, double bidAmount) async {
    print('💰 Submitting bid: ₹$bidAmount for ride $rideId');
    state = state.copyWith(isLoading: true);
    try {
      final response = await _dio.post('/api/v1/private-rides/bid', data: {
        'ride_id': rideId,
        'bid_amount': bidAmount,
      });
      
      final bidId = response.data['bid_id'] as String;
      state = state.copyWith(
        isLoading: false,
        activeBid: {'bid_id': bidId, 'ride_id': rideId, 'amount': bidAmount},
      );
      print('✅ Bid submitted: $bidId');
      return {'bid_id': bidId, 'success': true};
    } catch (e) {
      print('❌ Failed to submit bid: $e');
      state = state.copyWith(isLoading: false, error: e.toString());
      rethrow;
    }
  }

  Future<Map<String, dynamic>?> checkCounterOffer(String bidId) async {
    print('🔍 Checking for counter offer on bid: $bidId');
    try {
      final response = await _dio.get('/drivers/counter-offer/$bidId/');
      final offers = List<Map<String, dynamic>>.from(response.data);
      if (offers.isNotEmpty) {
        state = state.copyWith(counterOffer: offers.first);
        print('💰 Counter offer found: ₹${offers.first['fare']?['riderCounterFare']}');
        return offers.first;
      }
      return null;
    } catch (e) {
      print('❌ Failed to check counter offer: $e');
      return null;
    }
  }

  Future<void> respondToCounterOffer(String bidId, String action, double amount) async {
    print('📤 Responding to counter offer: $action');
    state = state.copyWith(isLoading: true);
    try {
      await _dio.post('/drivers/bids/acceptedOrrejected/counter-action/', data: {
        'bid_id': bidId,
        'action': action,
        'bid_amount': amount,
      });
      
      if (action == 'accept') {
        print('✅ Counter offer accepted');
      } else {
        print('❌ Counter offer rejected');
      }
      
      state = state.copyWith(isLoading: false, counterOffer: null);
    } catch (e) {
      print('❌ Failed to respond to counter offer: $e');
      state = state.copyWith(isLoading: false, error: e.toString());
      rethrow;
    }
  }

  Future<void> acceptRide(String rideId) async {
    print('✅ Accepting ride: $rideId');
    state = state.copyWith(isLoading: true);
    try {
      final response = await _dio.post('/drivers/ride/$rideId/accept');
      final ride = Map<String, dynamic>.from(response.data['ride']);
      state = state.copyWith(isLoading: false, currentRide: ride);
      print('✅ Ride accepted');
    } catch (e) {
      print('❌ Failed to accept ride: $e');
      state = state.copyWith(isLoading: false, error: e.toString());
      rethrow;
    }
  }

  Future<Map<String, dynamic>> arrivedAtPickup(String rideId) async {
    print('📍 Arrived at pickup: $rideId');
    try {
      final response = await _dio.post('/api/v1/private-rides/driver-arrived', data: {
        'ride_id': rideId,
      });
      final result = Map<String, dynamic>.from(response.data);
      state = state.copyWith(currentRide: result);
      print('🔐 OTP for verification: ${result['otp']}');
      return result;
    } catch (e) {
      print('❌ Failed to update arrival: $e');
      rethrow;
    }
  }

  Future<Map<String, dynamic>> verifyOTPAndStart(String rideId, String otp) async {
    print('🔐 Verifying OTP and starting ride: $rideId');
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

  Future<void> startRide(String rideId) async {
    print('🚗 Starting ride: $rideId');
    try {
      final response = await _dio.post('/api/v1/private-rides/start', data: {
        'ride_id': rideId,
      });
      final result = Map<String, dynamic>.from(response.data);
      state = state.copyWith(currentRide: result);
    } catch (e) {
      print('❌ Failed to start ride: $e');
      rethrow;
    }
  }

  Future<Map<String, dynamic>> completeRide(String rideId, {double? finalFare}) async {
    print('🎉 Completing ride: $rideId');
    try {
      final response = await _dio.post('/api/v1/private-rides/complete', data: {
        'ride_id': rideId,
      });
      final result = Map<String, dynamic>.from(response.data);
      final invoice = Map<String, dynamic>.from(result['invoice'] ?? {});
      state = state.copyWith(currentRide: result);
      print('✅ Ride completed, Invoice: ${invoice['invoice_id']}');
      print('💰 Driver earnings: ₹${invoice['driver_earnings']}');
      return invoice;
    } catch (e) {
      print('❌ Failed to complete ride: $e');
      rethrow;
    }
  }

  void reset() {
    state = RidesState();
  }
}
