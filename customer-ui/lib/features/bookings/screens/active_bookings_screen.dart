import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Booking type enum matching backend
enum BookingType {
  passenger,
  cargo,
  passengerWithCargo,
}

/// Booking status enum
enum BookingStatus {
  pending,
  searchingDriver,
  driverAssigned,
  driverEnRoute,
  inProgress,
  completed,
  cancelled,
  timedOut,
}

/// Color themes for each booking type
class BookingTypeTheme {
  final Color primary;
  final Color secondary;
  final Color accent;
  final Color gradientStart;
  final Color gradientEnd;
  final IconData icon;
  final String label;
  final String description;

  const BookingTypeTheme({
    required this.primary,
    required this.secondary,
    required this.accent,
    required this.gradientStart,
    required this.gradientEnd,
    required this.icon,
    required this.label,
    required this.description,
  });

  static const passenger = BookingTypeTheme(
    primary: Color(0xFF2196F3),
    secondary: Color(0xFFBBDEFB),
    accent: Color(0xFF1565C0),
    gradientStart: Color(0xFF42A5F5),
    gradientEnd: Color(0xFF1976D2),
    icon: Icons.directions_car,
    label: 'Passenger Rides',
    description: 'Book a ride for yourself',
  );

  static const cargo = BookingTypeTheme(
    primary: Color(0xFFFF9800),
    secondary: Color(0xFFFFE0B2),
    accent: Color(0xFFE65100),
    gradientStart: Color(0xFFFFA726),
    gradientEnd: Color(0xFFF57C00),
    icon: Icons.local_shipping,
    label: 'Cargo Delivery',
    description: 'Send packages without traveling',
  );

  static const passengerWithCargo = BookingTypeTheme(
    primary: Color(0xFF9C27B0),
    secondary: Color(0xFFE1BEE7),
    accent: Color(0xFF6A1B9A),
    gradientStart: Color(0xFFAB47BC),
    gradientEnd: Color(0xFF7B1FA2),
    icon: Icons.airport_shuttle,
    label: 'Travel with Cargo',
    description: 'Travel along with your cargo',
  );

  static BookingTypeTheme fromType(BookingType type) {
    switch (type) {
      case BookingType.passenger:
        return passenger;
      case BookingType.cargo:
        return cargo;
      case BookingType.passengerWithCargo:
        return passengerWithCargo;
    }
  }
}

/// Model for a single booking
class ActiveBooking {
  final String bookingId;
  final BookingType type;
  final BookingStatus status;
  final bool isConfirmed;
  final bool isPending;
  final DateTime createdAt;
  final DateTime timeoutAt;
  final int timeRemainingSeconds;
  final String? vehicleName;
  final String? driverName;
  final String? pickupAddress;
  final String? dropAddress;

  const ActiveBooking({
    required this.bookingId,
    required this.type,
    required this.status,
    required this.isConfirmed,
    required this.isPending,
    required this.createdAt,
    required this.timeoutAt,
    required this.timeRemainingSeconds,
    this.vehicleName,
    this.driverName,
    this.pickupAddress,
    this.dropAddress,
  });

  factory ActiveBooking.fromJson(Map<String, dynamic> json, BookingType type) {
    return ActiveBooking(
      bookingId: json['booking_id'] ?? '',
      type: type,
      status: _parseStatus(json['status'] ?? ''),
      isConfirmed: json['is_confirmed'] ?? false,
      isPending: json['is_pending'] ?? true,
      createdAt: DateTime.parse(json['created_at'] ?? DateTime.now().toIso8601String()),
      timeoutAt: DateTime.parse(json['timeout_at'] ?? DateTime.now().toIso8601String()),
      timeRemainingSeconds: json['time_remaining_seconds'] ?? 0,
      vehicleName: json['vehicle_name'],
      driverName: json['driver_name'],
      pickupAddress: json['pickup_address'],
      dropAddress: json['drop_address'],
    );
  }

