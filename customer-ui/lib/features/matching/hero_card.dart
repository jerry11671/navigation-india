import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_ui/navigate_ui.dart';

class IncomingHero {
  const IncomingHero({
    required this.id,
    required this.name,
    required this.vehicle,
    required this.plate,
    this.rating = 4.9,
    this.etaMinutes,
    this.distanceKm,
    this.fareEstimate,
    this.progress = 0.0,
  });

  final String id;
  final String name;
  final String vehicle;
  final String plate;
  final double rating;
  final int? etaMinutes;
  final double? distanceKm;
  final double? fareEstimate;
  final double progress;

  IncomingHero copyWith({
    String? id,
    String? name,
    String? vehicle,
    String? plate,
    double? rating,
    int? etaMinutes,
    double? distanceKm,
    double? fareEstimate,
    double? progress,
  }) {
    return IncomingHero(
      id: id ?? this.id,
      name: name ?? this.name,
      vehicle: vehicle ?? this.vehicle,
      plate: plate ?? this.plate,
      rating: rating ?? this.rating,
      etaMinutes: etaMinutes ?? this.etaMinutes,
      distanceKm: distanceKm ?? this.distanceKm,
      fareEstimate: fareEstimate ?? this.fareEstimate,
      progress: progress ?? this.progress,
    );
  }
}

class IncomingHeroController extends StateNotifier<IncomingHero?> {
  IncomingHeroController() : super(null);

  void setHero(IncomingHero hero) {
    state = hero;
  }

  void clear() {
    state = null;
  }

  void setProgress(double progress) {
    final current = state;
    if (current == null) return;

    state = current.copyWith(progress: progress);
  }
}

final incomingHeroProvider =
    StateNotifierProvider<IncomingHeroController, IncomingHero?>((ref) {
  return IncomingHeroController();
});

class HeroCardHud extends ConsumerWidget {
  const HeroCardHud({
    super.key,
    this.onTrack,
    this.onCancel,
  });

  final void Function(IncomingHero hero)? onTrack;
  final void Function(IncomingHero hero)? onCancel;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final hero = ref.watch(incomingHeroProvider);

    Widget child = const SizedBox.shrink();
    if (hero != null) {
      child = HeroCard(
        key: ValueKey<String>('hero_${hero.id}'),
        hero: hero,
        onTrack: onTrack == null ? null : () => onTrack!(hero),
        onCancel: onCancel == null ? null : () => onCancel!(hero),
      );
    }

    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 240),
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

class HeroCard extends StatelessWidget {
  const HeroCard({
    super.key,
    required this.hero,
    this.onTrack,
    this.onCancel,
  });

  final IncomingHero hero;
  final VoidCallback? onTrack;
  final VoidCallback? onCancel;

