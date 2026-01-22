import 'package:flutter_dotenv/flutter_dotenv.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_core/navigate_core.dart';

import '../config/dynamic_config_loader.dart';

class ApiConfig {
  const ApiConfig({
    required this.apiBaseUrl,
    required this.negotiatorBaseUrl,
    required this.auctionSocketUrl,
    required this.kyberPublicKey,
    required this.endpoints,
    this.connectTimeout = const Duration(milliseconds: 5000),
    this.isDynamic = false,
  });

  final String apiBaseUrl;
  final String negotiatorBaseUrl;
  final String auctionSocketUrl;
  final String kyberPublicKey;
  final Map<String, String> endpoints;
  final Duration connectTimeout;
  final bool isDynamic;

  /// Load config from .env (static, build-time)
  static ApiConfig fromEnv() {
    final apiBaseUrl = (dotenv.env['API_BASE_URL'] ?? '').trim();
    final negotiatorBaseUrl = (dotenv.env['NEGOTIATOR_URL'] ?? '').trim();
    return ApiConfig(
      apiBaseUrl: apiBaseUrl,
      negotiatorBaseUrl: negotiatorBaseUrl.isNotEmpty
          ? negotiatorBaseUrl
          : _deriveNegotiatorBaseUrl(apiBaseUrl),
      auctionSocketUrl: (dotenv.env['AUCTION_SOCKET_URL'] ?? '').trim(),
      kyberPublicKey: (dotenv.env['KYBER_PUBLIC_KEY'] ?? '').trim(),
      endpoints: const {
        'auth': '/auth',
        'prefs': '/preferences',
        'bid': '/bid',
      },
    );
  }

  /// Load config dynamically from config server (runtime discovery)
  /// Falls back to .env values if config server unavailable
  static Future<ApiConfig> fromDynamicConfig() async {
    final loader = getDynamicConfigLoader();
    
    // Get fallback values from .env
    final fallbackApiBaseUrl = (dotenv.env['API_BASE_URL'] ?? '').trim();
    final fallbackNegotiatorUrl = (dotenv.env['NEGOTIATOR_URL'] ?? '').trim();
    final fallbackSupportUrl = (dotenv.env['SUPPORT_SERVICE_BASE_URL'] ?? '').trim();
    final fallbackIdentityUrl = (dotenv.env['IDENTITY_SERVICE_BASE_URL'] ?? '').trim();
    
    final endpoints = await loader.loadEndpoints(
      fallbackApiBaseUrl: fallbackApiBaseUrl,
      fallbackIdentityUrl: fallbackIdentityUrl.isNotEmpty 
          ? fallbackIdentityUrl 
          : _deriveIdentityUrl(fallbackApiBaseUrl),
      fallbackNegotiatorUrl: fallbackNegotiatorUrl.isNotEmpty
          ? fallbackNegotiatorUrl
          : _deriveNegotiatorBaseUrl(fallbackApiBaseUrl),
      fallbackSupportUrl: fallbackSupportUrl.isNotEmpty
          ? fallbackSupportUrl
          : _deriveSupportServiceBaseUrl(fallbackApiBaseUrl),
    );
    
    return ApiConfig(
      apiBaseUrl: endpoints['api_base_url'] ?? fallbackApiBaseUrl,
      negotiatorBaseUrl: endpoints['negotiator_url'] ?? _deriveNegotiatorBaseUrl(fallbackApiBaseUrl),
      auctionSocketUrl: endpoints['websocket_url'] ?? (dotenv.env['AUCTION_SOCKET_URL'] ?? '').trim(),
      kyberPublicKey: (dotenv.env['KYBER_PUBLIC_KEY'] ?? '').trim(),
      endpoints: const {
        'auth': '/auth',
        'prefs': '/preferences',
        'bid': '/bid',
      },
      isDynamic: true,
    );
  }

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

  /// LLM configuration (model-agnostic - swap provider by changing .env)
  static String get llmApiKey => (dotenv.env['LLM_API_KEY'] ?? '').trim();
  static String get llmBaseUrl =>
      (dotenv.env['LLM_BASE_URL'] ?? 'https://api.x.ai/v1').trim();
  static String get llmModel => (dotenv.env['LLM_MODEL'] ?? 'grok-2').trim();
  static String get llmProvider => (dotenv.env['LLM_PROVIDER'] ?? 'xai').trim();

  static EnvType _parseEnvType(String raw) {
    final normalized = raw.trim().toLowerCase();
    if (normalized == 'prod' || normalized == 'production') return EnvType.prod;
    return EnvType.dev;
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

  AppConfig toAppConfig() {
    final supportServiceBaseUrl =
        (dotenv.env['SUPPORT_SERVICE_BASE_URL'] ?? '').trim();
    final identityServiceBaseUrl =
        (dotenv.env['IDENTITY_SERVICE_BASE_URL'] ?? '').trim();
    final mapApiKey = (dotenv.env['MAPS_API_KEY'] ?? '').trim().isNotEmpty
        ? (dotenv.env['MAPS_API_KEY'] ?? '').trim()
        : (dotenv.env['MAP_API_KEY'] ?? '').trim();

    final envType = _parseEnvType((dotenv.env['ENV_TYPE'] ?? 'dev').trim());

    return AppConfig(
      apiBaseUrl: apiBaseUrl,
      negotiatorBaseUrl: negotiatorBaseUrl,
      supportServiceBaseUrl: supportServiceBaseUrl.trim().isNotEmpty
          ? supportServiceBaseUrl
          : _deriveSupportServiceBaseUrl(apiBaseUrl),
      identityServiceBaseUrl: identityServiceBaseUrl.trim().isNotEmpty
          ? identityServiceBaseUrl
          : _deriveIdentityUrl(apiBaseUrl),
      mapApiKey: mapApiKey,
      envType: envType,
    );
  }
}

final apiConfigProvider = Provider<ApiConfig>((ref) {
  return ApiConfig.fromEnv();
});
