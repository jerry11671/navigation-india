/// DigiLocker Service Package
/// 
/// A comprehensive Flutter package for DigiLocker OAuth integration
/// and document verification for both customer and driver apps.
/// 
/// Features:
/// - OAuth 2.0 flow implementation
/// - Parallel API calls for fast verification (< 5 seconds)
/// - Customer verification (name, age, gender from Aadhaar)
/// - Driver verification (DL, RC, Aadhaar documents)
/// - Type-safe document handling
library digilocker_service;

export 'src/digilocker_config.dart';
export 'src/digilocker_service.dart';
