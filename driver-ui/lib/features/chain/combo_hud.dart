import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_ui/navigate_ui.dart';

class ChainComboState {
  const ChainComboState({
    int streak = 0,
    double meter = 0.0,
  })  : streak = streak < 0 ? 0 : streak,
        meter = meter < 0.0 ? 0.0 : (meter > 1.0 ? 1.0 : meter);

  final int streak;
  final double meter;

  bool get isActive => streak > 0;

  double get multiplier {
    final capped = streak > 12 ? 12 : streak;
    return 1.0 + capped * 0.05;
  }

  ChainComboState copyWith({
    int? streak,
    double? meter,
  }) {
    return ChainComboState(
      streak: streak ?? this.streak,
      meter: meter ?? this.meter,
    );
  }
}

class ChainComboController extends StateNotifier<ChainComboState> {
  ChainComboController() : super(const ChainComboState());

  void reset() {
    state = const ChainComboState();
  }

  void setOnline(bool online) {
    if (!online) {
      reset();
      return;
    }

    if (state.streak == 0) {
      state = const ChainComboState(streak: 1, meter: 0.10);
    }
  }

  void increment() {
    final nextStreak = state.streak + 1;
    final nextMeter = nextStreak >= 10 ? 1.0 : nextStreak / 10.0;

    state = state.copyWith(streak: nextStreak, meter: nextMeter);
  }

  void setStreak(int streak) {
    final safeStreak = streak < 0 ? 0 : streak;
    final nextMeter = safeStreak >= 10 ? 1.0 : safeStreak / 10.0;
    state = state.copyWith(streak: safeStreak, meter: nextMeter);
  }

  void setMeter(double meter) {
    state = state.copyWith(meter: meter);
  }
}

final chainComboControllerProvider =
    StateNotifierProvider<ChainComboController, ChainComboState>((ref) {
  return ChainComboController();
});

class ComboHud extends ConsumerWidget {
  const ComboHud({
    super.key,
    this.onTap,
  });

  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final combo = ref.watch(chainComboControllerProvider);

    Widget child = const SizedBox.shrink();
    if (combo.isActive) {
      child = _ComboCard(combo: combo, onTap: onTap);
    }

    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 220),
      switchInCurve: Curves.easeOutCubic,
      switchOutCurve: Curves.easeInCubic,
      transitionBuilder: (child, animation) {
        return FadeTransition(
          opacity: animation,
          child: SizeTransition(
            sizeFactor: animation,
            axisAlignment: -1,
            child: child,
          ),
        );
      },
      child: child,
    );
  }
}

class _ComboCard extends StatelessWidget {
  const _ComboCard({
    required this.combo,
    this.onTap,
  });

  final ChainComboState combo;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final accent = Theme.of(context).colorScheme.primary;

    final multiplierText = combo.multiplier.toStringAsFixed(2);

    final card = GlassCard(
      padding: const EdgeInsets.all(12),
      borderRadius: 18,
      blurSigma: 14,
      backgroundOpacity: 0.06,
      borderOpacity: 0.12,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 38,
                height: 38,
                decoration: BoxDecoration(
                  color: accent.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(
                    color: accent.withValues(alpha: 0.40),
                    width: 1,
                  ),
                ),
                child: Icon(
                  Icons.flash_on_rounded,
                  size: 20,
                  color: accent,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'CHAIN STREAK',
                      style: Theme.of(context).textTheme.labelLarge?.copyWith(
                            letterSpacing: 0.8,
                            fontWeight: FontWeight.w800,
                            color: Colors.white.withValues(alpha: 0.78),
                          ),
                    ),
                    const SizedBox(height: 2),
                    AnimatedSwitcher(
                      duration: const Duration(milliseconds: 240),
                      switchInCurve: Curves.easeOutBack,
                      switchOutCurve: Curves.easeIn,
                      transitionBuilder: (child, animation) {
                        return ScaleTransition(
                          scale: animation,
                          child: FadeTransition(opacity: animation, child: child),
                        );
                      },
                      child: Text(
                        'x${combo.streak}',
                        key: ValueKey<int>(combo.streak),
                        style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                              fontWeight: FontWeight.w900,
                              height: 1.0,
                              color: Colors.white.withValues(alpha: 0.96),
                            ),
                      ),
                    ),
                  ],
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                decoration: BoxDecoration(
                  color: accent.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(999),
                  border: Border.all(
                    color: accent.withValues(alpha: 0.35),
                    width: 1,
                  ),
                ),
                child: Text(
                  'x$multiplierText',
                  style: Theme.of(context).textTheme.labelLarge?.copyWith(
                        color: accent,
                        fontWeight: FontWeight.w900,
                        letterSpacing: 0.4,
                      ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          TweenAnimationBuilder<double>(
            tween: Tween<double>(end: combo.meter),
            duration: const Duration(milliseconds: 360),
            curve: Curves.easeOutCubic,
            builder: (context, value, _) {
              return ClipRRect(
                borderRadius: BorderRadius.circular(999),
                child: Container(
                  height: 10,
                  color: Colors.white.withValues(alpha: 0.06),
                  child: Align(
                    alignment: Alignment.centerLeft,
                    child: FractionallySizedBox(
                      widthFactor: value,
                      child: Container(
                        decoration: BoxDecoration(
                          gradient: LinearGradient(
                            colors: [
                              accent.withValues(alpha: 0.92),
                              Colors.cyanAccent.withValues(alpha: 0.75),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
              );
            },
          ),
        ],
      ),
    );

    if (onTap == null) return card;

    return GestureDetector(
      onTap: onTap,
      child: card,
    );
  }
}
