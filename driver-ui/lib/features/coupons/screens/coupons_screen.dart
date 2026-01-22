import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class CouponsScreen extends StatelessWidget {
  const CouponsScreen({super.key});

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
          'Coupons & Offers',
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
              'Available Coupons',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w600,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 16),
            _buildCouponCard(
              context: context,
              code: 'BONUS500',
              title: 'Earn Extra ₹500',
              description: 'Complete 10 rides this week',
              discount: '₹500',
              color: NavigateColors.success,
              progress: 0.7,
              current: 7,
              target: 10,
            ),
            const SizedBox(height: 16),
            _buildCouponCard(
              context: context,
              code: 'WEEKEND20',
              title: '20% Bonus on Weekends',
              description: 'Valid on Sat & Sun only',
              discount: '20%',
              color: NavigateColors.warning,
              validUntil: '31 Jan, 2026',
            ),
            const SizedBox(height: 16),
            _buildCouponCard(
              context: context,
              code: 'REFER100',
              title: 'Refer & Earn ₹100',
              description: 'For each successful referral',
              discount: '₹100',
              color: NavigateColors.primaryBlue,
            ),
            const SizedBox(height: 24),
            const Text(
              'Expired Coupons',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w600,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 16),
            _buildCouponCard(
              context: context,
              code: 'NEWYEAR25',
              title: 'New Year Bonus',
              description: 'Expired on 15 Jan, 2026',
              discount: '25%',
              color: NavigateColors.textGray,
              isExpired: true,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildCouponCard({
    required BuildContext context,
    required String code,
    required String title,
    required String description,
    required String discount,
    required Color color,
    bool isExpired = false,
    String? validUntil,
    double? progress,
    int? current,
    int? target,
  }) {
    return GestureDetector(
      onTap: isExpired
          ? null
          : () {
              _showCouponDetails(
                context,
                code: code,
                title: title,
                description: description,
                discount: discount,
                color: color,
                validUntil: validUntil,
              );
            },
      child: Container(
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: isExpired ? NavigateColors.border : color.withOpacity(0.3),
            width: 2,
          ),
        ),
        child: Stack(
          children: [
            if (!isExpired)
              Positioned(
                right: 0,
                top: 0,
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                  decoration: BoxDecoration(
                    color: color,
                    borderRadius: const BorderRadius.only(
                      topRight: Radius.circular(10),
                      bottomLeft: Radius.circular(12),
                    ),
                  ),
                  child: Text(
                    discount,
                    style: const TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w700,
                      color: Colors.white,
                    ),
                  ),
                ),
              ),
            Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 12,
                          vertical: 6,
                        ),
                        decoration: BoxDecoration(
                          color: isExpired
                              ? NavigateColors.lightGray
                              : color.withOpacity(0.1),
                          borderRadius: BorderRadius.circular(6),
                          border: Border.all(
                            color: isExpired ? NavigateColors.border : color.withOpacity(0.3),
                          ),
                        ),
                        child: Text(
                          code,
                          style: TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w700,
                            color: isExpired ? NavigateColors.textGray : color,
                            letterSpacing: 1,
                          ),
                        ),
                      ),
                      const Spacer(),
                      if (!isExpired)
                        Icon(
                          Icons.arrow_forward_ios,
                          size: 16,
                          color: color,
                        ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Text(
                    title,
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: isExpired ? NavigateColors.textGray : NavigateColors.textDark,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    description,
                    style: const TextStyle(
                      fontSize: 13,
                      color: NavigateColors.textGray,
                    ),
                  ),
                  if (validUntil != null) ...[
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        const Icon(
                          Icons.access_time,
                          size: 14,
                          color: NavigateColors.textGray,
                        ),
                        const SizedBox(width: 4),
                        Text(
                          'Valid until $validUntil',
                          style: const TextStyle(
                            fontSize: 12,
                            color: NavigateColors.textGray,
                          ),
                        ),
                      ],
                    ),
                  ],
                  if (progress != null && current != null && target != null) ...[
                    const SizedBox(height: 12),
                    ClipRRect(
                      borderRadius: BorderRadius.circular(4),
                      child: LinearProgressIndicator(
                        value: progress,
                        backgroundColor: NavigateColors.lightGray,
                        valueColor: AlwaysStoppedAnimation<Color>(color),
                        minHeight: 6,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      '$current/$target rides completed',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: color,
                      ),
                    ),
                  ],
                  if (isExpired) ...[
                    const SizedBox(height: 8),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                      decoration: BoxDecoration(
                        color: NavigateColors.dangerLight,
                        borderRadius: BorderRadius.circular(4),
                      ),
                      child: const Text(
                        'EXPIRED',
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w700,
                          color: NavigateColors.danger,
                        ),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _showCouponDetails(
    BuildContext context, {
    required String code,
    required String title,
    required String description,
    required String discount,
    required Color color,
    String? validUntil,
  }) {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (context) => Container(
        padding: const EdgeInsets.all(24),
        decoration: const BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.only(
            topLeft: Radius.circular(24),
            topRight: Radius.circular(24),
          ),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Center(
              child: Container(
                width: 40,
                height: 4,
                decoration: BoxDecoration(
                  color: NavigateColors.border,
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
            ),
            const SizedBox(height: 24),
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: color.withOpacity(0.1),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: color.withOpacity(0.3)),
              ),
              child: Column(
                children: [
                  Text(
                    discount,
                    style: TextStyle(
                      fontSize: 36,
                      fontWeight: FontWeight.w700,
                      color: color,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: color.withOpacity(0.3)),
                    ),
                    child: Text(
                      code,
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w700,
                        color: color,
                        letterSpacing: 2,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),
            Text(
              title,
              style: const TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w700,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              description,
              style: const TextStyle(
                fontSize: 14,
                color: NavigateColors.textGray,
              ),
            ),
            if (validUntil != null) ...[
              const SizedBox(height: 16),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: NavigateColors.infoLight,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Row(
                  children: [
                    const Icon(
                      Icons.info_outline,
                      size: 20,
                      color: NavigateColors.primaryBlue,
                    ),
                    const SizedBox(width: 8),
                    Text(
                      'Valid until $validUntil',
                      style: const TextStyle(
                        fontSize: 13,
                        color: NavigateColors.primaryBlue,
                      ),
                    ),
                  ],
                ),
              ),
            ],
            const SizedBox(height: 24),
            SizedBox(
              width: double.infinity,
              height: 48,
              child: ElevatedButton(
                onPressed: () => Navigator.pop(context),
                style: ElevatedButton.styleFrom(
                  backgroundColor: color,
                  foregroundColor: Colors.white,
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(8),
                  ),
                ),
                child: const Text(
                  'Got It',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ),
            const SizedBox(height: 16),
          ],
        ),
      ),
    );
  }
}
