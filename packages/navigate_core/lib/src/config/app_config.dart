import 'package:flutter_riverpod/flutter_riverpod.dart';

enum EnvType {
  dev,
  prod,
}

class Env {
  static const apiBaseUrl = String.fromEnvironment('API_BASE_URL');
  static const negotiatorBaseUrl = String.fromEnvironment('NEGOTIATOR_URL');
  static const identityServiceBaseUrl = String.fromEnvironment('IDENTITY_SERVICE_BASE_URL');
  static const mapApiKey = String.fromEnvironment('MAPS_API_KEY');
  static const legacyMapApiKey = String.fromEnvironment('MAP_API_KEY');
  static const envType = String.fromEnvironment('ENV_TYPE', defaultValue: 'dev');
  static const supportServiceBaseUrl = String.fromEnvironment('SUPPORT_SERVICE_BASE_URL');
  static const svpBaseUrl = String.fromEnvironment('SVP_BASE_URL');
}

EnvType _parseEnvType(String raw) {
  final normalized = raw.trim().toLowerCase();
  if (normalized == 'prod' || normalized == 'production') return EnvType.prod;
  return EnvType.dev;
}

String _deriveSupportServiceBaseUrl(String apiBaseUrl) {
  final trimmed = apiBaseUrl.trim();
  if (trimmed.isEmpty) return '';

  try {
    final parsed = Uri.parse(trimmed);
    if (!parsed.hasScheme || parsed.host.isEmpty) return '';
    // Support service runs on port 8020
    return parsed.replace(port: 8020, path: '').toString();
  } catch (_) {
    return '';
  }
}

String _deriveNegotiatorBaseUrl(String apiBaseUrl) {
  final trimmed = apiBaseUrl.trim();
  if (trimmed.isEmpty) return '';

  try {
    final parsed = Uri.parse(trimmed);
    if (!parsed.hasScheme || parsed.host.isEmpty) return '';
    return parsed.replace(port: 8006).toString();
  } catch (_) {
    return '';
  }
}

String _deriveSvpBaseUrl(String apiBaseUrl) {
  final trimmed = apiBaseUrl.trim();
  if (trimmed.isEmpty) return '';

  try {
    final parsed = Uri.parse(trimmed);
    if (!parsed.hasScheme || parsed.host.isEmpty) return '';
    return parsed.replace(port: 8050, path: '').toString();
  } catch (_) {
    return '';
  }
}

String _deriveIdentityServiceBaseUrl(String apiBaseUrl) {
  final trimmed = apiBaseUrl.trim();
  if (trimmed.isEmpty) return '';

  try {
    final parsed = Uri.parse(trimmed);
    if (!parsed.hasScheme || parsed.host.isEmpty) return '';
    return parsed.replace(port: 8030, path: '').toString();
  } catch (_) {
    return '';
  }
}

class AppConfig {
  const AppConfig({
    required this.apiBaseUrl,
    required this.negotiatorBaseUrl,
    required this.mapApiKey,
    required this.envType,
    this.supportServiceBaseUrl = '',
    this.svpBaseUrl = '',
    this.identityServiceBaseUrl = '',
  });

  final String apiBaseUrl;
  final String negotiatorBaseUrl;
  final String supportServiceBaseUrl;
  final String svpBaseUrl;
  final String identityServiceBaseUrl;
  final String mapApiKey;
  final EnvType envType;

  bool get isDev => envType == EnvType.dev;
  bool get isProd => envType == EnvType.prod;

