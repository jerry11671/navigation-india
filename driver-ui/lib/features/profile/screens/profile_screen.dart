import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        title: const Text(
          'User Profile',
          style: TextStyle(
            color: NavigateColors.textDark,
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: SingleChildScrollView(
        child: Column(
          children: [
            const SizedBox(height: 24),
            const DriverProfileHeader(
              name: "Driver's Profile Name",
              phone: '+91 12354 69870',
            ),
            const SizedBox(height: 20),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: NavigateWarningButton(
                text: 'Under Review',
                onPressed: () {},
              ),
            ),
            const SizedBox(height: 20),
            const Padding(
              padding: EdgeInsets.symmetric(horizontal: 16),
              child: ProfileStatsRow(
                earnings: '3,250',
                rating: '4.5',
                tier: 'GOLD',
                ridesCompleted: '120',
              ),
            ),
            const SizedBox(height: 24),
            Container(
              margin: const EdgeInsets.symmetric(horizontal: 16),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: NavigateColors.border),
              ),
              child: Column(
                children: [
                  ProfileMenuItem(
                    icon: Icons.person_outline,
                    title: 'Personal Details',
                    onTap: () {},
                  ),
                  const Divider(height: 1),
                  ProfileMenuItem(
                    icon: Icons.directions_car_outlined,
                    title: 'Vehicles & Details',
                    onTap: () {
                      Navigator.pushNamed(context, '/profile/vehicle-information');
                    },
                  ),
                  const Divider(height: 1),
                  ProfileMenuItem(
                    icon: Icons.payment_outlined,
                    title: 'Payment Methods',
                    onTap: () {},
                  ),
                  const Divider(height: 1),
                  ProfileMenuItem(
                    icon: Icons.route_outlined,
                    title: 'My Ride & Deliveries',
                    onTap: () {
                      Navigator.pushNamed(context, '/profile/rides-trips');
                    },
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: NavigateOutlinedButton(
                text: 'Log Out',
                borderColor: NavigateColors.lightGray,
                textColor: NavigateColors.textDark,
                onPressed: () {},
              ),
            ),
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                TextButton(
                  onPressed: () {},
                  child: const Text(
                    'Terms & Conditions',
                    style: TextStyle(
                      color: NavigateColors.primaryBlue,
                      fontSize: 13,
                    ),
                  ),
                ),
                const SizedBox(width: 32),
                TextButton(
                  onPressed: () {},
                  child: const Text(
                    'Privacy Policies',
                    style: TextStyle(
                      color: NavigateColors.primaryBlue,
                      fontSize: 13,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            const Text(
              'App version: Demo(V1.0)',
              style: TextStyle(
                color: NavigateColors.textGray,
                fontSize: 11,
              ),
            ),
            const SizedBox(height: 32),
          ],
        ),
      ),
      bottomNavigationBar: NavigateBottomNav(
        currentIndex: 2,
        onTap: (index) {
          switch (index) {
            case 0:
              Navigator.pushReplacementNamed(context, '/');
              break;
            case 1:
              Navigator.pushReplacementNamed(context, '/rides');
              break;
            case 2:
              break;
          }
        },
        items: const [
          NavigateBottomNavItem(icon: Icons.dashboard_outlined, label: 'My Profile'),
          NavigateBottomNavItem(icon: Icons.groups_outlined, label: 'Passenger'),
          NavigateBottomNavItem(icon: Icons.local_shipping_outlined, label: 'Logistics'),
        ],
      ),
    );
  }
}
