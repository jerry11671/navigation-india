import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

class ActiveRideScreen extends ConsumerStatefulWidget {
  final String rideId;

  const ActiveRideScreen({super.key, required this.rideId});

  @override
  ConsumerState<ActiveRideScreen> createState() => _ActiveRideScreenState();
}

class _ActiveRideScreenState extends ConsumerState<ActiveRideScreen> {
  bool _showRideRequest = true;
  bool _isNavigating = false;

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
              initialZoom: 15,
              showCurrentLocationMarker: true,
            ),
          ),

          // Top bar with "Active Ride" label
          Positioned(
            top: 0,
            left: 0,
            right: 0,
            child: SafeArea(
              child: Container(
                margin: const EdgeInsets.all(16),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(8),
                        boxShadow: [
                          BoxShadow(
                            color: Colors.black.withOpacity(0.1),
                            blurRadius: 8,
                            offset: const Offset(0, 2),
                          ),
                        ],
                      ),
                      child: const Text(
                        'Active Ride',
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w600,
                          color: NavigateColors.driverTextPrimary,
                        ),
                      ),
                    ),
                    const Spacer(),
                    // Navigation button
                    Container(
                      decoration: BoxDecoration(
                        color: NavigateColors.primaryBlue,
                        borderRadius: BorderRadius.circular(8),
                        boxShadow: [
                          BoxShadow(
                            color: Colors.black.withOpacity(0.1),
                            blurRadius: 8,
                            offset: const Offset(0, 2),
                          ),
                        ],
                      ),
                      child: IconButton(
                        icon: const Icon(Icons.navigation, color: Colors.white),
                        onPressed: () {
                          setState(() {
                            _isNavigating = !_isNavigating;
                          });
                        },
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),

          // Ride request card overlay
          if (_showRideRequest)
            Positioned(
              bottom: 0,
              left: 0,
              right: 0,
              child: CompactRideRequestCard(
                fare: '₹58',
                eta: '7min',
                pickupLocation: '123, ABC Street, Near XYZ Tower',
                pickupAddress: '123, ABC Street, Near XYZ Tower',
                dropLocation: '123, XYZ Street, near ABC Tower',
                dropAddress: '123, XYZ Street, near ABC Tower',
                onAccept: () {
                  setState(() {
                    _showRideRequest = false;
                  });
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(
                      content: Text('Ride accepted! Navigate to pickup.'),
                      backgroundColor: NavigateColors.driverSecondary,
                    ),
                  );
                },
                onReject: () {
                  setState(() {
                    _showRideRequest = false;
                  });
                  context.pop();
                },
              ),
            ),

          // Destination reached overlay (shown when ride is complete)
          if (!_showRideRequest && _isNavigating)
            Positioned.fill(
              child: Container(
                color: Colors.black.withOpacity(0.5),
                child: Center(
                  child: DestinationReachedOverlay(
                    isPassenger: true,
                    onTap: () {
                      _showRideCompleteDialog();
                    },
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  void _showRideCompleteDialog() {
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) => Dialog(
        backgroundColor: Colors.white,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text(
                'Ride Complete',
                style: TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.bold,
                  color: NavigateColors.driverTextPrimary,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                'Confirm payment before ending the ride.',
                style: TextStyle(
                  fontSize: 14,
                  color: NavigateColors.driverTextSecondary,
                ),
              ),
              const SizedBox(height: 24),
              _buildDetailRow('Trip Details', ''),
              const Divider(),
              _buildDetailRow('Pickup Location', '123, ABC Street'),
              _buildDetailRow('Stop 1', 'XYZ Tower'),
              _buildDetailRow('Drop-off Location', '456, DEF Street'),
              _buildDetailRow('Total Distance', '12.5 km'),
              _buildDetailRow('Duration', '35 min'),
              _buildDetailRow('Ride ID', widget.rideId),
              _buildDetailRow('Service Type', 'Standard'),
              _buildDetailRow('Ride Status', 'Completed'),
              const Divider(),
              _buildDetailRow('Price Breakdown', ''),
              _buildDetailRow('Base Fare', '₹50'),
              _buildDetailRow('Taxes & Fees', '₹8'),
              const Divider(),
              _buildDetailRow('Total Fare', '₹58', isBold: true),
              const SizedBox(height: 24),
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: () {
                    Navigator.pop(context);
                    context.go('/home');
                  },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: NavigateColors.primaryBlue,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 14),
                  ),
                  child: const Text('Complete Ride'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildDetailRow(String label, String value, {bool isBold = false}) {
    if (value.isEmpty) {
      return Padding(
        padding: const EdgeInsets.symmetric(vertical: 4),
        child: Text(
          label,
          style: const TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w600,
            color: NavigateColors.driverTextPrimary,
          ),
        ),
      );
    }
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            label,
            style: TextStyle(
              fontSize: 13,
              color: NavigateColors.driverTextSecondary,
            ),
          ),
          Text(
            value,
            style: TextStyle(
              fontSize: 13,
              fontWeight: isBold ? FontWeight.bold : FontWeight.normal,
              color: NavigateColors.driverTextPrimary,
            ),
          ),
        ],
      ),
    );
  }
}
