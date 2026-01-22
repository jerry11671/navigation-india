import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_ui/navigate_ui.dart';

import 'mocks/mock_providers.dart';

/// Test app wrapper with mocked providers
/// Uses the SAME theme as the production app (customerTheme from navigate_ui)
class TestApp extends StatelessWidget {
  const TestApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ProviderScope(
      overrides: mockProviderOverrides,
      child: MaterialApp(
        title: 'Navigate Customer Test',
        debugShowCheckedModeBanner: false,
        // Use the SAME theme as the real app
        theme: customerTheme(),
        darkTheme: customerTheme(),
        themeMode: ThemeMode.light,
        home: const TestHomeScreen(),
      ),
    );
  }
}

/// Test home screen with navigation to all test screens
/// Uses NavigateColors from navigate_ui package for consistent styling
class TestHomeScreen extends StatelessWidget {
  const TestHomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Navigate Test'),
        actions: [
          IconButton(
            icon: const Icon(Icons.bookmark),
            onPressed: () {
              Navigator.push(
                context,
                MaterialPageRoute(
                  builder: (_) => const MockActiveBookingsScreen(),
                ),
              );
            },
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Vehicle Selection Section
            _buildSection(
              context,
              title: 'Vehicle Selection',
              children: [
                _buildTestButton(
                  context,
                  label: 'Phase 1: Basic',
                  color: NavigateColors.customerPrimary,
                  onTap: () => _navigateToVehicleSelection(context, 1),
                ),
                _buildTestButton(
                  context,
                  label: 'Phase 2: Premium',
                  color: NavigateColors.segmentPremium,
                  onTap: () => _navigateToVehicleSelection(context, 2),
                ),
                _buildTestButton(
                  context,
                  label: 'Phase 3: Cargo',
                  color: NavigateColors.segmentLcv,
                  onTap: () => _navigateToVehicleSelection(context, 3),
                ),
                _buildTestButton(
                  context,
                  label: 'Phase 4: Rental',
                  color: NavigateColors.segmentOutstation,
                  onTap: () => _navigateToVehicleSelection(context, 4),
                ),
                _buildTestButton(
                  context,
                  label: 'Phase 5: Specialized',
                  color: NavigateColors.segmentSpecialty,
                  onTap: () => _navigateToVehicleSelection(context, 5),
                ),
              ],
            ),
            const SizedBox(height: 24),

            // Booking Types Section
            _buildSection(
              context,
              title: 'Booking Types',
              children: [
                _buildBookingTypeCard(
                  context,
                  type: 'Passenger',
                  color: NavigateColors.customerPrimary,
                  icon: Icons.directions_car,
                  description: 'Regular ride',
                ),
                _buildBookingTypeCard(
                  context,
                  type: 'Cargo',
                  color: NavigateColors.driverAccent,
                  icon: Icons.local_shipping,
                  description: 'Delivery only',
                ),
                _buildBookingTypeCard(
                  context,
                  type: 'Passenger+Cargo',
                  color: NavigateColors.segmentPremium,
                  icon: Icons.airport_shuttle,
                  description: 'Travel with cargo',
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSection(
    BuildContext context, {
    required String title,
    required List<Widget> children,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: const TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.bold,
            color: NavigateColors.customerTextPrimary,
          ),
        ),
        const SizedBox(height: 12),
        ...children,
      ],
    );
  }

  Widget _buildTestButton(
    BuildContext context, {
    required String label,
    required Color color,
    required VoidCallback onTap,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: ElevatedButton(
        onPressed: onTap,
        style: ElevatedButton.styleFrom(
          backgroundColor: color,
          foregroundColor: Colors.white,
          padding: const EdgeInsets.symmetric(vertical: 12),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(8),
          ),
        ),
        child: Text(label),
      ),
    );
  }

  Widget _buildBookingTypeCard(
    BuildContext context, {
    required String type,
    required Color color,
    required IconData icon,
    required String description,
  }) {
    return Card(
      margin: const EdgeInsets.only(bottom: 8),
      child: ListTile(
        leading: Container(
          padding: const EdgeInsets.all(8),
          decoration: BoxDecoration(
            color: color.withOpacity(0.1),
            borderRadius: BorderRadius.circular(8),
          ),
          child: Icon(icon, color: color),
        ),
        title: Text(type, style: TextStyle(color: NavigateColors.customerTextPrimary, fontWeight: FontWeight.bold)),
        subtitle: Text(description, style: const TextStyle(color: NavigateColors.customerTextSecondary)),
        trailing: Icon(Icons.chevron_right, color: color),
      ),
    );
  }

  void _navigateToVehicleSelection(BuildContext context, int phase) {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => MockVehicleSelectionScreen(phase: phase),
      ),
    );
  }
}

/// Mock vehicle selection screen for testing
/// Uses the same theme as production app
class MockVehicleSelectionScreen extends StatelessWidget {
  final int phase;

  const MockVehicleSelectionScreen({super.key, required this.phase});

