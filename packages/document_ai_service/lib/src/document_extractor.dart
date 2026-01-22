import 'dart:typed_data';
import 'package:dio/dio.dart';

/// AI-powered document extraction service
/// Uses Google Document AI or similar OCR/AI services to extract validity dates
class DocumentAIExtractor {
  final String apiEndpoint;
  final String apiKey;
  final Dio _dio;

  DocumentAIExtractor({
    required this.apiEndpoint,
    required this.apiKey,
    Dio? dio,
  }) : _dio = dio ?? Dio(BaseOptions(
          connectTimeout: const Duration(seconds: 30),
          receiveTimeout: const Duration(seconds: 30),
        ));

  /// Extract document information from PDF using AI
  Future<DocumentExtractionResult> extractFromPDF({
    required Uint8List pdfBytes,
    required DocumentType documentType,
  }) async {
    try {
      final response = await _dio.post(
        apiEndpoint,
        data: FormData.fromMap({
          'file': MultipartFile.fromBytes(pdfBytes, filename: 'document.pdf'),
          'document_type': documentType.name,
          'extract_fields': [
            'issue_date',
            'valid_from',
            'valid_until',
            'expiry_date',
            'license_number',
            'registration_number',
            'name',
            'dob',
          ].join(','),
        }),
        options: Options(
          headers: {
            'Authorization': 'Bearer $apiKey',
            'Content-Type': 'multipart/form-data',
          },
        ),
      );

      final data = response.data as Map<String, dynamic>;
      return DocumentExtractionResult.fromJson(data);
    } catch (e) {
      throw DocumentExtractionException('Failed to extract document data: $e');
    }
  }

  /// Extract driving license information
  Future<DrivingLicenseData> extractDrivingLicense(Uint8List pdfBytes) async {
    final result = await extractFromPDF(
      pdfBytes: pdfBytes,
      documentType: DocumentType.drivingLicense,
    );

    return DrivingLicenseData(
      licenseNumber: result.fields['license_number'] as String? ?? '',
      holderName: result.fields['name'] as String? ?? '',
      dob: _parseDate(result.fields['dob']),
      issueDate: _parseDate(result.fields['issue_date']),
      validFrom: _parseDate(result.fields['valid_from']),
      validUntil: _parseDate(result.fields['valid_until']),
      bloodGroup: result.fields['blood_group'] as String?,
      address: result.fields['address'] as String?,
      vehicleClasses: _extractVehicleClasses(result.fields['vehicle_classes']),
      confidence: result.confidence,
    );
  }

  /// Extract vehicle registration information
  Future<VehicleRegistrationData> extractVehicleRC(Uint8List pdfBytes) async {
    final result = await extractFromPDF(
      pdfBytes: pdfBytes,
      documentType: DocumentType.vehicleRegistration,
    );

    return VehicleRegistrationData(
      registrationNumber: result.fields['registration_number'] as String? ?? '',
      ownerName: result.fields['name'] as String? ?? '',
      vehicleMake: result.fields['make'] as String?,
      vehicleModel: result.fields['model'] as String?,
      registrationDate: _parseDate(result.fields['registration_date']),
      validUntil: _parseDate(result.fields['valid_until']),
      chasisNumber: result.fields['chasis_number'] as String?,
      engineNumber: result.fields['engine_number'] as String?,
      fuelType: result.fields['fuel_type'] as String?,
      vehicleClass: result.fields['vehicle_class'] as String?,
      confidence: result.confidence,
    );
  }

  /// Extract insurance information
  Future<InsuranceData> extractInsurance(Uint8List pdfBytes) async {
    final result = await extractFromPDF(
      pdfBytes: pdfBytes,
      documentType: DocumentType.insurance,
    );

    return InsuranceData(
      policyNumber: result.fields['policy_number'] as String? ?? '',
      insuredName: result.fields['name'] as String? ?? '',
      vehicleNumber: result.fields['vehicle_number'] as String?,
      issueDate: _parseDate(result.fields['issue_date']),
      validFrom: _parseDate(result.fields['valid_from']),
      validUntil: _parseDate(result.fields['valid_until']),
      insuranceCompany: result.fields['insurance_company'] as String?,
      coverageType: result.fields['coverage_type'] as String?,
      confidence: result.confidence,
    );
  }

