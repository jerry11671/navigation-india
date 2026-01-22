import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';

/// Vehicle option for customer booking
class BookingVehicleOption {
  const BookingVehicleOption({
    required this.id,
    required this.name,
    required this.plateNumber,
    this.icon,
    this.estimatedFare,
    this.eta,
  });

  final String id;
  final String name;
  final String plateNumber;
  final IconData? icon;
  final double? estimatedFare;
  final String? eta;
}

/// Vehicle selector for customer booking (matching the design mockups)
class BookingVehicleSelector extends StatelessWidget {
  const BookingVehicleSelector({
    super.key,
    required this.vehicles,
    required this.selectedId,
    required this.onSelect,
    this.onConfirm,
  });

  final List<BookingVehicleOption> vehicles;
  final String? selectedId;
  final ValueChanged<String> onSelect;
  final VoidCallback? onConfirm;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: const BorderRadius.vertical(top: Radius.circular(20)),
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
          // Handle
          Center(
            child: Container(
              width: 40,
              height: 4,
              decoration: BoxDecoration(
                color: const Color(0xFFE5E7EB),
                borderRadius: BorderRadius.circular(2),
              ),
            ),
          ),
          const SizedBox(height: 16),
          // Vehicle options
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceEvenly,
            children: vehicles.map((vehicle) {
              final isSelected = vehicle.id == selectedId;
              return GestureDetector(
                onTap: () => onSelect(vehicle.id),
                child: _VehicleCard(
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

class _VehicleCard extends StatelessWidget {
  const _VehicleCard({
    required this.vehicle,
    required this.isSelected,
  });

  final BookingVehicleOption vehicle;
  final bool isSelected;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 100,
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

/// Ride summary card for customer booking confirmation
class RideSummaryCard extends StatelessWidget {
  const RideSummaryCard({
    super.key,
    required this.pickupLocation,
    required this.pickupAddress,
    required this.dropLocation,
    required this.dropAddress,
    required this.fare,
    required this.distance,
    required this.duration,
    required this.passengers,
    this.onShareLocation,
    this.onChat,
    this.onCall,
    this.driverName,
    this.driverRating,
  });

  final String pickupLocation;
  final String pickupAddress;
  final String dropLocation;
  final String dropAddress;
  final String fare;
  final String distance;
  final String duration;
  final int passengers;
  final VoidCallback? onShareLocation;
  final VoidCallback? onChat;
  final VoidCallback? onCall;
  final String? driverName;
  final double? driverRating;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.08),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Ride Details',
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w600,
              color: NavigateColors.driverTextPrimary,
            ),
          ),
          const SizedBox(height: 12),
          // Location info
          _LocationInfo(
            pickupLocation: pickupLocation,
            pickupAddress: pickupAddress,
            dropLocation: dropLocation,
            dropAddress: dropAddress,
          ),
          const SizedBox(height: 16),
          // Ride stats
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: NavigateColors.primaryBlueBg,
              borderRadius: BorderRadius.circular(8),
            ),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceAround,
              children: [
                _StatItem(icon: Icons.currency_rupee, value: fare, label: 'KM Based'),
                _StatItem(icon: Icons.straighten, value: distance, label: '(KM Approx)'),
                _StatItem(icon: Icons.person, value: passengers.toString(), label: 'Passengers'),
                _StatItem(icon: Icons.access_time, value: duration, label: ''),
              ],
            ),
          ),
          if (driverName != null) ...[
            const SizedBox(height: 16),
            // Driver info
            Row(
              children: [
                CircleAvatar(
                  radius: 20,
                  backgroundColor: NavigateColors.primaryBlueBg,
                  child: const Icon(Icons.person, color: NavigateColors.primaryBlue),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        driverName!,
                        style: const TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w600,
                          color: NavigateColors.driverTextPrimary,
                        ),
                      ),
                      if (driverRating != null)
                        Row(
                          children: [
                            const Icon(Icons.star, size: 14, color: NavigateColors.driverAccent),
                            const SizedBox(width: 2),
                            Text(
                              driverRating!.toStringAsFixed(1),
                              style: TextStyle(
                                fontSize: 12,
                                color: NavigateColors.driverTextSecondary,
                              ),
                            ),
                          ],
                        ),
                    ],
                  ),
                ),
              ],
            ),
          ],
          const SizedBox(height: 16),
          // Action buttons
          Row(
            children: [
              if (onShareLocation != null)
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: onShareLocation,
                    icon: const Icon(Icons.share_location, size: 18),
                    label: const Text('Share Live Location'),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: NavigateColors.primaryBlue,
                      side: const BorderSide(color: NavigateColors.primaryBlue),
                      padding: const EdgeInsets.symmetric(vertical: 10),
                    ),
                  ),
                ),
              if (onChat != null) ...[
                const SizedBox(width: 8),
                OutlinedButton.icon(
                  onPressed: onChat,
                  icon: const Icon(Icons.chat, size: 18),
                  label: const Text('Chat'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: NavigateColors.primaryBlue,
                    side: const BorderSide(color: NavigateColors.primaryBlue),
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                  ),
                ),
              ],
              if (onCall != null) ...[
                const SizedBox(width: 8),
                OutlinedButton.icon(
                  onPressed: onCall,
                  icon: const Icon(Icons.call, size: 18),
                  label: const Text('Call'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: NavigateColors.primaryBlue,
                    side: const BorderSide(color: NavigateColors.primaryBlue),
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                  ),
                ),
              ],
            ],
          ),
          const SizedBox(height: 12),
          // View less link
          Center(
            child: TextButton(
              onPressed: () {},
              child: const Text(
                'View less',
                style: TextStyle(
                  color: NavigateColors.primaryBlue,
                  fontSize: 13,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _LocationInfo extends StatelessWidget {
  const _LocationInfo({
    required this.pickupLocation,
    required this.pickupAddress,
    required this.dropLocation,
    required this.dropAddress,
  });

  final String pickupLocation;
  final String pickupAddress;
  final String dropLocation;
  final String dropAddress;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        _LocationRow(
          icon: Icons.circle,
          iconColor: NavigateColors.primaryBlue,
          label: 'Pickup Location',
          location: pickupLocation,
          address: pickupAddress,
        ),
        Padding(
          padding: const EdgeInsets.only(left: 5),
          child: Container(
            width: 2,
            height: 20,
            color: NavigateColors.driverTextSecondary.withOpacity(0.3),
          ),
        ),
        _LocationRow(
          icon: Icons.location_on,
          iconColor: NavigateColors.danger,
          label: 'Drop Location',
          location: dropLocation,
          address: dropAddress,
        ),
      ],
    );
  }
}

class _LocationRow extends StatelessWidget {
  const _LocationRow({
    required this.icon,
    required this.iconColor,
    required this.label,
    required this.location,
    required this.address,
  });

  final IconData icon;
  final Color iconColor;
  final String label;
  final String location;
  final String address;

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 12, color: iconColor),
        const SizedBox(width: 8),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                style: TextStyle(
                  color: NavigateColors.driverTextSecondary,
                  fontSize: 10,
                ),
              ),
              Text(
                location,
                style: const TextStyle(
                  color: NavigateColors.driverTextPrimary,
                  fontSize: 13,
                  fontWeight: FontWeight.w500,
                ),
              ),
              Text(
                address,
                style: TextStyle(
                  color: NavigateColors.driverTextSecondary,
                  fontSize: 11,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _StatItem extends StatelessWidget {
  const _StatItem({
    required this.icon,
    required this.value,
    required this.label,
  });

  final IconData icon;
  final String value;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 14, color: NavigateColors.primaryBlue),
            Text(
              value,
              style: const TextStyle(
                color: NavigateColors.primaryBlue,
                fontSize: 14,
                fontWeight: FontWeight.bold,
              ),
            ),
          ],
        ),
        if (label.isNotEmpty)
          Text(
            label,
            style: TextStyle(
              color: NavigateColors.driverTextSecondary,
              fontSize: 10,
            ),
          ),
      ],
    );
  }
}