  @override
  Widget build(BuildContext context) {
    final vehicles = _getVehiclesForPhase(phase);
    final phaseNames = {
      1: 'Basic',
      2: 'Premium',
      3: 'Cargo',
      4: 'Rental',
      5: 'Specialized',
    };

    return Scaffold(
      appBar: AppBar(
        title: Text('Phase $phase: ${phaseNames[phase]}'),
      ),
      body: ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: vehicles.length,
        itemBuilder: (context, index) {
          final vehicle = vehicles[index];
          return Card(
            margin: const EdgeInsets.only(bottom: 12),
            child: ListTile(
              leading: Icon(
                vehicle['icon'] as IconData, 
                size: 32,
                color: NavigateColors.customerPrimary,
              ),
              title: Text(
                vehicle['name'] as String,
                style: const TextStyle(
                  color: NavigateColors.customerTextPrimary,
                  fontWeight: FontWeight.w600,
                ),
              ),
              subtitle: Text(
                '₹${vehicle['baseFare']} base',
                style: const TextStyle(color: NavigateColors.customerTextSecondary),
              ),
              trailing: ElevatedButton(
                onPressed: () {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(
                      content: Text('Selected: ${vehicle['name']}'),
                      backgroundColor: NavigateColors.customerPrimary,
                    ),
                  );
                },
                child: const Text('Select'),
              ),
            ),
          );
        },
      ),
    );
  }

  List<Map<String, dynamic>> _getVehiclesForPhase(int phase) {
    switch (phase) {
      case 1:
        return [
          {'id': 'bike_standard', 'name': 'Bike', 'baseFare': 25, 'icon': Icons.two_wheeler},
          {'id': 'auto_standard', 'name': 'Auto', 'baseFare': 35, 'icon': Icons.electric_rickshaw},
          {'id': 'sedan_standard', 'name': 'Sedan', 'baseFare': 80, 'icon': Icons.directions_car},
        ];
      case 2:
        return [
          {'id': 'suv_premium', 'name': 'SUV Premium', 'baseFare': 150, 'icon': Icons.directions_car},
          {'id': 'van_12_seater', 'name': 'Van 12-Seater', 'baseFare': 200, 'icon': Icons.airport_shuttle},
          {'id': 'bus_32_seater', 'name': 'Bus 32-Seater', 'baseFare': 500, 'icon': Icons.directions_bus},
        ];
      case 3:
        return [
          {'id': 'cargo_light', 'name': 'Light Cargo', 'baseFare': 100, 'icon': Icons.local_shipping},
          {'id': 'cargo_medium', 'name': 'Medium Cargo', 'baseFare': 200, 'icon': Icons.local_shipping},
          {'id': 'cargo_heavy', 'name': 'Heavy Cargo', 'baseFare': 400, 'icon': Icons.local_shipping},
        ];
      case 4:
        return [
          {'id': 'rental_hourly', 'name': 'Hourly Rental', 'baseFare': 150, 'icon': Icons.access_time},
          {'id': 'rental_self_drive', 'name': 'Self-Drive', 'baseFare': 500, 'icon': Icons.car_rental},
          {'id': 'rental_outstation', 'name': 'Outstation', 'baseFare': 2000, 'icon': Icons.flight_takeoff},
        ];
      case 5:
        return [
          {'id': 'jcb_standard', 'name': 'JCB', 'baseFare': 1500, 'icon': Icons.construction},
          {'id': 'crane_mobile', 'name': 'Mobile Crane', 'baseFare': 3000, 'icon': Icons.precision_manufacturing},
          {'id': 'ambulance_basic', 'name': 'Ambulance', 'baseFare': 500, 'icon': Icons.local_hospital},
        ];
      default:
        return [];
    }
  }
}

/// Mock active bookings screen for testing
/// Uses the same theme as production app
class MockActiveBookingsScreen extends StatelessWidget {
  const MockActiveBookingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('My Bookings'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            // Summary row
            Row(
              children: [
                _buildSummaryCard('Passenger', 1, 2, NavigateColors.customerPrimary),
                const SizedBox(width: 8),
                _buildSummaryCard('Cargo', 0, 1, NavigateColors.driverAccent),
                const SizedBox(width: 8),
                _buildSummaryCard('Combined', 0, 1, NavigateColors.segmentPremium),
              ],
            ),
            const SizedBox(height: 24),

            // Booking tiles
            _buildBookingTile(
              type: 'Passenger',
              color: NavigateColors.customerPrimary,
              icon: Icons.directions_car,
              hasBooking: true,
              status: 'Driver En Route',
            ),
            _buildBookingTile(
              type: 'Cargo',
              color: NavigateColors.driverAccent,
              icon: Icons.local_shipping,
              hasBooking: false,
              status: null,
            ),
            _buildBookingTile(
              type: 'Passenger+Cargo',
              color: NavigateColors.segmentPremium,
              icon: Icons.airport_shuttle,
              hasBooking: false,
              status: null,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSummaryCard(String label, int count, int max, Color color) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: color.withOpacity(0.1),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: color.withOpacity(0.3)),
        ),
        child: Column(
          children: [
            Text(
              '$count/$max',
              style: TextStyle(
                color: color,
                fontSize: 20,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              label,
              style: const TextStyle(
                color: NavigateColors.customerTextSecondary,
                fontSize: 11,
              ),
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildBookingTile({
    required String type,
    required Color color,
    required IconData icon,
    required bool hasBooking,
    required String? status,
  }) {
    return Card(
      margin: const EdgeInsets.only(bottom: 16),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: color.withOpacity(0.1),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Icon(icon, color: color, size: 24),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    type,
                    style: const TextStyle(
                      color: NavigateColors.customerTextPrimary,
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
                if (status != null)
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                    decoration: BoxDecoration(
                      color: NavigateColors.success.withOpacity(0.1),
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: Text(
                      status,
                      style: const TextStyle(color: NavigateColors.success, fontSize: 12),
                    ),
                  ),
              ],
            ),
            if (!hasBooking) ...[
              const SizedBox(height: 12),
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: () {},
                  style: ElevatedButton.styleFrom(
                    backgroundColor: color,
                    foregroundColor: Colors.white,
                  ),
                  child: const Text('Book Now'),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
