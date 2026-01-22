import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class PromotionsScreen extends StatefulWidget {
  const PromotionsScreen({super.key});

  @override
  State<PromotionsScreen> createState() => _PromotionsScreenState();
}

class _PromotionsScreenState extends State<PromotionsScreen> {
  int _selectedTab = 0;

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
            fontSize: 18,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: Column(
        children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            child: Row(
              children: [
                Expanded(
                  child: _buildTabButton('Available', 0),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: _buildTabButton('Expired', 1),
                ),
              ],
            ),
          ),
          Expanded(
            child: _selectedTab == 0
                ? _buildAvailableCoupons()
                : _buildExpiredCoupons(),
          ),
        ],
      ),
    );
  }

  Widget _buildTabButton(String label, int index) {
    final isSelected = _selectedTab == index;
    return InkWell(
      onTap: () => setState(() => _selectedTab = index),
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 12),
        decoration: BoxDecoration(
          color: isSelected ? NavigateColors.primaryBlue : Colors.transparent,
          borderRadius: BorderRadius.circular(8),
          border: Border.all(
            color: isSelected ? NavigateColors.primaryBlue : NavigateColors.border,
          ),
        ),
        child: Text(
          label,
          textAlign: TextAlign.center,
          style: TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w600,
            color: isSelected ? Colors.white : NavigateColors.textGray,
          ),
        ),
      ),
    );
  }

  Widget _buildAvailableCoupons() {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        _buildCouponCard(
          code: 'FIRST50',
          title: '50% Off First Ride',
          description: 'Get 50% off on your first ride up to ₹100',
          discount: '50% OFF',
          expiresIn: 'Expires in 5 days',
          color: NavigateColors.primaryBlue,
        ),
        _buildCouponCard(
          code: 'SAVE100',
          title: 'Flat ₹100 Off',
          description: 'Save ₹100 on rides above ₹300',
          discount: '₹100 OFF',
          expiresIn: 'Expires in 10 days',
          color: NavigateColors.success,
        ),
        _buildCouponCard(
          code: 'WEEKEND20',
          title: 'Weekend Special',
          description: 'Get 20% off on weekend rides',
          discount: '20% OFF',
          expiresIn: 'Valid on Sat & Sun',
          color: NavigateColors.warning,
        ),
      ],
    );
  }

  Widget _buildExpiredCoupons() {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        _buildCouponCard(
          code: 'NEW50',
          title: 'New Year Special',
          description: 'Flat ₹50 off on all rides',
          discount: '₹50 OFF',
          expiresIn: 'Expired on Jan 10',
          color: NavigateColors.textGray,
          isExpired: true,
        ),
        _buildCouponCard(
          code: 'FESTIVE30',
          title: 'Festival Offer',
          description: 'Get 30% off up to ₹150',
          discount: '30% OFF',
          expiresIn: 'Expired on Jan 5',
          color: NavigateColors.textGray,
          isExpired: true,
        ),
      ],
    );
  }

  Widget _buildCouponCard({
    required String code,
    required String title,
    required String description,
    required String discount,
    required String expiresIn,
    required Color color,
    bool isExpired = false,
  }) {
    return Container(
      margin: const EdgeInsets.only(bottom: 16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: isExpired ? NavigateColors.border : color.withOpacity(0.3),
          width: 2,
        ),
        boxShadow: isExpired
            ? null
            : [
                BoxShadow(
                  color: color.withOpacity(0.1),
                  blurRadius: 10,
                  offset: const Offset(0, 4),
                ),
              ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: isExpired ? NavigateColors.lightGray : color.withOpacity(0.1),
              borderRadius: const BorderRadius.only(
                topLeft: Radius.circular(10),
                topRight: Radius.circular(10),
              ),
            ),
            child: Row(
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                  decoration: BoxDecoration(
                    color: isExpired ? NavigateColors.textGray : color,
                    borderRadius: BorderRadius.circular(6),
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
                const Spacer(),
                if (!isExpired)
                  Icon(
                    Icons.local_offer,
                    color: color,
                    size: 24,
                  ),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                    color: isExpired ? NavigateColors.textGray : NavigateColors.textDark,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  description,
                  style: TextStyle(
                    fontSize: 13,
                    color: NavigateColors.textGray.withOpacity(0.8),
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                        decoration: BoxDecoration(
                          color: NavigateColors.lightGray,
                          borderRadius: BorderRadius.circular(6),
                          border: Border.all(
                            color: NavigateColors.border,
                            style: BorderStyle.solid,
                          ),
                        ),
                        child: Text(
                          code,
                          style: const TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w700,
                            color: NavigateColors.textDark,
                            letterSpacing: 1.2,
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(width: 12),
                    if (!isExpired)
                      ElevatedButton(
                        onPressed: () {
                          _showCouponDetails(code, title, description);
                        },
                        style: ElevatedButton.styleFrom(
                          backgroundColor: color,
                          foregroundColor: Colors.white,
                          elevation: 0,
                          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(6),
                          ),
                        ),
                        child: const Text(
                          'Apply',
                          style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                  ],
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Icon(
                      Icons.access_time,
                      size: 14,
                      color: isExpired ? NavigateColors.danger : NavigateColors.textGray,
                    ),
                    const SizedBox(width: 4),
                    Text(
                      expiresIn,
                      style: TextStyle(
                        fontSize: 12,
                        color: isExpired ? NavigateColors.danger : NavigateColors.textGray,
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  void _showCouponDetails(String code, String title, String description) {
    showModalBottomSheet(
      context: context,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (context) {
        return Container(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      title,
                      style: const TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.w700,
                        color: NavigateColors.textDark,
                      ),
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.close),
                    onPressed: () => Navigator.pop(context),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Text(
                description,
                style: const TextStyle(
                  fontSize: 14,
                  color: NavigateColors.textGray,
                ),
              ),
              const SizedBox(height: 24),
              const Text(
                'Terms & Conditions:',
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                  color: NavigateColors.textDark,
                ),
              ),
              const SizedBox(height: 8),
              const Text(
                '• Valid for one-time use only\n• Cannot be combined with other offers\n• Subject to availability\n• Company terms apply',
                style: TextStyle(
                  fontSize: 13,
                  color: NavigateColors.textGray,
                  height: 1.6,
                ),
              ),
              const SizedBox(height: 24),
              SizedBox(
                width: double.infinity,
                height: 48,
                child: ElevatedButton(
                  onPressed: () {
                    Navigator.pop(context);
                    ScaffoldMessenger.of(context).showSnackBar(
                      SnackBar(content: Text('Coupon $code applied!')),
                    );
                  },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: NavigateColors.primaryBlue,
                    foregroundColor: Colors.white,
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                    ),
                  ),
                  child: const Text(
                    'Apply Coupon',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
