import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_core/navigate_core.dart';

import '../../features/auth/screens/phone_login_screen.dart';
import '../../features/auth/screens/otp_verify_screen.dart';
import '../../features/auth/screens/signup_details_screen.dart';
import '../../features/auth/screens/splash_screen.dart';
import '../../features/auth/screens/onboarding_screen.dart';
import '../../features/home/screens/home_screen.dart';
import '../../features/booking/screens/booking_screen.dart';
import '../../features/booking/screens/ride_tracking_screen.dart';
import '../../features/booking/screens/ride_complete_screen.dart';
import '../../features/booking/screens/home_map_screen.dart';
import '../../features/booking/screens/vehicle_selection_screen.dart';
import '../../features/booking/screens/ride_searching_screen.dart';
import '../../features/booking/screens/bidding_screen.dart';
import '../../features/booking/screens/pickup_confirmation_screen.dart';
import '../../features/booking/screens/driver_chat_screen.dart';
import '../../features/auction/screens/live_auction_screen.dart';
import '../../features/support/screens/chat_screen.dart';
import '../../features/wallet/wallet_screen.dart';
import '../../features/wallet/screens/wallet_transactions_screen.dart';
import '../../features/wallet/screens/transaction_detail_screen.dart';
import '../../features/profile/screens/user_profile_screen.dart';
import '../../features/profile/screens/personal_details_screen.dart';
import '../../features/profile/screens/saved_address_screen.dart';
import '../../features/rides/screens/my_rides_screen.dart';
import '../../features/rides/screens/upcoming_ride_detail_screen.dart';
import '../../features/rides/screens/completed_ride_detail_screen.dart';
import '../../features/promotions/screens/coupons_screen.dart';
import '../../features/referral/screens/refer_earn_screen.dart';
import '../../features/booking/screens/unified_vehicle_selection_screen.dart';
import '../../features/booking/screens/cargo_details_screen.dart';
import '../../features/booking/screens/touch_verification_screen.dart';
import '../../features/profile/screens/profile_screen.dart';
import '../../features/rides/screens/ride_detail_screen.dart';
import '../../features/booking/screens/booking_confirmation_screen.dart';
import '../../features/wallet/screens/wallet_home_screen.dart';
import '../../features/promotions/screens/promotions_screen.dart';
import '../../features/settings/screens/settings_screen.dart';

final _routerRefreshProvider = Provider<_RouterRefreshNotifier>((ref) {
  final notifier = _RouterRefreshNotifier();

  ref.listen<AuthStatus>(authStatusProvider, (_, _) {
    notifier.notify();
  });

  ref.onDispose(notifier.dispose);
  return notifier;
});

class _RouterRefreshNotifier extends ChangeNotifier {
  void notify() {
    notifyListeners();
  }
}

