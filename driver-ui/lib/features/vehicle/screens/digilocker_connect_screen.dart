import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class DigiLockerConnectScreen extends StatelessWidget {
  const DigiLockerConnectScreen({super.key});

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
          'Connect DigiLocker',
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
                width: 120,
                height: 120,
                decoration: BoxDecoration(
                  color: NavigateColors.primaryBlueBg,
                  borderRadius: BorderRadius.circular(16),
                ),
                child: const Icon(
                  Icons.account_balance_wallet_outlined,
                  size: 60,
                  color: NavigateColors.primaryBlue,
                ),
              ),
            ),
            const SizedBox(height: 32),
            const Text(
              'Connect Your DigiLocker',
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.w700,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 12),
            const Text(
              'We need to verify your vehicle documents. Connect your DigiLocker to automatically fetch:',
              style: TextStyle(
                fontSize: 14,
                color: NavigateColors.textGray,
                height: 1.4,
              ),
            ),
            const SizedBox(height: 24),
            _buildDocumentItem(
              icon: Icons.credit_card,
              title: 'Driving License (DL)',
              description: 'Valid driving license verification',
            ),
            const SizedBox(height: 12),
            _buildDocumentItem(
              icon: Icons.description_outlined,
              title: 'Registration Certificate (RC)',
              description: 'Vehicle registration details',
            ),
            const SizedBox(height: 12),
            _buildDocumentItem(
              icon: Icons.fingerprint,
              title: 'PAN Card',
              description: 'Identity and tax verification',
            ),
            const SizedBox(height: 32),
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
                      'Your data is secure and encrypted. We only access documents necessary for verification.',
                      style: TextStyle(
                        fontSize: 12,
                        color: NavigateColors.primaryBlue.withOpacity(0.8),
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 32),
            NavigateButton(
              text: 'Connect DigiLocker',
              onPressed: () {
                Navigator.pushNamed(context, '/vehicle/document-verification');
              },
            ),
            const SizedBox(height: 16),
            NavigateOutlinedButton(
              text: 'Upload Manually',
              onPressed: () {
                Navigator.pushNamed(context, '/profile/vehicle-registration');
              },
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildDocumentItem({
    required IconData icon,
    required String title,
    required String description,
  }) {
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
            width: 40,
            height: 40,
            decoration: BoxDecoration(
              color: NavigateColors.lightGray,
              borderRadius: BorderRadius.circular(8),
            ),
            child: Icon(
              icon,
              color: NavigateColors.textGray,
              size: 20,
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
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: NavigateColors.textDark,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  description,
                  style: const TextStyle(
                    fontSize: 12,
                    color: NavigateColors.textGray,
                  ),
                ),
              ],
            ),
          ),
          const Icon(
            Icons.check_circle_outline,
            color: NavigateColors.textLightGray,
            size: 20,
          ),
        ],
      ),
    );
  }
}
