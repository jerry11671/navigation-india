import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';

/// Status badge (Active, Under Review, etc.)
class NavigateStatusBadge extends StatelessWidget {
  final String text;
  final NavigateStatusType type;

  const NavigateStatusBadge({
    super.key,
    required this.text,
    required this.type,
  });

  @override
  Widget build(BuildContext context) {
    Color bgColor;
    Color textColor;

    switch (type) {
      case NavigateStatusType.active:
        bgColor = NavigateColors.primaryBlue;
        textColor = Colors.white;
        break;
      case NavigateStatusType.pending:
        bgColor = NavigateColors.warning;
        textColor = Colors.white;
        break;
      case NavigateStatusType.success:
        bgColor = NavigateColors.success;
        textColor = Colors.white;
        break;
      case NavigateStatusType.error:
        bgColor = NavigateColors.danger;
        textColor = Colors.white;
        break;
      case NavigateStatusType.neutral:
        bgColor = NavigateColors.lightGray;
        textColor = NavigateColors.textGray;
        break;
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
      decoration: BoxDecoration(
        color: bgColor,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Text(
        text,
        style: TextStyle(
          color: textColor,
          fontSize: 12,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }
}

enum NavigateStatusType { active, pending, success, error, neutral }

/// Vehicle status indicator dot
class VehicleStatusDot extends StatelessWidget {
  final VehicleStatus status;
  final double size;

  const VehicleStatusDot({
    super.key,
    required this.status,
    this.size = 8,
  });

  @override
  Widget build(BuildContext context) {
    Color color;
    switch (status) {
      case VehicleStatus.active:
        color = NavigateColors.success;
        break;
      case VehicleStatus.pending:
        color = NavigateColors.warning;
        break;
      case VehicleStatus.rejected:
        color = NavigateColors.danger;
        break;
    }

    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        color: color,
        shape: BoxShape.circle,
      ),
    );
  }
}

enum VehicleStatus { active, pending, rejected }
