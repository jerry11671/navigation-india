/// Test Scenarios and Mock Data for E2E Testing
/// 
/// This file contains all test data used across the E2E test suite.
/// NO modifications to actual app code - only test data definitions.

class TestScenarios {
  TestScenarios._();

  // =========================================================================
  // AUTHENTICATION DATA
  // =========================================================================
  
  /// Valid Indian phone number for testing
  static const String validPhone = '9876543210';
  
  /// Invalid phone numbers for edge cases
  static const String shortPhone = '12345';
  static const String nonNumericPhone = 'ABCD123456';
  static const String internationalPhone = '+919876543210';
  
  /// OTP test data
  static const String validOTP = '123456';
  static const String expiredOTP = '000000';
  static const String wrongOTP = '999999';
  static const int otpTimeoutSeconds = 120;
  static const int maxOTPAttempts = 3;

  // =========================================================================
  // PROFILE DATA
  // =========================================================================
  
  /// Names with special characters
  static const String nameWithSpecialChars = "José O'Brien-Müller";
  static const String normalName = 'Rahul Sharma';
  static const String veryLongName = 'Padmanabhan Venkatanarasimharajuvaripeta Krishnamurthy';
  
  /// Email test data
  static const String validEmail = 'test@navigate.com';
  static const String invalidEmail = 'not-an-email';

  // =========================================================================
  // ADDRESS DATA
  // =========================================================================
  
  /// Standard addresses
  static const String homeAddress = '123, MG Road, Koramangala, Bangalore 560034';
  static const String workAddress = '456, Whitefield Main Road, Bangalore 560066';
  static const String destinationAddress = 'Kempegowda International Airport, Bangalore';
  
  /// Edge case addresses
  static const String veryLongAddress = '''
    Building No. 123, Floor 45, Wing A, Block B, 
    Prestige Shantiniketan Complex, ITPL Main Road, 
    Whitefield, Bangalore, Karnataka, India - 560066,
    Near Forum Mall, Opposite Tech Park, 
    Landmark: Behind the Big Banyan Tree
  ''';
  
  static const String addressWithSpecialChars = "Shop #42, 'Krishna' Complex, M.G. Road & 5th Cross";
  
  /// Wrong drop location for edge case
  static const String wrongDropLocation = 'Electronic City Phase 2, Bangalore';
  static const double wrongDropDistanceKm = 15.5;

  // =========================================================================
  // LOCATION DATA
  // =========================================================================
  
  /// Bangalore coordinates
  static const double pickupLat = 12.9716;
  static const double pickupLng = 77.5946;
  static const double destLat = 13.1989;
  static const double destLng = 77.7068;
  
  /// Route deviation threshold
  static const double routeDeviationKm = 2.5;

  // =========================================================================
  // FARE & PRICING DATA
  // =========================================================================
  
  /// Base fares by vehicle type
  static const double baseFare = 150.0;
  static const double bikeFare = 25.0;
  static const double autoFare = 50.0;
  static const double sedanFare = 100.0;
  static const double suvFare = 180.0;
  
  /// Surge pricing
  static const double surgeMultiplier = 1.8;
  static const double maxSurgeMultiplier = 3.0;
  
  /// Distance boundaries
  static const double minDistanceKm = 1.0;
  static const double perKmBoundary = 5.0;
  static const double maxDistanceKm = 100.0;
  
  /// Per km rates
  static const double perKmRate = 12.0;
  static const double perKmRateSurge = 21.6;

  // =========================================================================
  // TIP & RATING DATA
  // =========================================================================
  
  /// Tip amounts
  static const double minTipAmount = 10.0;
  static const double maxTipAmount = 500.0;
  static const List<double> suggestedTips = [20, 50, 100];
  
  /// Rating values
  static const int minRating = 1;
  static const int maxRating = 5;

  // =========================================================================
  // TIMING DATA
  // =========================================================================
  
  /// Scheduling
  static const String pastDateTime = '2020-01-01 10:00';
  static const String futureDateTime = '2030-12-31 23:59';
  static const int maxAdvanceBookingDays = 7;
  
  /// Timeouts
  static const int driverSearchTimeoutSeconds = 300;
  static const int paymentTimeoutSeconds = 60;
  static const int locationUpdateIntervalSeconds = 5;

  // =========================================================================
  // BOOKING LIMITS
  // =========================================================================
  
  /// Concurrent booking limits
  static const int maxPassengerBookings = 2;
  static const int maxCargoBookings = 1;
  static const int maxPassengerCargoBookings = 1;
  
