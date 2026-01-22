import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class RentalVerificationFlowScreen extends StatelessWidget {
  const RentalVerificationFlowScreen({super.key});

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
          'Verification Progress',
          style: TextStyle(
            color: NavigateColors.textDark,
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Multi-Party Verification in Progress',
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.w700,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Your account will be activated once all parties complete their document verification.',
              style: TextStyle(
                fontSize: 14,
                color: NavigateColors.textGray,
                height: 1.4,
              ),
            ),
            const SizedBox(height: 32),
            _buildVerificationCard(
              title: 'Vehicle Owner Verification',
              name: 'Rajesh Kumar',
              phone: '+91 98765 43210',
              status: VerificationStatus.pending,
              documents: ['RC', 'DL', 'PAN'],
              statusText: 'Pending - SMS sent to owner',
            ),
            const SizedBox(height: 16),
            _buildVerificationCard(
              title: 'Your Verification',
              name: 'You',
              phone: '+91 12345 67890',
              status: VerificationStatus.notStarted,
              documents: ['DL', 'PAN'],
              statusText: 'Not Started - Waiting for owner',
            ),
            const SizedBox(height: 32),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: NavigateColors.infoLight,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: NavigateColors.primaryBlue.withOpacity(0.3)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(
                        Icons.info_outline,
                        color: NavigateColors.primaryBlue,
                        size: 20,
                      ),
                      const SizedBox(width: 8),
                      Text(
                        'What happens next?',
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w600,
                          color: NavigateColors.primaryBlue.withOpacity(0.9),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  _buildInfoStep('Owner connects DigiLocker and verifies documents'),
                  const SizedBox(height: 8),
                  _buildInfoStep('You will receive notification to connect your DigiLocker'),
                  const SizedBox(height: 8),
                  _buildInfoStep('Once both verifications complete, your account activates'),
                  const SizedBox(height: 8),
                  _buildInfoStep('Estimated time: 24-48 hours'),
                ],
              ),
            ),
            const SizedBox(height: 24),
            NavigateButton(
              text: 'Notify Owner Again',
              backgroundColor: NavigateColors.primaryBlue,
              onPressed: () {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Notification sent to vehicle owner')),
                );
              },
            ),
            const SizedBox(height: 12),
            NavigateOutlinedButton(
              text: 'Save Progress & Exit',
              onPressed: () {
                Navigator.pushNamedAndRemoveUntil(context, '/home', (route) => false);
              },
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildVerificationCard({
    required String title,
    required String name,
    required String phone,
    required VerificationStatus status,
    required List<String> documents,
    required String statusText,
  }) {
    Color statusColor;
    IconData statusIcon;

    switch (status) {
      case VerificationStatus.completed:
        statusColor = NavigateColors.success;
        statusIcon = Icons.check_circle;
        break;
      case VerificationStatus.pending:
        statusColor = NavigateColors.warning;
        statusIcon = Icons.schedule;
        break;
      case VerificationStatus.notStarted:
        statusColor = NavigateColors.textGray;
        statusIcon = Icons.hourglass_empty;
        break;
    }

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: NavigateColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  title,
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                    color: NavigateColors.textDark,
                  ),
                ),
              ),
              Icon(
                statusIcon,
                color: statusColor,
                size: 24,
              ),
            ],
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              const Icon(Icons.person_outline, size: 16, color: NavigateColors.textGray),
              const SizedBox(width: 8),
              Text(
                name,
                style: const TextStyle(
                  fontSize: 14,
                  color: NavigateColors.textDark,
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Row(
            children: [
              const Icon(Icons.phone_outlined, size: 16, color: NavigateColors.textGray),
              const SizedBox(width: 8),
              Text(
                phone,
                style: const TextStyle(
                  fontSize: 14,
                  color: NavigateColors.textDark,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          const Divider(),
          const SizedBox(height: 12),
          const Text(
            'Documents Required:',
            style: TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w500,
              color: NavigateColors.textGray,
            ),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: documents.map((doc) {
              return Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                decoration: BoxDecoration(
                  color: NavigateColors.lightGray,
                  borderRadius: BorderRadius.circular(16),
                ),
                child: Text(
                  doc,
                  style: const TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                    color: NavigateColors.textDark,
                  ),
                ),
              );
            }).toList(),
          ),
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            decoration: BoxDecoration(
              color: statusColor.withOpacity(0.1),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(statusIcon, size: 14, color: statusColor),
                const SizedBox(width: 8),
                Text(
                  statusText,
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w500,
                    color: statusColor,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildInfoStep(String text) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          width: 4,
          height: 4,
          margin: const EdgeInsets.only(top: 6),
          decoration: BoxDecoration(
            color: NavigateColors.primaryBlue.withOpacity(0.6),
            shape: BoxShape.circle,
          ),
        ),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            text,
            style: TextStyle(
              fontSize: 12,
              color: NavigateColors.primaryBlue.withOpacity(0.8),
            ),
          ),
        ),
      ],
    );
  }
}

enum VerificationStatus { completed, pending, notStarted }