  @override
  Widget build(BuildContext context) {
    final accent = Theme.of(context).colorScheme.primary;

    final eta = hero.etaMinutes;
    final etaText = eta == null
        ? 'ETA: --'
        : eta <= 0
            ? 'ARRIVED'
            : 'ETA: ${eta}m';

    final detailParts = <String>[];
    final distance = hero.distanceKm;
    if (distance != null) {
      detailParts.add('${distance.toStringAsFixed(1)} km');
    }

    final fare = hero.fareEstimate;
    if (fare != null) {
      detailParts.add('₹${fare.toStringAsFixed(0)}');
    }

    final clampedProgress = hero.progress < 0.0
        ? 0.0
        : hero.progress > 1.0
            ? 1.0
            : hero.progress;

    return GlassCard(
      padding: const EdgeInsets.all(14),
      borderRadius: 22,
      blurSigma: 16,
      backgroundOpacity: 0.06,
      borderOpacity: 0.14,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              _HeroAvatar(accent: accent),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'INCOMING HERO',
                      style: Theme.of(context).textTheme.labelLarge?.copyWith(
                            letterSpacing: 0.9,
                            fontWeight: FontWeight.w800,
                            color: Colors.white.withValues(alpha: 0.78),
                          ),
                    ),
                    const SizedBox(height: 3),
                    Text(
                      hero.name,
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.w800,
                            color: Colors.white.withValues(alpha: 0.96),
                          ),
                    ),
                    const SizedBox(height: 4),
                    Row(
                      children: [
                        Icon(
                          Icons.star_rounded,
                          size: 16,
                          color: Colors.amber.withValues(alpha: 0.95),
                        ),
                        const SizedBox(width: 3),
                        Text(
                          hero.rating.toStringAsFixed(1),
                          style: Theme.of(context).textTheme.bodySmall?.copyWith(
                                fontWeight: FontWeight.w700,
                                color: Colors.white.withValues(alpha: 0.82),
                              ),
                        ),
                        if (detailParts.isNotEmpty) ...[
                          const SizedBox(width: 8),
                          Text(
                            detailParts.join(' • '),
                            style:
                                Theme.of(context).textTheme.bodySmall?.copyWith(
                                      color: Colors.white.withValues(alpha: 0.72),
                                      fontWeight: FontWeight.w600,
                                    ),
                          ),
                        ],
                      ],
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 10),
              _EtaPill(accent: accent, text: etaText),
            ],
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 10,
            runSpacing: 10,
            children: [
              _InfoChip(
                accent: accent,
                icon: Icons.directions_car_rounded,
                label: hero.vehicle,
              ),
              _InfoChip(
                accent: accent,
                icon: Icons.confirmation_number_rounded,
                label: hero.plate,
              ),
            ],
          ),
          const SizedBox(height: 12),
          TweenAnimationBuilder<double>(
            tween: Tween<double>(end: clampedProgress),
            duration: const Duration(milliseconds: 420),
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
                              Colors.cyanAccent.withValues(alpha: 0.70),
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
          const SizedBox(height: 14),
          Row(
            children: [
              Expanded(
                child: PrimaryButton(
                  label: 'TRACK',
                  onPressed: onTrack,
                ),
              ),
              if (onCancel != null) ...[
                const SizedBox(width: 12),
                _IconAction(
                  accent: accent,
                  icon: Icons.close_rounded,
                  onTap: onCancel,
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }
}

class _HeroAvatar extends StatelessWidget {
  const _HeroAvatar({required this.accent});

  final Color accent;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 44,
      height: 44,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(16),
        gradient: LinearGradient(
          colors: [
            accent.withValues(alpha: 0.92),
            Colors.cyanAccent.withValues(alpha: 0.68),
          ],
        ),
        boxShadow: [
          BoxShadow(
            color: accent.withValues(alpha: 0.35),
            blurRadius: 18,
            offset: const Offset(0, 10),
          ),
        ],
      ),
      child: const Icon(
        Icons.shield_rounded,
        size: 22,
        color: Colors.white,
      ),
    );
  }
}

class _EtaPill extends StatelessWidget {
  const _EtaPill({
    required this.accent,
    required this.text,
  });

  final Color accent;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: accent.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(
          color: accent.withValues(alpha: 0.38),
          width: 1,
        ),
      ),
      child: Text(
        text,
        style: Theme.of(context).textTheme.labelLarge?.copyWith(
              fontWeight: FontWeight.w900,
              letterSpacing: 0.5,
              color: accent,
            ),
      ),
    );
  }
}

class _InfoChip extends StatelessWidget {
  const _InfoChip({
    required this.accent,
    required this.icon,
    required this.label,
  });

  final Color accent;
  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.04),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: Colors.white.withValues(alpha: 0.12),
          width: 1,
        ),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 18, color: accent),
          const SizedBox(width: 8),
          Text(
            label,
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  fontWeight: FontWeight.w700,
                  color: Colors.white.withValues(alpha: 0.86),
                ),
          ),
        ],
      ),
    );
  }
}

class _IconAction extends StatelessWidget {
  const _IconAction({
    required this.accent,
    required this.icon,
    required this.onTap,
  });

  final Color accent;
  final IconData icon;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(16),
      child: Container(
        width: 48,
        height: 48,
        decoration: BoxDecoration(
          color: Colors.white.withValues(alpha: 0.04),
          borderRadius: BorderRadius.circular(16),
          border: Border.all(
            color: Colors.white.withValues(alpha: 0.12),
            width: 1,
          ),
        ),
        child: Icon(
          icon,
          color: accent,
        ),
      ),
    );
  }
}
