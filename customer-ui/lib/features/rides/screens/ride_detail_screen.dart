import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class RideDetailScreen extends StatelessWidget {
  final bool isCompleted;

  const RideDetailScreen({
    super.key,
    this.isCompleted = false,
  });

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
        title: Text(
          isCompleted ? 'Completed Ride' : 'Upcoming Ride',
          style: const TextStyle(
            color: NavigateColors.textDark,
            fontSize: 18,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (isCompleted)
              Container(
                margin: const EdgeInsets.all(16),
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                decoration: BoxDecoration(
                  color: NavigateColors.successLight,
                  borderRadius: BorderRadius.circular(20),
                ),
                child: const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.check_circle, color: NavigateColors.success, size: 16),
                    SizedBox(width: 4),
                    Text(
                      'Paid',
                      style: TextStyle(
                        color: NavigateColors.success,
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ),
            Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Container(
                        width: 60,
                        height: 60,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: NavigateColors.lightGray,
                        ),
                        child: const Icon(
                          Icons.person,
                          size: 32,
                          color: NavigateColors.textGray,
                        ),
                      ),
                      const SizedBox(width: 16),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text(
                              'Rajesh Kumar',
                              style: TextStyle(
                                fontSize: 18,
                                fontWeight: FontWeight.w700,
                                color: NavigateColors.textDark,
                              ),
                            ),
                            const SizedBox(height: 4),
                            Row(
                              children: [
                                const Icon(
                                  Icons.star,
                                  size: 16,
                                  color: NavigateColors.warning,
                                ),
                                const SizedBox(width: 4),
                                const Text(
                                  '4.9',
                                  style: TextStyle(
                                    fontSize: 14,
                                    fontWeight: FontWeight.w600,
                                    color: NavigateColors.textDark,
                                  ),
                                ),
                                const SizedBox(width: 4),
                                Text(
                                  '(250 rides)',
                                  style: TextStyle(
                                    fontSize: 12,
                                    color: NavigateColors.textGray.withOpacity(0.8),
                                  ),
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),
                      IconButton(
                        icon: const Icon(Icons.phone, color: NavigateColors.primaryBlue),
                        onPressed: () {},
                      ),
                    ],
                  ),
                  const SizedBox(height: 24),
                  const Text(
                    'KA 01 AB 1234',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: NavigateColors.textDark,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    'White Sedan • Toyota Etios',
                    style: TextStyle(
                      fontSize: 14,
                      color: NavigateColors.textGray.withOpacity(0.8),
                    ),
                  ),
                  const SizedBox(height: 24),
                  _buildLocationTimeline(),
                  const SizedBox(height: 24),
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: NavigateColors.primaryBlueBg,
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceAround,
                      children: [
                        _buildInfoItem(Icons.attach_money, '₹250'),
                        _buildInfoItem(Icons.straighten, '12.5 km'),
                        _buildInfoItem(Icons.access_time, '25 min'),
                      ],
                    ),
                  ),
                  if (!isCompleted) ...[
                    const SizedBox(height: 24),
                    const Text(
                      'Ride Preferences',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w600,
                        color: NavigateColors.textDark,
                      ),
                    ),
                    const SizedBox(height: 12),
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: [
                        _buildPreferenceChip('AC'),
                        _buildPreferenceChip('Music'),
                        _buildPreferenceChip('2 Passengers'),
                      ],
                    ),
                  ],
                  if (isCompleted) ...[
                    const SizedBox(height: 24),
                    TextButton.icon(
                      onPressed: () {},
                      icon: const Icon(Icons.receipt_long, size: 18),
                      label: const Text('View Ride Receipt'),
                      style: TextButton.styleFrom(
                        foregroundColor: NavigateColors.primaryBlue,
                      ),
                    ),
                    const SizedBox(height: 16),
                    const Text(
                      'Your Rating',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w600,
                        color: NavigateColors.textDark,
                      ),
                    ),
                    const SizedBox(height: 12),
                    Row(
                      children: List.generate(5, (index) {
                        return const Padding(
                          padding: EdgeInsets.only(right: 8),
                          child: Icon(
                            Icons.star,
                            color: NavigateColors.warning,
                            size: 32,
                          ),
                        );
                      }),
                    ),
                    const SizedBox(height: 16),
                    const Text(
                      'Your Review',
                      style: TextStyle(
                        fontSize: 14,
                        color: NavigateColors.textGray,
                        height: 1.5,
                      ),
                    ),
                  ],
                ],
              ),
            ),
            if (!isCompleted)
              Padding(
                padding: const EdgeInsets.all(16),
                child: SizedBox(
                  width: double.infinity,
                  height: 48,
                  child: OutlinedButton(
                    onPressed: () {},
                    style: OutlinedButton.styleFrom(
                      side: const BorderSide(color: NavigateColors.danger),
                      foregroundColor: NavigateColors.danger,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(8),
                      ),
                    ),
                    child: const Text(
                      'Cancel Ride',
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
      ),
    );
  }

  Widget _buildLocationTimeline() {
    return Column(
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Column(
              children: [
                Container(
                  width: 12,
                  height: 12,
                  decoration: const BoxDecoration(
                    color: NavigateColors.success,
                    shape: BoxShape.circle,
                  ),
                ),
                Container(
                  width: 2,
                  height: 40,
                  color: NavigateColors.border,
                ),
              ],
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Pickup',
                    style: TextStyle(
                      fontSize: 12,
                      color: NavigateColors.textGray,
                    ),
                  ),
                  const SizedBox(height: 4),
                  const Text(
                    'MG Road Metro Station',
                    style: TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w600,
                      color: NavigateColors.textDark,
                    ),
                  ),
                  Text(
                    'Bangalore, Karnataka 560001',
                    style: TextStyle(
                      fontSize: 13,
                      color: NavigateColors.textGray.withOpacity(0.8),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              width: 12,
              height: 12,
              decoration: const BoxDecoration(
                color: NavigateColors.danger,
                shape: BoxShape.circle,
              ),
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Drop',
                    style: TextStyle(
                      fontSize: 12,
                      color: NavigateColors.textGray,
                    ),
                  ),
                  const SizedBox(height: 4),
                  const Text(
                    'Indiranagar 100 Feet Road',
                    style: TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w600,
                      color: NavigateColors.textDark,
                    ),
                  ),
                  Text(
                    'Bangalore, Karnataka 560038',
                    style: TextStyle(
                      fontSize: 13,
                      color: NavigateColors.textGray.withOpacity(0.8),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildInfoItem(IconData icon, String text) {
    return Column(
      children: [
        Icon(icon, color: NavigateColors.primaryBlue, size: 20),
        const SizedBox(height: 4),
        Text(
          text,
          style: const TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w600,
            color: NavigateColors.textDark,
          ),
        ),
      ],
    );
  }

  Widget _buildPreferenceChip(String label) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        color: NavigateColors.lightGray,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Text(
        label,
        style: const TextStyle(
          fontSize: 13,
          color: NavigateColors.textDark,
        ),
      ),
    );
  }
}
