import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

final driverOnlineProvider = StateProvider<bool>((ref) => false);

final driverStatsProvider = StateProvider<DriverDailyStats>((ref) {
  return const DriverDailyStats(
    earnings: 121,
    rides: 12,
    hoursActive: 8,
  );
});

class DriverDailyStats {
  const DriverDailyStats({
    required this.earnings,
    required this.rides,
    required this.hoursActive,
  });

  final double earnings;
  final int rides;
  final int hoursActive;
}

class DriverDashboardScreen extends ConsumerStatefulWidget {
  const DriverDashboardScreen({super.key});

  @override
  ConsumerState<DriverDashboardScreen> createState() => _DriverDashboardScreenState();
}

class _DriverDashboardScreenState extends ConsumerState<DriverDashboardScreen> {
  int _selectedTabIndex = 0;
  final List<String> _tabs = ['All Requests', 'Live Requests', 'Scheduled Rides'];

  @override
  Widget build(BuildContext context) {
    final isOnline = ref.watch(driverOnlineProvider);
    final stats = ref.watch(driverStatsProvider);

    return Scaffold(
      backgroundColor: NavigateColors.driverBackground,
      body: SafeArea(
        child: Column(
          children: [
            // Header
            DriverHeader(
              name: 'David!',
              rating: 4.8,
              totalRides: 120,
              isOnline: isOnline,
              onOnlineToggle: (value) {
                ref.read(driverOnlineProvider.notifier).state = value;
              },
              onReset: () {
                ref.read(driverStatsProvider.notifier).state = const DriverDailyStats(
                  earnings: 0,
                  rides: 0,
                  hoursActive: 0,
                );
              },
            ),
            
            // Daily Overview
            const DailyOverviewHeader(),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: StatsCardRow(
                earnings: '₹${stats.earnings.toInt()}',
                rides: stats.rides.toString(),
                hours: '${stats.hoursActive} hrs',
                onEarningsTap: () => context.push('/earnings'),
                onRidesTap: () => context.push('/ride-history'),
                onHoursTap: () => context.push('/activity'),
              ),
            ),
            
            const SizedBox(height: 16),
            
            // Tab selector
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: NavigateTabSelector(
                tabs: _tabs,
                selectedIndex: _selectedTabIndex,
                onTabSelected: (index) {
                  setState(() {
                    _selectedTabIndex = index;
                  });
                },
              ),
            ),
            
            const SizedBox(height: 12),
            
            // Ride requests list
            Expanded(
              child: _buildRidesList(),
            ),
          ],
        ),
      ),
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: 0,
        onTap: (index) {
          switch (index) {
            case 0:
              break;
            case 1:
              context.push('/ride-history');
              break;
            case 2:
              context.push('/earnings');
              break;
            case 3:
              context.push('/profile');
              break;
          }
        },
        items: const [
          BottomNavigationBarItem(
            icon: Icon(Icons.home),
            label: 'Home',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.history),
            label: 'History',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.account_balance_wallet),
            label: 'Earnings',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.person),
            label: 'Profile',
          ),
        ],
      ),
    );
  }

  Widget _buildRidesList() {
    final rides = _getMockRides();
    
    if (rides.isEmpty) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(
              Icons.directions_car_outlined,
              size: 64,
              color: NavigateColors.driverTextSecondary.withOpacity(0.5),
            ),
            const SizedBox(height: 16),
            Text(
              'No ride requests available',
              style: TextStyle(
                fontSize: 16,
                color: NavigateColors.driverTextSecondary,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              'New requests will appear here',
              style: TextStyle(
                fontSize: 14,
                color: NavigateColors.driverTextSecondary.withOpacity(0.7),
              ),
            ),
          ],
        ),
      );
    }

    return ListView.builder(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      itemCount: rides.length,
      itemBuilder: (context, index) {
        final ride = rides[index];
        return RideRequestCard(
          pickupLocation: ride['pickupLocation']!,
          pickupAddress: ride['pickupAddress']!,
          dropLocation: ride['dropLocation']!,
          dropAddress: ride['dropAddress']!,
          fare: ride['fare']!,
          distance: ride['distance']!,
          passengers: int.parse(ride['passengers']!),
          stops: int.parse(ride['stops']!),
          time: ride['time']!,
          status: _getStatusBadge(ride['status']),
          onAccept: () => _handleAccept(ride),
          onReject: () => _handleReject(ride),
          onTap: () => _showRideDetails(ride),
        );
      },
    );
  }

  List<Map<String, String>> _getMockRides() {
    if (_selectedTabIndex == 2) {
      return [
        {
          'pickupLocation': '123, ABC Street, Near XYZ Tower',
          'pickupAddress': '123, XYZ Street, near ABC Tower',
          'dropLocation': '123, ABC Street, Near XYZ Tower',
          'dropAddress': '123, XYZ Street, near ABC Tower',
          'fare': '₹12',
          'distance': '3.2',
          'passengers': '4',
          'stops': '2',
          'time': '02:00PM',
          'status': 'reserved',
        },
        {
          'pickupLocation': '123, ABC Street, Near XYZ Tower',
          'pickupAddress': '123, XYZ Street, near ABC Tower',
          'dropLocation': '123, ABC Street, Near XYZ Tower',
          'dropAddress': '123, XYZ Street, near ABC Tower',
          'fare': '₹12',
          'distance': '3.2',
          'passengers': '4',
          'stops': '2',
          'time': '05:00PM',
          'status': 'reserved',
        },
      ];
    }
    
    return [
      {
        'pickupLocation': '123, ABC Street, Near XYZ Tower',
        'pickupAddress': '123, XYZ Street, near ABC Tower',
        'dropLocation': '123, ABC Street, Near XYZ Tower',
        'dropAddress': '123, XYZ Street, near ABC Tower',
        'fare': '₹12',
        'distance': '3.2',
        'passengers': '4',
        'stops': '3',
        'time': '02:00PM',
        'status': 'counter_offer',
      },
      {
        'pickupLocation': '123, ABC Street, Near XYZ Tower',
        'pickupAddress': '123, XYZ Street, near ABC Tower',
        'dropLocation': '123, ABC Street, Near XYZ Tower',
        'dropAddress': '123, XYZ Street, near ABC Tower',
        'fare': '₹12',
        'distance': '3.2',
        'passengers': '4',
        'stops': '2',
        'time': '02:00PM',
        'status': 'new',
      },
      {
        'pickupLocation': '123, ABC Street, Near XYZ Tower',
        'pickupAddress': '123, XYZ Street, near ABC Tower',
        'dropLocation': '123, ABC Street, Near XYZ Tower',
        'dropAddress': '123, XYZ Street, near ABC Tower',
        'fare': '₹12',
        'distance': '3.2',
        'passengers': '4',
        'stops': '2',
        'time': '02:00PM',
        'status': '',
      },
    ];
  }

  RideStatusBadge? _getStatusBadge(String? status) {
    switch (status) {
      case 'counter_offer':
        return RideStatusBadge.counterOffer();
      case 'reserved':
        return RideStatusBadge.reserved();
      case 'scheduled':
        return RideStatusBadge.scheduled();
      default:
        return null;
    }
  }

  void _handleAccept(Map<String, String> ride) {
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Ride accepted!'),
        backgroundColor: NavigateColors.driverSecondary,
      ),
    );
  }

  void _handleReject(Map<String, String> ride) {
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Ride rejected'),
        backgroundColor: NavigateColors.danger,
      ),
    );
  }

  void _showRideDetails(Map<String, String> ride) {
    context.push('/ride-details');
  }
}
