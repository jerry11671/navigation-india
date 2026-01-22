import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';

/// Status badge for ride cards (Counter Offer, Reserved, etc.)
class RideStatusBadge extends StatelessWidget {
  const RideStatusBadge({
    super.key,
    required this.label,
    this.color,
    this.backgroundColor,
  });

  final String label;
  final Color? color;
  final Color? backgroundColor;

  factory RideStatusBadge.counterOffer() => const RideStatusBadge(
        label: 'Counter Offer',
        color: Colors.white,
        backgroundColor: NavigateColors.driverAccent,
      );

  factory RideStatusBadge.reserved() => const RideStatusBadge(
        label: 'Reserved',
        color: Colors.white,
        backgroundColor: NavigateColors.driverSecondary,
      );

  factory RideStatusBadge.scheduled() => const RideStatusBadge(
        label: 'Scheduled',
        color: NavigateColors.primaryBlue,
        backgroundColor: NavigateColors.primaryBlueBg,
      );

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: backgroundColor ?? NavigateColors.primaryBlueBg,
        borderRadius: BorderRadius.circular(4),
      ),
      child: Text(
        label,
        style: TextStyle(
          color: color ?? NavigateColors.primaryBlue,
          fontSize: 11,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }
}

/// Ride info row showing fare, distance, passengers, stops, time
class RideInfoRow extends StatelessWidget {
  const RideInfoRow({
    super.key,
    required this.fare,
    required this.distance,
    required this.passengers,
    required this.stops,
    required this.time,
  });

  final String fare;
  final String distance;
  final int passengers;
  final int stops;
  final String time;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: NavigateColors.primaryBlueBg,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          _InfoItem(
            icon: Icons.currency_rupee,
            value: fare,
            label: 'KM Based',
          ),
          _InfoItem(
            icon: Icons.straighten,
            value: distance,
            label: '(KM Approx)',
          ),
          _InfoItem(
            icon: Icons.person,
            value: passengers.toString(),
            label: 'Passengers',
          ),
          _InfoItem(
            icon: Icons.location_on,
            value: stops.toString(),
            label: 'Stops',
          ),
          _InfoItem(
            icon: Icons.access_time,
            value: time,
            label: '',
            isTime: true,
          ),
        ],
      ),
    );
  }
}

class _InfoItem extends StatelessWidget {
  const _InfoItem({
    required this.icon,
    required this.value,
    required this.label,
    this.isTime = false,
  });

  final IconData icon;
  final String value;
  final String label;
  final bool isTime;

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (!isTime)
              Icon(
                icon,
                size: 14,
                color: NavigateColors.primaryBlue,
              ),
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

/// Location display with pickup and drop icons
class LocationDisplay extends StatelessWidget {
  const LocationDisplay({
    super.key,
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
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _LocationRow(
          icon: Icons.circle,
          iconColor: NavigateColors.primaryBlue,
          location: pickupLocation,
          address: pickupAddress,
          label: 'Pickup Location',
        ),
        Padding(
          padding: const EdgeInsets.only(left: 7),
          child: Container(
            width: 2,
            height: 20,
            color: NavigateColors.driverTextSecondary.withOpacity(0.3),
          ),
        ),
        _LocationRow(
          icon: Icons.location_on,
          iconColor: NavigateColors.danger,
          location: dropLocation,
          address: dropAddress,
          label: 'Drop Location',
        ),
      ],
    );
  }
}

class _LocationRow extends StatelessWidget {
  const _LocationRow({
    required this.icon,
    required this.iconColor,
    required this.location,
    required this.address,
    required this.label,
  });

