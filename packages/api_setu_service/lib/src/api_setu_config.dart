/// API Setu Configuration for Transport Documents
/// Ministry of Road Transport and Highways Integration
class ApiSetuConfig {
  final String baseUrl;
  final String clientId;
  final String clientSecret;
  final String apiKey;

  const ApiSetuConfig({
    required this.baseUrl,
    required this.clientId,
    required this.clientSecret,
    required this.apiKey,
  });

  /// Default production URL
  static const String productionUrl = 'https://apisetu.gov.in/certificate/v3/transport';

  /// Get endpoint URL for specific document type
  String getEndpointUrl(TransportDocumentType type) {
    return '$baseUrl${type.endpoint}';
  }
}

/// Transport document types available via API Setu
enum TransportDocumentType {
  drivingLicense('/drvlc', 'Driving License'),
  vehicleRegistration('/rvcer', 'Vehicle Registration Certificate'),
  vehicleInsurance('/vhinsc', 'Vehicle Insurance Certificate'),
  fitnessCertificate('/fitcer', 'Fitness Certificate'),
  challan('/chaln', 'Challan');

  final String endpoint;
  final String displayName;

  const TransportDocumentType(this.endpoint, this.displayName);
}

/// Base request structure for API Setu
class ApiSetuRequest {
  final String txnId;
  final String format; // 'pdf' or 'xml'
  final Map<String, dynamic> certificateParameters;
  final ConsentArtifact consentArtifact;

  ApiSetuRequest({
    required this.txnId,
    required this.format,
    required this.certificateParameters,
    required this.consentArtifact,
  });

  Map<String, dynamic> toJson() {
    return {
      'txnId': txnId,
      'format': format,
      'certificateParameters': certificateParameters,
      'consentArtifact': consentArtifact.toJson(),
    };
  }
}

/// Consent artifact structure
class ConsentArtifact {
  final Consent consent;
  final Signature signature;

  ConsentArtifact({
    required this.consent,
    required this.signature,
  });

  Map<String, dynamic> toJson() {
    return {
      'consent': consent.toJson(),
      'signature': signature.toJson(),
    };
  }
}

/// Consent details
class Consent {
  final String consentId;
  final DateTime timestamp;
  final DataParty dataConsumer;
  final DataParty dataProvider;
  final Purpose purpose;
  final User user;
  final Data data;
  final Permission permission;

  Consent({
    required this.consentId,
    required this.timestamp,
    required this.dataConsumer,
    required this.dataProvider,
    required this.purpose,
    required this.user,
    required this.data,
    required this.permission,
  });

  Map<String, dynamic> toJson() {
    return {
      'consentId': consentId,
      'timestamp': timestamp.toIso8601String(),
      'dataConsumer': dataConsumer.toJson(),
      'dataProvider': dataProvider.toJson(),
      'purpose': purpose.toJson(),
      'user': user.toJson(),
      'data': data.toJson(),
      'permission': permission.toJson(),
    };
  }
}

class DataParty {
  final String id;

  DataParty({required this.id});

  Map<String, dynamic> toJson() => {'id': id};
}

class Purpose {
  final String description;

  Purpose({required this.description});

  Map<String, dynamic> toJson() => {'description': description};
}

class User {
  final String idType;
  final String idNumber;
  final String mobile;
  final String email;

  User({
    required this.idType,
    required this.idNumber,
    required this.mobile,
    required this.email,
  });

  Map<String, dynamic> toJson() {
    return {
      'idType': idType,
      'idNumber': idNumber,
      'mobile': mobile,
      'email': email,
    };
  }
}

class Data {
  final String id;

  Data({required this.id});

  Map<String, dynamic> toJson() => {'id': id};
}

class Permission {
  final String access;
  final DateRange dateRange;
  final Frequency frequency;

  Permission({
    required this.access,
    required this.dateRange,
    required this.frequency,
  });

  Map<String, dynamic> toJson() {
    return {
      'access': access,
      'dateRange': dateRange.toJson(),
      'frequency': frequency.toJson(),
    };
  }
}

class DateRange {
  final DateTime from;
  final DateTime to;

  DateRange({
    required this.from,
    required this.to,
  });

  Map<String, dynamic> toJson() {
    return {
      'from': from.toIso8601String(),
      'to': to.toIso8601String(),
    };
  }
}

class Frequency {
  final String unit;
  final int value;
  final int repeats;

  Frequency({
    required this.unit,
    required this.value,
    required this.repeats,
  });

  Map<String, dynamic> toJson() {
    return {
      'unit': unit,
      'value': value,
      'repeats': repeats,
    };
  }
}

class Signature {
  final String signature;

  Signature({required this.signature});

  Map<String, dynamic> toJson() => {'signature': signature};
}

/// Driving License request parameters
class DrivingLicenseParams {
  final String dlNo;
  final String uid;
  final String fullName;
  final String dob;

  DrivingLicenseParams({
    required this.dlNo,
    required this.uid,
    required this.fullName,
    required this.dob,
  });

  Map<String, dynamic> toJson() {
    return {
      'dlno': '$dlNo. As per your Driving License.',
      'UID': uid,
      'FullName': fullName,
      'DOB': dob,
    };
  }
}

/// Vehicle Registration request parameters
class VehicleRegistrationParams {
  final String regNo;
  final String chasisNo;
  final String uid;
  final String fullName;

  VehicleRegistrationParams({
    required this.regNo,
    required this.chasisNo,
    required this.uid,
    required this.fullName,
  });

  Map<String, dynamic> toJson() {
    return {
      'reg_no': '$regNo. As per your Vehicle Registration Certificate.',
      'chasis_no': '$chasisNo. As per your Vehicle Registration Certificate.',
      'UID': uid,
      'FullName': fullName,
    };
  }
}

/// Vehicle Insurance request parameters
class VehicleInsuranceParams {
  final String regNo;
  final String swdName;
  final String chasisNo;
  final String uid;
  final String fullName;

  VehicleInsuranceParams({
    required this.regNo,
    required this.swdName,
    required this.chasisNo,
    required this.uid,
    required this.fullName,
  });

  Map<String, dynamic> toJson() {
    return {
      'reg_no': regNo,
      'swd_name': swdName,
      'chasis_no': chasisNo,
      'UID': uid,
      'FullName': fullName,
    };
  }
}

/// Fitness Certificate request parameters  
class FitnessCertificateParams {
  final String regNo;
  final String swdName;
  final String chasisNo;
  final String uid;
  final String fullName;

  FitnessCertificateParams({
    required this.regNo,
    required this.swdName,
    required this.chasisNo,
    required this.uid,
    required this.fullName,
  });

  Map<String, dynamic> toJson() {
    return {
      'reg_no': regNo,
      'swd_name': swdName,
      'chasis_no': chasisNo,
      'UID': uid,
      'FullName': fullName,
    };
  }
}

/// API Setu error response
class ApiSetuError {
  final String error;
  final String errorDescription;

  ApiSetuError({
    required this.error,
    required this.errorDescription,
  });

  factory ApiSetuError.fromJson(Map<String, dynamic> json) {
    return ApiSetuError(
      error: json['error'] as String? ?? 'Unknown error',
      errorDescription: json['errorDescription'] as String? ?? 'No description provided',
    );
  }
}
