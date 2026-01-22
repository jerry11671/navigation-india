import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class RidesTripsScreen extends StatefulWidget {
  const RidesTripsScreen({super.key});

  @override
  State<RidesTripsScreen> createState() => _RidesTripsScreenState();
}

class _RidesTripsScreenState extends State<RidesTripsScreen> {
  int _selectedTabIndex = 0;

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
          'My Ride & Trips',
          style: TextStyle(
            color: NavigateColors.textDark,
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: NavigateTabSelector(
              tabs: const ['All', 'Upcoming', 'Completed', 'Cancelled'],
              selectedIndex: _selectedTabIndex,
              onTabSelected: (index) {
                setState(() {
                  _selectedTabIndex = index;
                });
              },
            ),
          ),
          Expanded(
            child: _selectedTabIndex == 0
                ? _buildAllRides()
                : _selectedTabIndex == 1
                    ? _buildUpcomingRides()
                    : _selectedTabIndex == 2
                        ? _buildCompletedRides()
                        : _buildCancelledRides(),
          ),
        ],
      ),
    );
  }

  Widget _buildAllRides() {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        _buildSectionHeader('Upcoming Rides'),
        const SizedBox(height: 12),
        RideCard(
          driverName: 'Michael Johnson',
          rating: '4.5',
          reviewCount: '128',
          pickupLocation: '123, ABC Street, Near XYZ Tower',
          dropLocation: '123, XYZ Street, near ABC Tower',
          fare: '₹12',
          distance: '3.2',
          passengers: '4',
          stops: '2',
          time: '02:00PM\nFeb 21',
          onTap: () {
            Navigator.pushNamed(context, '/rides/upcoming-detail');
          },
        ),
        const SizedBox(height: 20),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            _buildSectionHeader('Completed Rides'),
            TextButton(
              onPressed: () {},
              child: const Text(
                'Clear Rides',
                style: TextStyle(
                  color: NavigateColors.primaryBlue,
                  fontSize: 13,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        RideCard(
          driverName: 'Michael Johnson',
          rating: '4.5',
          reviewCount: '128',
          pickupLocation: '123, ABC Street, Near XYZ Tower',
          dropLocation: '123, XYZ Street, near ABC Tower',
          fare: '₹12',
          distance: '3.2',
          passengers: '4',
          stops: '1',
          time: '02:00PM\nFeb 21',
          onTap: () {
            Navigator.pushNamed(context, '/rides/completed-detail');
          },
        ),
        const SizedBox(height: 12),
        RideCard(
          driverName: 'Michael Johnson',
          rating: '4.5',
          reviewCount: '128',
          pickupLocation: '123, ABC Street, Near XYZ Tower',
          dropLocation: '123, XYZ Street, near ABC Tower',
          fare: '₹12',
          distance: '3.2',
          passengers: '4',
          stops: '1',
          time: '02:00PM\nFeb 21',
          onTap: () {
            Navigator.pushNamed(context, '/rides/completed-detail');
          },
        ),
      ],
    );
  }

  Widget _buildUpcomingRides() {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        _buildSectionHeader('Upcoming Rides'),
        const SizedBox(height: 12),
        RideCard(
          driverName: 'Michael Johnson',
          rating: '4.5',
          reviewCount: '128',
          pickupLocation: '123, ABC Street, Near XYZ Tower',
          dropLocation: '123, XYZ Street, near ABC Tower',
          fare: '₹12',
          distance: '3.2',
          passengers: '4',
          stops: '2',
          time: '02:00PM\nFeb 21',
          onTap: () {
            Navigator.pushNamed(context, '/rides/upcoming-detail');
          },
        ),
      ],
    );
  }

  Widget _buildCompletedRides() {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            _buildSectionHeader('Completed Rides'),
            TextButton(
              onPressed: () {},
              child: const Text(
                'Clear Rides',
                style: TextStyle(
                  color: NavigateColors.primaryBlue,
                  fontSize: 13,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        RideCard(
          driverName: 'Michael Johnson',
          rating: '4.5',
          reviewCount: '128',
          pickupLocation: '123, ABC Street, Near XYZ Tower',
          dropLocation: '123, XYZ Street, near ABC Tower',
          fare: '₹12',
          distance: '3.2',
          passengers: '4',
          stops: '1',
          time: '02:00PM\nFeb 21',
          onTap: () {
            Navigator.pushNamed(context, '/rides/completed-detail');
          },
        ),
        const SizedBox(height: 12),
        RideCard(
          driverName: 'Michael Johnson',
          rating: '4.5',
          reviewCount: '128',
          pickupLocation: '123, ABC Street, Near XYZ Tower',
          dropLocation: '123, XYZ Street, near ABC Tower',
          fare: '₹12',
          distance: '3.2',
          passengers: '4',
          stops: '1',
          time: '02:00PM\nFeb 21',
        ),
      ],
    );
  }

  Widget _buildCancelledRides() {
    return const Center(
      child: Padding(
        padding: EdgeInsets.all(32),
        child: Text(
          'No cancelled rides',
          style: TextStyle(
            color: NavigateColors.textGray,
            fontSize: 14,
          ),
        ),
      ),
    );
  }

  Widget _buildSectionHeader(String title) {
    return Text(
      title,
      style: const TextStyle(
        fontSize: 16,
        fontWeight: FontWeight.w600,
        color: NavigateColors.textDark,
      ),
    );
  }
}