  static BookingStatus _parseStatus(String status) {
    switch (status) {
      case 'pending':
        return BookingStatus.pending;
      case 'searching_driver':
        return BookingStatus.searchingDriver;
      case 'driver_assigned':
        return BookingStatus.driverAssigned;
      case 'driver_en_route':
        return BookingStatus.driverEnRoute;
      case 'in_progress':
        return BookingStatus.inProgress;
      case 'completed':
        return BookingStatus.completed;
      case 'cancelled':
        return BookingStatus.cancelled;
      case 'timed_out':
        return BookingStatus.timedOut;
      default:
        return BookingStatus.pending;
    }
  }
}

/// Model for booking type summary
class BookingTypeSummary {
  final BookingType type;
  final List<ActiveBooking> bookings;
  final int count;
  final int maxAllowed;
  final bool canBookMore;
  final bool hasPending;
  final BookingTypeTheme theme;

  const BookingTypeSummary({
    required this.type,
    required this.bookings,
    required this.count,
    required this.maxAllowed,
    required this.canBookMore,
    required this.hasPending,
    required this.theme,
  });

  int get availableSlots => maxAllowed - count;
}

/// Active Bookings Screen - Beautiful tile-based UI
class ActiveBookingsScreen extends ConsumerStatefulWidget {
  const ActiveBookingsScreen({super.key});

  @override
  ConsumerState<ActiveBookingsScreen> createState() => _ActiveBookingsScreenState();
}

