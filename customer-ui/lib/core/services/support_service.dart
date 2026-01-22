import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_core/navigate_core.dart';

enum SupportChatRole {
  user,
  bot,
}

class SupportChatHistoryMessage {
  const SupportChatHistoryMessage({
    required this.role,
    required this.content,
    this.ts,
  });

  final SupportChatRole role;
  final String content;
  final DateTime? ts;

  Map<String, dynamic> toJson() {
    return {
      'role': role.name,
      'content': content,
      if (ts != null) 'ts': ts!.toIso8601String(),
    };
  }
}

class SupportService {
  SupportService({
    required ApiClient apiClient,
    required AppConfig config,
  })  : _apiClient = apiClient,
        _config = config;

  final ApiClient _apiClient;
  final AppConfig _config;

  Future<Map<String, dynamic>?> escalateChat({
    required String message,
    required String trigger,
    required List<SupportChatHistoryMessage> history,
  }) async {
    final trimmedHistory = history.length > 50
        ? history.sublist(history.length - 50)
        : history;
    final url = _config.joinSupportServicePath('/chat/escalate');

    final payload = <String, dynamic>{
      'app': 'customer',
      'trigger': trigger,
      'message': message,
      'chat_history': trimmedHistory.map((m) => m.toJson()).toList(),
      'history': trimmedHistory.map((m) => m.toJson()).toList(),
      'metadata': {
        'client': 'customer-ui',
      },
    };

    if (trigger == 'safety') {
      payload['severity'] = 'CRITICAL';
    } else {
      payload['severity'] = 'HIGH';
    }

    final response = await _apiClient.dio.post<Map<String, dynamic>>(
      url,
      data: payload,
    );

    return response.data;
  }
}

final supportServiceProvider = Provider<SupportService>((ref) {
  final apiClient = ref.read(apiClientProvider);
  final config = ref.read(appConfigProvider);
  return SupportService(apiClient: apiClient, config: config);
});
