import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Mock driver state
class MockDriverState {
  final String driverId;
  final String name;
  final double rating;
  final bool isPremium;
  final bool isOnline;
  final bool isFrozen;
  final double walletBalance;
  final int todayRides;
  final double todayEarnings;

  const MockDriverState({
    this.driverId = 'DRV001',
    this.name = 'Rajesh Kumar',
    this.rating = 4.9,
    this.isPremium = true,
    this.isOnline = true,
    this.isFrozen = false,
    this.walletBalance = 12450.0,
    this.todayRides = 12,
    this.todayEarnings = 2450.0,
  });
}

/// Mock certification state
class MockCertificationState {
  final bool isValid;
  final DateTime? validUntil;
  final double progressPercent;
  final int hoursCompleted;
  final int hoursRequired;
  final String enforcementLevel; // none, reminder, mandatory, lockout

  const MockCertificationState({
    this.isValid = true,
    this.validUntil,
    this.progressPercent = 75.0,
    this.hoursCompleted = 30,
    this.hoursRequired = 40,
    this.enforcementLevel = 'none',
  });
}

/// Mock ride request
class MockRideRequest {
  final String requestId;
  final String bookingType; // passenger, cargo, passenger_with_cargo
  final String pickupAddress;
  final String dropAddress;
  final double distanceKm;
  final double minBid;
  final double maxBid;
  final DateTime expiresAt;

  const MockRideRequest({
    required this.requestId,
    required this.bookingType,
    required this.pickupAddress,
    required this.dropAddress,
    required this.distanceKm,
    required this.minBid,
    required this.maxBid,
    required this.expiresAt,
  });
}

/// Mock active ride
class MockActiveRide {
  final String rideId;
  final String bookingType;
  final String status; // assigned, en_route_pickup, at_pickup, in_progress, completed
  final String passengerName;
  final String passengerPhone;
  final String pickupAddress;
  final String dropAddress;
  final double fare;
  final String? otp;

  const MockActiveRide({
    required this.rideId,
    required this.bookingType,
    required this.status,
    required this.passengerName,
    required this.passengerPhone,
    required this.pickupAddress,
    required this.dropAddress,
    required this.fare,
    this.otp,
  });
}

/// Mock invoice
class MockInvoice {
  final String invoiceNumber;
  final String rideId;
  final DateTime date;
  final double grossAmount;
  final double cgst;
  final double sgst;
  final double igst;
  final double totalTax;
  final double netAmount;
  final double driverEarnings;

  const MockInvoice({
    required this.invoiceNumber,
    required this.rideId,
    required this.date,
    required this.grossAmount,
    required this.cgst,
    required this.sgst,
    this.igst = 0,
    required this.totalTax,
    required this.netAmount,
    required this.driverEarnings,
  });
}

/// Mock notification
class MockNotification {
  final String id;
  final String title;
  final String body;
  final String priority; // critical, high, medium, low
  final DateTime createdAt;
  final bool isRead;
  final String? actionUrl;

  const MockNotification({
    required this.id,
    required this.title,
    required this.body,
    required this.priority,
    required this.createdAt,
    this.isRead = false,
    this.actionUrl,
  });
}

/// Mock chat message
class MockChatMessage {
  final String id;
  final String text;
  final bool isFromDriver;
  final DateTime timestamp;
  final String? trigger; // safety, sentiment, earnings, escalate

  const MockChatMessage({
    required this.id,
    required this.text,
    required this.isFromDriver,
    required this.timestamp,
    this.trigger,
  });
}

/// Mock training chapter
class MockTrainingChapter {
  final String id;
  final String title;
  final String status; // locked, available, in_progress, completed
  final double progressPercent;
  final int durationMinutes;
  final bool hasQuiz;

  const MockTrainingChapter({
    required this.id,
    required this.title,
    required this.status,
    required this.progressPercent,
    required this.durationMinutes,
    this.hasQuiz = true,
  });
}

// =============================================================================
// PROVIDERS
// =============================================================================

final mockDriverProvider = StateProvider<MockDriverState>((ref) {
  return const MockDriverState();
});

final mockCertificationProvider = StateProvider<MockCertificationState>((ref) {
  return MockCertificationState(
    validUntil: DateTime.now().add(const Duration(days: 180)),
  );
});

