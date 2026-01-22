import 'package:flutter/material.dart';

/// Subscription tier badge for user profiles
class SubscriptionBadge extends StatelessWidget {
  final SubscriptionTier tier;
  final bool compact;

  const SubscriptionBadge({
    Key? key,
    required this.tier,
    this.compact = false,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    final config = _getConfig(tier);

    if (compact) {
      return Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
        decoration: BoxDecoration(
          color: config.color,
          borderRadius: BorderRadius.circular(6),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              config.icon,
              style: const TextStyle(fontSize: 12),
            ),
            const SizedBox(width: 4),
            Text(
              config.label,
              style: const TextStyle(
                color: Colors.white,
                fontSize: 11,
                fontWeight: FontWeight.bold,
              ),
            ),
          ],
        ),
      );
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [config.color, config.color.withValues(alpha: 0.8)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(8),
        boxShadow: [
          BoxShadow(
            color: config.color.withValues(alpha: 0.3),
            blurRadius: 8,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            config.icon,
            style: const TextStyle(fontSize: 16),
          ),
          const SizedBox(width: 8),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                config.label,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 14,
                  fontWeight: FontWeight.bold,
                ),
              ),
              if (config.subtitle != null)
                Text(
                  config.subtitle!,
                  style: TextStyle(
                    color: Colors.white.withValues(alpha: 0.9),
                    fontSize: 11,
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }

  BadgeConfig _getConfig(SubscriptionTier tier) {
    switch (tier) {
      case SubscriptionTier.free:
        return BadgeConfig(
          label: 'FREE',
          icon: '🆓',
          color: const Color(0xFF6B7280),
        );
      case SubscriptionTier.goldPremium:
        return BadgeConfig(
          label: 'GOLD',
          icon: '🌟',
          color: const Color(0xFFF59E0B),
          subtitle: 'Premium Member',
        );
      case SubscriptionTier.platinum:
        return BadgeConfig(
          label: 'PLATINUM',
          icon: '💎',
          color: const Color(0xFF3B82F6),
          subtitle: 'Elite Member',
        );
      case SubscriptionTier.navigatePlus:
        return BadgeConfig(
          label: 'PLUS',
          icon: '⭐',
          color: const Color(0xFF10B981),
          subtitle: 'Navigate Plus',
        );
      case SubscriptionTier.navigatePremium:
        return BadgeConfig(
          label: 'PREMIUM',
          icon: '👑',
          color: const Color(0xFF8B5CF6),
          subtitle: 'Navigate Premium',
        );
    }
  }
}

class BadgeConfig {
  final String label;
  final String icon;
  final Color color;
  final String? subtitle;

  BadgeConfig({
    required this.label,
    required this.icon,
    required this.color,
    this.subtitle,
  });
}

enum SubscriptionTier {
  free,
  goldPremium,
  platinum,
  navigatePlus,
  navigatePremium,
}
