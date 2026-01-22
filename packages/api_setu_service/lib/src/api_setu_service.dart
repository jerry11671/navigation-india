import 'dart:async';
import 'dart:typed_data';
import 'package:dio/dio.dart';
import 'package:uuid/uuid.dart';
import 'api_setu_config.dart';

/// API Setu Service for Transport Document Verification
/// Fetches DL, RC, Insurance, and Fitness certificates in parallel (< 5 seconds)
class ApiSetuService {
  final ApiSetuConfig config;
  final Dio _dio;
  final _uuid = const Uuid();

  ApiSetuService({
    required this.config,
    Dio? dio,
  }) : _dio = dio ?? Dio(BaseOptions(
          connectTimeout: const Duration(seconds: 10),
          receiveTimeout: const Duration(seconds: 10),
        ));

  /// Generate transaction ID for request
  String generateTxnId() => _uuid.v4();

  /// Create consent artifact for document request
  ConsentArtifact createConsentArtifact({
    required String userMobile,
    required String userEmail,
    required String aadhaarNumber,
  }) {
    final now = DateTime.now();
    final consentId = _uuid.v4();

    return ConsentArtifact(
      consent: Consent(
        consentId: consentId,
        timestamp: now,
        dataConsumer: DataParty(id: 'navigate-platform'),
        dataProvider: DataParty(id: 'morth'),
        purpose: Purpose(description: 'Driver verification for ride-sharing platform'),
        user: User(
          idType: 'aadhaar',
          idNumber: aadhaarNumber,
          mobile: userMobile,
          email: userEmail,
        ),
        data: Data(id: 'transport-documents'),
        permission: Permission(
          access: 'one-time',
          dateRange: DateRange(
            from: now,
            to: now.add(const Duration(hours: 1)),
          ),
          frequency: Frequency(
            unit: 'hour',
            value: 1,
            repeats: 1,
          ),
        ),
      ),
      signature: Signature(signature: 'signed-by-navigate'),
    );
  }

  /// Fetch Driving License (PDF format)
  Future<DriverDocumentResult> fetchDrivingLicense({
    required String dlNo,
    required String aadhaarNumber,
    required String fullName,
    required String dob,
    required String mobile,
    required String email,
  }) async {
    try {
      final txnId = generateTxnId();
      final consent = createConsentArtifact(
        userMobile: mobile,
        userEmail: email,
        aadhaarNumber: aadhaarNumber,
      );

      final params = DrivingLicenseParams(
        dlNo: dlNo,
        uid: aadhaarNumber,
        fullName: fullName,
        dob: dob,
      );

      final request = ApiSetuRequest(
        txnId: txnId,
        format: 'pdf',
        certificateParameters: params.toJson(),
        consentArtifact: consent,
      );

      final response = await _dio.post(
        config.getEndpointUrl(TransportDocumentType.drivingLicense),
        data: request.toJson(),
        options: Options(
          headers: {
            'X-APISETU-APIKEY': config.apiKey,
            'X-APISETU-CLIENTID': config.clientId,
            'Content-Type': 'application/json',
          },
          responseType: ResponseType.bytes,
        ),
      );

      return DriverDocumentResult(
        documentType: TransportDocumentType.drivingLicense,
        success: true,
        pdfData: Uint8List.fromList(response.data as List<int>),
        txnId: txnId,
      );
    } catch (e) {
      return DriverDocumentResult(
        documentType: TransportDocumentType.drivingLicense,
        success: false,
        error: _extractError(e),
      );
    }
  }

