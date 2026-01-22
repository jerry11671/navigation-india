/// API Setu Service Package
/// 
/// Integration with Ministry of Road Transport and Highways (MoRTH)
/// for fetching transport documents via API Setu.
/// 
/// Features:
/// - Parallel document fetching (< 5 seconds)
/// - Driving License verification
/// - Vehicle Registration Certificate (RC)
/// - Vehicle Insurance Certificate
/// - Fitness Certificate
/// - Type-safe API structure
/// - Comprehensive error handling
library api_setu_service;

export 'src/api_setu_config.dart';
export 'src/api_setu_service.dart';
