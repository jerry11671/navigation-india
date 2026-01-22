import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';

class RideNotificationDialog extends StatefulWidget {
  final String pickupLocation;
  final String dropLocation;
  final String fare;
  final String distance;
  final String estimatedTime;
  final VoidCallback onAccept;
  final VoidCallback onReject;

  const RideNotificationDialog({
    super.key,
    required this.pickupLocation,
    required this.dropLocation,
    required this.fare,
    required this.distance,
    required this.estimatedTime,
    required this.onAccept,
    required this.onReject,
  });

  @override
  State<RideNotificationDialog> createState() => _RideNotificationDialogState();
}

class _RideNotificationDialogState extends State<RideNotificationDialog> {
  int _remainingSeconds = 15;

  @override
  void initState() {
    super.initState();
    _startCountdown();
  }

  void _startCountdown() {
    Future.delayed(const Duration(seconds: 1), () {
      if (mounted && _remainingSeconds > 0) {
        setState(() => _remainingSeconds--);
        _startCountdown();
      } else if (mounted && _remainingSeconds == 0) {
        widget.onReject();
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Dialog(
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
      ),
      child: Container(
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(20),
          boxShadow: [
            BoxShadow(
              color: NavigateColors.primaryBlue.withOpacity(0.2),
              blurRadius: 20,
              offset: const Offset(0, 10),
            ),
          ],
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              padding: const EdgeInsets.all(20),
              decoration: const BoxDecoration(
                color: NavigateColors.primaryBlue,
                borderRadius: BorderRadius.only(
                  topLeft: Radius.circular(20),
                  topRight: Radius.circular(20),
                ),
              ),
              child: Column(
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text(
                        'New Ride Request',
                        style: TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.w700,
                          color: Colors.white,
                        ),
                      ),
                      Container(
                        width: 48,
                        height: 48,
                        decoration: BoxDecoration(
                          color: Colors.white.withOpacity(0.2),
                          shape: BoxShape.circle,
                        ),
                        child: Center(
                          child: Text(
                            '$_remainingSeconds',
                            style: const TextStyle(
                              fontSize: 20,
                              fontWeight: FontWeight.w700,
                              color: Colors.white,
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: Colors.white.withOpacity(0.15),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceAround,
                      children: [
                        _buildInfoItem(Icons.attach_money, widget.fare),
                        _buildInfoItem(Icons.straighten, widget.distance),
                        _buildInfoItem(Icons.access_time, widget.estimatedTime),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                children: [
                  _buildLocationRow(
                    icon: Icons.radio_button_checked,
                    iconColor: NavigateColors.success,
                    label: 'Pickup',
                    location: widget.pickupLocation,
                  ),
                  Container(
                    margin: const EdgeInsets.symmetric(vertical: 12),
                    height: 40,
                    width: 2,
                    decoration: BoxDecoration(
                      gradient: LinearGradient(
                        begin: Alignment.topCenter,
                        end: Alignment.bottomCenter,
                        colors: [
                          NavigateColors.success.withOpacity(0.5),
                          NavigateColors.danger.withOpacity(0.5),
                        ],
                      ),
                    ),
                  ),
                  _buildLocationRow(
                    icon: Icons.location_on,
                    iconColor: NavigateColors.danger,
                    label: 'Drop',
                    location: widget.dropLocation,
                  ),
                  const SizedBox(height: 24),
                  Row(
                    children: [
                      Expanded(
                        child: SizedBox(
                          height: 48,
                          child: OutlinedButton(
                            onPressed: widget.onReject,
                            style: OutlinedButton.styleFrom(
                              side: const BorderSide(color: NavigateColors.danger),
                              foregroundColor: NavigateColors.danger,
                              shape: RoundedRectangleBorder(
                                borderRadius: BorderRadius.circular(8),
                              ),
                            ),
                            child: const Text(
                              'Reject',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: SizedBox(
                          height: 48,
                          child: ElevatedButton(
                            onPressed: widget.onAccept,
                            style: ElevatedButton.styleFrom(
                              backgroundColor: NavigateColors.success,
                              foregroundColor: Colors.white,
                              elevation: 0,
                              shape: RoundedRectangleBorder(
                                borderRadius: BorderRadius.circular(8),
                              ),
                            ),
                            child: const Text(
                              'Accept',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildInfoItem(IconData icon, String text) {
    return Column(
      children: [
        Icon(icon, color: Colors.white, size: 20),
        const SizedBox(height: 4),
        Text(
          text,
          style: const TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w600,
            color: Colors.white,
          ),
        ),
      ],
    );
  }

  Widget _buildLocationRow({
    required IconData icon,
    required Color iconColor,
    required String label,
    required String location,
  }) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, color: iconColor, size: 24),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                style: const TextStyle(
                  fontSize: 12,
                  color: NavigateColors.textGray,
                ),
              ),
              const SizedBox(height: 2),
              Text(
                location,
                style: const TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                  color: NavigateColors.textDark,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

void showRideNotification({
  required BuildContext context,
  required String pickupLocation,
  required String dropLocation,
  required String fare,
  required String distance,
  required String estimatedTime,
  required VoidCallback onAccept,
  required VoidCallback onReject,
}) {
  showDialog(
    context: context,
    barrierDismissible: false,
    builder: (context) => RideNotificationDialog(
      pickupLocation: pickupLocation,
      dropLocation: dropLocation,
      fare: fare,
      distance: distance,
      estimatedTime: estimatedTime,
      onAccept: () {
        Navigator.pop(context);
        onAccept();
      },
      onReject: () {
        Navigator.pop(context);
        onReject();
      },
    ),
  );
}
