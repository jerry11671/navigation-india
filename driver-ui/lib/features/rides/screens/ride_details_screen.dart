import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

import '../providers/rides_provider.dart';

class RideDetailsScreen extends ConsumerStatefulWidget {
  final String rideId;

  const RideDetailsScreen({super.key, required this.rideId});

  @override
  ConsumerState<RideDetailsScreen> createState() => _RideDetailsScreenState();
}

class _RideDetailsScreenState extends ConsumerState<RideDetailsScreen> {
  final _bidController = TextEditingController();
  Timer? _counterOfferTimer;
  bool _bidSubmitted = false;
  String? _activeBidId;

  @override
  void initState() {
    super.initState();
    _loadRideDetails();
  }

  @override
  void dispose() {
    _bidController.dispose();
    _counterOfferTimer?.cancel();
    super.dispose();
  }

  void _loadRideDetails() {
    print('📋 [DRIVER-UI] Loading ride details for: ${widget.rideId}');
    ref.read(ridesProvider.notifier).getRideDetails(widget.rideId);
  }

  void _startCounterOfferPolling(String bidId) {
    print('🔄 [DRIVER-UI] Starting counter-offer polling for bid: $bidId');
    _counterOfferTimer = Timer.periodic(const Duration(seconds: 3), (_) async {
      print('🔍 [DRIVER-UI] Polling for counter-offer on bid: $bidId');
      final counter = await ref.read(ridesProvider.notifier).checkCounterOffer(bidId);
      if (counter != null && mounted) {
        print('💰 [DRIVER-UI] Counter-offer received! Showing dialog...');
        _showCounterOfferDialog(counter);
        _counterOfferTimer?.cancel();
      }
    });
  }

  Future<void> _submitBid() async {
    final amount = double.tryParse(_bidController.text);
    if (amount == null || amount <= 0) {
      print('⚠️ [DRIVER-UI] Invalid bid amount entered');
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please enter a valid bid amount')),
      );
      return;
    }

    print('💰 [DRIVER-UI] Submitting bid: ₹$amount for ride ${widget.rideId}');
    try {
      final result = await ref.read(ridesProvider.notifier).submitBid(widget.rideId, amount);
      print('✅ [DRIVER-UI] Bid submitted successfully: ${result['bid_id']}');
      setState(() {
        _bidSubmitted = true;
        _activeBidId = result['bid_id'];
      });
      
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Bid of ₹${amount.toStringAsFixed(0)} submitted!')),
      );
      
