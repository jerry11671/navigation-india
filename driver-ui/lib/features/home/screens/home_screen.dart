import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_core/navigate_core.dart';
import 'package:navigate_ui/navigate_ui.dart';
import 'package:titanium_ui/titanium_ui.dart';

import '../../chain/combo_hud.dart';
import '../earnings_card.dart';
import '../widgets/driver_menu_drawer.dart';

final driverOnlineProvider = StateProvider<bool>((ref) => false);

class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key});

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends ConsumerState<HomeScreen> {
  @override
  void dispose() {
    _clearImageCache();
    super.dispose();
  }

  void _clearImageCache() {
    final cache = PaintingBinding.instance.imageCache;
    cache.clear();
    cache.clearLiveImages();
  }

  @override
  Widget build(BuildContext context) {
    final isOnline = ref.watch(driverOnlineProvider);
    final accent = isOnline ? Theme.of(context).colorScheme.primary : Colors.redAccent;

    final autoBidEnabled = ref.watch(autoBidProvider);
    final premiumAsync = ref.watch(isPremiumEntitledProvider);
    final premiumValue = premiumAsync.valueOrNull;
    final premiumKnown = premiumValue != null;
    final isPremium = premiumValue == true;

    final baseSwitch = NeuralSwitch(
      value: autoBidEnabled,
      onChanged: isPremium
          ? (next) => ref.read(autoBidProvider.notifier).setEnabled(next)
          : null,
    );

    Widget autoBidControl = baseSwitch;
    if (!premiumKnown) {
      autoBidControl = Opacity(
        opacity: 0.75,
        child: baseSwitch,
      );
    } else if (!isPremium) {
      autoBidControl = Tooltip(
        message: 'Premium Subscription Required for Auto-Bid',
        triggerMode: TooltipTriggerMode.tap,
        showDuration: const Duration(seconds: 2),
        decoration: BoxDecoration(
          color: Colors.white.withValues(alpha: 0.08),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: Colors.white.withValues(alpha: 0.14),
            width: 1,
          ),
        ),
        textStyle: Theme.of(context).textTheme.bodySmall?.copyWith(
              color: Colors.white.withValues(alpha: 0.92),
              fontWeight: FontWeight.w600,
            ),
        child: Stack(
          alignment: Alignment.center,
          children: [
            baseSwitch,
            Positioned.fill(
              child: GlassCard(
                padding: EdgeInsets.zero,
                borderRadius: 999,
                blurSigma: 12,
                backgroundOpacity: 0.04,
                borderOpacity: 0.10,
                child: Center(
                  child: Icon(
                    Icons.lock_rounded,
                    size: 14,
                    color: Colors.white.withValues(alpha: 0.80),
                  ),
                ),
              ),
            ),
          ],
        ),
      );
    }

    return Scaffold(
      drawer: const DriverMenuDrawer(),
      body: Stack(
        children: [
          Positioned.fill(
            child: MapWidget(
              markers: const <Marker>[],
              currentLocation: null,
              initialZoom: 3,
              showCurrentLocationMarker: false,
            ),
          ),
          Positioned.fill(
            child: SafeArea(
              child: Column(
                children: [
                  const SizedBox(height: 16),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    child: SizedBox(
                      height: 48,
                      child: Stack(
                        children: [
                          Align(
                            alignment: Alignment.centerLeft,
                            child: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Builder(
                                  builder: (context) => IconButton(
                                    tooltip: 'Menu',
                                    onPressed: () => Scaffold.of(context).openDrawer(),
                                    icon: Icon(
                                      Icons.menu_rounded,
                                      color: Theme.of(context).colorScheme.primary,
                                    ),
                                  ),
                                ),
                                autoBidControl,
                              ],
                            ),
                          ),
                          Center(
                            child: _StatusPill(
                              label: isOnline ? 'ONLINE' : 'OFFLINE',
                              color: accent,
                            ),
                          ),
                          Align(
                            alignment: Alignment.centerRight,
                            child: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                IconButton(
                                  tooltip: 'Wallet',
                                  onPressed: () {
                                    context.go('/wallet');
                                  },
                                  icon: Icon(
                                    Icons.account_balance_wallet_rounded,
                                    color: Theme.of(context).colorScheme.primary,
                                  ),
                                ),
                                IconButton(
                                  tooltip: 'Support Chat',
                                  onPressed: () {
                                    context.go('/support/chat');
                                  },
                                  icon: Icon(
                                    Icons.headset_mic,
                                    color: Theme.of(context).colorScheme.primary,
                                  ),
                                ),
                                IconButton(
                                  tooltip: 'Learning Center',
                                  onPressed: () {
                                    context.go('/training');
                                  },
                                  icon: Icon(
                                    Icons.school,
                                    color: Theme.of(context).colorScheme.primary,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 14, 16, 0),
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 520),
                      child: ComboHud(
                        onTap: () {
                          ref.read(chainComboControllerProvider.notifier).increment();
                        },
                      ),
                    ),
                  ),
                  const Spacer(),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 520),
                      child: const EarningsCard(),
                    ),
                  ),
                  const SizedBox(height: 12),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 520),
                      child: PrimaryButton(
                        label: 'View Available Rides',
                        onPressed: () {
                          context.push('/available-rides');
                        },
                      ),
                    ),
                  ),
                  const SizedBox(height: 12),
                  Padding(
                    padding: const EdgeInsets.all(16),
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 520),
                      child: PrimaryButton(
                        label: isOnline ? 'GO OFFLINE' : 'GO ONLINE',
                        onPressed: () {
                          final nextOnline = !isOnline;
                          ref.read(driverOnlineProvider.notifier).state = nextOnline;
                          ref.read(chainComboControllerProvider.notifier).setOnline(nextOnline);
                        },
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _StatusPill extends StatelessWidget {
  const _StatusPill({
    required this.label,
    required this.color,
  });

  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 10),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(
          color: color.withValues(alpha: 0.65),
          width: 1,
        ),
        boxShadow: [
          BoxShadow(
            color: color.withValues(alpha: 0.25),
            blurRadius: 18,
            spreadRadius: 1,
          ),
        ],
      ),
      child: Text(
        label,
        style: Theme.of(context).textTheme.labelLarge?.copyWith(
              color: color,
              fontWeight: FontWeight.w700,
              letterSpacing: 1.1,
            ),
      ),
    );
  }
}