  final IconData icon;
  final Color iconColor;
  final String location;
  final String address;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 16, color: iconColor),
        const SizedBox(width: 8),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                style: TextStyle(
                  color: NavigateColors.driverTextSecondary,
                  fontSize: 11,
                ),
              ),
              Text(
                location,
                style: const TextStyle(
                  color: NavigateColors.driverTextPrimary,
                  fontSize: 14,
                  fontWeight: FontWeight.w500,
                ),
              ),
              Text(
                address,
                style: TextStyle(
                  color: NavigateColors.driverTextSecondary,
                  fontSize: 12,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

/// Complete ride request card matching the design mockups
class RideRequestCard extends StatelessWidget {
  const RideRequestCard({
    super.key,
    required this.pickupLocation,
    required this.pickupAddress,
    required this.dropLocation,
    required this.dropAddress,
    required this.fare,
    required this.distance,
    required this.passengers,
    required this.stops,
    required this.time,
    this.status,
    this.onAccept,
    this.onReject,
    this.onTap,
    this.showActions = true,
  });

  final String pickupLocation;
  final String pickupAddress;
  final String dropLocation;
  final String dropAddress;
  final String fare;
  final String distance;
  final int passengers;
  final int stops;
  final String time;
  final RideStatusBadge? status;
  final VoidCallback? onAccept;
  final VoidCallback? onReject;
  final VoidCallback? onTap;
  final bool showActions;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        margin: const EdgeInsets.symmetric(vertical: 6),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: const Color(0xFFE5E7EB)),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (status != null)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.end,
                  children: [status!],
                ),
              ),
            LocationDisplay(
              pickupLocation: pickupLocation,
              pickupAddress: pickupAddress,
              dropLocation: dropLocation,
              dropAddress: dropAddress,
            ),
            const SizedBox(height: 12),
            RideInfoRow(
              fare: fare,
              distance: distance,
              passengers: passengers,
              stops: stops,
              time: time,
            ),
            if (showActions && (onAccept != null || onReject != null)) ...[
              const SizedBox(height: 12),
              Row(
                children: [
                  if (onAccept != null)
                    Expanded(
                      child: ElevatedButton(
                        onPressed: onAccept,
                        style: ElevatedButton.styleFrom(
                          backgroundColor: NavigateColors.driverSecondary,
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(vertical: 12),
                        ),
                        child: const Text('Accept'),
                      ),
                    ),
                  if (onAccept != null && onReject != null)
                    const SizedBox(width: 12),
                  if (onReject != null)
                    Expanded(
                      child: OutlinedButton(
                        onPressed: onReject,
                        style: OutlinedButton.styleFrom(
                          foregroundColor: NavigateColors.danger,
                          side: const BorderSide(color: NavigateColors.danger),
                          padding: const EdgeInsets.symmetric(vertical: 12),
                        ),
                        child: const Text('Reject'),
                      ),
                    ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}

/// Compact ride request card for map overlay (matching the design)
class CompactRideRequestCard extends StatelessWidget {
  const CompactRideRequestCard({
    super.key,
    required this.fare,
    required this.eta,
    required this.pickupLocation,
    required this.pickupAddress,
    required this.dropLocation,
    required this.dropAddress,
    this.isCargo = false,
    this.onAccept,
    this.onReject,
  });

  final String fare;
  final String eta;
  final String pickupLocation;
  final String pickupAddress;
  final String dropLocation;
  final String dropAddress;
  final bool isCargo;
  final VoidCallback? onAccept;
  final VoidCallback? onReject;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.1),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // Header with fare and ETA
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            decoration: BoxDecoration(
              color: isCargo ? NavigateColors.driverSecondary : NavigateColors.primaryBlueBg,
              borderRadius: const BorderRadius.vertical(top: Radius.circular(12)),
            ),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Row(
                  children: [
                    Text(
                      'Fare: ',
                      style: TextStyle(
                        color: isCargo ? Colors.white : NavigateColors.driverTextSecondary,
                        fontSize: 12,
                      ),
                    ),
                    Text(
                      fare,
                      style: TextStyle(
                        color: isCargo ? Colors.white : NavigateColors.primaryBlue,
                        fontSize: 14,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ],
                ),
                Row(
                  children: [
                    Text(
                      'Pickup ETA: ',
                      style: TextStyle(
                        color: isCargo ? Colors.white : NavigateColors.driverTextSecondary,
                        fontSize: 12,
                      ),
                    ),
                    Text(
                      eta,
                      style: TextStyle(
                        color: isCargo ? Colors.white : NavigateColors.primaryBlue,
                        fontSize: 14,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ],
                ),
                if (isCargo)
                  const Icon(Icons.local_shipping, color: Colors.white, size: 20),
              ],
            ),
          ),
          if (isCargo)
            Container(
              width: double.infinity,
              padding: const EdgeInsets.symmetric(vertical: 4),
              color: NavigateColors.driverSecondary.withOpacity(0.8),
              child: const Text(
                'Cargo Without Passengers',
                textAlign: TextAlign.center,
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 11,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ),
          // Location info
          Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _CompactLocationRow(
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
                    height: 16,
                    color: NavigateColors.driverTextSecondary.withOpacity(0.3),
                  ),
                ),
                _CompactLocationRow(
                  icon: Icons.location_on,
                  iconColor: NavigateColors.danger,
                  label: 'Drop Location',
                  location: dropLocation,
                  address: dropAddress,
                ),
              ],
            ),
          ),
          // Action buttons
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 0, 12, 12),
            child: Row(
              children: [
                Expanded(
                  child: SizedBox(
                    height: 36,
                    child: ElevatedButton(
                      onPressed: onAccept,
                      style: ElevatedButton.styleFrom(
                        backgroundColor: NavigateColors.driverSecondary,
                        foregroundColor: Colors.white,
                        padding: EdgeInsets.zero,
                        textStyle: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                      ),
                      child: const Text('Accept'),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: SizedBox(
                    height: 36,
                    child: OutlinedButton(
                      onPressed: onReject,
                      style: OutlinedButton.styleFrom(
                        foregroundColor: NavigateColors.danger,
                        side: const BorderSide(color: NavigateColors.danger),
                        padding: EdgeInsets.zero,
                        textStyle: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                      ),
                      child: const Text('Reject'),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _CompactLocationRow extends StatelessWidget {
  const _CompactLocationRow({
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
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
            ],
          ),
        ),
      ],
    );
  }
}
