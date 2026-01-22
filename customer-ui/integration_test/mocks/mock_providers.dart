import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Mock booking summary state
class MockBookingSummaryState {
  final int passengerCount;
  final int passengerMax;
  final bool passengerCanBook;
  final bool passengerHasPending;
  
  final int cargoCount;
  final int cargoMax;
  final bool cargoCanBook;
  final bool cargoHasPending;
  
  final int passengerCargoCount;
  final int passengerCargoMax;
  final bool passengerCargoCanBook;
  final bool passengerCargoHasPending;
  
  final int totalActive;
  final bool isLoading;

  const MockBookingSummaryState({
    this.passengerCount = 1,
    this.passengerMax = 2,
    this.passengerCanBook = true,
    this.passengerHasPending = false,
    this.cargoCount = 0,
    this.cargoMax = 1,
    this.cargoCanBook = true,
    this.cargoHasPending = false,
    this.passengerCargoCount = 0,
    this.passengerCargoMax = 1,
    this.passengerCargoCanBook = true,
    this.passengerCargoHasPending = false,
    this.totalActive = 1,
    this.isLoading = false,
  });
}

/// Mock booking summary provider
final mockBookingSummaryProvider = StateProvider<MockBookingSummaryState>((ref) {
  return const MockBookingSummaryState();
});

/// Mock vehicle list provider
final mockVehicleListProvider = StateProvider<List<MockVehicle>>((ref) {
  return [
    // Phase 1: Basic
    MockVehicle(id: 'bike_standard', name: 'Bike', phase: 1, baseFare: 25),
    MockVehicle(id: 'auto_standard', name: 'Auto', phase: 1, baseFare: 35),
    MockVehicle(id: 'sedan_standard', name: 'Sedan', phase: 1, baseFare: 80),
    // Phase 2: Premium
    MockVehicle(id: 'suv_premium', name: 'SUV Premium', phase: 2, baseFare: 150),
    MockVehicle(id: 'van_12_seater', name: 'Van 12-Seater', phase: 2, baseFare: 200),
    MockVehicle(id: 'bus_32_seater', name: 'Bus 32-Seater', phase: 2, baseFare: 500),
    // Phase 3: Cargo
    MockVehicle(id: 'cargo_light', name: 'Light Cargo', phase: 3, baseFare: 100),
    MockVehicle(id: 'cargo_medium', name: 'Medium Cargo', phase: 3, baseFare: 200),
    MockVehicle(id: 'cargo_heavy', name: 'Heavy Cargo', phase: 3, baseFare: 400),
    // Phase 4: Rental
    MockVehicle(id: 'rental_hourly', name: 'Hourly Rental', phase: 4, baseFare: 150),
    MockVehicle(id: 'rental_self_drive', name: 'Self-Drive', phase: 4, baseFare: 500),
    MockVehicle(id: 'rental_outstation', name: 'Outstation', phase: 4, baseFare: 2000),
    // Phase 5: Specialized
    MockVehicle(id: 'jcb_standard', name: 'JCB', phase: 5, baseFare: 1500),
    MockVehicle(id: 'crane_mobile', name: 'Mobile Crane', phase: 5, baseFare: 3000),
    MockVehicle(id: 'ambulance_basic', name: 'Ambulance', phase: 5, baseFare: 500),
  ];
});

/// Mock vehicle model
class MockVehicle {
  final String id;
  final String name;
  final int phase;
  final double baseFare;

  const MockVehicle({
    required this.id,
    required this.name,
    required this.phase,
    required this.baseFare,
  });
}

/// Mock active booking model
class MockActiveBooking {
  final String bookingId;
  final String bookingType;
  final String status;
  final bool isConfirmed;
  final bool isPending;
  final String? vehicleName;
  final String? driverName;

  const MockActiveBooking({
    required this.bookingId,
    required this.bookingType,
    required this.status,
    required this.isConfirmed,
    required this.isPending,
    this.vehicleName,
    this.driverName,
  });
}

/// Mock active bookings provider
final mockActiveBookingsProvider = StateProvider<List<MockActiveBooking>>((ref) {
  return [
    const MockActiveBooking(
      bookingId: 'BK001',
      bookingType: 'passenger',
      status: 'driver_en_route',
      isConfirmed: true,
      isPending: false,
      vehicleName: 'Sedan',
      driverName: 'Rajesh Kumar',
    ),
  ];
});

/// Mock can-book check provider
final mockCanBookProvider = FutureProvider.family<bool, String>((ref, bookingType) async {
  final summary = ref.read(mockBookingSummaryProvider);
  
  switch (bookingType) {
    case 'passenger':
      return summary.passengerCanBook;
    case 'cargo':
      return summary.cargoCanBook;
    case 'passenger_with_cargo':
      return summary.passengerCargoCanBook;
    default:
      return false;
  }
});

/// All mock provider overrides for testing
final List<Override> mockProviderOverrides = [
  // Add any provider overrides here
];