class _ActiveBookingsScreenState extends ConsumerState<ActiveBookingsScreen>
    with TickerProviderStateMixin {
  late AnimationController _pulseController;
  late Animation<double> _pulseAnimation;

  // Mock data for demonstration
  late List<BookingTypeSummary> _summaries;

  @override
  void initState() {
    super.initState();
    _pulseController = AnimationController(
      duration: const Duration(milliseconds: 1500),
      vsync: this,
    )..repeat(reverse: true);

    _pulseAnimation = Tween<double>(begin: 1.0, end: 1.05).animate(
      CurvedAnimation(parent: _pulseController, curve: Curves.easeInOut),
    );

    // Initialize with mock data
    _summaries = _getMockSummaries();
  }

  @override
  void dispose() {
    _pulseController.dispose();
    super.dispose();
  }

  List<BookingTypeSummary> _getMockSummaries() {
    return [
      BookingTypeSummary(
        type: BookingType.passenger,
        bookings: [
          ActiveBooking(
            bookingId: 'BK001',
            type: BookingType.passenger,
            status: BookingStatus.driverEnRoute,
            isConfirmed: true,
            isPending: false,
            createdAt: DateTime.now().subtract(const Duration(minutes: 15)),
            timeoutAt: DateTime.now().add(const Duration(minutes: 45)),
            timeRemainingSeconds: 2700,
            vehicleName: 'Sedan',
            driverName: 'Rajesh Kumar',
            pickupAddress: 'MG Road, Bangalore',
            dropAddress: 'Koramangala, Bangalore',
          ),
        ],
        count: 1,
        maxAllowed: 2,
        canBookMore: true,
        hasPending: false,
        theme: BookingTypeTheme.passenger,
      ),
      BookingTypeSummary(
        type: BookingType.cargo,
        bookings: [],
        count: 0,
        maxAllowed: 1,
        canBookMore: true,
        hasPending: false,
        theme: BookingTypeTheme.cargo,
      ),
      BookingTypeSummary(
        type: BookingType.passengerWithCargo,
        bookings: [],
        count: 0,
        maxAllowed: 1,
        canBookMore: true,
        hasPending: false,
        theme: BookingTypeTheme.passengerWithCargo,
      ),
    ];
  }

  @override
  Widget build(BuildContext context) {
    final totalActive = _summaries.fold<int>(0, (sum, s) => sum + s.count);

    return Scaffold(
      backgroundColor: const Color(0xFF0A0E21),
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        title: const Text(
          'My Bookings',
          style: TextStyle(
            color: Colors.white,
            fontSize: 24,
            fontWeight: FontWeight.bold,
          ),
        ),
        actions: [
          Container(
            margin: const EdgeInsets.only(right: 16),
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
            decoration: BoxDecoration(
              color: Colors.white.withOpacity(0.1),
              borderRadius: BorderRadius.circular(20),
            ),
            child: Row(
              children: [
                const Icon(Icons.bookmark, color: Colors.white70, size: 18),
                const SizedBox(width: 6),
                Text(
                  '$totalActive Active',
                  style: const TextStyle(
                    color: Colors.white70,
                    fontSize: 14,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Summary Cards Row
              _buildSummaryRow(),
              const SizedBox(height: 24),

              // Booking Type Tiles
              ..._summaries.map((summary) => _buildBookingTypeTile(summary)),

              const SizedBox(height: 24),

              // Quick Actions
              _buildQuickActions(),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildSummaryRow() {
    return Row(
      children: [
        Expanded(
          child: _buildMiniSummaryCard(
            'Passenger',
            _summaries[0].count,
            _summaries[0].maxAllowed,
            BookingTypeTheme.passenger.primary,
            Icons.directions_car,
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: _buildMiniSummaryCard(
            'Cargo',
            _summaries[1].count,
            _summaries[1].maxAllowed,
            BookingTypeTheme.cargo.primary,
            Icons.local_shipping,
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: _buildMiniSummaryCard(
            'Combined',
            _summaries[2].count,
            _summaries[2].maxAllowed,
            BookingTypeTheme.passengerWithCargo.primary,
            Icons.airport_shuttle,
          ),
        ),
      ],
    );
  }

  Widget _buildMiniSummaryCard(
    String label,
    int count,
    int max,
    Color color,
    IconData icon,
  ) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            color.withOpacity(0.3),
            color.withOpacity(0.1),
          ],
        ),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: color.withOpacity(0.3)),
      ),
      child: Column(
        children: [
          Icon(icon, color: color, size: 28),
          const SizedBox(height: 8),
          Text(
            '$count/$max',
            style: TextStyle(
              color: color,
              fontSize: 20,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            label,
            style: TextStyle(
              color: Colors.white.withOpacity(0.7),
              fontSize: 12,
            ),
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
  }

  Widget _buildBookingTypeTile(BookingTypeSummary summary) {
    final theme = summary.theme;
    final hasBookings = summary.bookings.isNotEmpty;

    return AnimatedBuilder(
      animation: _pulseAnimation,
      builder: (context, child) {
        return Transform.scale(
          scale: summary.hasPending ? _pulseAnimation.value : 1.0,
          child: child,
        );
      },
      child: Container(
        margin: const EdgeInsets.only(bottom: 16),
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [
              theme.gradientStart.withOpacity(hasBookings ? 0.25 : 0.1),
              theme.gradientEnd.withOpacity(hasBookings ? 0.15 : 0.05),
            ],
          ),
          borderRadius: BorderRadius.circular(20),
          border: Border.all(
            color: theme.primary.withOpacity(hasBookings ? 0.5 : 0.2),
            width: hasBookings ? 2 : 1,
          ),
          boxShadow: hasBookings
              ? [
                  BoxShadow(
                    color: theme.primary.withOpacity(0.3),
                    blurRadius: 20,
                    offset: const Offset(0, 8),
                  ),
                ]
              : null,
        ),
        child: Column(
          children: [
            // Header
            Padding(
              padding: const EdgeInsets.all(20),
              child: Row(
                children: [
                  // Icon with glow effect
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      gradient: LinearGradient(
                        colors: [theme.gradientStart, theme.gradientEnd],
                      ),
                      borderRadius: BorderRadius.circular(14),
                      boxShadow: [
                        BoxShadow(
                          color: theme.primary.withOpacity(0.4),
                          blurRadius: 12,
                          offset: const Offset(0, 4),
                        ),
                      ],
                    ),
                    child: Icon(theme.icon, color: Colors.white, size: 28),
                  ),
                  const SizedBox(width: 16),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          theme.label,
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 18,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          theme.description,
                          style: TextStyle(
                            color: Colors.white.withOpacity(0.6),
                            fontSize: 13,
                          ),
                        ),
                      ],
                    ),
                  ),
                  // Status indicator
                  _buildStatusBadge(summary),
                ],
              ),
            ),

            // Active bookings list
            if (hasBookings) ...[
              const Divider(color: Colors.white12, height: 1),
              ...summary.bookings.map((booking) => _buildBookingCard(booking, theme)),
            ],

            // Book button
            if (summary.canBookMore)
              Padding(
                padding: const EdgeInsets.all(16),
                child: SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    onPressed: () => _onBookPressed(summary.type),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: theme.primary,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                      elevation: 0,
                    ),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        const Icon(Icons.add_circle_outline, size: 20),
                        const SizedBox(width: 8),
                        Text(
                          hasBookings ? 'Book Another' : 'Book Now',
                          style: const TextStyle(
                            fontSize: 15,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              )
            else if (!hasBookings)
              Padding(
                padding: const EdgeInsets.all(16),
                child: Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: Colors.white.withOpacity(0.05),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Row(
                    children: [
                      Icon(
                        Icons.info_outline,
                        color: Colors.white.withOpacity(0.5),
                        size: 20,
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          'No active ${theme.label.toLowerCase()}',
                          style: TextStyle(
                            color: Colors.white.withOpacity(0.5),
                            fontSize: 14,
                          ),
                        ),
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

  Widget _buildStatusBadge(BookingTypeSummary summary) {
    if (summary.hasPending) {
      return Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
        decoration: BoxDecoration(
          color: Colors.amber.withOpacity(0.2),
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: Colors.amber.withOpacity(0.5)),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            SizedBox(
              width: 12,
              height: 12,
              child: CircularProgressIndicator(
                strokeWidth: 2,
                valueColor: AlwaysStoppedAnimation<Color>(Colors.amber),
              ),
            ),
            const SizedBox(width: 6),
            const Text(
              'Searching',
              style: TextStyle(
                color: Colors.amber,
                fontSize: 12,
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
        ),
      );
    }

    if (summary.count > 0) {
      return Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
        decoration: BoxDecoration(
          color: Colors.green.withOpacity(0.2),
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: Colors.green.withOpacity(0.5)),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.check_circle, color: Colors.green, size: 14),
            const SizedBox(width: 6),
            Text(
              '${summary.count} Active',
              style: const TextStyle(
                color: Colors.green,
                fontSize: 12,
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
        ),
      );
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        color: Colors.white.withOpacity(0.1),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        '${summary.availableSlots} Available',
        style: TextStyle(
          color: Colors.white.withOpacity(0.6),
          fontSize: 12,
          fontWeight: FontWeight.w500,
        ),
      ),
    );
  }

  Widget _buildBookingCard(ActiveBooking booking, BookingTypeTheme theme) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        border: Border(
          bottom: BorderSide(color: Colors.white.withOpacity(0.05)),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Status row
          Row(
            children: [
              _buildBookingStatusChip(booking),
              const Spacer(),
              Text(
                booking.bookingId,
                style: TextStyle(
                  color: Colors.white.withOpacity(0.4),
                  fontSize: 12,
                  fontFamily: 'monospace',
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),

          // Vehicle and driver info
          if (booking.vehicleName != null || booking.driverName != null)
            Row(
              children: [
                if (booking.vehicleName != null) ...[
                  Icon(Icons.directions_car, color: theme.primary, size: 16),
                  const SizedBox(width: 6),
                  Text(
                    booking.vehicleName!,
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 14,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ],
                if (booking.vehicleName != null && booking.driverName != null)
                  Container(
                    margin: const EdgeInsets.symmetric(horizontal: 12),
                    width: 1,
                    height: 16,
                    color: Colors.white24,
                  ),
                if (booking.driverName != null) ...[
                  Icon(Icons.person, color: theme.primary, size: 16),
                  const SizedBox(width: 6),
                  Text(
                    booking.driverName!,
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 14,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ],
              ],
            ),

          // Location info
          if (booking.pickupAddress != null || booking.dropAddress != null) ...[
            const SizedBox(height: 12),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Column(
                  children: [
                    Container(
                      width: 10,
                      height: 10,
                      decoration: BoxDecoration(
                        color: Colors.green,
                        shape: BoxShape.circle,
                        border: Border.all(color: Colors.white, width: 2),
                      ),
                    ),
                    Container(
                      width: 2,
                      height: 24,
                      color: Colors.white24,
                    ),
                    Container(
                      width: 10,
                      height: 10,
                      decoration: BoxDecoration(
                        color: Colors.red,
                        shape: BoxShape.circle,
                        border: Border.all(color: Colors.white, width: 2),
                      ),
                    ),
                  ],
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        booking.pickupAddress ?? 'Pickup location',
                        style: TextStyle(
                          color: Colors.white.withOpacity(0.8),
                          fontSize: 13,
                        ),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                      const SizedBox(height: 16),
                      Text(
                        booking.dropAddress ?? 'Drop location',
                        style: TextStyle(
                          color: Colors.white.withOpacity(0.8),
                          fontSize: 13,
                        ),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ],

          // Action buttons
          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () => _onTrackPressed(booking),
                  icon: const Icon(Icons.location_on, size: 18),
                  label: const Text('Track'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: theme.primary,
                    side: BorderSide(color: theme.primary.withOpacity(0.5)),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(10),
                    ),
                    padding: const EdgeInsets.symmetric(vertical: 10),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () => _onCancelPressed(booking),
                  icon: const Icon(Icons.close, size: 18),
                  label: const Text('Cancel'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: Colors.red.shade300,
                    side: BorderSide(color: Colors.red.shade300.withOpacity(0.5)),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(10),
                    ),
                    padding: const EdgeInsets.symmetric(vertical: 10),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildBookingStatusChip(ActiveBooking booking) {
    Color color;
    String label;
    IconData icon;

    switch (booking.status) {
      case BookingStatus.pending:
      case BookingStatus.searchingDriver:
        color = Colors.amber;
        label = 'Finding Driver';
        icon = Icons.search;
        break;
      case BookingStatus.driverAssigned:
        color = Colors.blue;
        label = 'Driver Assigned';
        icon = Icons.person_pin;
        break;
      case BookingStatus.driverEnRoute:
        color = Colors.green;
        label = 'Driver En Route';
        icon = Icons.directions_car;
        break;
      case BookingStatus.inProgress:
        color = Colors.purple;
        label = 'In Progress';
        icon = Icons.play_arrow;
        break;
      default:
        color = Colors.grey;
        label = 'Unknown';
        icon = Icons.help_outline;
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: color.withOpacity(0.15),
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: color.withOpacity(0.3)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, color: color, size: 14),
          const SizedBox(width: 6),
          Text(
            label,
            style: TextStyle(
              color: color,
              fontSize: 12,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildQuickActions() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Quick Actions',
          style: TextStyle(
            color: Colors.white.withOpacity(0.8),
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            Expanded(
              child: _buildQuickActionButton(
                'View History',
                Icons.history,
                Colors.teal,
                () {},
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: _buildQuickActionButton(
                'Support',
                Icons.headset_mic,
                Colors.indigo,
                () {},
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildQuickActionButton(
    String label,
    IconData icon,
    Color color,
    VoidCallback onPressed,
  ) {
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onPressed,
        borderRadius: BorderRadius.circular(12),
        child: Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: color.withOpacity(0.1),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: color.withOpacity(0.2)),
          ),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(icon, color: color, size: 20),
              const SizedBox(width: 8),
              Text(
                label,
                style: TextStyle(
                  color: color,
                  fontSize: 14,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _onBookPressed(BookingType type) {
    // Navigate to booking screen with type
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Book ${type.name} ride'),
        backgroundColor: BookingTypeTheme.fromType(type).primary,
      ),
    );
  }

  void _onTrackPressed(ActiveBooking booking) {
    // Navigate to tracking screen
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Track booking ${booking.bookingId}'),
      ),
    );
  }

  void _onCancelPressed(ActiveBooking booking) {
    // Show cancel confirmation
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: const Color(0xFF1A1F36),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: const Text(
          'Cancel Booking?',
          style: TextStyle(color: Colors.white),
        ),
        content: Text(
          'Are you sure you want to cancel booking ${booking.bookingId}? Cancellation charges may apply.',
          style: TextStyle(color: Colors.white.withOpacity(0.7)),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('No, Keep It'),
          ),
          ElevatedButton(
            onPressed: () {
              Navigator.pop(context);
              // Cancel booking
            },
            style: ElevatedButton.styleFrom(
              backgroundColor: Colors.red,
            ),
            child: const Text('Yes, Cancel'),
          ),
        ],
      ),
    );
  }
}
