import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class DocumentVerificationStatusScreen extends StatelessWidget {
  const DocumentVerificationStatusScreen({super.key});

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
          'Document Verification',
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
            Center(
              child: Container(
                width: 100,
                height: 100,
                decoration: BoxDecoration(
                  color: NavigateColors.successLight,
                  shape: BoxShape.circle,
                ),
                child: const Icon(
                  Icons.cloud_done_outlined,
                  size: 50,
                  color: NavigateColors.success,
                ),
              ),
            ),
            const SizedBox(height: 24),
            const Center(
              child: Text(
                'DigiLocker Connected Successfully!',
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w700,
                  color: NavigateColors.textDark,
                ),
              ),
            ),
            const SizedBox(height: 8),
            const Center(
              child: Text(
                'We are fetching your documents...',
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 14,
                  color: NavigateColors.textGray,
                ),
              ),
            ),
            const SizedBox(height: 32),
            _buildDocumentStatus(
              icon: Icons.credit_card,
              title: 'Driving License',
              status: DocumentStatus.verified,
              details: 'DL12345678901234',
            ),
            const SizedBox(height: 12),
            _buildDocumentStatus(
              icon: Icons.description_outlined,
              title: 'Registration Certificate',
              status: DocumentStatus.verified,
              details: 'MH 14 DH 0044',
            ),
            const SizedBox(height: 12),
            _buildDocumentStatus(
              icon: Icons.fingerprint,
              title: 'PAN Card',
              status: DocumentStatus.verified,
              details: 'ABCDE1234F',
            ),
            const SizedBox(height: 32),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: NavigateColors.successLight,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: NavigateColors.success.withOpacity(0.3)),
              ),
              child: Row(
                children: [
                  const Icon(
                    Icons.check_circle_outline,
                    color: NavigateColors.success,
                    size: 24,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'All Documents Verified',
                          style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w600,
                            color: NavigateColors.success.withOpacity(0.9),
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Your documents have been successfully verified. You can now start accepting rides.',
                          style: TextStyle(
                            fontSize: 12,
                            color: NavigateColors.success.withOpacity(0.8),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 32),
            NavigateButton(
              text: 'Continue to Profile',
              onPressed: () {
                Navigator.pushNamedAndRemoveUntil(context, '/profile', (route) => false);
              },
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildDocumentStatus({
    required IconData icon,
    required String title,
    required DocumentStatus status,
    String? details,
  }) {
    Color statusColor;
    IconData statusIcon;
    String statusText;

    switch (status) {
      case DocumentStatus.verified:
        statusColor = NavigateColors.success;
        statusIcon = Icons.check_circle;
        statusText = 'Verified';
        break;
      case DocumentStatus.pending:
        statusColor = NavigateColors.warning;
        statusIcon = Icons.schedule;
        statusText = 'Pending';
        break;
      case DocumentStatus.failed:
        statusColor = NavigateColors.danger;
        statusIcon = Icons.cancel;
        statusText = 'Failed';
        break;
      case DocumentStatus.fetching:
        statusColor = NavigateColors.primaryBlue;
        statusIcon = Icons.sync;
        statusText = 'Fetching...';
        break;
    }

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: NavigateColors.border),
      ),
      child: Row(
        children: [
          Container(
            width: 48,
            height: 48,
            decoration: BoxDecoration(
              color: statusColor.withOpacity(0.1),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Icon(
              icon,
              color: statusColor,
              size: 24,
            ),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w600,
                    color: NavigateColors.textDark,
                  ),
                ),
                if (details != null) ...[
                  const SizedBox(height: 2),
                  Text(
                    details,
                    style: const TextStyle(
                      fontSize: 12,
                      color: NavigateColors.textGray,
                    ),
                  ),
                ],
              ],
            ),
          ),
          Row(
            children: [
              Icon(
                statusIcon,
                color: statusColor,
                size: 20,
              ),
              const SizedBox(width: 6),
              Text(
                statusText,
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w600,
                  color: statusColor,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

enum DocumentStatus { verified, pending, failed, fetching }
