import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

/// Fast-track onboarding banner for new drivers
class FastTrackBanner extends StatelessWidget {
  const FastTrackBanner({
    super.key,
    required this.onStartFastTrack,
    required this.chaptersRequired,
    this.expiresInDays,
  });

  final VoidCallback onStartFastTrack;
  final int chaptersRequired;
  final int? expiresInDays;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            NavigateColors.success.withOpacity(0.15),
            NavigateColors.primary.withOpacity(0.1),
            NavigateColors.background,
          ],
        ),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: NavigateColors.success.withOpacity(0.3),
          width: 2,
        ),
        boxShadow: [
          BoxShadow(
            color: NavigateColors.success.withOpacity(0.2),
            blurRadius: 20,
            offset: const Offset(0, 8),
          ),
        ],
      ),
      child: Stack(
        children: [
          // Decorative circles
          Positioned(
            top: -30,
            right: -30,
            child: Container(
              width: 100,
              height: 100,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: NavigateColors.success.withOpacity(0.1),
              ),
            ),
          ),
          Positioned(
            bottom: -20,
            left: -20,
            child: Container(
              width: 80,
              height: 80,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: NavigateColors.primary.withOpacity(0.1),
              ),
            ),
          ),
          // Content
          Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        gradient: LinearGradient(
                          colors: [
                            NavigateColors.success,
                            NavigateColors.success.withOpacity(0.7),
                          ],
                        ),
                        borderRadius: BorderRadius.circular(12),
                        boxShadow: [
                          BoxShadow(
                            color: NavigateColors.success.withOpacity(0.4),
                            blurRadius: 12,
                            offset: const Offset(0, 4),
                          ),
                        ],
                      ),
                      child: const Icon(
                        Icons.rocket_launch,
                        color: Colors.white,
                        size: 28,
                      ),
                    ),
                    const SizedBox(width: 16),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '🎯 Quick Start Available!',
                            style: TextStyle(
                              fontSize: 20,
                              fontWeight: FontWeight.bold,
                              color: NavigateColors.textDark,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            'Start earning in just 15 minutes',
                            style: TextStyle(
                              fontSize: 14,
                              color: NavigateColors.textGray,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 20),
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: Colors.white.withOpacity(0.7),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'New Driver Fast-Track',
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.bold,
                          color: NavigateColors.textDark,
                        ),
                      ),
                      const SizedBox(height: 12),
                      _buildFeatureRow(
                        Icons.check_circle,
                        'Only $chaptersRequired chapters required',
                        NavigateColors.success,
                      ),
                      const SizedBox(height: 8),
                      _buildFeatureRow(
                        Icons.timer,
                        '~15 minutes to complete',
                        NavigateColors.primary,
                      ),
                      const SizedBox(height: 8),
                      _buildFeatureRow(
                        Icons.star,
                        'Start accepting rides immediately',
                        NavigateColors.warning,
                      ),
                      if (expiresInDays != null) ...[
                        const SizedBox(height: 12),
                        Container(
                          padding: const EdgeInsets.all(10),
                          decoration: BoxDecoration(
                            color: NavigateColors.warning.withOpacity(0.1),
                            borderRadius: BorderRadius.circular(8),
                            border: Border.all(
                              color: NavigateColors.warning.withOpacity(0.3),
                            ),
                          ),
                          child: Row(
                            children: [
                              Icon(
                                Icons.info_outline,
                                size: 18,
                                color: NavigateColors.warning,
                              ),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  'Complete full training within $expiresInDays days',
                                  style: TextStyle(
                                    fontSize: 12,
                                    color: NavigateColors.warning,
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                const SizedBox(height: 20),
                SizedBox(
                  width: double.infinity,
                  height: 56,
                  child: ElevatedButton(
                    onPressed: onStartFastTrack,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: NavigateColors.success,
                      foregroundColor: Colors.white,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(16),
                      ),
                      elevation: 4,
                    ),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: const [
                        Icon(Icons.play_arrow, size: 28),
                        SizedBox(width: 12),
                        Text(
                          'Start Fast-Track Now',
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildFeatureRow(IconData icon, String text, Color color) {
    return Row(
      children: [
        Icon(icon, size: 20, color: color),
        const SizedBox(width: 12),
        Expanded(
          child: Text(
            text,
            style: TextStyle(
              fontSize: 14,
              color: NavigateColors.textDark,
              fontWeight: FontWeight.w500,
            ),
          ),
        ),
      ],
    );
  }
}

/// Certification badge widget to display on profile and training screens
class CertificationBadge extends StatelessWidget {
  const CertificationBadge({
    super.key,
    required this.tier,
    required this.scorePercent,
    required this.startDate,
    required this.expiryDate,
    this.isFastTrack = false,
  });

  final String tier;
  final double scorePercent;
  final DateTime startDate;
  final DateTime expiryDate;
  final bool isFastTrack;

  @override
  Widget build(BuildContext context) {
    final daysUntilExpiry = expiryDate.difference(DateTime.now()).inDays;
    final isExpiring = daysUntilExpiry <= 30 && daysUntilExpiry > 0;
    final isExpired = daysUntilExpiry <= 0;

    Color tierColor;
    String tierEmoji;
    String tierLabel;

    if (isFastTrack) {
      tierColor = NavigateColors.success;
      tierEmoji = '🚀';
      tierLabel = 'Fast-Track Active';
    } else {
      switch (tier.toLowerCase()) {
        case 'elite_driver':
          tierColor = const Color(0xFFFFD700); // Gold
          tierEmoji = '⭐';
          tierLabel = 'Elite Driver';
          break;
        case 'professional_driver':
          tierColor = const Color(0xFFC0C0C0); // Silver
          tierEmoji = '🏆';
          tierLabel = 'Professional';
          break;
        case 'certified_driver':
          tierColor = const Color(0xFFCD7F32); // Bronze
          tierEmoji = '✓';
          tierLabel = 'Certified Driver';
          break;
        default:
          tierColor = NavigateColors.textGray;
          tierEmoji = '📋';
          tierLabel = 'In Progress';
      }
    }

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            tierColor.withOpacity(0.15),
            NavigateColors.background,
          ],
        ),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: tierColor.withOpacity(0.4),
          width: 2,
        ),
        boxShadow: [
          BoxShadow(
            color: tierColor.withOpacity(0.2),
            blurRadius: 16,
            offset: const Offset(0, 6),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 60,
                height: 60,
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    colors: [tierColor, tierColor.withOpacity(0.7)],
                  ),
                  shape: BoxShape.circle,
                  boxShadow: [
                    BoxShadow(
                      color: tierColor.withOpacity(0.4),
                      blurRadius: 12,
                      offset: const Offset(0, 4),
                    ),
                  ],
                ),
                child: Center(
                  child: Text(
                    tierEmoji,
                    style: const TextStyle(fontSize: 28),
                  ),
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      tierLabel,
                      style: TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.bold,
                        color: NavigateColors.textDark,
                      ),
                    ),
                    const SizedBox(height: 4),
                    if (!isFastTrack)
                      Text(
                        'Score: ${scorePercent.toStringAsFixed(0)}%',
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w600,
                          color: tierColor,
                        ),
                      ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          Divider(color: NavigateColors.border),
          const SizedBox(height: 16),
          _buildDateRow(
            Icons.calendar_today,
            'Certified',
            _formatDate(startDate),
            NavigateColors.textGray,
          ),
          const SizedBox(height: 12),
          _buildDateRow(
            Icons.event_available,
            'Valid Until',
            _formatDate(expiryDate),
            isExpired
                ? NavigateColors.danger
                : isExpiring
                    ? NavigateColors.warning
                    : NavigateColors.success,
          ),
          if (isExpiring || isExpired) ...[
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: (isExpired ? NavigateColors.danger : NavigateColors.warning)
                    .withOpacity(0.1),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(
                  color: (isExpired ? NavigateColors.danger : NavigateColors.warning)
                      .withOpacity(0.3),
                ),
              ),
              child: Row(
                children: [
                  Icon(
                    isExpired ? Icons.error : Icons.warning,
                    size: 20,
                    color: isExpired ? NavigateColors.danger : NavigateColors.warning,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      isExpired
                          ? 'Certification expired! Complete renewal training.'
                          : 'Expires in $daysUntilExpiry days. Renew soon!',
                      style: TextStyle(
                        fontSize: 13,
                        fontWeight: FontWeight.w600,
                        color: isExpired ? NavigateColors.danger : NavigateColors.warning,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildDateRow(IconData icon, String label, String date, Color color) {
    return Row(
      children: [
        Icon(icon, size: 18, color: color),
        const SizedBox(width: 12),
        Text(
          '$label:',
          style: TextStyle(
            fontSize: 14,
            color: NavigateColors.textGray,
            fontWeight: FontWeight.w500,
          ),
        ),
        const Spacer(),
        Text(
          date,
          style: TextStyle(
            fontSize: 14,
            color: color,
            fontWeight: FontWeight.bold,
          ),
        ),
      ],
    );
  }

  String _formatDate(DateTime date) {
    final months = [
      'Jan',
      'Feb',
      'Mar',
      'Apr',
      'May',
      'Jun',
      'Jul',
      'Aug',
      'Sep',
      'Oct',
      'Nov',
      'Dec'
    ];
    return '${date.day} ${months[date.month - 1]} ${date.year}';
  }
}
