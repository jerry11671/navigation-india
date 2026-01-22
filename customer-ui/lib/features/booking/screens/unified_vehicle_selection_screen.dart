import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

import '../controllers/unified_booking_controller.dart';
import '../models/vehicle_model.dart';
import '../widgets/vehicle_card.dart';
import '../widgets/phase_tab_bar.dart';

/// Unified Vehicle Selection Screen
/// Shows all vehicle types (Phase 1-5) with filtering and search
class UnifiedVehicleSelectionScreen extends ConsumerStatefulWidget {
  final double? pickupLat;
  final double? pickupLng;
  final double? dropLat;
  final double? dropLng;

  const UnifiedVehicleSelectionScreen({
    super.key,
    this.pickupLat,
    this.pickupLng,
    this.dropLat,
    this.dropLng,
  });

  @override
  ConsumerState<UnifiedVehicleSelectionScreen> createState() =>
      _UnifiedVehicleSelectionScreenState();
}

class _UnifiedVehicleSelectionScreenState
    extends ConsumerState<UnifiedVehicleSelectionScreen>
    with SingleTickerProviderStateMixin {
  late TabController _tabController;
  int _selectedPhase = 0; // 0 = All, 1-5 = specific phase
  String? _selectedVehicleId;

  final List<PhaseInfo> _phases = [
    PhaseInfo(id: 0, name: 'All', icon: Icons.apps, color: NavigateColors.customerPrimary),
    PhaseInfo(id: 1, name: 'Rides', icon: Icons.directions_car, color: NavigateColors.segmentStandard),
    PhaseInfo(id: 2, name: 'Premium', icon: Icons.star, color: NavigateColors.segmentPremium),
    PhaseInfo(id: 3, name: 'Cargo', icon: Icons.local_shipping, color: NavigateColors.segmentLcv),
    PhaseInfo(id: 4, name: 'Rentals', icon: Icons.access_time, color: NavigateColors.segmentOutstation),
    PhaseInfo(id: 5, name: 'Special', icon: Icons.emergency, color: NavigateColors.segmentSpecialty),
  ];

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: _phases.length, vsync: this);
    _tabController.addListener(() {
      setState(() {
        _selectedPhase = _tabController.index;
      });
    });
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final vehiclesAsync = ref.watch(vehiclesProvider);
    final fareEstimate = ref.watch(fareEstimateProvider);

    return Scaffold(
      backgroundColor: NavigateColors.customerBackground,
      appBar: AppBar(
        title: const Text('Select Vehicle'),
        backgroundColor: NavigateColors.customerPrimary,
        foregroundColor: Colors.white,
        elevation: 0,
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(60),
          child: _buildPhaseTabBar(),
        ),
      ),
      body: Column(
        children: [
          // Route summary
          _buildRouteSummary(),
          
          // Vehicle list
          Expanded(
            child: vehiclesAsync.when(
              data: (vehicles) => _buildVehicleList(vehicles),
              loading: () => const Center(child: CircularProgressIndicator()),
              error: (e, _) => Center(child: Text('Error: $e')),
            ),
          ),
          
          // Bottom action bar
          if (_selectedVehicleId != null) _buildBottomBar(fareEstimate),
        ],
      ),
    );
  }

  Widget _buildPhaseTabBar() {
    return Container(
      color: NavigateColors.customerPrimary,
      child: TabBar(
        controller: _tabController,
        isScrollable: true,
        indicatorColor: Colors.white,
        indicatorWeight: 3,
        labelColor: Colors.white,
        unselectedLabelColor: Colors.white70,
        tabs: _phases.map((phase) => Tab(
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(phase.icon, size: 18),
              const SizedBox(width: 6),
              Text(phase.name),
            ],
          ),
        )).toList(),
      ),
    );
  }

  Widget _buildRouteSummary() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 4,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Row(
        children: [
          Column(
            children: [
              Container(
                width: 12,
                height: 12,
                decoration: BoxDecoration(
                  color: NavigateColors.success,
                  shape: BoxShape.circle,
                  border: Border.all(color: Colors.white, width: 2),
                ),
              ),
              Container(
                width: 2,
                height: 24,
                color: NavigateColors.customerTextSecondary.withOpacity(0.3),
              ),
              Container(
                width: 12,
                height: 12,
                decoration: BoxDecoration(
                  color: NavigateColors.danger,
                  shape: BoxShape.circle,
                  border: Border.all(color: Colors.white, width: 2),
                ),
              ),
            ],
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Pickup Location',
                  style: TextStyle(
                    color: NavigateColors.customerTextSecondary,
                    fontSize: 12,
                  ),
                ),
                const Text(
                  'Current Location', // TODO: Geocode
                  style: TextStyle(fontWeight: FontWeight.w500),
                ),
                const SizedBox(height: 8),
                Text(
                  'Drop Location',
                  style: TextStyle(
                    color: NavigateColors.customerTextSecondary,
                    fontSize: 12,
                  ),
                ),
                const Text(
                  'Destination', // TODO: Geocode
                  style: TextStyle(fontWeight: FontWeight.w500),
                ),
              ],
            ),
          ),
          TextButton(
            onPressed: () => context.pop(),
            child: const Text('Edit'),
          ),
        ],
      ),
    );
  }

  Widget _buildVehicleList(List<VehicleModel> vehicles) {
    // Filter by phase
    final filtered = _selectedPhase == 0
        ? vehicles
        : vehicles.where((v) => v.phase == _selectedPhase).toList();

    if (filtered.isEmpty) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(
              Icons.search_off,
              size: 64,
              color: NavigateColors.customerTextSecondary.withOpacity(0.5),
            ),
            const SizedBox(height: 16),
            Text(
              'No vehicles available',
              style: TextStyle(
                color: NavigateColors.customerTextSecondary,
                fontSize: 16,
              ),
            ),
          ],
        ),
      );
    }

    // Group by category
    final grouped = _groupVehicles(filtered);

    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: grouped.length,
      itemBuilder: (context, index) {
        final category = grouped.keys.elementAt(index);
        final categoryVehicles = grouped[category]!;

        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (index > 0) const SizedBox(height: 16),
            _buildCategoryHeader(category),
            const SizedBox(height: 8),
            ...categoryVehicles.map((vehicle) => Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: VehicleCard(
                vehicle: vehicle,
                isSelected: _selectedVehicleId == vehicle.vehicleId,
                onTap: () => _selectVehicle(vehicle),
              ),
            )),
          ],
        );
      },
    );
  }

  Widget _buildCategoryHeader(String category) {
    final categoryInfo = _getCategoryInfo(category);
    
    return Row(
      children: [
        Container(
          padding: const EdgeInsets.all(6),
          decoration: BoxDecoration(
            color: categoryInfo.color.withOpacity(0.1),
            borderRadius: BorderRadius.circular(6),
          ),
          child: Icon(
            categoryInfo.icon,
            size: 16,
            color: categoryInfo.color,
          ),
        ),
        const SizedBox(width: 8),
        Text(
          category,
          style: TextStyle(
            fontWeight: FontWeight.bold,
            color: NavigateColors.customerTextPrimary,
            fontSize: 14,
          ),
        ),
      ],
    );
  }

  Map<String, List<VehicleModel>> _groupVehicles(List<VehicleModel> vehicles) {
    final Map<String, List<VehicleModel>> grouped = {};
    
    for (final vehicle in vehicles) {
      final category = _getCategory(vehicle);
      grouped.putIfAbsent(category, () => []);
      grouped[category]!.add(vehicle);
    }
    
    return grouped;
  }

  String _getCategory(VehicleModel vehicle) {
    switch (vehicle.phase) {
      case 1:
        return 'Basic Rides';
      case 2:
        return 'Premium & Group';
      case 3:
        return 'Cargo & Goods';
      case 4:
        return 'Rentals';
      case 5:
        if (vehicle.vehicleId.startsWith('P5-001') ||
            vehicle.vehicleId.startsWith('P5-002') ||
            vehicle.vehicleId.startsWith('P5-003')) {
          return 'Emergency';
        } else if (vehicle.vehicleId.startsWith('P5-008') ||
            vehicle.vehicleId.startsWith('P5-009') ||
            vehicle.vehicleId.startsWith('P5-010') ||
            vehicle.vehicleId.startsWith('P5-011')) {
          return 'Construction';
        }
        return 'Utility';
      default:
        return 'Other';
    }
  }

  CategoryInfo _getCategoryInfo(String category) {
    switch (category) {
      case 'Basic Rides':
        return CategoryInfo(Icons.directions_car, NavigateColors.segmentStandard);
      case 'Premium & Group':
        return CategoryInfo(Icons.star, NavigateColors.segmentPremium);
      case 'Cargo & Goods':
        return CategoryInfo(Icons.local_shipping, NavigateColors.segmentLcv);
      case 'Rentals':
        return CategoryInfo(Icons.access_time, NavigateColors.segmentOutstation);
      case 'Emergency':
        return CategoryInfo(Icons.emergency, NavigateColors.danger);
      case 'Construction':
        return CategoryInfo(Icons.construction, NavigateColors.segmentHcv);
      case 'Utility':
        return CategoryInfo(Icons.build, NavigateColors.segmentSpecialty);
      default:
        return CategoryInfo(Icons.category, NavigateColors.customerPrimary);
    }
  }

  void _selectVehicle(VehicleModel vehicle) {
    setState(() {
      _selectedVehicleId = vehicle.vehicleId;
    });

    // Fetch fare estimate
    ref.read(fareEstimateProvider.notifier).estimate(
      vehicleId: vehicle.vehicleId,
      pickupLat: widget.pickupLat ?? 0,
      pickupLng: widget.pickupLng ?? 0,
      dropLat: widget.dropLat,
      dropLng: widget.dropLng,
    );
  }

  Widget _buildBottomBar(AsyncValue<FareEstimate?> fareEstimate) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.1),
            blurRadius: 8,
            offset: const Offset(0, -2),
          ),
        ],
      ),
      child: SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            // Fare breakdown
            fareEstimate.when(
              data: (estimate) => estimate != null
                  ? _buildFareBreakdown(estimate)
                  : const SizedBox.shrink(),
              loading: () => const LinearProgressIndicator(),
              error: (_, __) => const SizedBox.shrink(),
            ),
            const SizedBox(height: 12),
            // Book button
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: () => _proceedToBooking(),
                style: ElevatedButton.styleFrom(
                  backgroundColor: NavigateColors.customerPrimary,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                child: const Text(
                  'Continue',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildFareBreakdown(FareEstimate estimate) {
    return Column(
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              'Estimated Fare',
              style: TextStyle(
                color: NavigateColors.customerTextSecondary,
                fontSize: 14,
              ),
            ),
            Text(
              '₹${estimate.total.toStringAsFixed(0)}',
              style: const TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
              ),
            ),
          ],
        ),
        if (estimate.auctionMin != null && estimate.auctionMax != null)
          Padding(
            padding: const EdgeInsets.only(top: 4),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                  decoration: BoxDecoration(
                    color: NavigateColors.info.withOpacity(0.1),
                    borderRadius: BorderRadius.circular(4),
                  ),
                  child: Text(
                    'Auction: ₹${estimate.auctionMin!.toStringAsFixed(0)} - ₹${estimate.auctionMax!.toStringAsFixed(0)}',
                    style: TextStyle(
                      color: NavigateColors.info,
                      fontSize: 12,
                    ),
                  ),
                ),
              ],
            ),
          ),
        if (estimate.ewayRequired)
          Padding(
            padding: const EdgeInsets.only(top: 8),
            child: Row(
              children: [
                Icon(Icons.warning_amber, size: 16, color: NavigateColors.warning),
                const SizedBox(width: 4),
                Text(
                  'E-way bill required for this cargo',
                  style: TextStyle(
                    color: NavigateColors.warning,
                    fontSize: 12,
                  ),
                ),
              ],
            ),
          ),
      ],
    );
  }

  void _proceedToBooking() {
    if (_selectedVehicleId == null) return;

    final vehicle = ref.read(vehiclesProvider).value?.firstWhere(
      (v) => v.vehicleId == _selectedVehicleId,
    );

    if (vehicle == null) return;

    // Navigate based on vehicle phase
    if (vehicle.phase == 3) {
      // Cargo - need recipient details
      context.push('/booking/cargo-details', extra: {
        'vehicleId': _selectedVehicleId,
        'pickupLat': widget.pickupLat,
        'pickupLng': widget.pickupLng,
        'dropLat': widget.dropLat,
        'dropLng': widget.dropLng,
      });
    } else if (vehicle.phase == 4 && vehicle.vehicleId.startsWith('P4-004')) {
      // Self-drive - need full KYC
      context.push('/booking/self-drive-kyc', extra: {
        'vehicleId': _selectedVehicleId,
      });
    } else {
      // Standard booking
      context.push('/booking/confirm', extra: {
        'vehicleId': _selectedVehicleId,
        'pickupLat': widget.pickupLat,
        'pickupLng': widget.pickupLng,
        'dropLat': widget.dropLat,
        'dropLng': widget.dropLng,
      });
    }
  }
}

class PhaseInfo {
  final int id;
  final String name;
  final IconData icon;
  final Color color;

  PhaseInfo({
    required this.id,
    required this.name,
    required this.icon,
    required this.color,
  });
}

class CategoryInfo {
  final IconData icon;
  final Color color;

  CategoryInfo(this.icon, this.color);
}
