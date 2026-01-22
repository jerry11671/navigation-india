import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_core/navigate_core.dart';

class AuthOTPNotifier extends StateNotifier<AsyncValue<String?>> {
  AuthOTPNotifier(this._identityClient, this._storage) : super(const AsyncValue.data(null));

  final ApiClient _identityClient;
  final StorageService _storage;

  Future<void> requestOTP(String phoneNumber) async {
    print('📱 Driver AuthOTPNotifier: Requesting OTP for $phoneNumber');
    
    state = const AsyncValue.loading();

    try {
      final response = await _identityClient.post(
        '/identity/login/otp/request',
        data: {'phone_number': phoneNumber},
      );

      final otp = response.data?['otp']?.toString();
      
      print('✅ Driver AuthOTPNotifier: OTP received: $otp');
      
      state = AsyncValue.data(otp);
    } catch (e, stack) {
      print('❌ Driver AuthOTPNotifier: OTP request failed: $e');
      state = AsyncValue.error(e, stack);
      rethrow;
    }
  }

  Future<void> verifyOTP(String phoneNumber, String otp) async {
    print('🔐 Driver AuthOTPNotifier: Verifying OTP $otp for $phoneNumber');

    try {
      final response = await _identityClient.post(
        '/identity/login/otp/verify',
        data: {
          'phone_number': phoneNumber,
          'otp': otp,
        },
      );

      final token = response.data?['token']?.toString();
      
      if (token != null) {
        await _storage.setString(authTokenStorageKey, token);
        print('✅ Driver AuthOTPNotifier: Token saved');
      }
    } catch (e) {
      print('❌ Driver AuthOTPNotifier: OTP verification failed: $e');
      rethrow;
    }
  }

  Future<bool> checkRegistration(String phoneNumber) async {
    print('🔍 Driver AuthOTPNotifier: Checking registration for $phoneNumber');

    try {
      final response = await _identityClient.get(
        '/identity/user/check',
        queryParameters: {'phone_number': phoneNumber},
      );

      final isRegistered = response.data?['registered'] == true;
      print('✅ Driver AuthOTPNotifier: Driver registered: $isRegistered');
      
      return isRegistered;
    } catch (e) {
      print('⚠️ Driver AuthOTPNotifier: Registration check failed: $e');
      return false;
    }
  }

  Future<void> register({
    required String phoneNumber,
    required String firstName,
    required String lastName,
    required String email,
    required String dob,
    required String gender,
    required String vehicleNumber,
    required String vehicleType,
  }) async {
    print('📝 Driver AuthOTPNotifier: Registering driver $firstName $lastName');

    try {
      await _identityClient.post(
        '/identity/driver/register',
        data: {
          'phone_number': phoneNumber,
          'first_name': firstName,
          'last_name': lastName,
          'email': email,
          'dob': dob,
          'gender': gender,
          'vehicle_number': vehicleNumber,
          'vehicle_type': vehicleType,
        },
      );

      print('✅ Driver AuthOTPNotifier: Registration successful');
    } catch (e) {
      print('❌ Driver AuthOTPNotifier: Registration failed: $e');
      rethrow;
    }
  }
}

final authOTPProvider = StateNotifierProvider<AuthOTPNotifier, AsyncValue<String?>>((ref) {
  final identityClient = ref.watch(identityApiClientProvider);
  final storage = ref.watch(storageServiceProvider);
  return AuthOTPNotifier(identityClient, storage);
});