  static AppConfig fromEnv() {
    final mapApiKey = Env.mapApiKey.trim().isNotEmpty ? Env.mapApiKey : Env.legacyMapApiKey;
    final supportBaseUrl = Env.supportServiceBaseUrl.trim().isNotEmpty
        ? Env.supportServiceBaseUrl
        : _deriveSupportServiceBaseUrl(Env.apiBaseUrl);
    final negotiatorBaseUrl = Env.negotiatorBaseUrl.trim().isNotEmpty
        ? Env.negotiatorBaseUrl
        : _deriveNegotiatorBaseUrl(Env.apiBaseUrl);
    final svpBaseUrl = Env.svpBaseUrl.trim().isNotEmpty
        ? Env.svpBaseUrl
        : _deriveSvpBaseUrl(Env.apiBaseUrl);
    final identityServiceBaseUrl = Env.identityServiceBaseUrl.trim().isNotEmpty
        ? Env.identityServiceBaseUrl
        : _deriveIdentityServiceBaseUrl(Env.apiBaseUrl);
    return AppConfig(
      apiBaseUrl: Env.apiBaseUrl,
      negotiatorBaseUrl: negotiatorBaseUrl,
      supportServiceBaseUrl: supportBaseUrl,
      svpBaseUrl: svpBaseUrl,
      identityServiceBaseUrl: identityServiceBaseUrl,
      mapApiKey: mapApiKey,
      envType: _parseEnvType(Env.envType),
    );
  }

  String joinSupportServicePath(String path) {
    final base = supportServiceBaseUrl.trim();
    if (base.isEmpty) {
      throw StateError(
        'Missing SUPPORT_SERVICE_BASE_URL. Provide --dart-define=SUPPORT_SERVICE_BASE_URL=https://... at build/run time.',
      );
    }

    final normalizedBase = base.endsWith('/') ? base.substring(0, base.length - 1) : base;
    final rawPath = path.trim();
    if (rawPath.isEmpty) return normalizedBase;

    final normalizedPath = rawPath.startsWith('/') ? rawPath : '/$rawPath';
    return '$normalizedBase$normalizedPath';
  }

  String joinNegotiatorPath(String path) {
    final base = negotiatorBaseUrl.trim();
    if (base.isEmpty) {
      throw StateError(
        'Missing NEGOTIATOR_URL. Provide --dart-define=NEGOTIATOR_URL=https://... at build/run time.',
      );
    }

    final normalizedBase = base.endsWith('/') ? base.substring(0, base.length - 1) : base;
    final rawPath = path.trim();
    if (rawPath.isEmpty) return normalizedBase;

    final normalizedPath = rawPath.startsWith('/') ? rawPath : '/$rawPath';
    return '$normalizedBase$normalizedPath';
  }

  String joinSvpPath(String path) {
    final base = svpBaseUrl.trim();
    if (base.isEmpty) {
      // SVP is optional - return empty string if not configured
      return '';
    }

    final normalizedBase = base.endsWith('/') ? base.substring(0, base.length - 1) : base;
    final rawPath = path.trim();
    if (rawPath.isEmpty) return normalizedBase;

    final normalizedPath = rawPath.startsWith('/') ? rawPath : '/$rawPath';
    return '$normalizedBase$normalizedPath';
  }

  void validate() {
    if (apiBaseUrl.trim().isEmpty) {
      throw StateError(
        'Missing API_BASE_URL. Provide --dart-define=API_BASE_URL=https://... at build/run time.',
      );
    }

    try {
      final parsed = Uri.parse(apiBaseUrl);
      if (!parsed.hasScheme || parsed.host.isEmpty) {
        throw StateError('Invalid API_BASE_URL format. Must be a valid URL with scheme and host.');
      }
    } catch (e) {
      throw StateError('Invalid API_BASE_URL: $e');
    }

    if (negotiatorBaseUrl.trim().isEmpty) {
      throw StateError(
        'Missing NEGOTIATOR_URL. Provide --dart-define=NEGOTIATOR_URL=https://... at build/run time.',
      );
    }

    try {
      final parsed = Uri.parse(negotiatorBaseUrl);
      if (!parsed.hasScheme || parsed.host.isEmpty) {
        throw StateError('Invalid NEGOTIATOR_URL format. Must be a valid URL with scheme and host.');
      }
    } catch (e) {
      throw StateError('Invalid NEGOTIATOR_URL: $e');
    }
  }
}

final appConfigProvider = Provider<AppConfig>((ref) {
  final config = AppConfig.fromEnv();
  config.validate();
  return config;
});
