import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:web_socket_channel/web_socket_channel.dart';
import '../../../core/config/app_config.dart';

class BidSubmissionScreen extends StatefulWidget {
  final RideRequestModel rideRequest;
  
  const BidSubmissionScreen({
    Key? key,
    required this.rideRequest,
  }) : super(key: key);
  
  @override
  State<BidSubmissionScreen> createState() => _BidSubmissionScreenState();
}

class _BidSubmissionScreenState extends State<BidSubmissionScreen>
    with TickerProviderStateMixin {
  
  late AnimationController _slideController;
  late AnimationController _pulseController;
  late AnimationController _countdownController;
  late AnimationController _priceAnimController;
  
  final TextEditingController _bidAmountController = TextEditingController();
  final TextEditingController _messageController = TextEditingController();
  
  double suggestedBid = 0;
  double minBid = 0;
  double maxBid = 0;
  double currentBid = 0;
  int countdownSeconds = 30;
  int estimatedPickupTime = 5;
  bool isSubmitting = false;
  
  Timer? _countdownTimer;
  WebSocketChannel? _channel;
  
  @override
  void initState() {
    super.initState();
    
    // Calculate suggested bid based on distance and base fare
    suggestedBid = widget.rideRequest.estimatedFare;
    minBid = suggestedBid * 0.8; // 20% below suggested
    maxBid = suggestedBid * 1.3; // 30% above suggested (surge cap at 1.5x)
    currentBid = suggestedBid;
    
    _bidAmountController.text = suggestedBid.toStringAsFixed(0);
    
    // Calculate countdown from deadline
    final deadline = widget.rideRequest.bidDeadline;
    countdownSeconds = deadline.difference(DateTime.now()).inSeconds;
    
    // Initialize animations (120fps capable)
    _slideController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 600),
    )..forward();
    
    _pulseController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1000),
    )..repeat(reverse: true);
    
    _countdownController = AnimationController(
      vsync: this,
      duration: Duration(seconds: countdownSeconds),
    )..forward();
    
    _priceAnimController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 300),
    );
    
    _startCountdownTimer();
    _connectWebSocket();
  }
  
  void _connectWebSocket() {
    final wsUrl = AppConfig.bidServiceUrl
        .replaceFirst('http://', 'ws://')
        .replaceFirst('https://', 'wss://');
    
    final driverId = AppConfig.driverId; // Get from auth
    final zoneId = widget.rideRequest.zoneId;
    
    _channel = WebSocketChannel.connect(
      Uri.parse('$wsUrl/ws/driver/$driverId?zone_id=$zoneId'),
    );
    
    _channel!.stream.listen((message) {
      final data = jsonDecode(message);
      _handleWebSocketMessage(data);
    });
  }
  
  void _handleWebSocketMessage(Map<String, dynamic> data) {
    final type = data['type'];
    
    switch (type) {
      case 'BID_ACCEPTED':
        _navigateToBidAccepted(data);
        break;
        
      case 'BID_REJECTED':
        _showBidRejectedDialog(data);
        break;
        
      case 'RIDE_CANCELLED':
        _showRideCancelled();
        break;
    }
  }
  
  void _startCountdownTimer() {
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (countdownSeconds > 0) {
        setState(() {
          countdownSeconds--;
        });
      } else {
        timer.cancel();
        _showTimeoutDialog();
      }
    });
  }
  
  @override
  void dispose() {
    _slideController.dispose();
    _pulseController.dispose();
    _countdownController.dispose();
    _priceAnimController.dispose();
    _bidAmountController.dispose();
    _messageController.dispose();
    _countdownTimer?.cancel();
    _channel?.sink.close();
    super.dispose();
  }
  
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF5F7FA),
      body: CustomScrollView(
        physics: const BouncingScrollPhysics(),
        slivers: [
          // Gradient header with countdown
          SliverAppBar(
            expandedHeight: 200,
            pinned: true,
            elevation: 0,
            backgroundColor: Colors.transparent,
            flexibleSpace: FlexibleSpaceBar(
              background: Container(
                decoration: const BoxDecoration(
                  gradient: LinearGradient(
                    colors: [Color(0xFF10B981), Color(0xFF059669)],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                ),
                child: SafeArea(
                  child: Center(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        const Text(
                          'New Ride Request',
                          style: TextStyle(
                            color: Colors.white,
                            fontSize: 28,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                        const SizedBox(height: 20),
                        // Animated countdown
                        AnimatedBuilder(
                          animation: _countdownController,
                          builder: (context, child) {
                            return Stack(
                              alignment: Alignment.center,
                              children: [
                                SizedBox(
                                  width: 100,
                                  height: 100,
                                  child: CircularProgressIndicator(
                                    value: 1 - _countdownController.value,
                                    strokeWidth: 8,
                                    backgroundColor: Colors.white.withOpacity(0.3),
                                    valueColor: const AlwaysStoppedAnimation<Color>(
                                      Colors.white,
                                    ),
                                  ),
                                ),
                                Text(
                                  '${countdownSeconds}s',
                                  style: const TextStyle(
                                    color: Colors.white,
                                    fontSize: 32,
                                    fontWeight: FontWeight.bold,
                                  ),
                                ),
                              ],
                            );
                          },
                        ),
                        const SizedBox(height: 10),
                        const Text(
                          'Submit your bid',
                          style: TextStyle(
                            color: Colors.white,
                            fontSize: 16,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
          
          // Content with smooth slide-in animation
          SliverToBoxAdapter(
            child: SlideTransition(
              position: Tween<Offset>(
                begin: const Offset(0, 0.3),
                end: Offset.zero,
              ).animate(CurvedAnimation(
                parent: _slideController,
                curve: Curves.easeOutCubic,
              )),
              child: FadeTransition(
                opacity: _slideController,
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      _buildRideDetailsCard(),
                      const SizedBox(height: 16),
                      _buildBidAmountCard(),
                      const SizedBox(height: 16),
                      _buildEarningsBreakdownCard(),
                      const SizedBox(height: 16),
                      _buildMessageCard(),
                      const SizedBox(height: 24),
                      _buildSubmitButton(),
                      const SizedBox(height: 100),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
  
  Widget _buildRideDetailsCard() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 10,
            offset: const Offset(0, 5),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Ride Details',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 16),
          _buildLocationRow(
            icon: Icons.trip_origin,
            iconColor: const Color(0xFF10B981),
            label: 'Pickup',
            address: widget.rideRequest.pickupAddress,
          ),
          const SizedBox(height: 12),
          _buildLocationRow(
            icon: Icons.location_on,
            iconColor: const Color(0xFFEF4444),
            label: 'Drop',
            address: widget.rideRequest.dropAddress,
          ),
          const Divider(height: 32),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceAround,
            children: [
              _buildInfoChip(
                icon: Icons.straighten,
                label: '${widget.rideRequest.distanceKm.toStringAsFixed(1)} km',
              ),
              _buildInfoChip(
                icon: Icons.access_time,
                label: '${widget.rideRequest.durationMin} min',
              ),
              _buildInfoChip(
                icon: Icons.directions_car,
                label: widget.rideRequest.vehicleType,
              ),
            ],
          ),
        ],
      ),
    );
  }
  
  Widget _buildLocationRow({
    required IconData icon,
    required Color iconColor,
    required String label,
    required String address,
  }) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          padding: const EdgeInsets.all(8),
          decoration: BoxDecoration(
            color: iconColor.withOpacity(0.1),
            borderRadius: BorderRadius.circular(8),
          ),
          child: Icon(icon, color: iconColor, size: 20),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                style: const TextStyle(
                  fontSize: 12,
                  color: Color(0xFF6B7280),
                  fontWeight: FontWeight.w500,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                address,
                style: const TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
  
  Widget _buildInfoChip({required IconData icon, required String label}) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        color: const Color(0xFFF3F4F6),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 16, color: const Color(0xFF6B7280)),
          const SizedBox(width: 6),
          Text(
            label,
            style: const TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: Color(0xFF374151),
            ),
          ),
        ],
      ),
    );
  }
  
  Widget _buildBidAmountCard() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 10,
            offset: const Offset(0, 5),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Your Bid Amount',
                style: TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.bold,
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                decoration: BoxDecoration(
                  color: const Color(0xFF10B981).withOpacity(0.1),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(
                  'Suggested: ₹${suggestedBid.toStringAsFixed(0)}',
                  style: const TextStyle(
                    fontSize: 12,
                    color: Color(0xFF10B981),
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 20),
          // Animated bid amount slider with 120fps smooth updates
          AnimatedBuilder(
            animation: _priceAnimController,
            builder: (context, child) {
              return Column(
                children: [
                  // Large price display
                  Text(
                    '₹${currentBid.toStringAsFixed(0)}',
                    style: const TextStyle(
                      fontSize: 48,
                      fontWeight: FontWeight.bold,
                      color: Color(0xFF10B981),
                    ),
                  ),
                  const SizedBox(height: 20),
                  // Smooth slider
                  SliderTheme(
                    data: SliderThemeData(
                      activeTrackColor: const Color(0xFF10B981),
                      inactiveTrackColor: const Color(0xFFE5E7EB),
                      thumbColor: const Color(0xFF10B981),
                      overlayColor: const Color(0xFF10B981).withOpacity(0.2),
                      thumbShape: const RoundSliderThumbShape(
                        enabledThumbRadius: 14,
                      ),
                      overlayShape: const RoundSliderOverlayShape(
                        overlayRadius: 28,
                      ),
                    ),
                    child: Slider(
                      value: currentBid,
                      min: minBid,
                      max: maxBid,
                      divisions: ((maxBid - minBid) / 10).round(),
                      onChanged: (value) {
                        setState(() {
                          currentBid = value;
                          _bidAmountController.text = value.toStringAsFixed(0);
                        });
                        HapticFeedback.selectionClick();
                        _priceAnimController.forward(from: 0);
                      },
                    ),
                  ),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        '₹${minBid.toStringAsFixed(0)}',
                        style: const TextStyle(
                          fontSize: 12,
                          color: Color(0xFF6B7280),
                        ),
                      ),
                      Text(
                        '₹${maxBid.toStringAsFixed(0)}',
                        style: const TextStyle(
                          fontSize: 12,
                          color: Color(0xFF6B7280),
                        ),
                      ),
                    ],
                  ),
                ],
              );
            },
          ),
          const SizedBox(height: 16),
          // Quick bid buttons
          Row(
            children: [
              Expanded(
                child: _buildQuickBidButton(
                  label: '-₹10',
                  onTap: () => _adjustBid(-10),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: _buildQuickBidButton(
                  label: 'Suggested',
                  onTap: () => _setBidToSuggested(),
                  isPrimary: true,
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: _buildQuickBidButton(
                  label: '+₹10',
                  onTap: () => _adjustBid(10),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
  
  Widget _buildQuickBidButton({
    required String label,
    required VoidCallback onTap,
    bool isPrimary = false,
  }) {
    return Material(
      color: isPrimary
          ? const Color(0xFF10B981).withOpacity(0.1)
          : const Color(0xFFF3F4F6),
      borderRadius: BorderRadius.circular(8),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(8),
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 12),
          alignment: Alignment.center,
          child: Text(
            label,
            style: TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w600,
              color: isPrimary
                  ? const Color(0xFF10B981)
                  : const Color(0xFF374151),
            ),
          ),
        ),
      ),
    );
  }
  
  void _adjustBid(double amount) {
    setState(() {
      currentBid = (currentBid + amount).clamp(minBid, maxBid);
      _bidAmountController.text = currentBid.toStringAsFixed(0);
    });
    HapticFeedback.lightImpact();
  }
  
  void _setBidToSuggested() {
    setState(() {
      currentBid = suggestedBid;
      _bidAmountController.text = suggestedBid.toStringAsFixed(0);
    });
    HapticFeedback.mediumImpact();
  }
  
  Widget _buildEarningsBreakdownCard() {
    final commission = currentBid * 0.15; // 15% commission
    final gst = commission * 0.18; // 18% GST on commission
    final netEarnings = currentBid - commission - gst;
    
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [
            const Color(0xFF10B981).withOpacity(0.1),
            const Color(0xFF059669).withOpacity(0.05),
          ],
        ),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFF10B981).withOpacity(0.3)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(Icons.account_balance_wallet, color: Color(0xFF10B981), size: 20),
              SizedBox(width: 8),
              Text(
                'Your Earnings',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          _buildEarningRow('Bid Amount', currentBid, isTotal: false),
          _buildEarningRow('Platform Fee (15%)', -commission, isNegative: true),
          _buildEarningRow('GST (18%)', -gst, isNegative: true),
          const Divider(height: 24),
          _buildEarningRow('You Earn', netEarnings, isTotal: true),
        ],
      ),
    );
  }
  
  Widget _buildEarningRow(String label, double amount, {bool isTotal = false, bool isNegative = false}) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            label,
            style: TextStyle(
              fontSize: isTotal ? 16 : 14,
              fontWeight: isTotal ? FontWeight.bold : FontWeight.normal,
              color: isTotal ? const Color(0xFF111827) : const Color(0xFF6B7280),
            ),
          ),
          Text(
            '${isNegative ? '-' : ''}₹${amount.abs().toStringAsFixed(0)}',
            style: TextStyle(
              fontSize: isTotal ? 20 : 14,
              fontWeight: isTotal ? FontWeight.bold : FontWeight.w600,
              color: isTotal
                  ? const Color(0xFF10B981)
                  : isNegative
                      ? const Color(0xFFEF4444)
                      : const Color(0xFF111827),
            ),
          ),
        ],
      ),
    );
  }
  
  Widget _buildMessageCard() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 10,
            offset: const Offset(0, 5),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Message to Customer (Optional)',
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _messageController,
            maxLines: 3,
            maxLength: 100,
            decoration: InputDecoration(
              hintText: 'e.g., "I\'m nearby and can pick you up immediately"',
              filled: true,
              fillColor: const Color(0xFFF9FAFB),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(12),
                borderSide: BorderSide.none,
              ),
              contentPadding: const EdgeInsets.all(16),
            ),
          ),
        ],
      ),
    );
  }
  
  Widget _buildSubmitButton() {
    return AnimatedBuilder(
      animation: _pulseController,
      builder: (context, child) {
        return Container(
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            boxShadow: [
              BoxShadow(
                color: const Color(0xFF10B981).withOpacity(0.4 * _pulseController.value),
                blurRadius: 20,
                spreadRadius: 5,
              ),
            ],
          ),
          child: SizedBox(
            width: double.infinity,
            height: 60,
            child: ElevatedButton(
              onPressed: isSubmitting ? null : _submitBid,
              style: ElevatedButton.styleFrom(
                backgroundColor: const Color(0xFF10B981),
                disabledBackgroundColor: const Color(0xFF9CA3AF),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(16),
                ),
                elevation: 0,
              ),
              child: isSubmitting
                  ? const SizedBox(
                      width: 24,
                      height: 24,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        valueColor: AlwaysStoppedAnimation<Color>(Colors.white),
                      ),
                    )
                  : const Text(
                      'Submit Bid',
                      style: TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.bold,
                        color: Colors.white,
                      ),
                    ),
            ),
          ),
        );
      },
    );
  }
  
  Future<void> _submitBid() async {
    if (isSubmitting) return;
    
    setState(() {
      isSubmitting = true;
    });
    
    HapticFeedback.heavyImpact();
    
    try {
      final response = await http.post(
        Uri.parse('${AppConfig.bidServiceUrl}/api/v1/bids/submit'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'ride_request_id': widget.rideRequest.id,
          'driver_id': AppConfig.driverId,
          'bid_amount': currentBid,
          'estimated_pickup_time': estimatedPickupTime,
          'message': _messageController.text,
        }),
      );
      
      if (response.statusCode == 201) {
        _showBidSubmittedSuccess();
      } else {
        _showError('Failed to submit bid: ${response.body}');
      }
    } catch (e) {
      _showError('Network error: $e');
    } finally {
      setState(() {
        isSubmitting = false;
      });
    }
  }
  
  void _showBidSubmittedSuccess() {
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) => Dialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
        child: Container(
          padding: const EdgeInsets.all(32),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 80,
                height: 80,
                decoration: BoxDecoration(
                  color: const Color(0xFF10B981).withOpacity(0.1),
                  shape: BoxShape.circle,
                ),
                child: const Icon(
                  Icons.check_circle,
                  color: Color(0xFF10B981),
                  size: 48,
                ),
              ),
              const SizedBox(height: 24),
              const Text(
                'Bid Submitted!',
                style: TextStyle(
                  fontSize: 24,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 12),
              Text(
                'Your bid of ₹${currentBid.toStringAsFixed(0)} has been submitted.',
                textAlign: TextAlign.center,
                style: const TextStyle(
                  fontSize: 14,
                  color: Color(0xFF6B7280),
                ),
              ),
              const SizedBox(height: 24),
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: () {
                    Navigator.pop(context);
                    Navigator.pop(context);
                  },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF10B981),
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                  child: const Text('Done'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
  
  void _showError(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: const Color(0xFFEF4444),
      ),
    );
  }
  
  void _showTimeoutDialog() {
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) => AlertDialog(
        title: const Text('Time\'s Up!'),
        content: const Text('The bidding deadline has passed.'),
        actions: [
          TextButton(
            onPressed: () {
              Navigator.pop(context);
              Navigator.pop(context);
            },
            child: const Text('OK'),
          ),
        ],
      ),
    );
  }
  
  void _navigateToBidAccepted(Map<String, dynamic> data) {
    // Navigate to ride accepted screen
    Navigator.pushReplacementNamed(
      context,
      '/ride/bid-accepted',
      arguments: data,
    );
  }
  
  void _showBidRejectedDialog(Map<String, dynamic> data) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Bid Not Selected'),
        content: Text(
          'Your bid was not selected.\nReason: ${data['reason']}\nYour rank: ${data['your_rank']}/${data['total_bids']}',
        ),
        actions: [
          TextButton(
            onPressed: () {
              Navigator.pop(context);
              Navigator.pop(context);
            },
            child: const Text('OK'),
          ),
        ],
      ),
    );
  }
  
  void _showRideCancelled() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Ride Cancelled'),
        content: const Text('The customer has cancelled this ride request.'),
        actions: [
          TextButton(
            onPressed: () {
              Navigator.pop(context);
              Navigator.pop(context);
            },
            child: const Text('OK'),
          ),
        ],
      ),
    );
  }
}

class RideRequestModel {
  final String id;
  final String pickupAddress;
  final String dropAddress;
  final double distanceKm;
  final int durationMin;
  final String vehicleType;
  final double estimatedFare;
  final DateTime bidDeadline;
  final String zoneId;
  
  RideRequestModel({
    required this.id,
    required this.pickupAddress,
    required this.dropAddress,
    required this.distanceKm,
    required this.durationMin,
    required this.vehicleType,
    required this.estimatedFare,
    required this.bidDeadline,
    required this.zoneId,
  });
  
  factory RideRequestModel.fromJson(Map<String, dynamic> json) {
    return RideRequestModel(
      id: json['ride_request_id'] ?? '',
      pickupAddress: json['pickup_location']['address'] ?? '',
      dropAddress: json['drop_location']['address'] ?? '',
      distanceKm: (json['distance_km'] ?? 0).toDouble(),
      durationMin: json['estimated_duration_min'] ?? 0,
      vehicleType: json['vehicle_type'] ?? 'SEDAN',
      estimatedFare: (json['estimated_fare'] ?? 0).toDouble(),
      bidDeadline: DateTime.parse(json['bid_deadline']),
      zoneId: 'zone_default', // Should come from location
    );
  }
}
