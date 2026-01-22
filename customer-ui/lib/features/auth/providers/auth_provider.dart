import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_core/navigate_core.dart';

class AuthOTPNotifier extends StateNotifier<AsyncValue<String?>> {
  AuthOTPNotifier(this._identityClient, this._storage) : super(const AsyncValue.data(null));

  final ApiClient _identityClient;
  final StorageService _storage;

  Future<void> requestOTP(String phoneNumber) async {
    print('📱 AuthOTPNotifier: Requesting OTP for $phoneNumber');
    
    state = const AsyncValue.loading();

    try {
      final response = await _identityClient.post(
        '/identity/login/otp/request',
        data: {'phone_number': phoneNumber},
      );

      final otp = response.data?['otp']?.toString();
      
      print('✅ AuthOTPNotifier: OTP received: $otp');
      
      state = AsyncValue.data(otp);
    } catch (e, stack) {
      print('❌ AuthOTPNotifier: OTP request failed: $e');
      state = AsyncValue.error(e, stack);
      rethrow;
    }
  }

  Future<void> verifyOTP(String phoneNumber, String otp) async {
    print('🔐 AuthOTPNotifier: Verifying OTP $otp for $phoneNumber');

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
        print('✅ AuthOTPNotifier: Token saved');
      }
    } catch (e) {
      print('❌ AuthOTPNotifier: OTP verification failed: $e');
      rethrow;
    }
  }

  Future<bool> checkRegistration(String phoneNumber) async {
    print('🔍 AuthOTPNotifier: Checking registration for $phoneNumber');

    try {
      final response = await _identityClient.get(
        '/identity/user/check',
        queryParameters: {'phone_number': phoneNumber},
      );

      final isRegistered = response.data?['registered'] == true;
      print('✅ AuthOTPNotifier: User registered: $isRegistered');
      
      return isRegistered;
    } catch (e) {
      print('⚠️ AuthOTPNotifier: Registration check failed: $e');
      return false;
    }
  }

  Future<Map<String, dynamic>> initiateDigiLockerVerification() async {
    print('🔐 AuthOTPNotifier: Initiating DigiLocker verification');

    try {
      final response = await _identityClient.post(
        '/identity/digilocker/initiate',
        data: {},
      );

      print('✅ AuthOTPNotifier: DigiLocker auth URL received');
      return {
        'success': true,
        'auth_url': response.data?['auth_url'],
        'request_id': response.data?['request_id'],
      };
    } catch (e) {
      print('❌ AuthOTPNotifier: DigiLocker initiation failed: $e');
      return {
        'success': false,
        'error': e.toString(),
      };
    }
  }

  Future<Map<String, dynamic>> verifyDigiLockerCallback(String requestId, String code) async {
    print('🔐 AuthOTPNotifier: Verifying DigiLocker callback');

    try {
      final response = await _identityClient.post(
        '/identity/digilocker/verify',
        data: {
          'request_id': requestId,
          'code': code,
        },
      );

      print('✅ AuthOTPNotifier: DigiLocker verification successful');
      return {
        'success': true,
        'name': response.data?['name'],
        'dob': response.data?['dob'],
        'gender': response.data?['gender'],
      };
    } catch (e) {
      print('❌ AuthOTPNotifier: DigiLocker verification failed: $e');
      return {
        'success': false,
        'error': e.toString(),
      };
    }
  }

  Future<void> register({
    required String phoneNumber,
    required String firstName,
    required String lastName,
    required String email,
    required String dob,
    required String gender,
  }) async {
    print('📝 AuthOTPNotifier: Registering user $firstName $lastName');

    try {
      final response = await _identityClient.post(
        '/identity/register',
        data: {
          'phone_number': phoneNumber,
          'first_name': firstName,
          'last_name': lastName,
          'email': email,
          'dob': dob,
          'gender': gender,
          'user_type': 'CUSTOMER',
        },
      );

      final token = response.data?['token']?.toString();
      if (token != null) {
        await _storage.setString(authTokenStorageKey, token);
        print('✅ AuthOTPNotifier: Registration successful, token saved');
      }
    } catch (e) {
      print('❌ AuthOTPNotifier: Registration failed: $e');
      rethrow;
    }
  }
}

final authOTPProvider = StateNotifierProvider<AuthOTPNotifier, AsyncValue<String?>>((ref) {
  final identityClient = ref.watch(identityApiClientProvider);
  final storage = ref.watch(storageServiceProvider);
  return AuthOTPNotifier(identityClient, storage);
});
