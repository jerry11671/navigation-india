import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_core/navigate_core.dart';

import '../../features/auth/screens/phone_login_screen.dart';
import '../../features/auth/screens/otp_verify_screen.dart';
import '../../features/auth/screens/signup_details_screen.dart';
import '../../features/auth/screens/splash_screen.dart';
import '../../features/home/screens/home_screen.dart';
import '../../features/home/screens/driver_dashboard_screen.dart';
import '../../features/rides/screens/available_rides_screen.dart';
import '../../features/rides/screens/ride_details_screen.dart';
import '../../features/rides/screens/active_ride_screen.dart';
import '../../features/rides/screens/shared_ride_screen.dart';
import '../../features/rides/screens/rides_trips_screen.dart';
import '../../features/rides/screens/upcoming_ride_detail_screen.dart';
import '../../features/rides/screens/completed_ride_detail_screen.dart';
import '../../features/support/screens/chat_screen.dart';
import '../../features/training/screens/learning_portal_screen.dart';
import '../../features/training/screens/chapter_content_screen.dart';
import '../../features/training/screens/quiz_screen.dart';
import '../../features/training/screens/lockout_screen.dart';
import '../../features/wallet/wallet_screen.dart';
import '../../features/profile/screens/profile_screen.dart';
import '../../features/profile/screens/vehicle_information_screen.dart';
import '../../features/profile/screens/vehicle_registration_screen.dart';
import '../../features/profile/screens/refer_earn_screen.dart';
import '../../features/vehicle/screens/vehicle_ownership_screen.dart';
import '../../features/vehicle/screens/digilocker_connect_screen.dart';
import '../../features/vehicle/screens/rental_vehicle_details_screen.dart';
import '../../features/vehicle/screens/rental_verification_flow_screen.dart';
import '../../features/vehicle/screens/document_verification_status_screen.dart';
import '../../features/auth/screens/onboarding_screen.dart';
import '../../features/profile/screens/ebadge_screen.dart';
import '../../features/rides/screens/ride_completion_screen.dart';
import '../../features/rides/screens/ride_cancelled_screen.dart';
import '../../features/earnings/screens/earnings_screen.dart';
import '../../features/subscription/screens/subscription_screen.dart';
import '../../features/coupons/screens/coupons_screen.dart';
import '../../features/chat/screens/ride_chat_screen.dart';
import '../../features/location/screens/live_location_share_screen.dart';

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
        builder: (context, state) => const HomeScreen(),
      ),
      GoRoute(
        path: '/wallet',
        builder: (context, state) => const WalletScreen(),
      ),
      GoRoute(
        path: '/support/chat',
        builder: (context, state) => const ChatScreen(),
      ),
      GoRoute(
        path: '/available-rides',
        builder: (context, state) => const AvailableRidesScreen(),
      ),
      GoRoute(
        path: '/ride-details/:rideId',
        builder: (context, state) {
          final rideId = state.pathParameters['rideId'] ?? '';
          return RideDetailsScreen(rideId: rideId);
        },
      ),
      GoRoute(
        path: '/dashboard',
        builder: (context, state) => const DriverDashboardScreen(),
      ),
      GoRoute(
        path: '/active-ride/:rideId',
        builder: (context, state) {
          final rideId = state.pathParameters['rideId'] ?? '';
          return ActiveRideScreen(rideId: rideId);
        },
      ),
      GoRoute(
        path: '/shared-ride/:rideId',
        builder: (context, state) {
          final rideId = state.pathParameters['rideId'] ?? '';
          return SharedRideScreen(rideId: rideId);
        },
      ),
      GoRoute(
        path: '/training',
        builder: (context, state) => const LearningPortalScreen(),
      ),
      GoRoute(
        path: '/training/chapter/:chapterId',
        builder: (context, state) {
          final chapterId = int.tryParse(state.pathParameters['chapterId'] ?? '') ?? 0;
          return ChapterContentScreen(chapterId: chapterId);
        },
      ),
      GoRoute(
        path: '/training/quiz/:chapterId',
        builder: (context, state) {
          final chapterId = int.tryParse(state.pathParameters['chapterId'] ?? '') ?? 0;
          return QuizScreen(chapterId: chapterId);
        },
      ),
      GoRoute(
        path: '/training/lockout',
        builder: (context, state) => const LockoutScreen(),
      ),
      GoRoute(
        path: '/profile',
        builder: (context, state) => const ProfileScreen(),
      ),
      GoRoute(
        path: '/profile/vehicle-information',
        builder: (context, state) => const VehicleInformationScreen(),
      ),
      GoRoute(
        path: '/profile/vehicle-registration',
        builder: (context, state) => const VehicleRegistrationScreen(),
      ),
      GoRoute(
        path: '/profile/refer-earn',
        builder: (context, state) => const ReferEarnScreen(),
      ),
      GoRoute(
        path: '/profile/rides-trips',
        builder: (context, state) => const RidesTripsScreen(),
      ),
      GoRoute(
        path: '/rides/upcoming-detail',
        builder: (context, state) => const UpcomingRideDetailScreen(),
      ),
      GoRoute(
        path: '/rides/completed-detail',
        builder: (context, state) => const CompletedRideDetailScreen(),
      ),
      GoRoute(
        path: '/onboarding',
        builder: (context, state) => const OnboardingScreen(showIllustration: true),
      ),
      GoRoute(
        path: '/signup',
        builder: (context, state) => const OnboardingScreen(showIllustration: true),
      ),
      GoRoute(
        path: '/vehicle/ownership',
        builder: (context, state) => const VehicleOwnershipScreen(),
      ),
      GoRoute(
        path: '/vehicle/digilocker-connect',
        builder: (context, state) => const DigiLockerConnectScreen(),
      ),
      GoRoute(
        path: '/vehicle/rental-details',
        builder: (context, state) => const RentalVehicleDetailsScreen(),
      ),
      GoRoute(
        path: '/vehicle/rental-verification-flow',
        builder: (context, state) => const RentalVerificationFlowScreen(),
      ),
      GoRoute(
        path: '/vehicle/document-verification',
        builder: (context, state) => const DocumentVerificationStatusScreen(),
      ),
      GoRoute(
        path: '/profile/ebadge',
        builder: (context, state) => const EBadgeScreen(),
      ),
      GoRoute(
        path: '/rides/completion',
        builder: (context, state) => const RideCompletionScreen(),
      ),
      GoRoute(
        path: '/rides/cancelled',
        builder: (context, state) => const RideCancelledScreen(),
      ),
      GoRoute(
        path: '/earnings',
        builder: (context, state) => const EarningsScreen(),
      ),
      GoRoute(
        path: '/subscription',
        builder: (context, state) => const SubscriptionScreen(),
      ),
      GoRoute(
        path: '/coupons',
        builder: (context, state) => const CouponsScreen(),
      ),
      GoRoute(
        path: '/chat/ride',
        builder: (context, state) => const RideChatScreen(),
      ),
      GoRoute(
        path: '/location/live-share',
        builder: (context, state) => const LiveLocationShareScreen(),
      ),
    ],
    redirect: (context, state) {
      final status = ref.read(authStatusProvider);
      final location = state.matchedLocation;

      final goingToLogin = location == '/login';
      final isAuthFlow = location == '/otp-verify' || 
                         location == '/signup-details' || 
                         location == '/signup';
      final isPublicRoute = location == '/' || goingToLogin || isAuthFlow;

      if (status == AuthStatus.loading) {
        return null;
      }

      if (status == AuthStatus.authenticated) {
        if (goingToLogin || isAuthFlow) return '/home';
        return null;
      }

      if (!isPublicRoute) return '/login';
      return null;
    },
  );
});