  /// Fetch Vehicle Registration Certificate (PDF format)
  Future<DriverDocumentResult> fetchVehicleRC({
    required String regNo,
    required String chasisNo,
    required String aadhaarNumber,
    required String fullName,
    required String mobile,
    required String email,
  }) async {
    try {
      final txnId = generateTxnId();
      final consent = createConsentArtifact(
        userMobile: mobile,
        userEmail: email,
        aadhaarNumber: aadhaarNumber,
      );

      final params = VehicleRegistrationParams(
        regNo: regNo,
        chasisNo: chasisNo,
        uid: aadhaarNumber,
        fullName: fullName,
      );

      final request = ApiSetuRequest(
        txnId: txnId,
        format: 'pdf',
        certificateParameters: params.toJson(),
        consentArtifact: consent,
      );

      final response = await _dio.post(
        config.getEndpointUrl(TransportDocumentType.vehicleRegistration),
        data: request.toJson(),
        options: Options(
          headers: {
            'X-APISETU-APIKEY': config.apiKey,
            'X-APISETU-CLIENTID': config.clientId,
            'Content-Type': 'application/json',
          },
          responseType: ResponseType.bytes,
        ),
      );

      return DriverDocumentResult(
        documentType: TransportDocumentType.vehicleRegistration,
        success: true,
        pdfData: Uint8List.fromList(response.data as List<int>),
        txnId: txnId,
      );
    } catch (e) {
      return DriverDocumentResult(
        documentType: TransportDocumentType.vehicleRegistration,
        success: false,
        error: _extractError(e),
      );
    }
  }

  /// Fetch Vehicle Insurance Certificate (PDF format)
  Future<DriverDocumentResult> fetchVehicleInsurance({
    required String regNo,
    required String chasisNo,
    required String swdName,
    required String aadhaarNumber,
    required String fullName,
    required String mobile,
    required String email,
  }) async {
    try {
      final txnId = generateTxnId();
      final consent = createConsentArtifact(
        userMobile: mobile,
        userEmail: email,
        aadhaarNumber: aadhaarNumber,
      );

      final params = VehicleInsuranceParams(
        regNo: regNo,
        swdName: swdName,
        chasisNo: chasisNo,
        uid: aadhaarNumber,
        fullName: fullName,
      );

      final request = ApiSetuRequest(
        txnId: txnId,
        format: 'pdf',
        certificateParameters: params.toJson(),
        consentArtifact: consent,
      );

      final response = await _dio.post(
        config.getEndpointUrl(TransportDocumentType.vehicleInsurance),
        data: request.toJson(),
        options: Options(
          headers: {
            'X-APISETU-APIKEY': config.apiKey,
            'X-APISETU-CLIENTID': config.clientId,
            'Content-Type': 'application/json',
          },
          responseType: ResponseType.bytes,
        ),
      );

      return DriverDocumentResult(
        documentType: TransportDocumentType.vehicleInsurance,
        success: true,
        pdfData: Uint8List.fromList(response.data as List<int>),
        txnId: txnId,
      );
    } catch (e) {
      return DriverDocumentResult(
        documentType: TransportDocumentType.vehicleInsurance,
        success: false,
        error: _extractError(e),
      );
    }
  }

  /// Fetch Fitness Certificate (PDF format)
  Future<DriverDocumentResult> fetchFitnessCertificate({
    required String regNo,
    required String chasisNo,
    required String swdName,
    required String aadhaarNumber,
    required String fullName,
    required String mobile,
    required String email,
  }) async {
    try {
      final txnId = generateTxnId();
      final consent = createConsentArtifact(
        userMobile: mobile,
        userEmail: email,
        aadhaarNumber: aadhaarNumber,
      );

      final params = FitnessCertificateParams(
        regNo: regNo,
        swdName: swdName,
        chasisNo: chasisNo,
        uid: aadhaarNumber,
        fullName: fullName,
      );

      final request = ApiSetuRequest(
        txnId: txnId,
        format: 'pdf',
        certificateParameters: params.toJson(),
        consentArtifact: consent,
      );

      final response = await _dio.post(
        config.getEndpointUrl(TransportDocumentType.fitnessCertificate),
        data: request.toJson(),
        options: Options(
          headers: {
            'X-APISETU-APIKEY': config.apiKey,
            'X-APISETU-CLIENTID': config.clientId,
            'Content-Type': 'application/json',
          },
          responseType: ResponseType.bytes,
        ),
      );

      return DriverDocumentResult(
        documentType: TransportDocumentType.fitnessCertificate,
        success: true,
        pdfData: Uint8List.fromList(response.data as List<int>),
        txnId: txnId,
      );
    } catch (e) {
      return DriverDocumentResult(
        documentType: TransportDocumentType.fitnessCertificate,
        success: false,
        error: _extractError(e),
      );
    }
  }