  /// Cancellation
  static const int freeCancellationMinutes = 5;
  static const double cancellationFee = 50.0;

  // =========================================================================
  // DRIVER DATA (for simulation)
  // =========================================================================
  
  static const List<Map<String, dynamic>> mockDrivers = [
    {
      'id': 'DRV001',
      'name': 'Rajesh Kumar',
      'rating': 4.8,
      'rides': 2500,
      'vehicle': 'KA01 AB 1234',
      'vehicleType': 'Sedan',
      'photo': 'assets/drivers/driver1.png',
    },
    {
      'id': 'DRV002',
      'name': 'Amit Singh',
      'rating': 4.6,
      'rides': 1800,
      'vehicle': 'KA02 CD 5678',
      'vehicleType': 'SUV',
      'photo': 'assets/drivers/driver2.png',
    },
    {
      'id': 'DRV003',
      'name': 'Suresh Yadav',
      'rating': 4.9,
      'rides': 5000,
      'vehicle': 'KA03 EF 9012',
      'vehicleType': 'Auto',
      'photo': 'assets/drivers/driver3.png',
    },
    {
      'id': 'DRV004',
      'name': 'Vikram Sharma',
      'rating': 4.5,
      'rides': 1200,
      'vehicle': 'KA04 GH 3456',
      'vehicleType': 'Bike',
      'photo': 'assets/drivers/driver4.png',
    },
    {
      'id': 'DRV005',
      'name': 'Manoj Verma',
      'rating': 4.7,
      'rides': 3200,
      'vehicle': 'KA05 IJ 7890',
      'vehicleType': 'Sedan',
      'photo': 'assets/drivers/driver5.png',
    },
  ];

  // =========================================================================
  // ERROR MESSAGES (expected)
  // =========================================================================
  
  static const String invalidPhoneError = 'Please enter a valid 10-digit phone number';
  static const String otpExpiredError = 'OTP has expired. Please request a new one';
  static const String maxAttemptsError = 'Maximum attempts exceeded. Try again later';
  static const String networkError = 'Network error. Please check your connection';
  static const String locationError = 'Unable to get your location';
  static const String paymentFailedError = 'Payment failed. Please try again';
  static const String noDriversError = 'No drivers available nearby';
  static const String samePlaceError = 'Pickup and destination cannot be the same';

  // =========================================================================
  // PROMO CODES
  // =========================================================================
  
  static const String validPromoCode = 'FIRST50';
  static const String expiredPromoCode = 'EXPIRED2023';
  static const String invalidPromoCode = 'NOTACODE';
  static const String fullDiscountPromo = 'FREE100';
  static const double promoDiscount = 50.0;
}

/// Vehicle types for testing
enum TestVehicleType {
  bike('Bike', 25, 'Two Wheeler'),
  auto('Auto', 50, 'Three Wheeler'),
  mini('Mini', 80, 'Hatchback'),
  sedan('Sedan', 100, 'Sedan'),
  suv('SUV', 180, 'SUV'),
  premium('Premium', 250, 'Luxury'),
  cargoLight('Light Cargo', 150, 'LCV'),
  cargoMedium('Medium Cargo', 300, 'MCV'),
  cargoHeavy('Heavy Cargo', 500, 'HCV');

  final String displayName;
  final double baseFare;
  final String category;

  const TestVehicleType(this.displayName, this.baseFare, this.category);
}

/// Booking types for testing
enum TestBookingType {
  passenger('Passenger', 0xFF2196F3),
  cargo('Cargo', 0xFFFF9800),
  passengerCargo('Passenger+Cargo', 0xFF9C27B0);

  final String displayName;
  final int colorValue;

  const TestBookingType(this.displayName, this.colorValue);
}

/// Ride status for testing
enum TestRideStatus {
  searching('Searching for drivers'),
  driverAssigned('Driver assigned'),
  driverEnRoute('Driver en route'),
  arrived('Driver arrived'),
  rideStarted('Ride started'),
  nearDestination('Near destination'),
  completed('Ride completed'),
  cancelled('Cancelled');

  final String displayText;

  const TestRideStatus(this.displayText);
}

/// Payment methods for testing
enum TestPaymentMethod {
  cash('Cash'),
  upi('UPI'),
  card('Credit/Debit Card'),
  wallet('Navigate Wallet'),
  netBanking('Net Banking');

  final String displayName;

  const TestPaymentMethod(this.displayName);
}
