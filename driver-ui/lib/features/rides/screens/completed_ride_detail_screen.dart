import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class CompletedRideDetailScreen extends StatelessWidget {
  const CompletedRideDetailScreen({super.key});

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
          'Completed Ride',
          style: TextStyle(
            color: NavigateColors.textDark,
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Text(
                  'Completed Ride',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                    color: NavigateColors.textDark,
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                  decoration: BoxDecoration(
                    color: NavigateColors.success,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Text(
                    'Paid',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 20),
            Row(
              children: [
                CircleAvatar(
                  radius: 20,
                  backgroundColor: NavigateColors.lightGray,
                  child: const Icon(Icons.person, color: NavigateColors.textGray),
                ),
                const SizedBox(width: 12),
                const Expanded(
                  child: Text(
                    'Michael Johnson',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: NavigateColors.textDark,
                    ),
                  ),
                ),
                Row(
                  children: [
                    const Icon(Icons.star, size: 14, color: NavigateColors.warning),
                    const SizedBox(width: 4),
                    const Text(
                      '4.5',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: NavigateColors.textDark,
                      ),
                    ),
                    Text(
                      ' (128 Reviews)',
                      style: const TextStyle(
                        fontSize: 10,
                        color: NavigateColors.textGray,
                      ),
                    ),
                  ],
                ),
              ],
            ),
            const SizedBox(height: 4),
            const Text(
              'Driver & Cab No: MH 14 DH 0044',
              style: TextStyle(
                fontSize: 12,
                color: NavigateColors.textGray,
              ),
            ),
            const SizedBox(height: 20),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Column(
                  children: [
                    Container(
                      width: 10,
                      height: 10,
                      decoration: BoxDecoration(
                        color: NavigateColors.success,
                        shape: BoxShape.circle,
                        border: Border.all(color: NavigateColors.success, width: 2),
                      ),
                    ),
                    Container(width: 1, height: 30, color: NavigateColors.border),
                    Container(
                      width: 10,
                      height: 10,
                      decoration: BoxDecoration(
                        color: NavigateColors.danger,
                        shape: BoxShape.circle,
                        border: Border.all(color: NavigateColors.danger, width: 2),
                      ),
                    ),
                  ],
                ),
                const SizedBox(width: 12),
                const Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Pickup Location',
                        style: TextStyle(fontSize: 10, color: NavigateColors.textLightGray),
                      ),
                      Text(
                        '123, ABC Street, Near XYZ Tower',
                        style: TextStyle(fontSize: 13, color: NavigateColors.textDark),
                      ),
                      SizedBox(height: 8),
                      Text(
                        'Drop Location',
                        style: TextStyle(fontSize: 10, color: NavigateColors.textLightGray),
                      ),
                      Text(
                        '123, XYZ Street, near ABC Tower',
                        style: TextStyle(fontSize: 13, color: NavigateColors.textDark),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 20),
            const RideInfoBar(
              fare: '₹12',
              distance: '3.2',
              passengers: '4',
              stops: '1',
              time: '02:00PM\nFeb 21',
              fareType: 'Confirmed',
            ),
            const SizedBox(height: 24),
            InkWell(
              onTap: () {},
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: NavigateColors.border),
                ),
                child: const Row(
                  children: [
                    Expanded(
                      child: Text(
                        'View Ride Receipt',
                        style: TextStyle(
                          fontSize: 14,
                          color: NavigateColors.textDark,
                        ),
                      ),
                    ),
                    Icon(Icons.chevron_right, color: NavigateColors.textGray),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 24),
            Row(
              children: [
                CircleAvatar(
                  radius: 24,
                  backgroundColor: NavigateColors.lightGray,
                  child: const Icon(Icons.person, color: NavigateColors.textGray),
                ),
                const SizedBox(width: 12),
                const Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Michael Johnson',
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w600,
                          color: NavigateColors.textDark,
                        ),
                      ),
                      Text(
                        'Driver & Cab No: MH 14 DH 0044',
                        style: TextStyle(
                          fontSize: 11,
                          color: NavigateColors.textGray,
                        ),
                      ),
                    ],
                  ),
                ),
                Row(
                  children: [
                    const Icon(Icons.star, size: 14, color: NavigateColors.warning),
                    const SizedBox(width: 4),
                    const Text(
                      '4.5',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: NavigateColors.textDark,
                      ),
                    ),
                    Text(
                      ' (128 Reviews)',
                      style: const TextStyle(
                        fontSize: 10,
                        color: NavigateColors.textGray,
                      ),
                    ),
                  ],
                ),
              ],
            ),
            const SizedBox(height: 16),
            const Text(
              'My Ratings',
              style: TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w600,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                Row(
                  children: List.generate(
                    5,
                    (index) => Icon(
                      index < 4 ? Icons.star : Icons.star_half,
                      color: NavigateColors.warning,
                      size: 20,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                const Text(
                  '4.5',
                  style: TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: NavigateColors.textDark,
                  ),
                ),
                const Spacer(),
                TextButton(
                  onPressed: () {},
                  child: const Text(
                    'View All (128)',
                    style: TextStyle(
                      color: NavigateColors.primaryBlue,
                      fontSize: 12,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            const Text(
              'Customer',
              style: TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w500,
                color: NavigateColors.textGray,
              ),
            ),
            const SizedBox(height: 4),
            Row(
              children: List.generate(
                5,
                (index) => const Icon(
                  Icons.star,
                  color: NavigateColors.warning,
                  size: 16,
                ),
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Apr 12',
              style: TextStyle(
                fontSize: 11,
                color: NavigateColors.textLightGray,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Great ride! Michael was friendly and the vehicle was clean.',
              style: TextStyle(
                fontSize: 13,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 12),
            Wrap(
              spacing: 8,
              children: [
                Chip(
                  label: const Text('Nice Music', style: TextStyle(fontSize: 11)),
                  backgroundColor: NavigateColors.lightGray,
                  side: BorderSide.none,
                ),
                Chip(
                  label: const Text('Friendly Driver', style: TextStyle(fontSize: 11)),
                  backgroundColor: NavigateColors.lightGray,
                  side: BorderSide.none,
                ),
                Chip(
                  label: const Text('Safe Driving', style: TextStyle(fontSize: 11)),
                  backgroundColor: NavigateColors.lightGray,
                  side: BorderSide.none,
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
