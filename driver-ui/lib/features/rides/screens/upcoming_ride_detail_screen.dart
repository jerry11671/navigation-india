import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class UpcomingRideDetailScreen extends StatelessWidget {
  const UpcomingRideDetailScreen({super.key});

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
          'Upcoming Ride',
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
            const Text(
              'Michael',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w600,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 4),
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
            const SizedBox(height: 20),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Column(
                  children: [
                    Container(
                      width: 40,
                      height: 40,
                      decoration: BoxDecoration(
                        color: NavigateColors.primaryBlue,
                        shape: BoxShape.circle,
                        border: Border.all(color: NavigateColors.primaryBlueDark, width: 2),
                      ),
                      child: const Center(
                        child: Text(
                          'S',
                          style: TextStyle(
                            color: Colors.white,
                            fontWeight: FontWeight.bold,
                            fontSize: 18,
                          ),
                        ),
                      ),
                    ),
                    Container(width: 2, height: 30, color: NavigateColors.border),
                    Container(
                      width: 40,
                      height: 40,
                      decoration: BoxDecoration(
                        color: Colors.white,
                        shape: BoxShape.circle,
                        border: Border.all(color: NavigateColors.primaryBlue, width: 2),
                      ),
                      child: const Center(
                        child: Text(
                          'A',
                          style: TextStyle(
                            color: NavigateColors.primaryBlue,
                            fontWeight: FontWeight.bold,
                            fontSize: 18,
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const SizedBox(height: 8),
                      const Text(
                        'Pickup Location',
                        style: TextStyle(
                          fontSize: 11,
                          color: NavigateColors.textLightGray,
                        ),
                      ),
                      const Text(
                        '123, ABC Street, Near XYZ',
                        style: TextStyle(
                          fontSize: 14,
                          color: NavigateColors.textDark,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                      const SizedBox(height: 20),
                      const Text(
                        'Drop Location',
                        style: TextStyle(
                          fontSize: 11,
                          color: NavigateColors.textLightGray,
                        ),
                      ),
                      const Text(
                        '123, XYZ Street, near ABC Tower',
                        style: TextStyle(
                          fontSize: 14,
                          color: NavigateColors.textDark,
                          fontWeight: FontWeight.w500,
                        ),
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
              stops: '2',
              time: '02:00PM\nFeb 21',
              fareType: 'Confirmed',
            ),
            const SizedBox(height: 24),
            const Text(
              'Passengers',
              style: TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w600,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Adult: 2    Children: 2',
              style: TextStyle(
                fontSize: 13,
                color: NavigateColors.textGray,
              ),
            ),
            const SizedBox(height: 16),
            const Text(
              'Preference by Rider',
              style: TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w600,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Lady Driver    AC',
              style: TextStyle(
                fontSize: 13,
                color: NavigateColors.textGray,
              ),
            ),
            const SizedBox(height: 16),
            const Text(
              'Driver Name : David',
              style: TextStyle(
                fontSize: 13,
                color: NavigateColors.textGray,
              ),
            ),
            const SizedBox(height: 32),
            NavigateButton(
              text: 'Cancel Ride',
              backgroundColor: NavigateColors.primaryBlue,
              onPressed: () {
                Navigator.pop(context);
              },
            ),
          ],
        ),
      ),
    );
  }
}
