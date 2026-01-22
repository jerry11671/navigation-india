import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class RideCancelledScreen extends StatelessWidget {
  const RideCancelledScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back, color: NavigateColors.textDark),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text(
          'Ride Cancelled',
          style: TextStyle(
            color: NavigateColors.textDark,
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          children: [
            const SizedBox(height: 40),
            Container(
              width: 100,
              height: 100,
              decoration: BoxDecoration(
                color: NavigateColors.dangerLight,
                shape: BoxShape.circle,
              ),
              child: const Icon(
                Icons.cancel_outlined,
                size: 60,
                color: NavigateColors.danger,
              ),
            ),
            const SizedBox(height: 24),
            const Text(
              'Ride Cancelled',
              style: TextStyle(
                fontSize: 22,
                fontWeight: FontWeight.w700,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 12),
            const Text(
              'This ride has been cancelled by the customer',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 14,
                color: NavigateColors.textGray,
              ),
            ),
            const SizedBox(height: 32),
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: NavigateColors.border),
              ),
              child: Column(
                children: [
                  _buildDetailRow(
                    icon: Icons.person_outline,
                    label: 'Customer',
                    value: 'John Doe',
                  ),
                  const SizedBox(height: 16),
                  _buildDetailRow(
                    icon: Icons.calendar_today,
                    label: 'Date & Time',
                    value: '15 Jan, 2026 | 02:30 PM',
                  ),
                  const SizedBox(height: 16),
                  _buildDetailRow(
                    icon: Icons.location_on_outlined,
                    label: 'Pickup Location',
                    value: 'MG Road, Bangalore',
                  ),
                  const SizedBox(height: 16),
                  _buildDetailRow(
                    icon: Icons.money_off_outlined,
                    label: 'Cancellation Fee',
                    value: '₹50',
                    valueColor: NavigateColors.success,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: NavigateColors.infoLight,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: NavigateColors.primaryBlue.withOpacity(0.3)),
              ),
              child: Row(
                children: [
                  const Icon(
                    Icons.info_outline,
                    color: NavigateColors.primaryBlue,
                    size: 20,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      'The cancellation fee of ₹50 has been credited to your wallet',
                      style: TextStyle(
                        fontSize: 12,
                        color: NavigateColors.primaryBlue.withOpacity(0.8),
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const Spacer(),
            NavigateButton(
              text: 'Find New Rides',
              onPressed: () {
                Navigator.pushNamedAndRemoveUntil(context, '/home', (route) => false);
              },
            ),
            const SizedBox(height: 12),
            NavigateOutlinedButton(
              text: 'Contact Support',
              onPressed: () {
                Navigator.pushNamed(context, '/support/chat');
              },
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildDetailRow({
    required IconData icon,
    required String label,
    required String value,
    Color? valueColor,
  }) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(
          icon,
          size: 20,
          color: NavigateColors.textGray,
        ),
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
              const SizedBox(height: 4),
              Text(
                value,
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                  color: valueColor ?? NavigateColors.textDark,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
