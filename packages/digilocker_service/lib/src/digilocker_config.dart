/// DigiLocker API Configuration
class DigiLockerConfig {
  final String clientId;
  final String clientSecret;
  final String redirectUri;
  final String baseUrl;

  const DigiLockerConfig({
    required this.clientId,
    required this.clientSecret,
    required this.redirectUri,
    this.baseUrl = 'https://api.digitallocker.gov.in',
  });

  /// Authorization URL for OAuth flow
  String getAuthorizationUrl(String state) {
    return '$baseUrl/public/oauth2/1/authorize'
        '?response_type=code'
        '&client_id=$clientId'
        '&redirect_uri=$redirectUri'
        '&state=$state';
  }

  /// Token exchange endpoint
  String get tokenUrl => '$baseUrl/public/oauth2/1/token';

  /// User profile endpoint
  String get userProfileUrl => '$baseUrl/public/oauth2/1/user';

  /// Issued documents list endpoint
  String get issuedDocumentsUrl => '$baseUrl/public/oauth2/2/files/issued';

  /// File download endpoint
  String fileUrl(String uri) => '$baseUrl/public/oauth2/2/file/$uri';
}

/// Document types available in DigiLocker
enum DigiLockerDocumentType {
  aadhaar('Aadhaar', 'in.gov.uidai.aadhaar'),
  drivingLicense('Driving License', 'in.gov.transport-DL'),
  vehicleRC('Vehicle Registration', 'in.gov.transport-RC'),
  pan('PAN Card', 'in.gov.incometax.pan'),
  passport('Passport', 'in.gov.mea.passport'),
  voterID('Voter ID', 'in.gov.eci.voterid');

  final String displayName;
  final String uriPrefix;

  const DigiLockerDocumentType(this.displayName, this.uriPrefix);
}

/// User profile data from DigiLocker
class DigiLockerUserProfile {
  final String name;
  final String dateOfBirth;
  final String gender;
  final String? email;
  final String? phone;
  final String digilockerId;
  final String? photo; // Base64 encoded photo

  DigiLockerUserProfile({
    required this.name,
    required this.dateOfBirth,
    required this.gender,
    this.email,
    this.phone,
    required this.digilockerId,
    this.photo,
  });

  factory DigiLockerUserProfile.fromJson(Map<String, dynamic> json) {
    return DigiLockerUserProfile(
      name: json['name'] as String? ?? '',
      dateOfBirth: json['dob'] as String? ?? '',
      gender: json['gender'] as String? ?? '',
      email: json['email'] as String?,
      phone: json['phone'] as String?,
      digilockerId: json['digilockerid'] as String? ?? '',
      photo: json['photo'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'name': name,
      'dob': dateOfBirth,
      'gender': gender,
      'email': email,
      'phone': phone,
      'digilockerid': digilockerId,
      'photo': photo,
    };
  }

  /// Calculate age from date of birth (format: DD/MM/YYYY)
  int get age {
    try {
      final parts = dateOfBirth.split('/');
      if (parts.length != 3) return 0;
      
      final day = int.parse(parts[0]);
      final month = int.parse(parts[1]);
      final year = int.parse(parts[2]);
      
      final dob = DateTime(year, month, day);
      final now = DateTime.now();
      
      int age = now.year - dob.year;
      if (now.month < dob.month || (now.month == dob.month && now.day < dob.day)) {
        age--;
      }
      
      return age;
    } catch (e) {
      return 0;
    }
  }
}

/// Document metadata from DigiLocker
class DigiLockerDocument {
  final String name;
  final String description;
  final String uri;
  final String docType;
  final String issuer;
  final String? issueDate;
  final String? validUpto;
  final int size;
  final String? mime;

  DigiLockerDocument({
    required this.name,
    required this.description,
    required this.uri,
    required this.docType,
    required this.issuer,
    this.issueDate,
    this.validUpto,
    required this.size,
    this.mime,
  });

  factory DigiLockerDocument.fromJson(Map<String, dynamic> json) {
    return DigiLockerDocument(
      name: json['name'] as String? ?? '',
      description: json['description'] as String? ?? '',
      uri: json['uri'] as String? ?? '',
      docType: json['doctype'] as String? ?? '',
      issuer: json['issuer'] as String? ?? '',
      issueDate: json['date'] as String?,
      validUpto: json['validupto'] as String?,
      size: json['size'] as int? ?? 0,
      mime: json['mime'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'name': name,
      'description': description,
      'uri': uri,
      'doctype': docType,
      'issuer': issuer,
      'date': issueDate,
      'validupto': validUpto,
      'size': size,
      'mime': mime,
    };
  }
}

/// OAuth token response
class DigiLockerTokenResponse {
  final String accessToken;
  final String tokenType;
  final int expiresIn;
  final String? refreshToken;
  final String digilockerId;

  DigiLockerTokenResponse({
    required this.accessToken,
    required this.tokenType,
    required this.expiresIn,
    this.refreshToken,
    required this.digilockerId,
  });

  factory DigiLockerTokenResponse.fromJson(Map<String, dynamic> json) {
    return DigiLockerTokenResponse(
      accessToken: json['access_token'] as String? ?? '',
      tokenType: json['token_type'] as String? ?? 'Bearer',
      expiresIn: json['expires_in'] as int? ?? 3600,
      refreshToken: json['refresh_token'] as String?,
      digilockerId: json['digilockerid'] as String? ?? '',
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'access_token': accessToken,
      'token_type': tokenType,
      'expires_in': expiresIn,
      'refresh_token': refreshToken,
      'digilockerid': digilockerId,
    };
  }
}
