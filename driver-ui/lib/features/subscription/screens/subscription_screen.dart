import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class SubscriptionScreen extends StatefulWidget {
  const SubscriptionScreen({super.key});

  @override
  State<SubscriptionScreen> createState() => _SubscriptionScreenState();
}

class _SubscriptionScreenState extends State<SubscriptionScreen> {
  int _selectedPlanIndex = 1;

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
          'Subscription Plans',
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
              'Choose Your Plan',
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.w700,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Select the best subscription plan for your vehicle',
              style: TextStyle(
                fontSize: 14,
                color: NavigateColors.textGray,
              ),
            ),
            const SizedBox(height: 24),
            _buildPlanCard(
              index: 0,
              title: 'Basic',
              price: '₹999',
              duration: '/month',
              features: [
                'Up to 50 rides per month',
                'Standard commission rate',
                'Basic support',
                'Weekly payouts',
              ],
              isPopular: false,
            ),
            const SizedBox(height: 16),
            _buildPlanCard(
              index: 1,
              title: 'Professional',
              price: '₹1,499',
              duration: '/month',
              features: [
                'Unlimited rides',
                'Reduced commission (15%)',
                'Priority support',
                'Daily payouts',
                'Premium badge',
              ],
              isPopular: true,
            ),
            const SizedBox(height: 16),
            _buildPlanCard(
              index: 2,
              title: 'Enterprise',
              price: '₹2,999',
              duration: '/month',
              features: [
                'Multiple vehicles (up to 5)',
                'Lowest commission (10%)',
                '24/7 dedicated support',
                'Instant payouts',
                'Premium badge',
                'Fleet management tools',
              ],
              isPopular: false,
            ),
            const SizedBox(height: 32),
            NavigateButton(
              text: 'Subscribe Now',
              onPressed: () {
                _showPaymentDialog();
              },
            ),
            const SizedBox(height: 16),
            Center(
              child: TextButton(
                onPressed: () {},
                child: const Text(
                  'View Current Plan Details',
                  style: TextStyle(
                    color: NavigateColors.primaryBlue,
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildPlanCard({
    required int index,
    required String title,
    required String price,
    required String duration,
    required List<String> features,
    required bool isPopular,
  }) {
    final isSelected = _selectedPlanIndex == index;

    return GestureDetector(
      onTap: () => setState(() => _selectedPlanIndex = index),
      child: Container(
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(
          color: isSelected ? NavigateColors.primaryBlueBg : Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(
            color: isSelected ? NavigateColors.primaryBlue : NavigateColors.border,
            width: isSelected ? 2 : 1,
          ),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Text(
                            title,
                            style: TextStyle(
                              fontSize: 18,
                              fontWeight: FontWeight.w700,
                              color: isSelected
                                  ? NavigateColors.primaryBlue
                                  : NavigateColors.textDark,
                            ),
                          ),
                          if (isPopular) ...[
                            const SizedBox(width: 8),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 8,
                                vertical: 4,
                              ),
                              decoration: BoxDecoration(
                                color: NavigateColors.warning,
                                borderRadius: BorderRadius.circular(12),
                              ),
                              child: const Text(
                                'POPULAR',
                                style: TextStyle(
                                  fontSize: 10,
                                  fontWeight: FontWeight.w700,
                                  color: Colors.white,
                                ),
                              ),
                            ),
                          ],
                        ],
                      ),
                      const SizedBox(height: 4),
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.end,
                        children: [
                          Text(
                            price,
                            style: TextStyle(
                              fontSize: 28,
                              fontWeight: FontWeight.w700,
                              color: isSelected
                                  ? NavigateColors.primaryBlue
                                  : NavigateColors.textDark,
                            ),
                          ),
                          Text(
                            duration,
                            style: const TextStyle(
                              fontSize: 14,
                              color: NavigateColors.textGray,
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
                Radio<int>(
                  value: index,
                  groupValue: _selectedPlanIndex,
                  onChanged: (val) => setState(() => _selectedPlanIndex = val!),
                  activeColor: NavigateColors.primaryBlue,
                ),
              ],
            ),
            const SizedBox(height: 16),
            const Divider(),
            const SizedBox(height: 16),
            ...features.map((feature) => Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: Row(
                    children: [
                      Icon(
                        Icons.check_circle,
                        size: 18,
                        color: isSelected
                            ? NavigateColors.primaryBlue
                            : NavigateColors.success,
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          feature,
                          style: const TextStyle(
                            fontSize: 13,
                            color: NavigateColors.textDark,
                          ),
                        ),
                      ),
                    ],
                  ),
                )),
          ],
        ),
      ),
    );
  }

  void _showPaymentDialog() {
    showDialog(
      context: context,
      builder: (context) => Dialog(
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
        ),
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 60,
                height: 60,
                decoration: BoxDecoration(
                  color: NavigateColors.successLight,
                  shape: BoxShape.circle,
                ),
                child: const Icon(
                  Icons.payment,
                  color: NavigateColors.success,
                  size: 30,
                ),
              ),
              const SizedBox(height: 16),
              const Text(
                'Confirm Subscription',
                style: TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w700,
                  color: NavigateColors.textDark,
                ),
              ),
              const SizedBox(height: 8),
              const Text(
                'You will be charged ₹1,499/month for the Professional plan',
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 13,
                  color: NavigateColors.textGray,
                ),
              ),
              const SizedBox(height: 24),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed: () => Navigator.pop(context),
                      style: OutlinedButton.styleFrom(
                        side: const BorderSide(color: NavigateColors.border),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(8),
                        ),
                      ),
                      child: const Text('Cancel'),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: ElevatedButton(
                      onPressed: () {
                        Navigator.pop(context);
                        ScaffoldMessenger.of(context).showSnackBar(
                          const SnackBar(
                            content: Text('Subscription activated successfully!'),
                          ),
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
                      child: const Text('Confirm'),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