  /// Extract fitness certificate information
  Future<FitnessData> extractFitness(Uint8List pdfBytes) async {
    final result = await extractFromPDF(
      pdfBytes: pdfBytes,
      documentType: DocumentType.fitness,
    );

    return FitnessData(
      vehicleNumber: result.fields['vehicle_number'] as String? ?? '',
      ownerName: result.fields['name'] as String? ?? '',
      issueDate: _parseDate(result.fields['issue_date']),
      validFrom: _parseDate(result.fields['valid_from']),
      validUntil: _parseDate(result.fields['valid_until']),
      testingAuthority: result.fields['testing_authority'] as String?,
      confidence: result.confidence,
    );
  }

  DateTime? _parseDate(dynamic dateValue) {
    if (dateValue == null) return null;
    
    try {
      if (dateValue is String) {
        // Try multiple date formats
        final formats = [
          RegExp(r'(\d{2})-(\d{2})-(\d{4})'), // DD-MM-YYYY
          RegExp(r'(\d{2})/(\d{2})/(\d{4})'), // DD/MM/YYYY
          RegExp(r'(\d{4})-(\d{2})-(\d{2})'), // YYYY-MM-DD
        ];

        for (final format in formats) {
          final match = format.firstMatch(dateValue);
          if (match != null) {
            if (format == formats[0] || format == formats[1]) {
              // DD-MM-YYYY or DD/MM/YYYY
              final day = int.parse(match.group(1)!);
              final month = int.parse(match.group(2)!);
              final year = int.parse(match.group(3)!);
              return DateTime(year, month, day);
            } else {
              // YYYY-MM-DD
              final year = int.parse(match.group(1)!);
              final month = int.parse(match.group(2)!);
              final day = int.parse(match.group(3)!);
              return DateTime(year, month, day);
            }
          }
        }
        
        // Try ISO format
        return DateTime.tryParse(dateValue);
      }
      return null;
    } catch (e) {
      return null;
    }
  }

  List<String> _extractVehicleClasses(dynamic value) {
    if (value == null) return [];
    if (value is List) return value.map((e) => e.toString()).toList();
    if (value is String) return value.split(',').map((e) => e.trim()).toList();
    return [];
  }
}

enum DocumentType {
  drivingLicense,
  vehicleRegistration,
  insurance,
  fitness,
}

/// Generic extraction result
class DocumentExtractionResult {
  final Map<String, dynamic> fields;
  final double confidence;
  final bool success;
  final String? error;

  DocumentExtractionResult({
    required this.fields,
    required this.confidence,
    required this.success,
    this.error,
  });

  factory DocumentExtractionResult.fromJson(Map<String, dynamic> json) {
    return DocumentExtractionResult(
      fields: json['fields'] as Map<String, dynamic>? ?? {},
      confidence: (json['confidence'] as num?)?.toDouble() ?? 0.0,
      success: json['success'] as bool? ?? false,
      error: json['error'] as String?,
    );
  }
}

/// Driving License extracted data
class DrivingLicenseData {
  final String licenseNumber;
  final String holderName;
  final DateTime? dob;
  final DateTime? issueDate;
  final DateTime? validFrom;
  final DateTime? validUntil;
  final String? bloodGroup;
  final String? address;
  final List<String> vehicleClasses;
  final double confidence;

  DrivingLicenseData({
    required this.licenseNumber,
    required this.holderName,
    this.dob,
    this.issueDate,
    this.validFrom,
    this.validUntil,
    this.bloodGroup,
    this.address,
    this.vehicleClasses = const [],
    required this.confidence,
  });

  bool get isValid {
    if (validUntil == null) return false;
    return validUntil!.isAfter(DateTime.now());
  }

  int get daysUntilExpiry {
    if (validUntil == null) return 0;
    return validUntil!.difference(DateTime.now()).inDays;
  }

  Map<String, dynamic> toJson() {
    return {
      'license_number': licenseNumber,
      'holder_name': holderName,
      'dob': dob?.toIso8601String(),
      'issue_date': issueDate?.toIso8601String(),
      'valid_from': validFrom?.toIso8601String(),
      'valid_until': validUntil?.toIso8601String(),
      'blood_group': bloodGroup,
      'address': address,
      'vehicle_classes': vehicleClasses,
      'confidence': confidence,
      'is_valid': isValid,
      'days_until_expiry': daysUntilExpiry,
    };
  }
}

