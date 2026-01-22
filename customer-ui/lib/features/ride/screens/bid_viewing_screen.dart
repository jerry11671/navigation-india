import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'dart:async';
import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';
import '../../../core/config/app_config.dart';

class BidViewingScreen extends StatefulWidget {
  final String rideRequestId;
  
  const BidViewingScreen({
    Key? key,
    required this.rideRequestId,
  }) : super(key: key);
  
  @override
  State<BidViewingScreen> createState() => _BidViewingScreenState();
}

class _BidViewingScreenState extends State<BidViewingScreen>
    with TickerProviderStateMixin {
  
  late AnimationController _pulseController;
  late AnimationController _slideController;
  late AnimationController _countdownController;
  late AnimationController _shimmerController;
  
  List<BidModel> bids = [];
  int countdownSeconds = 30;
  bool autoSelectEnabled = true;
  WebSocketChannel? _channel;
  Timer? _countdownTimer;
  
  // 120fps support - using vsync and optimized animations
  @override
  void initState() {
    super.initState();
    
    // Pulse animation for new bids (120fps capable)
    _pulseController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 800),
    )..repeat(reverse: true);
    
    // Slide-in animation for bid cards
    _slideController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 400),
    );
    
    // Countdown circular progress
    _countdownController = AnimationController(
      vsync: this,
      duration: Duration(seconds: countdownSeconds),
    )..forward();
    
    // Shimmer effect for loading
    _shimmerController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1500),
    )..repeat();
    
    _connectWebSocket();
    _startCountdownTimer();
  }
  
  void _connectWebSocket() {
    final wsUrl = AppConfig.bidServiceUrl
        .replaceFirst('http://', 'ws://')
        .replaceFirst('https://', 'wss://');
    
    final customerId = AppConfig.userId; // Get from auth
    
    _channel = WebSocketChannel.connect(
      Uri.parse('$wsUrl/ws/customer/$customerId'),
    );
    
    // Subscribe to ride updates
    _channel!.sink.add(jsonEncode({
      'type': 'SUBSCRIBE_RIDE',
      'ride_request_id': widget.rideRequestId,
    }));
    
    _channel!.stream.listen((message) {
      final data = jsonDecode(message);
      _handleWebSocketMessage(data);
    });
  }
  
  void _handleWebSocketMessage(Map<String, dynamic> data) {
    final type = data['type'];
    
    switch (type) {
      case 'NEW_BID':
        setState(() {
          bids.add(BidModel.fromJson(data));
          _triggerNewBidAnimation();
        });
        HapticFeedback.lightImpact();
        break;
        
      case 'BID_RANKING_UPDATE':
        setState(() {
          final topBids = (data['top_3_bids'] as List)
              .map((b) => BidModel.fromJson(b))
              .toList();
          // Update bids with new rankings
          for (var topBid in topBids) {
            final index = bids.indexWhere((b) => b.id == topBid.id);
            if (index != -1) {
              bids[index] = topBid;
            }
          }
          bids.sort((a, b) => a.rank.compareTo(b.rank));
          countdownSeconds = data['countdown_seconds'] ?? 0;
        });
        break;
        
      case 'DRIVER_MATCHED':
        // Navigate to driver matched screen
        _navigateToDriverMatched(data);
        break;
    }
  }
  
  void _triggerNewBidAnimation() {
    _slideController.reset();
    _slideController.forward();
  }
  
  void _startCountdownTimer() {
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (countdownSeconds > 0) {
        setState(() {
          countdownSeconds--;
        });
      } else {
        timer.cancel();
      }
    });
  }
  
  void _navigateToDriverMatched(Map<String, dynamic> data) {
    // Navigate to driver matched screen
    Navigator.pushReplacementNamed(
      context,
      '/ride/driver-matched',
      arguments: data,
    );
  }
  
  @override
  void dispose() {
    _pulseController.dispose();
    _slideController.dispose();
    _countdownController.dispose();
    _shimmerController.dispose();
    _countdownTimer?.cancel();
    _channel?.sink.close();
    super.dispose();
  }
  
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF5F7FA),
      body: CustomScrollView(
        physics: const BouncingScrollPhysics(), // iOS-style smooth bounce
        slivers: [
          // Animated header with countdown
          SliverAppBar(
            expandedHeight: 200,
            pinned: true,
            elevation: 0,
            backgroundColor: Colors.transparent,
            flexibleSpace: FlexibleSpaceBar(
              background: Container(
                decoration: const BoxDecoration(
                  gradient: LinearGradient(
                    colors: [Color(0xFF667eea), Color(0xFF764ba2)],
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
                          'Drivers Are Bidding!',
                          style: TextStyle(
                            color: Colors.white,
                            fontSize: 28,
                            fontWeight: FontWeight.bold,
                            letterSpacing: 0.5,
                          ),
                        ),
                        const SizedBox(height: 20),
                        // Circular countdown timer with 120fps animation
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
                        Text(
                          '${bids.length} bids received',
                          style: TextStyle(
                            color: Colors.white.withOpacity(0.9),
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
          
          // Bid list with 120fps slide animations
          SliverPadding(
            padding: const EdgeInsets.all(16),
            sliver: bids.isEmpty
                ? SliverToBoxAdapter(
                    child: _buildEmptyState(),
                  )
                : SliverList(
                    delegate: SliverChildBuilderDelegate(
                      (context, index) {
                        final bid = bids[index];
                        
                        return SlideTransition(
                          position: Tween<Offset>(
                            begin: const Offset(1, 0),
                            end: Offset.zero,
                          ).animate(CurvedAnimation(
                            parent: _slideController,
                            curve: Curves.easeOutCubic,
                          )),
                          child: FadeTransition(
                            opacity: _slideController,
                            child: _buildBidCard(bid, index),
                          ),
                        );
                      },
                      childCount: bids.length,
                    ),
                  ),
          ),
        ],
      ),
      
      // Auto-select toggle at bottom
      bottomNavigationBar: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: Colors.white,
          boxShadow: [
            BoxShadow(
              color: Colors.black.withOpacity(0.05),
              blurRadius: 10,
              offset: const Offset(0, -5),
            ),
          ],
        ),
        child: SafeArea(
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Auto-select best bid',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.w500),
              ),
              Switch(
                value: autoSelectEnabled,
                activeColor: const Color(0xFF667eea),
                onChanged: (value) {
                  setState(() {
                    autoSelectEnabled = value;
                  });
                },
              ),
            ],
          ),
        ),
      ),
    );
  }
  
  Widget _buildEmptyState() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const SizedBox(height: 60),
          // Shimmer loading animation
          AnimatedBuilder(
            animation: _shimmerController,
            builder: (context, child) {
              return ShaderMask(
                shaderCallback: (bounds) {
                  return LinearGradient(
                    colors: const [
                      Color(0xFFE0E0E0),
                      Color(0xFFF5F5F5),
                      Color(0xFFE0E0E0),
                    ],
                    stops: [
                      _shimmerController.value - 0.3,
                      _shimmerController.value,
                      _shimmerController.value + 0.3,
                    ],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ).createShader(bounds);
                },
                child: const Icon(
                  Icons.hourglass_empty,
                  size: 80,
                  color: Colors.white,
                ),
              );
            },
          ),
          const SizedBox(height: 20),
          const Text(
            'Waiting for bids...',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.w600,
              color: Color(0xFF666666),
            ),
          ),
          const SizedBox(height: 8),
          const Text(
            'Nearby drivers will bid on your ride',
            style: TextStyle(
              fontSize: 14,
              color: Color(0xFF999999),
            ),
          ),
        ],
      ),
    );
  }
  
  Widget _buildBidCard(BidModel bid, int index) {
    final isTopBid = index == 0;
    
    return Container(
      margin: const EdgeInsets.only(bottom: 16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: isTopBid
            ? Border.all(color: const Color(0xFF667eea), width: 2)
            : null,
        boxShadow: [
          BoxShadow(
            color: isTopBid
                ? const Color(0xFF667eea).withOpacity(0.3)
                : Colors.black.withOpacity(0.05),
            blurRadius: isTopBid ? 15 : 10,
            offset: const Offset(0, 5),
          ),
        ],
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: () => _acceptBid(bid),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: [
                // Driver avatar with pulse animation
                AnimatedBuilder(
                  animation: isTopBid ? _pulseController : const AlwaysStoppedAnimation(0),
                  builder: (context, child) {
                    return Container(
                      width: 60,
                      height: 60,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        boxShadow: isTopBid
                            ? [
                                BoxShadow(
                                  color: const Color(0xFF667eea).withOpacity(
                                    0.5 * _pulseController.value,
                                  ),
                                  blurRadius: 20,
                                  spreadRadius: 5,
                                ),
                              ]
                            : [],
                      ),
                      child: CircleAvatar(
                        backgroundImage: NetworkImage(bid.driverPhotoUrl),
                        child: bid.driverPhotoUrl.isEmpty
                            ? const Icon(Icons.person, size: 30)
                            : null,
                      ),
                    );
                  },
                ),
                const SizedBox(width: 16),
                
                // Driver details
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Flexible(
                            child: Text(
                              bid.driverName,
                              style: const TextStyle(
                                fontSize: 18,
                                fontWeight: FontWeight.bold,
                              ),
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                          if (isTopBid) ...[
                            const SizedBox(width: 8),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 8,
                                vertical: 4,
                              ),
                              decoration: BoxDecoration(
                                color: const Color(0xFF667eea),
                                borderRadius: BorderRadius.circular(12),
                              ),
                              child: const Text(
                                'BEST',
                                style: TextStyle(
                                  color: Colors.white,
                                  fontSize: 12,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ),
                          ],
                        ],
                      ),
                      const SizedBox(height: 4),
                      Row(
                        children: [
                          const Icon(Icons.star, color: Color(0xFFF59E0B), size: 16),
                          const SizedBox(width: 4),
                          Text('${bid.driverRating.toStringAsFixed(1)}'),
                          const SizedBox(width: 16),
                          const Icon(Icons.local_taxi, size: 16, color: Color(0xFF6B7280)),
                          const SizedBox(width: 4),
                          Flexible(
                            child: Text(
                              bid.vehicleModel,
                              style: const TextStyle(fontSize: 12, color: Color(0xFF6B7280)),
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 4),
                      Text(
                        '${bid.estimatedPickupTime} min away',
                        style: const TextStyle(
                          color: Color(0xFF9CA3AF),
                          fontSize: 12,
                        ),
                      ),
                    ],
                  ),
                ),
                
                // Bid amount (prominent)
                Column(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Text(
                      '₹${bid.bidAmount.toStringAsFixed(0)}',
                      style: const TextStyle(
                        fontSize: 24,
                        fontWeight: FontWeight.bold,
                        color: Color(0xFF667eea),
                      ),
                    ),
                    if (index == 0)
                      const Text(
                        'Lowest',
                        style: TextStyle(
                          fontSize: 12,
                          color: Color(0xFF10B981),
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
  
  void _acceptBid(BidModel bid) {
    // Show confirmation dialog with smooth animation
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: const Text('Accept Bid?'),
        content: Text(
          'Accept ${bid.driverName}\'s bid of ₹${bid.bidAmount.toStringAsFixed(0)}?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () {
              Navigator.pop(context);
              _confirmBidAcceptance(bid);
            },
            style: ElevatedButton.styleFrom(
              backgroundColor: const Color(0xFF667eea),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(8),
              ),
            ),
            child: const Text('Accept'),
          ),
        ],
      ),
    );
  }
  
  void _confirmBidAcceptance(BidModel bid) {
    // Send acceptance via WebSocket or API
    _channel?.sink.add(jsonEncode({
      'type': 'ACCEPT_BID',
      'bid_id': bid.id,
    }));
    
    HapticFeedback.mediumImpact();
  }
}

