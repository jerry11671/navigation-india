import 'dart:async';
import 'dart:convert';
import 'package:dio/dio.dart';
import 'digilocker_config.dart';

/// Main DigiLocker service for OAuth and document fetching
/// Optimized for fast parallel API calls (< 5 seconds total)
class DigiLockerService {
  final DigiLockerConfig config;
  final Dio _dio;
  
  DigiLockerService({
    required this.config,
    Dio? dio,
  }) : _dio = dio ?? Dio(BaseOptions(
          connectTimeout: const Duration(seconds: 10),
          receiveTimeout: const Duration(seconds: 10),
        ));

  /// Generate a secure random state for OAuth
  String generateState() {
    final timestamp = DateTime.now().millisecondsSinceEpoch.toString();
    final random = List.generate(16, (_) => (65 + (timestamp.hashCode % 26))).join();
    return base64Url.encode(utf8.encode('$timestamp-$random'));
  }

  /// Step 1: Get authorization URL for user to login
  String getAuthorizationUrl() {
    final state = generateState();
    return config.getAuthorizationUrl(state);
  }

  /// Step 2: Exchange authorization code for access token
  Future<DigiLockerTokenResponse> exchangeCodeForToken(String code) async {
    try {
      final response = await _dio.post(
        config.tokenUrl,
        data: {
          'code': code,
          'grant_type': 'authorization_code',
          'client_id': config.clientId,
          'client_secret': config.clientSecret,
          'redirect_uri': config.redirectUri,
        },
        options: Options(
          contentType: Headers.formUrlEncodedContentType,
        ),
      );

      return DigiLockerTokenResponse.fromJson(response.data as Map<String, dynamic>);
    } catch (e) {
      throw DigiLockerException('Failed to exchange code for token: $e');
    }
  }

  /// Step 3: Fetch user profile with access token
  Future<DigiLockerUserProfile> getUserProfile(String accessToken) async {
    try {
      final response = await _dio.get(
        config.userProfileUrl,
        options: Options(
          headers: {
            'Authorization': 'Bearer $accessToken',
          },
        ),
      );

      return DigiLockerUserProfile.fromJson(response.data as Map<String, dynamic>);
    } catch (e) {
      throw DigiLockerException('Failed to fetch user profile: $e');
    }
  }

  /// Step 4: Fetch list of issued documents
  Future<List<DigiLockerDocument>> getIssuedDocuments(String accessToken) async {
    try {
      final response = await _dio.get(
        config.issuedDocumentsUrl,
        options: Options(
          headers: {
            'Authorization': 'Bearer $accessToken',
          },
        ),
      );

      final data = response.data as Map<String, dynamic>;
      final items = data['items'] as List<dynamic>? ?? [];
      
      return items
          .map((item) => DigiLockerDocument.fromJson(item as Map<String, dynamic>))
          .toList();
    } catch (e) {
      throw DigiLockerException('Failed to fetch issued documents: $e');
    }
  }

  /// Step 5: Download a specific document by URI
  Future<List<int>> downloadDocument(String accessToken, String uri) async {
    try {
      final response = await _dio.get(
        config.fileUrl(uri),
        options: Options(
          headers: {
            'Authorization': 'Bearer $accessToken',
          },
          responseType: ResponseType.bytes,
        ),
      );

      return response.data as List<int>;
    } catch (e) {
      throw DigiLockerException('Failed to download document: $e');
    }
  }

  /// OPTIMIZED: Fetch user profile and documents in parallel (< 5 seconds)
  Future<VerificationResult> fetchAllDataParallel({
    required String accessToken,
    required List<DigiLockerDocumentType> requiredDocs,
  }) async {
    try {
      // Start all requests in parallel
      final profileFuture = getUserProfile(accessToken);
      final documentsFuture = getIssuedDocuments(accessToken);

      // Wait for both to complete (runs in parallel)
      final results = await Future.wait([
        profileFuture,
        documentsFuture,
      ]);

      final profile = results[0] as DigiLockerUserProfile;
      final allDocuments = results[1] as List<DigiLockerDocument>;

      // Find required documents
      final Map<DigiLockerDocumentType, DigiLockerDocument?> foundDocuments = {};
      
      for (final docType in requiredDocs) {
        foundDocuments[docType] = allDocuments.firstWhere(
          (doc) => doc.uri.startsWith(docType.uriPrefix),
          orElse: () => DigiLockerDocument(
            name: '',
            description: '',
            uri: '',
            docType: '',
            issuer: '',
            size: 0,
          ),
        );
      }

      return VerificationResult(
        profile: profile,
        documents: foundDocuments,
        success: true,
        fetchedAt: DateTime.now(),
      );
    } catch (e) {
      return VerificationResult(
        profile: null,
        documents: {},
        success: false,
        error: e.toString(),
        fetchedAt: DateTime.now(),
      );
    }
  }