      // Start polling for counter offers
      if (_activeBidId != null) {
        _startCounterOfferPolling(_activeBidId!);
      }
    } catch (e) {
      print('❌ [DRIVER-UI] Failed to submit bid: $e');
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Failed to submit bid: $e')),
      );
    }
  }

  void _showCounterOfferDialog(Map<String, dynamic> counter) {
    final fare = counter['fare'] as Map<String, dynamic>? ?? {};
    final riderCounterFare = (fare['riderCounterFare'] as num?)?.toDouble() ?? 0;
    final driverBidAmt = (fare['driverBidAmt'] as num?)?.toDouble() ?? 0;
    final riderInitialFare = (fare['riderInitialFare'] as num?)?.toDouble() ?? 0;

    print('📊 [DRIVER-UI] Counter-offer details:');
    print('   - Your bid: ₹$driverBidAmt');
    print('   - Rider initial: ₹$riderInitialFare');
    print('   - Counter offer: ₹$riderCounterFare');

    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => AlertDialog(
        title: const Text('Counter Offer Received!'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _PriceRow(label: 'Your Bid', value: '₹${driverBidAmt.toStringAsFixed(0)}'),
            _PriceRow(label: 'Rider\'s Initial Fare', value: '₹${riderInitialFare.toStringAsFixed(0)}'),
            const Divider(),
            _PriceRow(
              label: 'Rider\'s Counter Offer',
              value: '₹${riderCounterFare.toStringAsFixed(0)}',
              isBold: true,
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () async {
              print('❌ [DRIVER-UI] Driver rejecting counter-offer');
              Navigator.pop(ctx);
              try {
                await ref.read(ridesProvider.notifier).respondToCounterOffer(
                  _activeBidId!,
                  'reject',
                  driverBidAmt,
                );
                print('✅ [DRIVER-UI] Counter-offer rejected successfully');
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Counter offer rejected')),
                );
                setState(() => _bidSubmitted = false);
              } catch (e) {
                print('❌ [DRIVER-UI] Failed to reject counter-offer: $e');
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text('Error: $e')),
                );
              }
            },
            child: const Text('Reject', style: TextStyle(color: Colors.red)),
          ),
          ElevatedButton(
            onPressed: () async {
              print('✅ [DRIVER-UI] Driver accepting counter-offer');
              Navigator.pop(ctx);
              try {
                await ref.read(ridesProvider.notifier).respondToCounterOffer(
                  _activeBidId!,
                  'accept',
                  riderCounterFare,
                );
                print('✅ [DRIVER-UI] Counter-offer accepted! Ride confirmed.');
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Counter offer accepted! Ride confirmed.')),
                );
                context.go('/home');
              } catch (e) {
                print('❌ [DRIVER-UI] Failed to accept counter-offer: $e');
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text('Error: $e')),
                );
              }
            },
            child: const Text('Accept'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(ridesProvider);
    final ride = state.currentRide;

    if (ride == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Ride Details')),
        body: const Center(child: CircularProgressIndicator()),
      );
    }

    final pickup = ride['pickup_address'] as Map<String, dynamic>? ?? {};
    final dropoff = ride['dropoff_address'] as Map<String, dynamic>? ?? {};
    final estimatedFare = (ride['estimated_fare'] as num?)?.toDouble() ?? 0;
    final distance = (ride['estimated_distance_km'] as num?)?.toDouble() ?? 0;
    final duration = (ride['estimated_duration_minutes'] as num?)?.toInt() ?? 0;
    final status = ride['status'] as String? ?? 'searching';

    return Scaffold(
      appBar: AppBar(
        title: const Text('Ride Details'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () => context.go('/available-rides'),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            GlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        ride['vehicle_category'] ?? 'Ride',
                        style: Theme.of(context).textTheme.titleMedium?.copyWith(
                              fontWeight: FontWeight.bold,
                            ),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                        decoration: BoxDecoration(
                          color: status == 'searching' ? Colors.orange.withOpacity(0.2) : Colors.green.withOpacity(0.2),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Text(
                          status.toUpperCase(),
                          style: TextStyle(
                            color: status == 'searching' ? Colors.orange : Colors.green,
                            fontWeight: FontWeight.bold,
                            fontSize: 12,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  _LocationRow(
                    icon: Icons.circle,
                    iconColor: Colors.green,
                    label: 'Pickup',
                    address: pickup['addressLine1'] ?? 'Pickup location',
                  ),
                  const SizedBox(height: 8),
                  _LocationRow(
                    icon: Icons.location_on,
                    iconColor: Colors.red,
                    label: 'Drop',
                    address: dropoff['addressLine1'] ?? 'Drop location',
                  ),
                  const Divider(height: 24),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceAround,
                    children: [
                      _StatItem(icon: Icons.route, value: '${distance.toStringAsFixed(1)} km', label: 'Distance'),
                      _StatItem(icon: Icons.access_time, value: '$duration min', label: 'Duration'),
                      _StatItem(icon: Icons.currency_rupee, value: '₹${estimatedFare.toStringAsFixed(0)}', label: 'Est. Fare'),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            GlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    _bidSubmitted ? 'Bid Submitted' : 'Place Your Bid',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    _bidSubmitted
                        ? 'Waiting for rider response...'
                        : 'Set your price and let the rider decide!',
                    style: TextStyle(color: Colors.grey[400], fontSize: 12),
                  ),
                  const SizedBox(height: 16),
                  if (!_bidSubmitted) ...[
                    TextField(
                      controller: _bidController,
                      keyboardType: TextInputType.number,
                      decoration: InputDecoration(
                        prefixText: '₹ ',
                        hintText: 'Enter your bid amount',
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
                        filled: true,
                      ),
                    ),
                    const SizedBox(height: 12),
                    Wrap(
                      spacing: 8,
                      children: ['+10', '+20', '+50'].map((e) {
                        return ActionChip(
                          label: Text(e),
                          onPressed: () {
                            final current = double.tryParse(_bidController.text) ?? estimatedFare;
                            final add = int.parse(e.replaceAll('+', ''));
                            _bidController.text = (current + add).toStringAsFixed(0);
                          },
                        );
                      }).toList(),
                    ),
                    const SizedBox(height: 8),
                    Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        color: Colors.blue.withOpacity(0.1),
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(color: Colors.blue.withOpacity(0.3)),
                      ),
                      child: Row(
                        children: [
                          Icon(Icons.lightbulb, color: Colors.blue[300], size: 16),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              'Tip: The rider has set a fare of ₹${estimatedFare.toStringAsFixed(0)}. Submit a competitive bid!',
                              style: TextStyle(color: Colors.blue[300], fontSize: 11),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 16),
                    PrimaryButton(
                      label: state.isLoading ? 'Submitting...' : 'Place Bid',
                      onPressed: state.isLoading ? null : _submitBid,
                    ),
                  ] else ...[
                    Center(
                      child: Column(
                        children: [
                          const CircularProgressIndicator(),
                          const SizedBox(height: 16),
                          Text(
                            'Bid: ₹${_bidController.text}',
                            style: Theme.of(context).textTheme.titleLarge?.copyWith(
                                  fontWeight: FontWeight.bold,
                                  color: Theme.of(context).primaryColor,
                                ),
                          ),
                          const SizedBox(height: 8),
                          const Text('Waiting for rider to accept or counter...'),
                        ],
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _LocationRow extends StatelessWidget {
  final IconData icon;
  final Color iconColor;
  final String label;
  final String address;

  const _LocationRow({
    required this.icon,
    required this.iconColor,
    required this.label,
    required this.address,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Icon(icon, color: iconColor, size: 16),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(label, style: TextStyle(color: Colors.grey[500], fontSize: 11)),
              Text(address, style: Theme.of(context).textTheme.bodyMedium),
            ],
          ),
        ),
      ],
    );
  }
}

class _StatItem extends StatelessWidget {
  final IconData icon;
  final String value;
  final String label;

  const _StatItem({required this.icon, required this.value, required this.label});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Icon(icon, size: 20, color: Colors.grey),
        const SizedBox(height: 4),
        Text(value, style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.bold)),
        Text(label, style: TextStyle(color: Colors.grey[500], fontSize: 10)),
      ],
    );
  }
}

class _PriceRow extends StatelessWidget {
  final String label;
  final String value;
  final bool isBold;

  const _PriceRow({required this.label, required this.value, this.isBold = false});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: TextStyle(color: Colors.grey[400])),
          Text(
            value,
            style: TextStyle(
              fontWeight: isBold ? FontWeight.bold : FontWeight.normal,
              fontSize: isBold ? 18 : 14,
            ),
          ),
        ],
      ),
    );
  }
}
