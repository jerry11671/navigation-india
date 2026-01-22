import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

class SharedRideScreen extends ConsumerStatefulWidget {
  final String rideId;

  const SharedRideScreen({super.key, required this.rideId});

  @override
  ConsumerState<SharedRideScreen> createState() => _SharedRideScreenState();
}

class _SharedRideScreenState extends ConsumerState<SharedRideScreen> {
  final List<SharedRideStop> _stops = [
    const SharedRideStop(
      id: '1',
      name: 'Stop 1 : XYZ',
      address: '123, ABC Street, Near XYZ Tower',
      eta: '5 Mins',
      status: StopStatus.current,
      isPickup: true,
    ),
    const SharedRideStop(
      id: '2',
      name: 'Stop 3 : XYZ',
      address: '123, ABC Street, Near XYZ Tower',
      eta: '10 Mins',
      stopsRemaining: 1,
      status: StopStatus.pending,
      isPickup: true,
    ),
    const SharedRideStop(
      id: '3',
      name: 'Stop 4 : XYZ',
      address: '123, ABC Street, Near XYZ Tower',
      eta: '15 Mins',
      stopsRemaining: 2,
      status: StopStatus.pending,
      isPickup: true,
    ),
    const SharedRideStop(
      id: '4',
      name: 'Stop 2 : XYZ',
      address: '123, ABC Street, Near XYZ Tower',
      eta: '20 Mins',
      stopsRemaining: 3,
      status: StopStatus.pending,
      isPickup: true,
    ),
    const SharedRideStop(
      id: '5',
      name: 'Stop 5 : XYZ',
      address: '123, ABC Street, Near XYZ Tower',
      eta: '25 Mins',
      stopsRemaining: 4,
      status: StopStatus.pending,
      isPickup: false,
    ),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Stack(
        children: [
          // Map background
          Positioned.fill(
            child: MapWidget(
              markers: const [],
              currentLocation: null,
              initialZoom: 14,
              showCurrentLocationMarker: true,
            ),
          ),

          // Header
          Positioned(
            top: 0,
            left: 0,
            right: 0,
            child: SharedRideHeader(
              etaMinutes: 6,
              destinationName: 'Stop 3',
              onBack: () => context.pop(),
            ),
          ),

          // Timeline bottom sheet
          Positioned(
            bottom: 0,
            left: 0,
            right: 0,
            child: SharedRideTimeline(
              stops: _stops,
              onStopTap: (stop) {
                _showStopDetails(stop);
              },
            ),
          ),
        ],
      ),
    );
  }

  void _showStopDetails(SharedRideStop stop) {
    showModalBottomSheet(
      context: context,
      backgroundColor: Colors.white,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (context) => Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              stop.name,
              style: const TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
                color: NavigateColors.driverTextPrimary,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              stop.address,
              style: TextStyle(
                fontSize: 14,
                color: NavigateColors.driverTextSecondary,
              ),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Icon(
                  Icons.access_time,
                  size: 16,
                  color: NavigateColors.driverTextSecondary,
                ),
                const SizedBox(width: 8),
                Text(
                  'ETA: ${stop.eta}',
                  style: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w500,
                    color: NavigateColors.driverTextPrimary,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 24),
            if (stop.status == StopStatus.current)
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: () {
                    Navigator.pop(context);
                    _completeStop(stop);
                  },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: NavigateColors.driverSecondary,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 14),
                  ),
                  child: Text(stop.isPickup ? 'Confirm Pickup' : 'Confirm Drop-off'),
                ),
              ),
            if (stop.status == StopStatus.pending)
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: () {
                    Navigator.pop(context);
                    _navigateToStop(stop);
                  },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: NavigateColors.primaryBlue,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 14),
                  ),
                  child: const Text('Navigate'),
                ),
              ),
          ],
        ),
      ),
    );
  }

  void _completeStop(SharedRideStop stop) {
    setState(() {
      final index = _stops.indexWhere((s) => s.id == stop.id);
      if (index >= 0) {
        _stops[index] = SharedRideStop(
          id: stop.id,
          name: stop.name,
          address: stop.address,
          eta: stop.eta,
          stopsRemaining: stop.stopsRemaining,
          status: StopStatus.completed,
          isPickup: stop.isPickup,
        );
        
        // Set next stop as current
        if (index + 1 < _stops.length) {
          final nextStop = _stops[index + 1];
          _stops[index + 1] = SharedRideStop(
            id: nextStop.id,
            name: nextStop.name,
            address: nextStop.address,
            eta: nextStop.eta,
            stopsRemaining: nextStop.stopsRemaining,
            status: StopStatus.current,
            isPickup: nextStop.isPickup,
          );
        }
      }
    });

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('${stop.isPickup ? 'Pickup' : 'Drop-off'} completed!'),
        backgroundColor: NavigateColors.driverSecondary,
      ),
    );
  }

  void _navigateToStop(SharedRideStop stop) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Navigating to ${stop.name}...'),
        backgroundColor: NavigateColors.primaryBlue,
      ),
    );
  }
}
