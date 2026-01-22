import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:navigate_ui/navigate_ui.dart';

class ReferEarnScreen extends StatelessWidget {
  const ReferEarnScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      body: Column(
        children: [
          Container(
            width: double.infinity,
            decoration: const BoxDecoration(
              color: NavigateColors.primaryBlue,
              borderRadius: BorderRadius.only(
                bottomLeft: Radius.circular(24),
                bottomRight: Radius.circular(24),
              ),
            ),
            child: SafeArea(
              bottom: false,
              child: Column(
                children: [
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                    child: Row(
                      children: [
                        IconButton(
                          icon: const Icon(Icons.arrow_back, color: Colors.white),
                          onPressed: () => Navigator.pop(context),
                        ),
                      ],
                    ),
                  ),
                  const Padding(
                    padding: EdgeInsets.symmetric(horizontal: 32),
                    child: Text(
                      'Refer & Earn',
                      style: TextStyle(
                        fontSize: 24,
                        fontWeight: FontWeight.w700,
                        color: Colors.white,
                      ),
                    ),
                  ),
                  const SizedBox(height: 24),
                  Image.asset(
                    'assets/images/refer_wallet.png',
                    width: 200,
                    height: 200,
                    errorBuilder: (context, error, stackTrace) {
                      return Container(
                        width: 200,
                        height: 200,
                        decoration: BoxDecoration(
                          color: Colors.white.withOpacity(0.2),
                          borderRadius: BorderRadius.circular(16),
                        ),
                        child: const Icon(
                          Icons.account_balance_wallet,
                          size: 80,
                          color: Colors.white,
                        ),
                      );
                    },
                  ),
                  const SizedBox(height: 24),
                ],
              ),
            ),
          ),
          Expanded(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: NavigateColors.border),
                    ),
                    child: Row(
                      children: [
                        const Icon(
                          Icons.link,
                          color: NavigateColors.textGray,
                          size: 20,
                        ),
                        const SizedBox(width: 12),
                        const Expanded(
                          child: Text(
                            'Navigate.com/ref/NAVIGATE123',
                            style: TextStyle(
                              fontSize: 14,
                              color: NavigateColors.textDark,
                            ),
                          ),
                        ),
                        TextButton(
                          onPressed: () {
                            Clipboard.setData(
                              const ClipboardData(text: 'Navigate.com/ref/NAVIGATE123'),
                            );
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(
                                content: Text('Link copied to clipboard'),
                                duration: Duration(seconds: 2),
                              ),
                            );
                          },
                          child: const Text(
                            'Invite',
                            style: TextStyle(
                              color: NavigateColors.primaryBlue,
                              fontSize: 14,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 24),
                  const Text(
                    'How it works?',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: NavigateColors.textDark,
                    ),
                  ),
                  const SizedBox(height: 16),
                  _buildStep(
                    icon: Icons.check_circle_outline,
                    text: 'Share your unique link with friends. (Copy & send via WhatsApp, email, or social media.)',
                  ),
                  const SizedBox(height: 12),
                  _buildStep(
                    icon: Icons.check_circle_outline,
                    text: 'Your friend signs up using your link and completes their first ride or rental booking.',
                  ),
                  const SizedBox(height: 12),
                  _buildStep(
                    icon: Icons.check_circle_outline,
                    text: 'You both earn rewards instantly! (Automatically applied to your next transaction.)',
                  ),
                  const SizedBox(height: 12),
                  _buildStep(
                    icon: Icons.check_circle_outline,
                    text: 'Earn ₹5 off your next ride when a friend completes their first ride.',
                  ),
                  const SizedBox(height: 12),
                  _buildStep(
                    icon: Icons.check_circle_outline,
                    text: 'Your friend also gets ₹5 off their first ride!',
                  ),
                  const SizedBox(height: 24),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                    children: [
                      _buildShareButton(
                        icon: Icons.chat,
                        label: 'Whatsapp',
                        color: const Color(0xFF25D366),
                        onTap: () {},
                      ),
                      _buildShareButton(
                        icon: Icons.facebook,
                        label: 'Facebook',
                        color: const Color(0xFF1877F2),
                        onTap: () {},
                      ),
                      _buildShareButton(
                        icon: Icons.message,
                        label: 'SMS',
                        color: NavigateColors.textGray,
                        onTap: () {},
                      ),
                      _buildShareButton(
                        icon: Icons.content_copy,
                        label: 'Copy Link',
                        color: NavigateColors.textGray,
                        onTap: () {
                          Clipboard.setData(
                            const ClipboardData(text: 'Navigate.com/ref/NAVIGATE123'),
                          );
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(
                              content: Text('Link copied to clipboard'),
                              duration: Duration(seconds: 2),
                            ),
                          );
                        },
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStep({required IconData icon, required String text}) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 20, color: NavigateColors.success),
        const SizedBox(width: 12),
        Expanded(
          child: Text(
            text,
            style: const TextStyle(
              fontSize: 13,
              color: NavigateColors.textGray,
              height: 1.4,
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildShareButton({
    required IconData icon,
    required String label,
    required Color color,
    required VoidCallback onTap,
  }) {
    return GestureDetector(
      onTap: onTap,
      child: Column(
        children: [
          Container(
            width: 48,
            height: 48,
            decoration: BoxDecoration(
              color: color.withOpacity(0.1),
              shape: BoxShape.circle,
            ),
            child: Icon(icon, color: color, size: 24),
          ),
          const SizedBox(height: 8),
          Text(
            label,
            style: const TextStyle(
              fontSize: 11,
              color: NavigateColors.textGray,
            ),
          ),
        ],
      ),
    );
  }
}
