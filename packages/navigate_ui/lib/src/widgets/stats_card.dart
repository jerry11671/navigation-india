import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';

/// Stats card matching the Daily Overview design
/// Shows icon, value, and label in a blue rounded card
class StatsCard extends StatelessWidget {
  const StatsCard({
    super.key,
    required this.icon,
    required this.value,
    required this.label,
    this.iconColor,
    this.valueColor,
    this.backgroundColor,
    this.onTap,
  });

  final IconData icon;
  final String value;
  final String label;
  final Color? iconColor;
  final Color? valueColor;
  final Color? backgroundColor;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final bgColor = backgroundColor ?? NavigateColors.primaryBlue;
    final isLight = bgColor == NavigateColors.primaryBlue;
    
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        decoration: BoxDecoration(
          color: bgColor,
          borderRadius: BorderRadius.circular(12),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              icon,
              color: iconColor ?? (isLight ? Colors.white : NavigateColors.primaryBlue),
              size: 28,
            ),
            const SizedBox(height: 8),
            Text(
              value,
              style: TextStyle(
                color: valueColor ?? (isLight ? Colors.white : NavigateColors.driverTextPrimary),
                fontSize: 18,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 2),
            Text(
              label,
              style: TextStyle(
                color: isLight ? Colors.white.withOpacity(0.9) : NavigateColors.driverTextSecondary,
                fontSize: 12,
              ),
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }
}

/// Row of stats cards for Daily Overview section
class StatsCardRow extends StatelessWidget {
  const StatsCardRow({
    super.key,
    required this.earnings,
    required this.rides,
    required this.hours,
    this.onEarningsTap,
    this.onRidesTap,
    this.onHoursTap,
  });

  final String earnings;
  final String rides;
  final String hours;
  final VoidCallback? onEarningsTap;
  final VoidCallback? onRidesTap;
  final VoidCallback? onHoursTap;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: StatsCard(
            icon: Icons.currency_rupee,
            value: earnings,
            label: "Today's Earning",
            onTap: onEarningsTap,
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: StatsCard(
            icon: Icons.directions_car,
            value: rides,
            label: "Today's Ride",
            onTap: onRidesTap,
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: StatsCard(
            icon: Icons.access_time,
            value: hours,
            label: "Today's Activity",
            onTap: onHoursTap,
          ),
        ),
      ],
    );
  }
}
