import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

import '../providers/booking_provider.dart';

class RideCompleteScreen extends ConsumerStatefulWidget {
  final String rideId;

  const RideCompleteScreen({
    super.key,
    required this.rideId,
  });

  @override
  ConsumerState<RideCompleteScreen> createState() => _RideCompleteScreenState();
}

class _RideCompleteScreenState extends ConsumerState<RideCompleteScreen> {
  Map<String, dynamic>? _invoice;
  bool _isLoading = true;
  int _rating = 5;

  @override
  void initState() {
    super.initState();
    _loadInvoice();
  }

  Future<void> _loadInvoice() async {
    print('📄 Loading invoice for ride: ${widget.rideId}');
    
    try {
      final bookingState = ref.read(bookingProvider);
      
      if (bookingState.invoice != null) {
        setState(() {
          _invoice = bookingState.invoice;
          _isLoading = false;
        });
      } else {
        // Get ride status which should contain invoice data
        final ride = await ref.read(bookingProvider.notifier).getRideStatus(widget.rideId);
        setState(() {
          _invoice = {
            'invoice_id': 'INV-${widget.rideId.substring(0, 8).toUpperCase()}',
            'base_fare': ride['fare'] ?? 100.0,
            'distance_fare': 50.0,
            'time_fare': 25.0,
            'subtotal': ride['fare'] ?? 175.0,
            'gst': ((ride['fare'] ?? 175.0) * 0.18).toStringAsFixed(2),
            'platform_fee': ((ride['fare'] ?? 175.0) * 0.15).toStringAsFixed(2),
            'total': ride['fare'] ?? 175.0,
            'payment_status': ride['payment_status'] ?? 'PAID',
            'payment_method': 'Wallet',
          };
          _isLoading = false;
        });
      }
      
      print('✅ Invoice loaded: ${_invoice?['invoice_id']}');
    } catch (e) {
      print('❌ Failed to load invoice: $e');
      setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: _isLoading
            ? const Center(child: CircularProgressIndicator())
            : SingleChildScrollView(
                padding: const EdgeInsets.all(24),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    _buildSuccessHeader(),
                    const SizedBox(height: 24),
                    if (_invoice != null) _buildInvoiceCard(),
                    const SizedBox(height: 24),
                    _buildRatingSection(),
                    const SizedBox(height: 32),
                    PrimaryButton(
                      label: 'Back to Home',
                      onPressed: () {
                        ref.read(bookingProvider.notifier).reset();
                        context.go('/home');
                      },
                    ),
                    const SizedBox(height: 12),
                    OutlinedButton(
                      onPressed: () {
                        context.push('/booking');
                      },
                      child: const Text('Book Another Ride'),
                    ),
                  ],
                ),
              ),
      ),
    );
  }

  Widget _buildSuccessHeader() {
    return GlassCard(
      child: Column(
        children: [
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.green.withOpacity(0.2),
              shape: BoxShape.circle,
            ),
            child: const Icon(
              Icons.check_circle,
              color: Colors.green,
              size: 64,
            ),
          ),
          const SizedBox(height: 16),
          Text(
            'Ride Completed!',
            style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                  fontWeight: FontWeight.bold,
                ),
          ),
          const SizedBox(height: 8),
          Text(
            'Thank you for riding with Navigate',
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: Colors.grey,
                ),
          ),
        ],
      ),
    );
  }

  Widget _buildInvoiceCard() {
    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Invoice',
                style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.bold,
                    ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                decoration: BoxDecoration(
                  color: Colors.green.withOpacity(0.2),
                  borderRadius: BorderRadius.circular(20),
                ),
                child: Text(
                  _invoice!['payment_status']?.toString().toUpperCase() ?? 'PAID',
                  style: const TextStyle(
                    color: Colors.green,
                    fontWeight: FontWeight.bold,
                    fontSize: 12,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            'ID: ${_invoice!['invoice_id']}',
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  color: Colors.grey,
                ),
          ),
          const Divider(height: 24),
          _buildInvoiceRow('Base Fare', '₹${_invoice!['base_fare']}'),
          _buildInvoiceRow('Distance Fare', '₹${_invoice!['distance_fare']}'),
          _buildInvoiceRow('Time Fare', '₹${_invoice!['time_fare']}'),
          const Divider(height: 16),
          _buildInvoiceRow('Subtotal', '₹${_invoice!['subtotal']}'),
          _buildInvoiceRow('GST (18%)', '₹${_invoice!['gst']}'),
          _buildInvoiceRow('Platform Fee', '₹${_invoice!['platform_fee']}'),
          const Divider(height: 16),
          _buildInvoiceRow(
            'Total',
            '₹${_invoice!['total']}',
            isTotal: true,
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              Icon(
                _invoice!['payment_method'] == 'Cash' ? Icons.money : Icons.credit_card,
                size: 20,
                color: Colors.grey,
              ),
              const SizedBox(width: 8),
              Text(
                'Paid via ${_invoice!['payment_method']}',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: Colors.grey,
                    ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildInvoiceRow(String label, String value, {bool isTotal = false}) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            label,
            style: isTotal
                ? Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.bold,
                    )
                : Theme.of(context).textTheme.bodyMedium,
          ),
          Text(
            value,
            style: isTotal
                ? Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.bold,
                      color: Theme.of(context).primaryColor,
                    )
                : Theme.of(context).textTheme.bodyMedium,
          ),
        ],
      ),
    );
  }

  Widget _buildRatingSection() {
    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Rate your ride',
            style: Theme.of(context).textTheme.titleMedium?.copyWith(
                  fontWeight: FontWeight.bold,
                ),
          ),
          const SizedBox(height: 16),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: List.generate(5, (index) {
              return IconButton(
                onPressed: () => setState(() => _rating = index + 1),
                icon: Icon(
                  index < _rating ? Icons.star : Icons.star_border,
                  color: Colors.amber,
                  size: 40,
                ),
              );
            }),
          ),
          const SizedBox(height: 8),
          Center(
            child: Text(
              _getRatingText(),
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                    color: Colors.grey,
                  ),
            ),
          ),
        ],
      ),
    );
  }

  String _getRatingText() {
    switch (_rating) {
      case 1:
        return 'Poor';
      case 2:
        return 'Fair';
      case 3:
        return 'Good';
      case 4:
        return 'Very Good';
      case 5:
        return 'Excellent!';
      default:
        return '';
    }
  }
}
