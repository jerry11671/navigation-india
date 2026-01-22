import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../auth/auth_repository.dart';
import '../preferences/auto_bid_preferences_provider.dart';

enum DriverPlan {
  titanium,
  free,
}

final driverPlanProvider = FutureProvider<DriverPlan>((ref) async {
  ref.watch(authStatusProvider);

  final isPremium = await ref.watch(isPremiumEntitledProvider.future);
  return isPremium ? DriverPlan.titanium : DriverPlan.free;
});