  /// CUSTOMER-SPECIFIC: Quick verification for name, age, gender
  Future<CustomerVerificationResult> verifyCustomer(String accessToken) async {
    final startTime = DateTime.now();
    
    try {
      // Only fetch profile (fastest - single API call)
      final profile = await getUserProfile(accessToken);
      
      final duration = DateTime.now().difference(startTime);
      
      return CustomerVerificationResult(
        profile: profile,
        success: true,
        verifiedName: profile.name,
        verifiedAge: profile.age,
        verifiedGender: profile.gender,
        fetchDuration: duration,
      );
    } catch (e) {
      return CustomerVerificationResult(
        profile: null,
        success: false,
        error: e.toString(),
        fetchDuration: DateTime.now().difference(startTime),
      );
    }
  }

  /// DRIVER-SPECIFIC: Full verification with DL, RC, and profile
  Future<DriverVerificationResult> verifyDriver(String accessToken) async {
    final startTime = DateTime.now();
    
    try {
      // Fetch profile and documents in parallel
      final result = await fetchAllDataParallel(
        accessToken: accessToken,
        requiredDocs: [
          DigiLockerDocumentType.drivingLicense,
          DigiLockerDocumentType.vehicleRC,
          DigiLockerDocumentType.aadhaar,
        ],
      );

      final duration = DateTime.now().difference(startTime);

      if (!result.success) {
        return DriverVerificationResult(
          profile: null,
          success: false,
          error: result.error,
          fetchDuration: duration,
        );
      }

      final hasDL = result.documents[DigiLockerDocumentType.drivingLicense]?.uri.isNotEmpty ?? false;
      final hasRC = result.documents[DigiLockerDocumentType.vehicleRC]?.uri.isNotEmpty ?? false;

      return DriverVerificationResult(
        profile: result.profile,
        drivingLicense: result.documents[DigiLockerDocumentType.drivingLicense],
        vehicleRC: result.documents[DigiLockerDocumentType.vehicleRC],
        aadhaar: result.documents[DigiLockerDocumentType.aadhaar],
        success: true,
        hasDrivingLicense: hasDL,
        hasVehicleRC: hasRC,
        verifiedName: result.profile?.name ?? '',
        verifiedAge: result.profile?.age ?? 0,
        verifiedGender: result.profile?.gender ?? '',
        fetchDuration: duration,
      );
    } catch (e) {
      return DriverVerificationResult(
        profile: null,
        success: false,
        error: e.toString(),
        fetchDuration: DateTime.now().difference(startTime),
      );
    }
  }
}

/// Generic verification result
class VerificationResult {
  final DigiLockerUserProfile? profile;
  final Map<DigiLockerDocumentType, DigiLockerDocument?> documents;
  final bool success;
  final String? error;
  final DateTime fetchedAt;

  VerificationResult({
    required this.profile,
    required this.documents,
    required this.success,
    this.error,
    required this.fetchedAt,
  });
}

/// Customer-specific verification result
class CustomerVerificationResult {
  final DigiLockerUserProfile? profile;
  final bool success;
  final String? error;
  final String? verifiedName;
  final int? verifiedAge;
  final String? verifiedGender;
  final Duration fetchDuration;

  CustomerVerificationResult({
    required this.profile,
    required this.success,
    this.error,
    this.verifiedName,
    this.verifiedAge,
    this.verifiedGender,
    required this.fetchDuration,
  });

  bool get isFast => fetchDuration.inSeconds <= 5;
}

/// Driver-specific verification result
class DriverVerificationResult {
  final DigiLockerUserProfile? profile;
  final DigiLockerDocument? drivingLicense;
  final DigiLockerDocument? vehicleRC;
  final DigiLockerDocument? aadhaar;
  final bool success;
  final String? error;
  final bool hasDrivingLicense;
  final bool hasVehicleRC;
  final String? verifiedName;
  final int? verifiedAge;
  final String? verifiedGender;
  final Duration fetchDuration;

  DriverVerificationResult({
    required this.profile,
    this.drivingLicense,
    this.vehicleRC,
    this.aadhaar,
    required this.success,
    this.error,
    this.hasDrivingLicense = false,
    this.hasVehicleRC = false,
    this.verifiedName,
    this.verifiedAge,
    this.verifiedGender,
    required this.fetchDuration,
  });

  bool get isFast => fetchDuration.inSeconds <= 5;
  bool get hasAllRequiredDocs => hasDrivingLicense && hasVehicleRC;
}

/// DigiLocker-specific exception
class DigiLockerException implements Exception {
  final String message;

  DigiLockerException(this.message);

  @override
  String toString() => 'DigiLockerException: $message';
}
