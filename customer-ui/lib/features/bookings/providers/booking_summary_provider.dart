import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:dio/dio.dart';

/// Booking type enum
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

/// Model for a single active booking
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
  final double? totalFare;
  final String? cargoType;
  final int? passengerCount;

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
    this.totalFare,
    this.cargoType,
    this.passengerCount,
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
      totalFare: json['total_fare']?.toDouble(),
      cargoType: json['cargo_type'],
      passengerCount: json['passenger_count'],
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

  factory BookingTypeSummary.fromJson(
    Map<String, dynamic> json,
    BookingType type,
  ) {
    final bookingsList = (json['bookings'] as List<dynamic>? ?? [])
        .map((b) => ActiveBooking.fromJson(b as Map<String, dynamic>, type))
        .toList();

    return BookingTypeSummary(
      type: type,
      bookings: bookingsList,
      count: json['count'] ?? 0,
      maxAllowed: json['max_allowed'] ?? 1,
      canBookMore: json['can_book_more'] ?? true,
      hasPending: json['has_pending'] ?? false,
      theme: BookingTypeTheme.fromType(type),
    );
  }
}

/// Complete booking summary state
class BookingSummaryState {
  final BookingTypeSummary passenger;
  final BookingTypeSummary cargo;
  final BookingTypeSummary passengerWithCargo;
  final int totalActive;
  final bool isLoading;
  final String? error;

  const BookingSummaryState({
    required this.passenger,
    required this.cargo,
    required this.passengerWithCargo,
    required this.totalActive,
    this.isLoading = false,
    this.error,
  });

  factory BookingSummaryState.initial() {
    return BookingSummaryState(
      passenger: BookingTypeSummary(
        type: BookingType.passenger,
        bookings: [],
        count: 0,
        maxAllowed: 2,
        canBookMore: true,
        hasPending: false,
        theme: BookingTypeTheme.passenger,
      ),
      cargo: BookingTypeSummary(
        type: BookingType.cargo,
        bookings: [],
        count: 0,
        maxAllowed: 1,
        canBookMore: true,
        hasPending: false,
        theme: BookingTypeTheme.cargo,
      ),
      passengerWithCargo: BookingTypeSummary(
        type: BookingType.passengerWithCargo,
        bookings: [],
        count: 0,
        maxAllowed: 1,
        canBookMore: true,
        hasPending: false,
        theme: BookingTypeTheme.passengerWithCargo,
      ),
      totalActive: 0,
      isLoading: true,
    );
  }

  factory BookingSummaryState.fromJson(Map<String, dynamic> json) {
    return BookingSummaryState(
      passenger: BookingTypeSummary.fromJson(
        json['passenger'] ?? {},
        BookingType.passenger,
      ),
      cargo: BookingTypeSummary.fromJson(
        json['cargo'] ?? {},
        BookingType.cargo,
      ),
      passengerWithCargo: BookingTypeSummary.fromJson(
        json['passenger_with_cargo'] ?? {},
        BookingType.passengerWithCargo,
      ),
      totalActive: json['total_active'] ?? 0,
      isLoading: false,
    );
  }

  BookingSummaryState copyWith({
    BookingTypeSummary? passenger,
    BookingTypeSummary? cargo,
    BookingTypeSummary? passengerWithCargo,
    int? totalActive,
    bool? isLoading,
    String? error,
  }) {
    return BookingSummaryState(
      passenger: passenger ?? this.passenger,
      cargo: cargo ?? this.cargo,
      passengerWithCargo: passengerWithCargo ?? this.passengerWithCargo,
      totalActive: totalActive ?? this.totalActive,
      isLoading: isLoading ?? this.isLoading,
      error: error,
    );
  }

  List<BookingTypeSummary> get allSummaries => [
        passenger,
        cargo,
        passengerWithCargo,
      ];
}

/// Booking summary notifier
class BookingSummaryNotifier extends StateNotifier<BookingSummaryState> {
  final Dio _dio;

  BookingSummaryNotifier(this._dio) : super(BookingSummaryState.initial()) {
    refresh();
  }

  Future<void> refresh() async {
    state = state.copyWith(isLoading: true, error: null);

    try {
      final response = await _dio.get('/booking/summary');

      if (response.statusCode == 200) {
        state = BookingSummaryState.fromJson(response.data);
      } else {
        state = state.copyWith(
          isLoading: false,
          error: 'Failed to load booking summary',
        );
      }
    } on DioException catch (e) {
      state = state.copyWith(
        isLoading: false,
        error: e.message ?? 'Network error',
      );
    } catch (e) {
      state = state.copyWith(
        isLoading: false,
        error: e.toString(),
      );
    }
  }

  Future<bool> canBook(BookingType type) async {
    try {
      final typeStr = _bookingTypeToString(type);
      final response = await _dio.get('/booking/can-book/$typeStr');

      if (response.statusCode == 200) {
        return response.data['can_create'] ?? false;
      }
      return false;
    } catch (e) {
      return false;
    }
  }

  String _bookingTypeToString(BookingType type) {
    switch (type) {
      case BookingType.passenger:
        return 'passenger';
      case BookingType.cargo:
        return 'cargo';
      case BookingType.passengerWithCargo:
        return 'passenger_with_cargo';
    }
  }
}

/// Provider for booking summary
final bookingSummaryProvider =
    StateNotifierProvider<BookingSummaryNotifier, BookingSummaryState>((ref) {
  // TODO: Get Dio instance from AppConfig
  final dio = Dio(BaseOptions(
    baseUrl: 'http://localhost:8006', // Replace with AppConfig.negotiatorBaseUrl
    headers: {
      'Content-Type': 'application/json',
    },
  ));

  return BookingSummaryNotifier(dio);
});

/// Provider to check if user can book a specific type
final canBookProvider = FutureProvider.family<bool, BookingType>((ref, type) async {
  final notifier = ref.read(bookingSummaryProvider.notifier);
  return notifier.canBook(type);
});

/// Provider for total active bookings count
final totalActiveBookingsProvider = Provider<int>((ref) {
  final summary = ref.watch(bookingSummaryProvider);
  return summary.totalActive;
});

/// Provider for specific booking type summary
final bookingTypeSummaryProvider =
    Provider.family<BookingTypeSummary, BookingType>((ref, type) {
  final summary = ref.watch(bookingSummaryProvider);
  switch (type) {
    case BookingType.passenger:
      return summary.passenger;
    case BookingType.cargo:
      return summary.cargo;
    case BookingType.passengerWithCargo:
      return summary.passengerWithCargo;
  }
});