/// Vehicle Registration extracted data
class VehicleRegistrationData {
  final String registrationNumber;
  final String ownerName;
  final String? vehicleMake;
  final String? vehicleModel;
  final DateTime? registrationDate;
  final DateTime? validUntil;
  final String? chasisNumber;
  final String? engineNumber;
  final String? fuelType;
  final String? vehicleClass;
  final double confidence;

  VehicleRegistrationData({
    required this.registrationNumber,
    required this.ownerName,
    this.vehicleMake,
    this.vehicleModel,
    this.registrationDate,
    this.validUntil,
    this.chasisNumber,
    this.engineNumber,
    this.fuelType,
    this.vehicleClass,
    required this.confidence,
  });

  bool get isValid {
    if (validUntil == null) return true; // RCs often don't have expiry
    return validUntil!.isAfter(DateTime.now());
  }

  Map<String, dynamic> toJson() {
    return {
      'registration_number': registrationNumber,
      'owner_name': ownerName,
      'vehicle_make': vehicleMake,
      'vehicle_model': vehicleModel,
      'registration_date': registrationDate?.toIso8601String(),
      'valid_until': validUntil?.toIso8601String(),
      'chasis_number': chasisNumber,
      'engine_number': engineNumber,
      'fuel_type': fuelType,
      'vehicle_class': vehicleClass,
      'confidence': confidence,
      'is_valid': isValid,
    };
  }
}

/// Insurance extracted data
class InsuranceData {
  final String policyNumber;
  final String insuredName;
  final String? vehicleNumber;
  final DateTime? issueDate;
  final DateTime? validFrom;
  final DateTime? validUntil;
  final String? insuranceCompany;
  final String? coverageType;
  final double confidence;

  InsuranceData({
    required this.policyNumber,
    required this.insuredName,
    this.vehicleNumber,
    this.issueDate,
    this.validFrom,
    this.validUntil,
    this.insuranceCompany,
    this.coverageType,
    required this.confidence,
  });

  bool get isValid {
    if (validUntil == null) return false;
    return validUntil!.isAfter(DateTime.now());
  }

  int get daysUntilExpiry {
    if (validUntil == null) return 0;
    return validUntil!.difference(DateTime.now()).inDays;
  }

  Map<String, dynamic> toJson() {
    return {
      'policy_number': policyNumber,
      'insured_name': insuredName,
      'vehicle_number': vehicleNumber,
      'issue_date': issueDate?.toIso8601String(),
      'valid_from': validFrom?.toIso8601String(),
      'valid_until': validUntil?.toIso8601String(),
      'insurance_company': insuranceCompany,
      'coverage_type': coverageType,
      'confidence': confidence,
      'is_valid': isValid,
      'days_until_expiry': daysUntilExpiry,
    };
  }
}

/// Fitness certificate extracted data
class FitnessData {
  final String vehicleNumber;
  final String ownerName;
  final DateTime? issueDate;
  final DateTime? validFrom;
  final DateTime? validUntil;
  final String? testingAuthority;
  final double confidence;

  FitnessData({
    required this.vehicleNumber,
    required this.ownerName,
    this.issueDate,
    this.validFrom,
    this.validUntil,
    this.testingAuthority,
    required this.confidence,
  });

  bool get isValid {
    if (validUntil == null) return false;
    return validUntil!.isAfter(DateTime.now());
  }

  int get daysUntilExpiry {
    if (validUntil == null) return 0;
    return validUntil!.difference(DateTime.now()).inDays;
  }

  Map<String, dynamic> toJson() {
    return {
      'vehicle_number': vehicleNumber,
      'owner_name': ownerName,
      'issue_date': issueDate?.toIso8601String(),
      'valid_from': validFrom?.toIso8601String(),
      'valid_until': validUntil?.toIso8601String(),
      'testing_authority': testingAuthority,
      'confidence': confidence,
      'is_valid': isValid,
      'days_until_expiry': daysUntilExpiry,
    };
  }
}

class DocumentExtractionException implements Exception {
  final String message;
  DocumentExtractionException(this.message);

  @override
  String toString() => 'DocumentExtractionException: $message';
}
