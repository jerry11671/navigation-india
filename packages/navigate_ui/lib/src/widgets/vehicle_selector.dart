import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';

/// Vehicle type for selection
class VehicleType {
  const VehicleType({
    required this.id,
    required this.name,
    required this.plateNumber,
    this.icon,
  });

  final String id;
  final String name;
  final String plateNumber;
  final IconData? icon;
}

/// Vehicle selector card matching the design mockups
class VehicleSelectorCard extends StatelessWidget {
  const VehicleSelectorCard({
    super.key,
    required this.vehicles,
    required this.selectedId,
    required this.onSelect,
    this.onConfirm,
  });

  final List<VehicleType> vehicles;
  final String? selectedId;
  final ValueChanged<String> onSelect;
  final VoidCallback? onConfirm;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.1),
            blurRadius: 10,
            offset: const Offset(0, -4),
          ),
        ],
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceEvenly,
            children: vehicles.map((vehicle) {
              final isSelected = vehicle.id == selectedId;
              return GestureDetector(
                onTap: () => onSelect(vehicle.id),
                child: _VehicleOption(
                  vehicle: vehicle,
                  isSelected: isSelected,
                ),
              );
            }).toList(),
          ),
          const SizedBox(height: 16),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton(
              onPressed: selectedId != null ? onConfirm : null,
              style: ElevatedButton.styleFrom(
                backgroundColor: NavigateColors.primaryBlue,
                foregroundColor: Colors.white,
                disabledBackgroundColor: NavigateColors.primaryBlue.withOpacity(0.5),
                padding: const EdgeInsets.symmetric(vertical: 14),
              ),
              child: const Text('Select Vehicle'),
            ),
          ),
        ],
      ),
    );
  }
}

class _VehicleOption extends StatelessWidget {
  const _VehicleOption({
    required this.vehicle,
    required this.isSelected,
  });

  final VehicleType vehicle;
  final bool isSelected;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: isSelected ? NavigateColors.primaryBlueBg : Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: isSelected ? NavigateColors.primaryBlue : const Color(0xFFE5E7EB),
          width: isSelected ? 2 : 1,
        ),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(
            vehicle.icon ?? Icons.directions_car,
            size: 32,
            color: isSelected ? NavigateColors.primaryBlue : NavigateColors.driverTextSecondary,
          ),
          const SizedBox(height: 8),
          Text(
            vehicle.name,
            style: TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w600,
              color: isSelected ? NavigateColors.primaryBlue : NavigateColors.driverTextPrimary,
            ),
          ),
          Text(
            vehicle.plateNumber,
            style: TextStyle(
              fontSize: 11,
              color: NavigateColors.driverTextSecondary,
            ),
          ),
        ],
      ),
    );
  }
}