  /// OPTIMIZED: Fetch all required driver documents in parallel (< 5 seconds)
  Future<DriverVerificationResult> verifyDriverDocuments({
    required String dlNo,
    required String regNo,
    required String chasisNo,
    required String swdName,
    required String aadhaarNumber,
    required String fullName,
    required String dob,
    required String mobile,
    required String email,
  }) async {
    final startTime = DateTime.now();

    try {
      // Fetch all documents in parallel
      final results = await Future.wait([
        fetchDrivingLicense(
          dlNo: dlNo,
          aadhaarNumber: aadhaarNumber,
          fullName: fullName,
          dob: dob,
          mobile: mobile,
          email: email,
        ),
        fetchVehicleRC(
          regNo: regNo,
          chasisNo: chasisNo,
          aadhaarNumber: aadhaarNumber,
          fullName: fullName,
          mobile: mobile,
          email: email,
        ),
        fetchVehicleInsurance(
          regNo: regNo,
          chasisNo: chasisNo,
          swdName: swdName,
          aadhaarNumber: aadhaarNumber,
          fullName: fullName,
          mobile: mobile,
          email: email,
        ),
        fetchFitnessCertificate(
          regNo: regNo,
          chasisNo: chasisNo,
          swdName: swdName,
          aadhaarNumber: aadhaarNumber,
          fullName: fullName,
          mobile: mobile,
          email: email,
        ),
      ]);

      final duration = DateTime.now().difference(startTime);

      final drivingLicense = results[0];
      final vehicleRC = results[1];
      final insurance = results[2];
      final fitness = results[3];

      return DriverVerificationResult(
        success: drivingLicense.success && vehicleRC.success,
        drivingLicense: drivingLicense,
        vehicleRC: vehicleRC,
        insurance: insurance,
        fitness: fitness,
        fetchDuration: duration,
        allDocumentsVerified: results.every((r) => r.success),
      );
    } catch (e) {
      return DriverVerificationResult(
        success: false,
        error: e.toString(),
        fetchDuration: DateTime.now().difference(startTime),
        allDocumentsVerified: false,
      );
    }
  }

  String _extractError(dynamic error) {
    if (error is DioException) {
      if (error.response?.data != null) {
        try {
          final errorData = error.response!.data as Map<String, dynamic>;
          final apiError = ApiSetuError.fromJson(errorData);
          return '${apiError.error}: ${apiError.errorDescription}';
        } catch (_) {
          return error.message ?? 'Network error occurred';
        }
      }
      return error.message ?? 'Network error occurred';
    }
    return error.toString();
  }
}

/// Result of a single document fetch
class DriverDocumentResult {
  final TransportDocumentType documentType;
  final bool success;
  final Uint8List? pdfData;
  final String? txnId;
  final String? error;

  DriverDocumentResult({
    required this.documentType,
    required this.success,
    this.pdfData,
    this.txnId,
    this.error,
  });

  bool get hasPdf => pdfData != null && pdfData!.isNotEmpty;
}

/// Complete driver verification result
class DriverVerificationResult {
  final bool success;
  final DriverDocumentResult? drivingLicense;
  final DriverDocumentResult? vehicleRC;
  final DriverDocumentResult? insurance;
  final DriverDocumentResult? fitness;
  final Duration fetchDuration;
  final String? error;
  final bool allDocumentsVerified;

  DriverVerificationResult({
    required this.success,
    this.drivingLicense,
    this.vehicleRC,
    this.insurance,
    this.fitness,
    required this.fetchDuration,
    this.error,
    required this.allDocumentsVerified,
  });

  bool get isFast => fetchDuration.inSeconds <= 5;
  bool get hasMandatoryDocs => (drivingLicense?.success ?? false) && (vehicleRC?.success ?? false);
  
  int get successCount {
    int count = 0;
    if (drivingLicense?.success ?? false) count++;
    if (vehicleRC?.success ?? false) count++;
    if (insurance?.success ?? false) count++;
    if (fitness?.success ?? false) count++;
    return count;
  }
}
