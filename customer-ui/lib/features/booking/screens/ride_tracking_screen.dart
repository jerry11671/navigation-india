import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

import '../providers/booking_provider.dart';

class RideTrackingScreen extends ConsumerStatefulWidget {
  final String rideId;

  const RideTrackingScreen({
    super.key,
    required this.rideId,
  });

  @override
  ConsumerState<RideTrackingScreen> createState() => _RideTrackingScreenState();
}

class _RideTrackingScreenState extends ConsumerState<RideTrackingScreen> {
  Timer? _statusTimer;
  Timer? _bidTimer;
  String _rideStatus = 'searching';
  Map<String, dynamic>? _driverInfo;
  List<Map<String, dynamic>> _bids = [];
  int _eta = 5;
  bool _showBids = true;

  @override
  void initState() {
    super.initState();
    _startStatusPolling();
    _startBidPolling();
  }

  @override
  void dispose() {
    _statusTimer?.cancel();
    _bidTimer?.cancel();
    super.dispose();
  }

  void _startStatusPolling() {
    print('🔄 Starting ride status polling for ${widget.rideId}');
    
    _statusTimer = Timer.periodic(const Duration(seconds: 3), (timer) async {
      try {
        final status = await ref.read(bookingProvider.notifier).getRideStatus(widget.rideId);
        
        if (!mounted) return;
        
        setState(() {
          _rideStatus = status['status'] ?? 'searching';
          _driverInfo = status['driver'];
          _eta = status['eta'] ?? 5;
        });

        print('📍 Ride status: $_rideStatus');

        if (_rideStatus == 'driver_assigned' || _rideStatus == 'arrived' || _rideStatus == 'in_progress') {
          _showBids = false;
        }

        if (_rideStatus == 'completed') {
          timer.cancel();
          _bidTimer?.cancel();
          context.pushReplacement('/ride-complete', extra: widget.rideId);
        } else if (_rideStatus == 'cancelled_by_rider' || _rideStatus == 'cancelled') {
          timer.cancel();
          _bidTimer?.cancel();
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Ride was cancelled')),
          );
          context.go('/home');
        }
      } catch (e) {
        print('❌ Status polling error: $e');
      }
    });
  }

  void _startBidPolling() {
    _bidTimer = Timer.periodic(const Duration(seconds: 2), (timer) async {
      if (_rideStatus != 'searching') {
        timer.cancel();
        return;
      }
      
      try {
        final bids = await ref.read(bookingProvider.notifier).getBids(widget.rideId);
        if (mounted) {
          setState(() => _bids = bids);
        }
      } catch (e) {
        print('❌ Bid polling error: $e');
      }
    });
  }

  Future<void> _acceptBid(String bidId) async {
    print('✅ Accepting bid: $bidId');
    try {
      await ref.read(bookingProvider.notifier).acceptBid(bidId);
      setState(() {
        _showBids = false;
        _rideStatus = 'driver_assigned';
      });
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Driver assigned! They are on their way.')),
      );
    } catch (e) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Failed to accept bid: $e')),
      );
    }
  }

  void _showCounterOfferDialog(Map<String, dynamic> bid) {
    final counterController = TextEditingController();
    final driverBidAmount = (bid['amount'] as num?)?.toDouble() ?? 0;
    
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Send Counter Offer'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Driver\'s bid: ₹${driverBidAmount.toStringAsFixed(0)}'),
            const SizedBox(height: 8),
            const Text('Enter your counter offer:', style: TextStyle(fontSize: 12, color: Colors.grey)),
            const SizedBox(height: 8),
            TextField(
              controller: counterController,
              keyboardType: TextInputType.number,
              decoration: InputDecoration(
                prefixText: '₹ ',
                hintText: 'Enter amount',
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
              ),
            ),
            const SizedBox(height: 8),
            Text(
              'Tip: Offer a price between your initial fare and driver\'s bid',
              style: TextStyle(fontSize: 11, color: Colors.blue[300]),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () async {
              final counterPrice = double.tryParse(counterController.text);
              if (counterPrice == null || counterPrice <= 0) {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Please enter a valid amount')),
                );
                return;
              }
              
              Navigator.pop(ctx);
              
              try {
                await ref.read(bookingProvider.notifier).sendCounterOffer(
                  bid['bid_id'],
                  counterPrice,
                );
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text('Counter offer of ₹${counterPrice.toStringAsFixed(0)} sent!')),
                );
                // Refresh bids to show updated status
                await ref.read(bookingProvider.notifier).getBids(widget.rideId);
              } catch (e) {
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text('Failed: $e')),
                );
              }
            },
            child: const Text('Send Offer'),
          ),
        ],
      ),
    );
  }

  Future<void> _simulateCompletion() async {
    print('🎉 Navigating to ride completion');
    try {
      // Ride completion is handled by driver, just navigate to complete screen
      if (mounted) {
        context.pushReplacement('/ride-complete', extra: widget.rideId);
      }
    } catch (e) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Failed to complete ride: $e')),
      );
    }
  }

  Future<void> _cancelRide() async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Cancel Ride?'),
        content: const Text('Are you sure you want to cancel this ride?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('No'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Yes, Cancel'),
          ),
        ],
      ),
    );

    if (confirm == true) {
      try {
        await ref.read(bookingProvider.notifier).cancelRide(widget.rideId);
        if (mounted) {
          context.go('/home');
        }
      } catch (e) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('Failed to cancel: $e')),
          );
        }
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              flex: 2,
              child: Container(
                color: Colors.grey[900],
                child: Center(
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(
                        Icons.map,
                        size: 100,
                        color: Colors.grey[700],
                      ),
                      const SizedBox(height: 16),
                      Text(
                        'Map View',
                        style: TextStyle(color: Colors.grey[600]),
                      ),
                      Text(
                        'Ride ID: ${widget.rideId}',
                        style: TextStyle(color: Colors.grey[700], fontSize: 12),
                      ),
                    ],
                  ),
                ),
              ),
            ),
            Expanded(
              flex: 3,
              child: Container(
                padding: const EdgeInsets.all(24),
                decoration: BoxDecoration(
                  color: Theme.of(context).scaffoldBackgroundColor,
                  borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
                ),
                child: SingleChildScrollView(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      _buildStatusHeader(),
                      const SizedBox(height: 16),
                      if (_showBids && _bids.isNotEmpty) _buildBidsList(),
                      if (_driverInfo != null) ...[
                        const SizedBox(height: 16),
                        _buildDriverCard(),
                      ],
                      const SizedBox(height: 24),
                      if (_rideStatus == 'driver_assigned' || _rideStatus == 'arrived' || _rideStatus == 'in_progress')
                        PrimaryButton(
                          label: 'Complete Ride (Simulation)',
                          onPressed: _simulateCompletion,
                        ),
                      const SizedBox(height: 12),
                      if (_rideStatus != 'in_progress' && _rideStatus != 'completed')
                        OutlinedButton(
                          onPressed: _cancelRide,
                          style: OutlinedButton.styleFrom(
                            foregroundColor: Colors.red,
                            side: const BorderSide(color: Colors.red),
                            padding: const EdgeInsets.symmetric(vertical: 16),
                          ),
                          child: const Text('Cancel Ride'),
                        ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStatusHeader() {
    String statusText;
    IconData statusIcon;
    Color statusColor;

    switch (_rideStatus) {
      case 'searching':
        statusText = 'Finding your driver...';
        statusIcon = Icons.search;
        statusColor = Colors.orange;
        break;
      case 'driver_assigned':
        statusText = 'Driver is on the way';
        statusIcon = Icons.directions_car;
        statusColor = Colors.blue;
        break;
      case 'arrived':
        statusText = 'Driver has arrived';
        statusIcon = Icons.location_on;
        statusColor = Colors.green;
        break;
      case 'in_progress':
        statusText = 'Ride in progress';
        statusIcon = Icons.navigation;
        statusColor = Colors.purple;
        break;
      default:
        statusText = 'Processing...';
        statusIcon = Icons.hourglass_empty;
        statusColor = Colors.grey;
    }

    return GlassCard(
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: statusColor.withOpacity(0.2),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(statusIcon, color: statusColor, size: 32),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  statusText,
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.bold,
                      ),
                ),
                if (_rideStatus != 'searching')
                  Text(
                    'ETA: $_eta minutes',
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                          color: Colors.grey,
                        ),
                  ),
              ],
            ),
          ),
          if (_rideStatus == 'searching')
            const SizedBox(
              width: 24,
              height: 24,
              child: CircularProgressIndicator(strokeWidth: 2),
            ),
        ],
      ),
    );
  }

  Widget _buildBidsList() {
    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Driver Bids (${_bids.length})',
            style: Theme.of(context).textTheme.titleMedium?.copyWith(
                  fontWeight: FontWeight.bold,
                ),
          ),
          const SizedBox(height: 12),
          ..._bids.map((bid) => _buildBidCard(bid)),
        ],
      ),
    );
  }

  Widget _buildBidCard(Map<String, dynamic> bid) {
    final driver = bid['driver'] as Map<String, dynamic>?;
    
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white.withOpacity(0.05),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.grey.withOpacity(0.3)),
      ),
      child: Row(
        children: [
          CircleAvatar(
            radius: 24,
            backgroundColor: Colors.grey[800],
            child: Text(
              driver?['name']?.toString().substring(0, 1).toUpperCase() ?? 'D',
              style: const TextStyle(fontWeight: FontWeight.bold),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  driver?['name'] ?? 'Driver',
                  style: Theme.of(context).textTheme.titleSmall?.copyWith(
                        fontWeight: FontWeight.bold,
                      ),
                ),
                Row(
                  children: [
                    const Icon(Icons.star, color: Colors.amber, size: 14),
                    Text(
                      ' ${driver?['rating'] ?? 4.5} • ${bid['eta_minutes']} min',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ],
            ),
          ),
          Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(
                '₹${bid['amount']}',
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.bold,
                      color: Theme.of(context).primaryColor,
                    ),
              ),
              const SizedBox(height: 4),
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (bid['status'] != 'counter')
                    TextButton(
                      onPressed: () => _showCounterOfferDialog(bid),
                      style: TextButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                        minimumSize: Size.zero,
                      ),
                      child: const Text('Counter', style: TextStyle(fontSize: 12)),
                    ),
                  const SizedBox(width: 4),
                  ElevatedButton(
                    onPressed: () => _acceptBid(bid['bid_id']),
                    style: ElevatedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                      minimumSize: Size.zero,
                    ),
                    child: const Text('Accept', style: TextStyle(fontSize: 12)),
                  ),
                ],
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildDriverCard() {
    return GlassCard(
      child: Column(
        children: [
          Row(
            children: [
              CircleAvatar(
                radius: 30,
                backgroundColor: Colors.grey[800],
                child: Text(
                  _driverInfo!['name']?.toString().substring(0, 1).toUpperCase() ?? 'D',
                  style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      _driverInfo!['name'] ?? 'Driver',
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.bold,
                          ),
                    ),
                    Row(
                      children: [
                        const Icon(Icons.star, color: Colors.amber, size: 16),
                        const SizedBox(width: 4),
                        Text(
                          '${_driverInfo!['rating'] ?? 4.5}',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                        const SizedBox(width: 8),
                        Text(
                          '• ${_driverInfo!['trips'] ?? 100}+ trips',
                          style: Theme.of(context).textTheme.bodySmall?.copyWith(
                                color: Colors.grey,
                              ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
              IconButton(
                onPressed: () {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('Calling driver...')),
                  );
                },
                icon: const Icon(Icons.phone, color: Colors.green),
              ),
            ],
          ),
          const Divider(height: 24),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceAround,
            children: [
              _buildVehicleInfo(
                Icons.directions_car,
                _driverInfo!['vehicle_number'] ?? 'KA-01-AB-1234',
              ),
              _buildVehicleInfo(
                Icons.color_lens,
                _driverInfo!['vehicle_color'] ?? 'White',
              ),
              _buildVehicleInfo(
                Icons.category,
                _driverInfo!['vehicle_type'] ?? 'Sedan',
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildVehicleInfo(IconData icon, String text) {
    return Column(
      children: [
        Icon(icon, size: 20, color: Colors.grey),
        const SizedBox(height: 4),
        Text(
          text,
          style: Theme.of(context).textTheme.bodySmall,
        ),
      ],
    );
  }
}
