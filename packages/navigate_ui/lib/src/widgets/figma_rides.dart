import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';

class RideInfoBar extends StatelessWidget {
  final String fare;
  final String distance;
  final String passengers;
  final String stops;
  final String time;
  final String? fareType;

  const RideInfoBar({super.key, required this.fare, required this.distance, required this.passengers, required this.stops, required this.time, this.fareType});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(color: NavigateColors.primaryBlue, borderRadius: BorderRadius.circular(8)),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceAround,
        children: [
          _InfoItem(icon: Icons.currency_rupee, value: fare, label: fareType ?? 'Confirmed'),
          _InfoItem(icon: Icons.route, value: distance, label: '(KM Approx.)'),
          _InfoItem(icon: Icons.people, value: passengers, label: 'Passengers'),
          _InfoItem(icon: Icons.location_on, value: stops, label: 'Stops'),
          _InfoItem(icon: Icons.access_time, value: time, label: ''),
        ],
      ),
    );
  }
}

class _InfoItem extends StatelessWidget {
  final IconData icon;
  final String value;
  final String label;

  const _InfoItem({required this.icon, required this.value, required this.label});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Text(value, style: const TextStyle(color: Colors.white, fontSize: 14, fontWeight: FontWeight.w700)),
        if (label.isNotEmpty) Text(label, style: const TextStyle(color: Colors.white70, fontSize: 9)),
      ],
    );
  }
}

class RideCard extends StatelessWidget {
  final String driverName;
  final String rating;
  final String reviewCount;
  final String pickupLocation;
  final String dropLocation;
  final String fare;
  final String distance;
  final String passengers;
  final String stops;
  final String time;
  final String? avatarUrl;
  final VoidCallback? onTap;

  const RideCard({super.key, required this.driverName, required this.rating, required this.reviewCount, required this.pickupLocation, required this.dropLocation, required this.fare, required this.distance, required this.passengers, required this.stops, required this.time, this.avatarUrl, this.onTap});

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: NavigateColors.border)),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                CircleAvatar(radius: 20, backgroundImage: avatarUrl != null ? NetworkImage(avatarUrl!) : null, child: avatarUrl == null ? const Icon(Icons.person) : null),
                const SizedBox(width: 12),
                Expanded(child: Text(driverName, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: NavigateColors.textDark))),
                Row(
                  children: [
                    const Icon(Icons.star, size: 14, color: NavigateColors.warning),
                    const SizedBox(width: 4),
                    Text(rating, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: NavigateColors.textDark)),
                    Text(' ($reviewCount Reviews)', style: const TextStyle(fontSize: 10, color: NavigateColors.textGray)),
                  ],
                ),
              ],
            ),
            const SizedBox(height: 16),
            _LocationTimeline(pickupLocation: pickupLocation, dropLocation: dropLocation),
            const SizedBox(height: 12),
            RideInfoBar(fare: fare, distance: distance, passengers: passengers, stops: stops, time: time),
          ],
        ),
      ),
    );
  }
}

class _LocationTimeline extends StatelessWidget {
  final String pickupLocation;
  final String dropLocation;

  const _LocationTimeline({required this.pickupLocation, required this.dropLocation});

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Column(
          children: [
            Container(width: 10, height: 10, decoration: BoxDecoration(color: NavigateColors.success, shape: BoxShape.circle, border: Border.all(color: NavigateColors.success, width: 2))),
            Container(width: 1, height: 30, color: NavigateColors.border),
            Container(width: 10, height: 10, decoration: BoxDecoration(color: NavigateColors.danger, shape: BoxShape.circle, border: Border.all(color: NavigateColors.danger, width: 2))),
          ],
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Pickup Location', style: TextStyle(fontSize: 10, color: NavigateColors.textLightGray)),
              Text(pickupLocation, style: const TextStyle(fontSize: 13, color: NavigateColors.textDark)),
              const SizedBox(height: 8),
              const Text('Drop Location', style: TextStyle(fontSize: 10, color: NavigateColors.textLightGray)),
              Text(dropLocation, style: const TextStyle(fontSize: 13, color: NavigateColors.textDark)),
            ],
          ),
        ),
      ],
    );
  }
}
