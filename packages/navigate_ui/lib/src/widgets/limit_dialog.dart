import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';

/// Warning/Limit dialog matching the design mockups
/// Used for "Allowed Hours Limit Reached", "Outside Allowed Hours", etc.
class LimitDialog extends StatelessWidget {
  const LimitDialog({
    super.key,
    required this.title,
    required this.message,
    required this.buttonText,
    this.icon,
    this.iconColor,
    this.onButtonPressed,
    this.onClose,
    this.showCloseButton = true,
  });

  final String title;
  final String message;
  final String buttonText;
  final IconData? icon;
  final Color? iconColor;
  final VoidCallback? onButtonPressed;
  final VoidCallback? onClose;
  final bool showCloseButton;

  /// Factory for "Allowed Hours Limit Reached" dialog
  factory LimitDialog.hoursLimitReached({
    VoidCallback? onUpgrade,
    VoidCallback? onClose,
  }) {
    return LimitDialog(
      title: 'Allowed Hours Limit Reached',
      message: "You've completed your allowed activity hours for today. You will not receive any new rides.",
      buttonText: 'Upgrade to Premium',
      icon: Icons.warning_amber_rounded,
      iconColor: NavigateColors.driverAccent,
      onButtonPressed: onUpgrade,
      onClose: onClose,
    );
  }

  /// Factory for "Premium Activity Limit Reached" dialog
  factory LimitDialog.premiumLimitReached({
    required int hours,
    VoidCallback? onOkay,
    VoidCallback? onClose,
  }) {
    return LimitDialog(
      title: 'Premium Activity Limit Reached',
      message: "You've reached your premium activity limit of $hours hours. You will not receive any new rides.",
      buttonText: 'Okay',
      icon: Icons.warning_amber_rounded,
      iconColor: NavigateColors.driverAccent,
      onButtonPressed: onOkay,
      onClose: onClose,
    );
  }

  /// Factory for "Outside Allowed Hours" dialog
  factory LimitDialog.outsideAllowedHours({
    VoidCallback? onOk,
    VoidCallback? onClose,
  }) {
    return LimitDialog(
      title: 'Outside Allowed Hours',
      message: 'You are trying to go online outside of the currently permitted hours. Please check your online schedule.',
      buttonText: 'OK',
      icon: Icons.access_time,
      iconColor: NavigateColors.danger,
      onButtonPressed: onOk,
      onClose: onClose,
      showCloseButton: false,
    );
  }

  /// Factory for "Destination Reached" success dialog
  factory LimitDialog.destinationReached({
    required bool isPassenger,
    VoidCallback? onConfirm,
  }) {
    return LimitDialog(
      title: 'Destination\nReached',
      message: isPassenger ? 'Drop The Passenger' : 'Drop The Package',
      buttonText: '',
      icon: Icons.check_circle_outline,
      iconColor: NavigateColors.driverSecondary,
      showCloseButton: false,
    );
  }

  @override
  Widget build(BuildContext context) {
    return Dialog(
      backgroundColor: Colors.white,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (showCloseButton)
              Align(
                alignment: Alignment.topRight,
                child: GestureDetector(
                  onTap: onClose ?? () => Navigator.of(context).pop(),
                  child: Container(
                    padding: const EdgeInsets.all(4),
                    decoration: BoxDecoration(
                      color: const Color(0xFFF3F4F6),
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: const Icon(
                      Icons.close,
                      size: 20,
                      color: NavigateColors.driverTextSecondary,
                    ),
                  ),
                ),
              ),
            const SizedBox(height: 8),
            if (icon != null)
              Icon(
                icon,
                size: 64,
                color: iconColor ?? NavigateColors.driverAccent,
              ),
            const SizedBox(height: 16),
            Text(
              title,
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.bold,
                color: NavigateColors.driverTextPrimary,
              ),
            ),
            const SizedBox(height: 12),
            Text(
              message,
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 14,
                color: NavigateColors.driverTextSecondary,
                height: 1.4,
              ),
            ),
            if (buttonText.isNotEmpty) ...[
              const SizedBox(height: 24),
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: onButtonPressed ?? () => Navigator.of(context).pop(),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: NavigateColors.primaryBlue,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 14),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                    ),
                  ),
                  child: Text(buttonText),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }

  /// Show the dialog
  static Future<void> show(
    BuildContext context, {
    required String title,
    required String message,
    required String buttonText,
    IconData? icon,
    Color? iconColor,
    VoidCallback? onButtonPressed,
    bool showCloseButton = true,
  }) {
    return showDialog(
      context: context,
      barrierDismissible: showCloseButton,
      builder: (context) => LimitDialog(
        title: title,
        message: message,
        buttonText: buttonText,
        icon: icon,
        iconColor: iconColor,
        onButtonPressed: onButtonPressed,
        showCloseButton: showCloseButton,
      ),
    );
  }
}

/// Success overlay for destination reached (green background version)
class DestinationReachedOverlay extends StatelessWidget {
  const DestinationReachedOverlay({
    super.key,
    required this.isPassenger,
    this.onTap,
  });

  final bool isPassenger;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 32, vertical: 24),
        decoration: BoxDecoration(
          color: NavigateColors.driverSecondary,
          borderRadius: BorderRadius.circular(16),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              'Destination\nReached',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
                color: Colors.white,
                height: 1.2,
              ),
            ),
            const SizedBox(height: 16),
            const Icon(
              Icons.check_circle_outline,
              size: 48,
              color: Colors.white,
            ),
            const SizedBox(height: 16),
            Text(
              isPassenger ? 'Drop The Passenger' : 'Drop The Package',
              style: const TextStyle(
                fontSize: 16,
                color: Colors.white,
                fontWeight: FontWeight.w500,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
