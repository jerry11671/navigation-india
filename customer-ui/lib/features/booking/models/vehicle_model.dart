/// Vehicle model for unified booking system
class VehicleModel {
  final String vehicleId;
  final String name;
  final int phase;
  final double baseFare;
  final double perKm;
  final String kycLevel;
  final bool auctionEnabled;
  final double auctionFlexibility;
  final bool driverDocsRequired;
  final bool driverPurposeRequired;

  VehicleModel({
    required this.vehicleId,
    required this.name,
    required this.phase,
    required this.baseFare,
    required this.perKm,
    required this.kycLevel,
    required this.auctionEnabled,
    required this.auctionFlexibility,
    required this.driverDocsRequired,
    required this.driverPurposeRequired,
  });

  factory VehicleModel.fromJson(Map<String, dynamic> json) {
    return VehicleModel(
      vehicleId: json['vehicle_id'] as String,
      name: json['name'] as String,
      phase: json['phase'] as int,
      baseFare: (json['base_fare'] as num).toDouble(),
      perKm: (json['per_km'] as num).toDouble(),
      kycLevel: json['kyc_level'] as String,
      auctionEnabled: json['auction_enabled'] as bool? ?? false,
      auctionFlexibility: (json['auction_flexibility'] as num?)?.toDouble() ?? 0,
      driverDocsRequired: json['driver_docs_required'] as bool? ?? false,
      driverPurposeRequired: json['driver_purpose_required'] as bool? ?? false,
    );
  }

  Map<String, dynamic> toJson() => {
    'vehicle_id': vehicleId,
    'name': name,
    'phase': phase,
    'base_fare': baseFare,
    'per_km': perKm,
    'kyc_level': kycLevel,
    'auction_enabled': auctionEnabled,
    'auction_flexibility': auctionFlexibility,
    'driver_docs_required': driverDocsRequired,
    'driver_purpose_required': driverPurposeRequired,
  };

  String get phaseLabel {
    switch (phase) {
      case 1: return 'Basic';
      case 2: return 'Premium';
      case 3: return 'Cargo';
      case 4: return 'Rental';
      case 5: return 'Specialized';
      default: return 'Unknown';
    }
  }

  String get icon {
    if (vehicleId.startsWith('P1-001')) return '🏍️';
    if (vehicleId.startsWith('P1-002')) return '🛺';
    if (vehicleId.startsWith('P1-003')) return '🚗';
    if (vehicleId.startsWith('P1-004')) return '🚙';
    if (vehicleId.startsWith('P1-005')) return '🚐';
    if (vehicleId.startsWith('P2-')) return '⭐';
    if (vehicleId.startsWith('P3-')) return '📦';
    if (vehicleId.startsWith('P4-')) return '⏰';
    if (vehicleId.startsWith('P5-001') || vehicleId.startsWith('P5-002')) return '🚑';
    if (vehicleId.startsWith('P5-003')) return '⚰️';
    if (vehicleId.startsWith('P5-004') || vehicleId.startsWith('P5-005')) return '🚛';
    if (vehicleId.startsWith('P5-006') || vehicleId.startsWith('P5-007')) return '💧';
    if (vehicleId.startsWith('P5-008') || vehicleId.startsWith('P5-009')) return '🏗️';
    return '🚗';
  }
}

/// Fare estimate model
class FareEstimate {
  final String vehicleId;
  final String vehicleName;
  final double baseFare;
  final double distanceFare;
  final double platformFee;
  final double gst;
  final double total;
  final double driverEarnings;
  final double? auctionMin;
  final double? auctionMax;
  final bool ewayRequired;

  FareEstimate({
    required this.vehicleId,
    required this.vehicleName,
    required this.baseFare,
    required this.distanceFare,
    required this.platformFee,
    required this.gst,
    required this.total,
    required this.driverEarnings,
    this.auctionMin,
    this.auctionMax,
    this.ewayRequired = false,
  });