final routerProvider = Provider<GoRouter>((ref) {
  final refreshListenable = ref.watch(_routerRefreshProvider);

  return GoRouter(
    initialLocation: '/',
    refreshListenable: refreshListenable,
    routes: [
      GoRoute(
        path: '/',
        builder: (context, state) => const SplashScreen(),
      ),
      GoRoute(
        path: '/onboarding',
        builder: (context, state) => const OnboardingScreen(),
      ),
      GoRoute(
        path: '/login',
        builder: (context, state) => const PhoneLoginScreen(),
      ),
      GoRoute(
        path: '/otp-verify',
        builder: (context, state) {
          final phone = state.extra as String? ?? '';
          return OTPVerifyScreen(phoneNumber: phone);
        },
      ),
      GoRoute(
        path: '/signup-details',
        builder: (context, state) {
          final phone = state.extra as String? ?? '';
          return SignupDetailsScreen(phoneNumber: phone);
        },
      ),
      GoRoute(
        path: '/home',
        builder: (context, state) => const HomeMapScreen(),
      ),
      GoRoute(
        path: '/profile',
        builder: (context, state) => const ProfileScreen(),
      ),
      GoRoute(
        path: '/profile/view',
        builder: (context, state) => const UserProfileScreen(),
      ),
      GoRoute(
        path: '/profile/personal-details',
        builder: (context, state) => const PersonalDetailsScreen(),
      ),
      GoRoute(
        path: '/profile/saved-addresses',
        builder: (context, state) => const SavedAddressScreen(),
      ),
      GoRoute(
        path: '/rides',
        builder: (context, state) => const MyRidesScreen(),
      ),
      GoRoute(
        path: '/rides/upcoming-detail',
        builder: (context, state) => const RideDetailScreen(isCompleted: false),
      ),
      GoRoute(
        path: '/rides/completed-detail',
        builder: (context, state) => const RideDetailScreen(isCompleted: true),
      ),
      GoRoute(
        path: '/rides/detail',
        builder: (context, state) {
          final extra = state.extra as Map<String, dynamic>? ?? {};
          return RideDetailScreen(isCompleted: extra['isCompleted'] as bool? ?? false);
        },
      ),
      GoRoute(
        path: '/wallet/transactions',
        builder: (context, state) => const WalletTransactionsScreen(),
      ),
      GoRoute(
        path: '/wallet/transaction-detail',
        builder: (context, state) => const TransactionDetailScreen(),
      ),
      GoRoute(
        path: '/promotions/coupons',
        builder: (context, state) => const PromotionsScreen(),
      ),
      GoRoute(
        path: '/promotions/coupons-old',
        builder: (context, state) => const CouponsScreen(),
      ),
      GoRoute(
        path: '/booking/confirmation',
        builder: (context, state) => const BookingConfirmationScreen(),
      ),
      GoRoute(
        path: '/referral/refer-earn',
        builder: (context, state) => const ReferEarnScreen(),
      ),
      GoRoute(
        path: '/booking/vehicle-selection',
        builder: (context, state) => const VehicleSelectionScreen(),
      ),
      GoRoute(
        path: '/booking/ride-search',
        builder: (context, state) => const RideSearchingScreen(),
      ),
      GoRoute(
        path: '/booking/bidding',
        builder: (context, state) => const BiddingScreen(),
      ),
      GoRoute(
        path: '/booking/pickup-confirmation',
        builder: (context, state) => const PickupConfirmationScreen(),
      ),
      GoRoute(
        path: '/booking/driver-chat',
        builder: (context, state) => const DriverChatScreen(),
      ),
      GoRoute(
        path: '/booking',
        builder: (context, state) => const BookingScreen(),
      ),
      GoRoute(
        path: '/ride-tracking',
        builder: (context, state) {
          final rideId = state.extra as String? ?? '';
          return RideTrackingScreen(rideId: rideId);
        },
      ),
      GoRoute(
        path: '/ride-complete',
        builder: (context, state) {
          final rideId = state.extra as String? ?? '';
          return RideCompleteScreen(rideId: rideId);
        },
      ),
      GoRoute(
        path: '/wallet',
        builder: (context, state) => const WalletHomeScreen(),
      ),
      GoRoute(
        path: '/wallet/old',
        builder: (context, state) => const WalletScreen(),
      ),
      GoRoute(
        path: '/support/chat',
        builder: (context, state) => const ChatScreen(),
      ),
      GoRoute(
        path: '/settings',
        builder: (context, state) => const SettingsScreen(),
      ),
      GoRoute(
        path: '/auction/:id',
        builder: (context, state) {
          final auctionId = (state.pathParameters['id'] ?? '').trim();
          return LiveAuctionScreen(auctionId: auctionId);
        },
      ),
      // Unified Vehicle Selection (Phase 1-5)
      GoRoute(
        path: '/booking/vehicles',
        builder: (context, state) {
          final extra = state.extra as Map<String, dynamic>? ?? {};
          return UnifiedVehicleSelectionScreen(
            pickupLat: extra['pickupLat'] as double?,
            pickupLng: extra['pickupLng'] as double?,
            dropLat: extra['dropLat'] as double?,
            dropLng: extra['dropLng'] as double?,
          );
        },
      ),
      // Cargo Details (Phase 3)
      GoRoute(
        path: '/booking/cargo-details',
        builder: (context, state) {
          final extra = state.extra as Map<String, dynamic>? ?? {};
          return CargoDetailsScreen(
            vehicleId: extra['vehicleId'] as String? ?? '',
            pickupLat: extra['pickupLat'] as double?,
            pickupLng: extra['pickupLng'] as double?,
            dropLat: extra['dropLat'] as double?,
            dropLng: extra['dropLng'] as double?,
          );
        },
      ),
      // Touch Verification
      GoRoute(
        path: '/touch-verification',
        builder: (context, state) {
          final extra = state.extra as Map<String, dynamic>? ?? {};
          return TouchVerificationScreen(
            sessionId: extra['sessionId'] as String? ?? '',
            bookingId: extra['bookingId'] as String? ?? '',
            purpose: extra['purpose'] as String? ?? 'ride_pickup',
            otherPartyName: extra['otherPartyName'] as String? ?? 'Driver',
            otherPartyRole: extra['otherPartyRole'] as String?,
          );
        },
      ),
    ],
    redirect: (context, state) {
      final status = ref.read(authStatusProvider);
      final location = state.matchedLocation;

      // Auth flow routes that should be accessible without login
      final authFlowRoutes = ['/', '/login', '/otp-verify', '/digilocker-verify', '/signup-details'];
      final isAuthFlowRoute = authFlowRoutes.contains(location);

      if (status == AuthStatus.loading) {
        return null;
      }

      if (status == AuthStatus.authenticated) {
        if (location == '/login') return '/home';
        return null;
      }

      if (!isAuthFlowRoute) return '/login';
      return null;
    },
  );
});
