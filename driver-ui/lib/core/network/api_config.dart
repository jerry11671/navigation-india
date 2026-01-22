import 'package:flutter_dotenv/flutter_dotenv.dart';
import 'package:navigate_core/navigate_core.dart';

import '../config/dynamic_config_loader.dart';

class ApiConfig {
  ApiConfig._();

  static const String authEndpoint = '/auth';
  static const String prefsEndpoint = '/preferences';
  static const String bidEndpoint = '/bid';

  static const Duration connectTimeout = Duration(milliseconds: 5000);

  // Dynamic endpoints (populated by loadDynamic)
  static String? _dynamicApiBaseUrl;
  static String? _dynamicNegotiatorUrl;
  static String? _dynamicSupportUrl;
  static String? _dynamicWebsocketUrl;
  static bool _isDynamic = false;

  static Future<void> load() {
    return dotenv.load(fileName: 'assets/.env');
  }

  /// Load config dynamically from config server (runtime discovery)
  /// Falls back to .env values if config server unavailable
  static Future<void> loadDynamic() async {
    final loader = getDynamicConfigLoader();
    
    final endpoints = await loader.loadEndpoints(
      fallbackApiBaseUrl: (dotenv.env['API_BASE_URL'] ?? '').trim(),
      fallbackIdentityUrl: _deriveIdentityUrl((dotenv.env['API_BASE_URL'] ?? '').trim()),
      fallbackNegotiatorUrl: (dotenv.env['NEGOTIATOR_URL'] ?? '').trim().isNotEmpty
          ? (dotenv.env['NEGOTIATOR_URL'] ?? '').trim()
          : _deriveNegotiatorBaseUrl((dotenv.env['API_BASE_URL'] ?? '').trim()),
      fallbackSupportUrl: (dotenv.env['SUPPORT_SERVICE_BASE_URL'] ?? '').trim().isNotEmpty
          ? (dotenv.env['SUPPORT_SERVICE_BASE_URL'] ?? '').trim()
          : _deriveSupportServiceBaseUrl((dotenv.env['API_BASE_URL'] ?? '').trim()),
    );
    
    _dynamicApiBaseUrl = endpoints['api_base_url'];
    _dynamicNegotiatorUrl = endpoints['negotiator_url'];
    _dynamicSupportUrl = endpoints['support_url'];
    _dynamicWebsocketUrl = endpoints['websocket_url'];
    _isDynamic = true;
  }

  static bool get isDynamic => _isDynamic;

  static String _deriveIdentityUrl(String apiBaseUrl) {
    final trimmed = apiBaseUrl.trim();
    if (trimmed.isEmpty) return '';
    try {
      final parsed = Uri.parse(trimmed);
      return parsed.replace(port: 8030, path: '').toString();
    } catch (_) {
      return '';
    }
  }

  static String get identityServiceBaseUrl {
    final explicit = (dotenv.env['IDENTITY_SERVICE_BASE_URL'] ?? '').trim();
    if (explicit.isNotEmpty) return explicit;
    return _deriveIdentityUrl(apiBaseUrl);
  }

  static String get apiBaseUrl => 
      _dynamicApiBaseUrl ?? (dotenv.env['API_BASE_URL'] ?? '').trim();

  static String get negotiatorBaseUrl {
    if (_dynamicNegotiatorUrl != null && _dynamicNegotiatorUrl!.isNotEmpty) {
      return _dynamicNegotiatorUrl!;
    }
    final explicit = (dotenv.env['NEGOTIATOR_URL'] ?? '').trim();
    if (explicit.isNotEmpty) return explicit;
    return _deriveNegotiatorBaseUrl(apiBaseUrl);
  }

  static String get auctionSocketUrl =>
      (dotenv.env['AUCTION_SOCKET_URL'] ?? '').trim();

  static String? get mapTileUrlTemplate {
    final value = (dotenv.env['MAP_TILE_URL_TEMPLATE'] ?? '').trim();
    return value.isEmpty ? null : value;
  }

  static String get _envTypeRaw {
    final value = (dotenv.env['ENV_TYPE'] ?? dotenv.env['ENVIRONMENT'] ?? 'dev')
        .trim();
    return value.isEmpty ? 'dev' : value;
  }

  static EnvType get envType {
    final normalized = _envTypeRaw.trim().toLowerCase();
    if (normalized == 'prod' || normalized == 'production') {
      return EnvType.prod;
    }
    return EnvType.dev;
  }

  static String get mapApiKey {
    final primary = (dotenv.env['MAPS_API_KEY'] ?? '').trim();
    if (primary.isNotEmpty) return primary;
    return (dotenv.env['MAP_API_KEY'] ?? '').trim();
  }

  static String _deriveSupportServiceBaseUrl(String apiBaseUrl) {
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

  static String _deriveNegotiatorBaseUrl(String apiBaseUrl) {
    final trimmed = apiBaseUrl.trim();
    if (trimmed.isEmpty) return '';

    try {
      final parsed = Uri.parse(trimmed);
      return parsed.replace(port: 8006).toString();
    } catch (_) {
      return '';
    }
  }

  static String get supportServiceBaseUrl {
    if (_dynamicSupportUrl != null && _dynamicSupportUrl!.isNotEmpty) {
      return _dynamicSupportUrl!;
    }
    final explicit = (dotenv.env['SUPPORT_SERVICE_BASE_URL'] ?? '').trim();
    if (explicit.isNotEmpty) return explicit;
    return _deriveSupportServiceBaseUrl(apiBaseUrl);
  }

  static String get trainingServiceBaseUrl {
    final explicit = (dotenv.env['TRAINING_SERVICE_BASE_URL'] ?? '').trim();
    if (explicit.isNotEmpty) return explicit;
    return _deriveTrainingServiceBaseUrl(apiBaseUrl);
  }

  static String _deriveTrainingServiceBaseUrl(String apiBaseUrl) {
    final trimmed = apiBaseUrl.trim();
    if (trimmed.isEmpty) return '';

    try {
      final parsed = Uri.parse(trimmed);
      if (!parsed.hasScheme || parsed.host.isEmpty) return '';
      // Training service runs on port 8040
      return parsed.replace(port: 8040, path: '').toString();
    } catch (_) {
      return '';
    }
  }

  static AppConfig toAppConfig() {
    return AppConfig(
      apiBaseUrl: apiBaseUrl,
      negotiatorBaseUrl: negotiatorBaseUrl,
      supportServiceBaseUrl: supportServiceBaseUrl,
      identityServiceBaseUrl: identityServiceBaseUrl,
      mapApiKey: mapApiKey,
      envType: envType,
    );
  }

  /// LLM configuration (model-agnostic - swap provider by changing .env)
  static String get llmApiKey => (dotenv.env['LLM_API_KEY'] ?? '').trim();
  static String get llmBaseUrl =>
      (dotenv.env['LLM_BASE_URL'] ?? 'https://api.x.ai/v1').trim();
  static String get llmModel => (dotenv.env['LLM_MODEL'] ?? 'grok-2').trim();
  static String get llmProvider => (dotenv.env['LLM_PROVIDER'] ?? 'xai').trim();
}
