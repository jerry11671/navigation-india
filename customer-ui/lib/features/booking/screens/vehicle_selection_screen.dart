import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

class VehicleSelectionScreen extends ConsumerWidget {
  const VehicleSelectionScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back, color: Color(0xFF1F2937)),
          onPressed: () => Navigator.pop(context),
        ),
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: const Color(0xFFF3F4F6),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Text(
                      'Pickup from',
                      style: TextStyle(
                        fontSize: 11,
                        color: Color(0xFF6B7280),
                      ),
                    ),
                    const Spacer(),
                    Container(
                      width: 60,
                      height: 40,
                      decoration: BoxDecoration(
                        color: const Color(0xFFE5E7EB),
                        borderRadius: BorderRadius.circular(4),
                      ),
                      child: const Icon(
                        Icons.map,
                        size: 20,
                        color: Color(0xFF9CA3AF),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 4),
                const Text(
                  '123, Sample Address, 12354',
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w500,
                    color: Color(0xFF1F2937),
                  ),
                ),
                const SizedBox(height: 12),
                const Text(
                  'Drop-to',
                  style: TextStyle(
                    fontSize: 11,
                    color: Color(0xFF6B7280),
                  ),
                ),
                const SizedBox(height: 4),
                const Text(
                  '123, Sample Address, 12354',
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w500,
                    color: Color(0xFF1F2937),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 24),
          const Text(
            'Make you Perfect Ride.',
            style: TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.w700,
              color: Color(0xFF1F2937),
            ),
          ),
          const SizedBox(height: 8),
          const Text(
            'Choose your type, When to Travel, Where to Travel and has more',
            style: TextStyle(
              fontSize: 13,
              color: Color(0xFF6B7280),
              height: 1.4,
            ),
          ),
          const SizedBox(height: 24),
          _buildVehicleCard(
            context,
            icon: '🚗',
            title: 'EV Cars',
            seats: '4-6 Seats',
            onTap: () => context.push('/booking/ride-search'),
          ),
          const SizedBox(height: 12),
          _buildVehicleCard(
            context,
            icon: '🚙',
            title: 'Non-EV Car',
            seats: '4-6 Seats',
            onTap: () => context.push('/booking/ride-search'),
          ),
          const SizedBox(height: 12),
          _buildVehicleCard(
            context,
            icon: '🏍️',
            title: 'Bike',
            seats: '1-2 Seats',
            onTap: () => context.push('/booking/ride-search'),
          ),
          const SizedBox(height: 12),
          _buildVehicleCard(
            context,
            icon: '🛵',
            title: 'EV Bike',
            seats: '1-2 Seats',
            onTap: () => context.push('/booking/ride-search'),
          ),
          const SizedBox(height: 12),
          _buildVehicleCard(
            context,
            icon: '🛺',
            title: 'Passenger Auto',
            seats: '3-5 Seats',
            onTap: () => context.push('/booking/ride-search'),
          ),
          const SizedBox(height: 12),
          _buildVehicleCard(
            context,
            icon: '🚐',
            title: 'Mini Van',
            seats: '6-7 Seats',
            onTap: () => context.push('/booking/ride-search'),
          ),
          const SizedBox(height: 12),
          _buildVehicleCard(
            context,
            icon: '🚌',
            title: 'Full-size Van',
            seats: '12 Seats',
            onTap: () => context.push('/booking/ride-search'),
          ),
          const SizedBox(height: 12),
          _buildVehicleCard(
            context,
            icon: '🚌',
            title: 'Bus',
            seats: '18-30 Seats',
            onTap: () => context.push('/booking/ride-search'),
          ),
        ],
      ),
    );
  }

  Widget _buildVehicleCard(
    BuildContext context, {
    required String icon,
    required String title,
    required String seats,
    required VoidCallback onTap,
  }) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(8),
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: Colors.white,
          border: Border.all(color: const Color(0xFFE5E7EB)),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Row(
          children: [
            Text(
              icon,
              style: const TextStyle(fontSize: 32),
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: const TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: Color(0xFF1F2937),
                    ),
                  ),
                  const SizedBox(height: 2),
                  Row(
                    children: [
                      const Icon(
                        Icons.person,
                        size: 14,
                        color: Color(0xFF6B7280),
                      ),
                      const SizedBox(width: 4),
                      Text(
                        seats,
                        style: const TextStyle(
                          fontSize: 13,
                          color: Color(0xFF6B7280),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const Icon(
              Icons.chevron_right,
              size: 24,
              color: Color(0xFF9CA3AF),
            ),
          ],
        ),
      ),
    );
  }
}
