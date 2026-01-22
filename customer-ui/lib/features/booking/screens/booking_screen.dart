import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

import '../providers/booking_provider.dart';

class BookingScreen extends ConsumerStatefulWidget {
  const BookingScreen({super.key});

  @override
  ConsumerState<BookingScreen> createState() => _BookingScreenState();
}

class _BookingScreenState extends ConsumerState<BookingScreen> {
  final _pickupController = TextEditingController();
  final _dropController = TextEditingController();
  bool _isSearchingDrivers = false;
  String? _selectedVehicleType;
  String? _selectedVehicleId;

  final List<Map<String, dynamic>> _vehicleTypes = [
    {'id': 'VT001', 'type': 'MINI', 'name': 'Mini', 'icon': Icons.directions_car, 'basePrice': 50},
    {'id': 'VT002', 'type': 'SEDAN', 'name': 'Sedan', 'icon': Icons.local_taxi, 'basePrice': 80},
    {'id': 'VT003', 'type': 'SUV', 'name': 'SUV', 'icon': Icons.airport_shuttle, 'basePrice': 120},
    {'id': 'VT004', 'type': 'PREMIUM', 'name': 'Premium', 'icon': Icons.star, 'basePrice': 200},
  ];

  @override
  void dispose() {
    _pickupController.dispose();
    _dropController.dispose();
    super.dispose();
  }

  Future<void> _searchRide() async {
    if (_pickupController.text.isEmpty || _dropController.text.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please enter pickup and drop locations')),
      );
      return;
    }

    if (_selectedVehicleType == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please select a vehicle type')),
      );
      return;
    }

    setState(() => _isSearchingDrivers = true);

    print('🚗 Searching for drivers...');
    print('   Pickup: ${_pickupController.text}');
    print('   Drop: ${_dropController.text}');
    print('   Vehicle: $_selectedVehicleType');

    try {
      final rideId = await ref.read(bookingProvider.notifier).createRide(
        pickup: _pickupController.text,
        drop: _dropController.text,
        vehicleType: _selectedVehicleType!,
        vehicleTypeId: _selectedVehicleId ?? 'VT002',
      );

      print('✅ Ride created: $rideId');

      if (mounted) {
        context.push('/ride-tracking', extra: rideId);
      }
    } catch (e) {
      print('❌ Ride creation failed: $e');
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to create ride: $e')),
        );
      }
    } finally {
      if (mounted) {
        setState(() => _isSearchingDrivers = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Book a Ride'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () => context.pop(),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            GlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Where to?',
                    style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                  ),
                  const SizedBox(height: 24),
                  _buildLocationInput(
                    controller: _pickupController,
                    hint: 'Pickup location',
                    icon: Icons.my_location,
                    iconColor: Colors.green,
                  ),
                  const SizedBox(height: 16),
                  _buildLocationInput(
                    controller: _dropController,
                    hint: 'Drop location',
                    icon: Icons.location_on,
                    iconColor: Colors.red,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),
            Text(
              'Select Vehicle Type',
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                    fontWeight: FontWeight.bold,
                  ),
            ),
            const SizedBox(height: 16),
            ..._vehicleTypes.map((vehicle) => _buildVehicleOption(vehicle)),
            const SizedBox(height: 24),
            PrimaryButton(
              label: _isSearchingDrivers ? 'Searching drivers...' : 'Book Now',
              onPressed: _isSearchingDrivers ? null : _searchRide,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildLocationInput({
    required TextEditingController controller,
    required String hint,
    required IconData icon,
    required Color iconColor,
  }) {
    return Container(
      decoration: BoxDecoration(
        color: Colors.white.withOpacity(0.05),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.grey.withOpacity(0.3)),
      ),
      child: Row(
        children: [
          Padding(
            padding: const EdgeInsets.all(12),
            child: Icon(icon, color: iconColor),
          ),
          Expanded(
            child: TextField(
              controller: controller,
              decoration: InputDecoration(
                hintText: hint,
                border: InputBorder.none,
                contentPadding: const EdgeInsets.symmetric(vertical: 16),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildVehicleOption(Map<String, dynamic> vehicle) {
    final isSelected = _selectedVehicleType == vehicle['type'];

    return GestureDetector(
      onTap: () => setState(() {
        _selectedVehicleType = vehicle['type'];
        _selectedVehicleId = vehicle['id'];
      }),
      child: Container(
        margin: const EdgeInsets.only(bottom: 12),
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: isSelected
              ? Theme.of(context).primaryColor.withOpacity(0.2)
              : Colors.white.withOpacity(0.05),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: isSelected
                ? Theme.of(context).primaryColor
                : Colors.grey.withOpacity(0.3),
            width: isSelected ? 2 : 1,
          ),
        ),
        child: Row(
          children: [
            Icon(
              vehicle['icon'] as IconData,
              size: 40,
              color: isSelected ? Theme.of(context).primaryColor : Colors.grey,
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    vehicle['name'] as String,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                  ),
                  Text(
                    '4 seats • AC',
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                          color: Colors.grey,
                        ),
                  ),
                ],
              ),
            ),
            Text(
              '₹${vehicle['basePrice']}+',
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.bold,
                    color: isSelected ? Theme.of(context).primaryColor : null,
                  ),
            ),
          ],
        ),
      ),
    );
  }
}