final mockRideRequestsProvider = StateProvider<List<MockRideRequest>>((ref) {
  return [
    MockRideRequest(
      requestId: 'REQ001',
      bookingType: 'passenger',
      pickupAddress: 'MG Road Metro Station',
      dropAddress: 'Koramangala 5th Block',
      distanceKm: 8.5,
      minBid: 180,
      maxBid: 220,
      expiresAt: DateTime.now().add(const Duration(minutes: 5)),
    ),
    MockRideRequest(
      requestId: 'REQ002',
      bookingType: 'cargo',
      pickupAddress: 'Jayanagar 4th Block',
      dropAddress: 'Electronic City Phase 1',
      distanceKm: 15.2,
      minBid: 350,
      maxBid: 420,
      expiresAt: DateTime.now().add(const Duration(minutes: 5)),
    ),
    MockRideRequest(
      requestId: 'REQ003',
      bookingType: 'passenger_with_cargo',
      pickupAddress: 'Indiranagar 100ft Road',
      dropAddress: 'Whitefield Main Road',
      distanceKm: 12.8,
      minBid: 280,
      maxBid: 350,
      expiresAt: DateTime.now().add(const Duration(minutes: 5)),
    ),
  ];
});

final mockActiveRideProvider = StateProvider<MockActiveRide?>((ref) {
  return const MockActiveRide(
    rideId: 'RIDE001',
    bookingType: 'passenger',
    status: 'en_route_pickup',
    passengerName: 'Priya Sharma',
    passengerPhone: '+919876543210',
    pickupAddress: 'MG Road Metro Station',
    dropAddress: 'Koramangala 5th Block',
    fare: 195.0,
    otp: '4521',
  );
});

final mockInvoicesProvider = StateProvider<List<MockInvoice>>((ref) {
  return List.generate(10, (i) => MockInvoice(
    invoiceNumber: 'NAV/2026/00${10 - i}',
    rideId: 'RIDE00${10 - i}',
    date: DateTime.now().subtract(Duration(days: i)),
    grossAmount: 180.0 + i * 20,
    cgst: (180.0 + i * 20) * 0.09,
    sgst: (180.0 + i * 20) * 0.09,
    totalTax: (180.0 + i * 20) * 0.18,
    netAmount: (180.0 + i * 20) * 1.18,
    driverEarnings: (180.0 + i * 20) * 0.80,
  ));
});

final mockNotificationsProvider = StateProvider<List<MockNotification>>((ref) {
  return [
    MockNotification(
      id: 'N001',
      title: 'Payment Issue',
      body: 'Your last payout failed. Please update bank details.',
      priority: 'critical',
      createdAt: DateTime.now().subtract(const Duration(minutes: 2)),
    ),
    MockNotification(
      id: 'N002',
      title: 'New Ride Request',
      body: 'Passenger ride available near you - ₹180',
      priority: 'high',
      createdAt: DateTime.now().subtract(const Duration(minutes: 5)),
    ),
    MockNotification(
      id: 'N003',
      title: 'Training Reminder',
      body: 'Complete your safety training by tomorrow',
      priority: 'medium',
      createdAt: DateTime.now().subtract(const Duration(hours: 1)),
    ),
    MockNotification(
      id: 'N004',
      title: 'Weekend Bonus',
      body: 'Earn 2x incentives this weekend!',
      priority: 'low',
      createdAt: DateTime.now().subtract(const Duration(hours: 3)),
    ),
  ];
});

final mockChatHistoryProvider = StateProvider<List<MockChatMessage>>((ref) {
  return [
    MockChatMessage(
      id: 'M001',
      text: 'Hello! How can I help you today?',
      isFromDriver: false,
      timestamp: DateTime.now().subtract(const Duration(minutes: 5)),
    ),
  ];
});

final mockTrainingChaptersProvider = StateProvider<List<MockTrainingChapter>>((ref) {
  return [
    const MockTrainingChapter(
      id: 'CH001',
      title: 'Road Safety Basics',
      status: 'completed',
      progressPercent: 100,
      durationMinutes: 120,
    ),
    const MockTrainingChapter(
      id: 'CH002',
      title: 'Customer Service',
      status: 'completed',
      progressPercent: 100,
      durationMinutes: 90,
    ),
    const MockTrainingChapter(
      id: 'CH003',
      title: 'Navigation Skills',
      status: 'in_progress',
      progressPercent: 60,
      durationMinutes: 60,
    ),
    const MockTrainingChapter(
      id: 'CH004',
      title: 'Emergency Procedures',
      status: 'locked',
      progressPercent: 0,
      durationMinutes: 45,
    ),
  ];
});

/// All mock provider overrides for testing
final List<Override> mockDriverProviderOverrides = [
  // Add any provider overrides here
];