class BidModel {
  final String id;
  final String driverName;
  final double driverRating;
  final String driverPhotoUrl;
  final double bidAmount;
  final int estimatedPickupTime;
  final String vehicleModel;
  final String vehicleNumber;
  final int rank;
  
  BidModel({
    required this.id,
    required this.driverName,
    required this.driverRating,
    required this.driverPhotoUrl,
    required this.bidAmount,
    required this.estimatedPickupTime,
    required this.vehicleModel,
    required this.vehicleNumber,
    required this.rank,
  });
  
  factory BidModel.fromJson(Map<String, dynamic> json) {
    return BidModel(
      id: json['bid_id'] ?? json['id'] ?? '',
      driverName: json['driver_name'] ?? 'Unknown Driver',
      driverRating: (json['driver_rating'] ?? 0).toDouble(),
      driverPhotoUrl: json['driver_photo_url'] ?? '',
      bidAmount: (json['bid_amount'] ?? json['amount'] ?? 0).toDouble(),
      estimatedPickupTime: json['estimated_pickup_time'] ?? json['eta'] ?? 0,
      vehicleModel: json['vehicle_model'] ?? 'Unknown Vehicle',
      vehicleNumber: json['vehicle_number'] ?? '',
      rank: json['rank'] ?? 0,
    );
  }
}
