import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';

/// Stop status for shared rides
enum StopStatus {
  pending,
  current,
  completed,
}

/// Stop data for shared ride timeline
class SharedRideStop {
  const SharedRideStop({
    required this.id,
    required this.name,
    required this.address,
    required this.eta,
    this.stopsRemaining,
    this.status = StopStatus.pending,
    this.isPickup = true,
  });

  final String id;
  final String name;
  final String address;
  final String eta;
  final int? stopsRemaining;
  final StopStatus status;
  final bool isPickup;
}

/// Shared ride header with time and destination info
class SharedRideHeader extends StatelessWidget {
  const SharedRideHeader({
    super.key,
    required this.etaMinutes,
    required this.destinationName,
    this.onBack,
  });

  final int etaMinutes;
  final String destinationName;
  final VoidCallback? onBack;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      color: Colors.white,
      child: SafeArea(
        bottom: false,
        child: Column(
          children: [
            Row(
              children: [
                if (onBack != null)
                  IconButton(
                    icon: const Icon(Icons.arrow_back),
                    onPressed: onBack,
                    padding: EdgeInsets.zero,
                    constraints: const BoxConstraints(),
                  ),
                const Spacer(),
                const Text(
                  'Shared Ride',
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.w600,
                    color: NavigateColors.driverTextPrimary,
                  ),
                ),
                const Spacer(),
                if (onBack != null) const SizedBox(width: 24),
              ],
            ),
            const SizedBox(height: 16),
            Text(
              '$etaMinutes mins',
              style: const TextStyle(
                fontSize: 32,
                fontWeight: FontWeight.bold,
                color: NavigateColors.driverTextPrimary,
              ),
            ),
            Text(
              'To $destinationName',
              style: const TextStyle(
                fontSize: 14,
                color: NavigateColors.driverTextSecondary,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Timeline widget for shared ride stops
class SharedRideTimeline extends StatelessWidget {
  const SharedRideTimeline({
    super.key,
    required this.stops,
    this.onStopTap,
  });

  final List<SharedRideStop> stops;
  final ValueChanged<SharedRideStop>? onStopTap;

  @override
  Widget build(BuildContext context) {
    return Container(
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
              margin: const EdgeInsets.symmetric(vertical: 12),
              width: 40,
              height: 4,
              decoration: BoxDecoration(
                color: const Color(0xFFE5E7EB),
                borderRadius: BorderRadius.circular(2),
              ),
            ),
          ),
          // Stops list
          ListView.builder(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            padding: const EdgeInsets.symmetric(horizontal: 16),
            itemCount: stops.length,
            itemBuilder: (context, index) {
              final stop = stops[index];
              final isLast = index == stops.length - 1;
              return _StopItem(
                stop: stop,
                isLast: isLast,
                onTap: onStopTap != null ? () => onStopTap!(stop) : null,
              );
            },
          ),
          const SizedBox(height: 16),
        ],
      ),
    );
  }
}

class _StopItem extends StatelessWidget {
  const _StopItem({
    required this.stop,
    required this.isLast,
    this.onTap,
  });

  final SharedRideStop stop;
  final bool isLast;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final isCompleted = stop.status == StopStatus.completed;
    final isCurrent = stop.status == StopStatus.current;

    return GestureDetector(
      onTap: onTap,
      child: IntrinsicHeight(
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Timeline indicator
            SizedBox(
              width: 24,
              child: Column(
                children: [
                  Container(
                    width: 12,
                    height: 12,
                    decoration: BoxDecoration(
                      color: isCompleted
                          ? NavigateColors.driverSecondary
                          : (isCurrent ? NavigateColors.primaryBlue : Colors.white),
                      border: Border.all(
                        color: isCompleted
                            ? NavigateColors.driverSecondary
                            : NavigateColors.primaryBlue,
                        width: 2,
                      ),
                      shape: BoxShape.circle,
                    ),
                    child: isCompleted
                        ? const Icon(Icons.check, size: 8, color: Colors.white)
                        : null,
                  ),
                  if (!isLast)
                    Expanded(
                      child: Container(
                        width: 2,
                        color: isCompleted
                            ? NavigateColors.driverSecondary
                            : const Color(0xFFE5E7EB),
                      ),
                    ),
                ],
              ),
            ),
            const SizedBox(width: 12),
            // Stop info
            Expanded(
              child: Padding(
                padding: const EdgeInsets.only(bottom: 16),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Text(
                                stop.name,
                                style: TextStyle(
                                  fontSize: 15,
                                  fontWeight: FontWeight.w600,
                                  color: isCompleted
                                      ? NavigateColors.driverTextSecondary
                                      : NavigateColors.driverTextPrimary,
                                  decoration: isCompleted
                                      ? TextDecoration.lineThrough
                                      : null,
                                ),
                              ),
                              if (stop.stopsRemaining != null) ...[
                                const SizedBox(width: 8),
                                Text(
                                  '${stop.stopsRemaining} stop${stop.stopsRemaining! > 1 ? 's' : ''} remaining',
                                  style: TextStyle(
                                    fontSize: 12,
                                    color: NavigateColors.driverTextSecondary,
                                  ),
                                ),
                              ],
                            ],
                          ),
                          const SizedBox(height: 2),
                          Text(
                            stop.address,
                            style: TextStyle(
                              fontSize: 13,
                              color: NavigateColors.driverTextSecondary,
                            ),
                          ),
                        ],
                      ),
                    ),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        Text(
                          isCompleted
                              ? '${stop.isPickup ? 'Stop' : 'Drop off'} Completed'
                              : (stop.isPickup ? 'Pick up' : 'Drop off'),
                          style: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w500,
                            color: isCompleted
                                ? NavigateColors.driverSecondary
                                : NavigateColors.driverTextSecondary,
                          ),
                        ),
                        Text(
                          stop.eta,
                          style: const TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w600,
                            color: NavigateColors.driverTextPrimary,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
