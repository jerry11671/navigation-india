/// Driver Test Scenarios and Mock Data for E2E Testing
/// 
/// This file contains all test data used across the Driver E2E test suite.
/// NO modifications to actual app code - only test data definitions.

class DriverTestScenarios {
  DriverTestScenarios._();

  // =========================================================================
  // AUTHENTICATION DATA
  // =========================================================================
  
  /// Valid driver phone number
  static const String validDriverPhone = '9876543211';
  
  /// OTP test data
  static const String validOTP = '123456';
  static const int otpTimeoutSeconds = 120;

  // =========================================================================
  // DOCUMENT DATA
  // =========================================================================
  
  /// Valid documents
  static const String validLicenseNumber = 'KA0120210012345';
  static const String validRCNumber = 'KA01AB1234';
  static const String validInsuranceNumber = 'INS/2024/12345678';
  static const String validAadhaarNumber = '1234 5678 9012';
  static const String validPanNumber = 'ABCDE1234F';
  
  /// Expired documents
  static const String expiredLicenseDate = '2023-06-15';
  static const String expiredInsuranceDate = '2023-12-31';
  static const String expiredRCDate = '2022-03-20';

  // =========================================================================
  // VEHICLE DATA
  // =========================================================================
  
  /// Vehicle details
  static const String vehicleNumber = 'KA01 AB 1234';
  static const String vehicleModel = 'Maruti Swift Dzire';
  static const String vehicleColor = 'White';
  static const int vehicleYear = 2022;
  static const String vehicleType = 'Sedan';

  // =========================================================================
  // TIMING & LIMITS
  // =========================================================================
  
  /// Daily limits
  static const int maxDailyHours = 12;
  static const int maxContinuousHours = 4;
  static const int mandatoryBreakMinutes = 30;
  
  /// Request handling
  static const int requestTimeoutSeconds = 30;
  static const int maxWaitMinutes = 5;
  static const int maxRideDistanceKm = 300;

  // =========================================================================
  // FARE & EARNINGS DATA
  // =========================================================================
  
  /// Test fares
  static const double testFare = 250.0;
  static const double minimumFare = 50.0;
  static const double tollAmount = 45.0;
  static const double parkingAmount = 30.0;
  
  /// Payout
  static const double payoutAmount = 5000.0;
  static const double minimumPayout = 100.0;
  static const double platformCommission = 0.20; // 20%

  // =========================================================================
  // INCENTIVE DATA
  // =========================================================================
  
  /// Daily incentives
  static const int dailyRideTarget = 20;
  static const double dailyIncentiveAmount = 500.0;
  
  /// Weekly incentives
  static const int weeklyRideTarget = 100;
  static const double weeklyIncentiveAmount = 3000.0;
  
  /// Peak hour bonus
  static const double peakHourMultiplier = 1.5;
  static const String peakHourStart = '08:00';
  static const String peakHourEnd = '10:00';

  // =========================================================================
  // LOCATION DATA
  // =========================================================================
  
  /// Service area boundaries (Bangalore)
  static const double serviceAreaCenterLat = 12.9716;
  static const double serviceAreaCenterLng = 77.5946;
  static const double serviceAreaRadiusKm = 50.0;
  
  /// Test locations
  static const String pickupLocation = 'MG Road Metro Station, Bangalore';
  static const String dropLocation = 'Whitefield Main Road, Bangalore';

  // =========================================================================
  // TRAINING DATA
  // =========================================================================
  
  /// Certification
  static const int trainingHoursRequired = 40;
  static const int certificationValidityMonths = 6;
  static const double passingScore = 70.0;

  // =========================================================================
  // MOCK RIDE REQUESTS
  // =========================================================================
  
  static const List<Map<String, dynamic>> mockRideRequests = [
    {
      'id': 'REQ001',
      'type': 'Passenger',
      'pickup': 'Koramangala 5th Block',
      'drop': 'Indiranagar 100ft Road',
      'distance': 5.2,
      'estimatedFare': 150,
      'customerName': 'Priya S.',
      'customerRating': 4.8,
    },
    {
      'id': 'REQ002',
      'type': 'Cargo',
      'pickup': 'Jayanagar 4th Block',
      'drop': 'Electronic City Phase 1',
      'distance': 15.8,
      'estimatedFare': 380,
      'customerName': 'Rahul M.',
      'customerRating': 4.5,
    },
    {
      'id': 'REQ003',
      'type': 'Passenger+Cargo',
      'pickup': 'HSR Layout Sector 2',
      'drop': 'Kempegowda Airport',
      'distance': 35.0,
      'estimatedFare': 850,
      'customerName': 'Amit K.',
      'customerRating': 4.9,
    },
  ];

  // =========================================================================
  // ERROR MESSAGES (expected)
  // =========================================================================
  
  static const String expiredLicenseError = 'Your driving license has expired';
  static const String outsideServiceAreaError = 'You are outside the service area';
  static const String maxHoursError = 'You have reached the maximum driving hours';
  static const String suspendedAccountError = 'Your account is temporarily suspended';
  static const String trainingExpiredError = 'Your certification has expired';
  static const String lowBatteryWarning = 'Battery is low. Consider charging soon';
  static const String gpsErrorMessage = 'Unable to get GPS location';
  static const String networkErrorMessage = 'Network connection lost';
}

/// Driver status for testing
enum DriverStatus {
  offline('Offline'),
  online('Online'),
  onRide('On Ride'),
  suspended('Suspended'),
  pendingVerification('Pending Verification');

  final String displayText;
  const DriverStatus(this.displayText);
}

/// Document status for testing
enum DocumentStatus {
  pending('Pending Review'),
  approved('Approved'),
  rejected('Rejected'),
  expired('Expired');

  final String displayText;
  const DocumentStatus(this.displayText);
}

/// Ride request status for testing
enum RideRequestStatus {
  pending('Pending'),
  accepted('Accepted'),
  rejected('Rejected'),
  expired('Expired'),
  cancelled('Cancelled');

  final String displayText;
  const RideRequestStatus(this.displayText);
}