  factory FareEstimate.fromJson(Map<String, dynamic> json) {
    return FareEstimate(
      vehicleId: json['vehicle_id'] as String,
      vehicleName: json['vehicle_name'] as String,
      baseFare: (json['base_fare'] as num).toDouble(),
      distanceFare: (json['distance_fare'] as num).toDouble(),
      platformFee: (json['platform_fee'] as num).toDouble(),
      gst: (json['gst'] as num).toDouble(),
      total: (json['total'] as num).toDouble(),
      driverEarnings: (json['driver_earnings'] as num).toDouble(),
      auctionMin: (json['auction_min'] as num?)?.toDouble(),
      auctionMax: (json['auction_max'] as num?)?.toDouble(),
      ewayRequired: json['eway_required'] as bool? ?? false,
    );
  }
}

/// Booking response model
class BookingResponse {
  final String bookingId;
  final String status;
  final VehicleModel vehicle;
  final Map<String, double> fareEstimate;
  final String kycStatus;
  final List<String> requiredVerifications;
  final String? auctionId;
  final String? touchSessionId;
  final String message;

  BookingResponse({
    required this.bookingId,
    required this.status,
    required this.vehicle,
    required this.fareEstimate,
    required this.kycStatus,
    required this.requiredVerifications,
    this.auctionId,
    this.touchSessionId,
    required this.message,
  });

  factory BookingResponse.fromJson(Map<String, dynamic> json) {
    return BookingResponse(
      bookingId: json['booking_id'] as String,
      status: json['status'] as String,
      vehicle: VehicleModel.fromJson(json['vehicle'] as Map<String, dynamic>),
      fareEstimate: (json['fare_estimate'] as Map<String, dynamic>).map(
        (k, v) => MapEntry(k, (v as num).toDouble()),
      ),
      kycStatus: json['kyc_status'] as String,
      requiredVerifications: (json['required_verifications'] as List<dynamic>)
          .map((e) => e as String)
          .toList(),
      auctionId: json['auction_id'] as String?,
      touchSessionId: json['touch_session_id'] as String?,
      message: json['message'] as String,
    );
  }

  bool get needsKyc => kycStatus != 'VERIFIED';
  bool get hasAuction => auctionId != null;
}

/// Cargo recipient model
class CargoRecipient {
  final String? recipientId;
  final String phone;
  final String name;
  final String relationship;
  final String? alternatePhone;
  final String? deliveryInstructions;
  final bool otpFallback;

  CargoRecipient({
    this.recipientId,
    required this.phone,
    required this.name,
    this.relationship = 'other',
    this.alternatePhone,
    this.deliveryInstructions,
    this.otpFallback = false,
  });

  Map<String, dynamic> toJson() => {
    'recipient_phone': phone,
    'recipient_name': name,
    'relationship': relationship,
    'alternate_phone': alternatePhone,
    'delivery_instructions': deliveryInstructions,
    'otp_fallback': otpFallback,
  };

  factory CargoRecipient.fromJson(Map<String, dynamic> json) {
    return CargoRecipient(
      recipientId: json['recipient_id'] as String?,
      phone: json['phone'] as String,
      name: json['name'] as String,
      relationship: json['relationship'] as String? ?? 'other',
      alternatePhone: json['alternate_phone'] as String?,
      deliveryInstructions: json['delivery_instructions'] as String?,
      otpFallback: json['otp_fallback'] as bool? ?? false,
    );
  }
}

/// KYC status model
class KycStatus {
  final String userId;
  final String kycLevel;
  final List<String> verifiedChecks;
  final List<String> pendingChecks;
  final Map<String, bool> canBook;

  KycStatus({
    required this.userId,
    required this.kycLevel,
    required this.verifiedChecks,
    required this.pendingChecks,
    required this.canBook,
  });

  factory KycStatus.fromJson(Map<String, dynamic> json) {
    return KycStatus(
      userId: json['user_id'] as String,
      kycLevel: json['kyc_level'] as String,
      verifiedChecks: (json['verified_checks'] as List<dynamic>)
          .map((e) => e as String)
          .toList(),
      pendingChecks: (json['pending_checks'] as List<dynamic>)
          .map((e) => e as String)
          .toList(),
      canBook: (json['can_book'] as Map<String, dynamic>).map(
        (k, v) => MapEntry(k, v as bool),
      ),
    );
  }

  bool canBookVehicle(String vehicleId) => canBook[vehicleId] ?? false;
}
