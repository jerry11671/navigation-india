import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';

/// Driver header with avatar, name, rating, and online status toggle
class DriverHeader extends StatelessWidget {
  const DriverHeader({
    super.key,
    required this.name,
    required this.rating,
    required this.totalRides,
    required this.isOnline,
    required this.onOnlineToggle,
    this.avatarUrl,
    this.onReset,
  });

  final String name;
  final double rating;
  final int totalRides;
  final bool isOnline;
  final ValueChanged<bool> onOnlineToggle;
  final String? avatarUrl;
  final VoidCallback? onReset;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      color: Colors.white,
      child: SafeArea(
        bottom: false,
        child: Row(
          children: [
            // Avatar
            CircleAvatar(
              radius: 24,
              backgroundColor: NavigateColors.primaryBlueBg,
              backgroundImage: avatarUrl != null ? NetworkImage(avatarUrl!) : null,
              child: avatarUrl == null
                  ? const Icon(Icons.person, color: NavigateColors.primaryBlue)
                  : null,
            ),
            const SizedBox(width: 12),
            // Name and rating
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Text(
                        'Welcome, $name',
                        style: const TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w600,
                          color: NavigateColors.driverTextPrimary,
                        ),
                      ),
                      const SizedBox(width: 8),
                      // Online status badge
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                        decoration: BoxDecoration(
                          color: isOnline
                              ? NavigateColors.driverSecondary
                              : NavigateColors.driverTextSecondary,
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: Text(
                          isOnline ? 'Online' : 'Offline',
                          style: const TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w600,
                            color: Colors.white,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 2),
                  Row(
                    children: [
                      const Icon(Icons.star, size: 14, color: NavigateColors.driverAccent),
                      const SizedBox(width: 2),
                      Text(
                        rating.toStringAsFixed(1),
                        style: const TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w500,
                          color: NavigateColors.driverTextPrimary,
                        ),
                      ),
                      Text(
                        ' ($totalRides Rides)',
                        style: TextStyle(
                          fontSize: 12,
                          color: NavigateColors.driverTextSecondary,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            // Online toggle switch
            Column(
              children: [
                Switch(
                  value: isOnline,
                  onChanged: onOnlineToggle,
                  activeColor: NavigateColors.driverSecondary,
                  activeTrackColor: NavigateColors.driverSecondary.withOpacity(0.3),
                ),
                if (onReset != null)
                  GestureDetector(
                    onTap: onReset,
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(
                          Icons.refresh,
                          size: 14,
                          color: NavigateColors.driverTextSecondary,
                        ),
                        const SizedBox(width: 4),
                        Text(
                          'Reset',
                          style: TextStyle(
                            fontSize: 12,
                            color: NavigateColors.driverTextSecondary,
                          ),
                        ),
                      ],
                    ),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

/// Daily overview section header
class DailyOverviewHeader extends StatelessWidget {
  const DailyOverviewHeader({
    super.key,
    this.onReset,
  });

  final VoidCallback? onReset;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          const Text(
            'Daily Overview',
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w600,
              color: NavigateColors.driverTextPrimary,
            ),
          ),
          if (onReset != null)
            GestureDetector(
              onTap: onReset,
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(
                    Icons.refresh,
                    size: 16,
                    color: NavigateColors.driverTextSecondary,
                  ),
                  const SizedBox(width: 4),
                  Text(
                    'Reset',
                    style: TextStyle(
                      fontSize: 13,
                      color: NavigateColors.driverTextSecondary,
                    ),
                  ),
                ],
              ),
            ),
        ],
      ),
    );
  }
}
