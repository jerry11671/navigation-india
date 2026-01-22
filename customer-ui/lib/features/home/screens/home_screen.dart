import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_core/navigate_core.dart';
import 'package:navigate_customer/core/preferences/preference_provider.dart';
import 'package:navigate_ui/navigate_ui.dart';
import 'package:titanium_ui/titanium_ui.dart';

import '../../matching/hero_card.dart';

class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key});

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends ConsumerState<HomeScreen> {
  final bool _requestingIntent = false;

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
    final accent = Theme.of(context).colorScheme.primary;

    final incomingHero = ref.watch(incomingHeroProvider);

    final autoBidEnabled = ref.watch(preferenceProvider);
    final premiumAsync = ref.watch(isPremiumEntitledProvider);
    final premiumValue = premiumAsync.valueOrNull;
    final premiumKnown = premiumValue != null;
    final isPremium = premiumValue == true;

    final baseSwitch = NeuralSwitch(
      value: autoBidEnabled,
      onChanged: isPremium
          ? (next) => ref.read(preferenceProvider.notifier).updateAutoBid(next)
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
        message: 'Premium Subscription Required for Auto-Book',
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
          SafeArea(
            child: Align(
              alignment: Alignment.topCenter,
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 520),
                  child: GlassCard(
                    child: Row(
                      children: [
                        Icon(Icons.search, color: accent),
                        const SizedBox(width: 12),
                        Expanded(
                          child: AbsorbPointer(
                            child: NeonInput(
                              hintText: 'Where to, Traveler?',
                              glowColor: accent,
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        IconButton(
                          tooltip: 'Wallet',
                          onPressed: () {
                            context.go('/wallet');
                          },
                          icon: Icon(
                            Icons.account_balance_wallet_rounded,
                            color: accent,
                          ),
                        ),
                        IconButton(
                          tooltip: 'Support Chat',
                          onPressed: () {
                            context.go('/support/chat');
                          },
                          icon: Icon(Icons.support_agent, color: accent),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
          Positioned.fill(
            child: SafeArea(
              top: false,
              child: Align(
                alignment: Alignment.bottomCenter,
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 520),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        HeroCardHud(
                          onTrack: (hero) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(
                                content: Text('Live tracking coming soon.'),
                              ),
                            );
                          },
                          onCancel: (hero) {
                            ref.read(incomingHeroProvider.notifier).clear();
                          },
                        ),
                        if (incomingHero == null)
                          Column(
                            children: [
                              PrimaryButton(
                                label: 'Book a Ride',
                                onPressed: () {
                                  context.push('/booking');
                                },
                              ),
                              const SizedBox(height: 12),
                              Row(
                                children: [
                                  Expanded(
                                    child: PrimaryButton(
                                      label: 'Request Ride',
                                      onPressed: () {
                                        ScaffoldMessenger.of(context).showSnackBar(
                                          const SnackBar(content: Text('Use Book a Ride above')),
                                        );
                                      },
                                    ),
                                  ),
                                  const SizedBox(width: 12),
                                  autoBidControl,
                                ],
                              ),
                            ],
                          ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
