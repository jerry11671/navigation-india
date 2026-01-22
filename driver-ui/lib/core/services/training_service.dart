import 'package:navigate_core/navigate_core.dart';

import '../network/api_config.dart';

class TrainingService {
  TrainingService({required this.apiClient});

  final ApiClient apiClient;

  String get _baseUrl {
    final explicit = ApiConfig.trainingServiceBaseUrl;
    if (explicit.isNotEmpty) return explicit;
    // Derive from API base URL - training service on port 8040
    final apiBase = ApiConfig.apiBaseUrl;
    if (apiBase.isEmpty) return '';
    try {
      final parsed = Uri.parse(apiBase);
      return parsed.replace(port: 8040, path: '').toString();
    } catch (_) {
      return '';
    }
  }

  Future<Map<String, dynamic>> getCertificationStatus() async {
    final response = await apiClient.dio.get('$_baseUrl/training/status');
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> checkLockout() async {
    final response = await apiClient.dio.get('$_baseUrl/training/lockout-check');
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> getModuleOverview({String language = 'en'}) async {
    final response = await apiClient.dio.get(
      '$_baseUrl/training/module',
      queryParameters: {'language': language},
    );
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> getChapterContent(
    int chapterId, {
    String language = 'en',
  }) async {
    final response = await apiClient.dio.get(
      '$_baseUrl/training/chapter/$chapterId',
      queryParameters: {'language': language},
    );
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> getDriverProgress({String language = 'en'}) async {
    final response = await apiClient.dio.get(
      '$_baseUrl/training/progress',
      queryParameters: {'language': language},
    );
    return response.data as Map<String, dynamic>;
  }

  Future<List<Map<String, dynamic>>> getAvailableLanguages() async {
    final response = await apiClient.dio.get('$_baseUrl/training/languages');
    return (response.data as List).cast<Map<String, dynamic>>();
  }

  Future<Map<String, dynamic>> recordProgress({
    required int chapterId,
    required int timeSpentSeconds,
    bool completed = false,
  }) async {
    final response = await apiClient.dio.post(
      '$_baseUrl/training/progress',
      data: {
        'chapter_id': chapterId,
        'time_spent_seconds': timeSpentSeconds,
        'completed': completed,
      },
    );
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> getChapterQuiz(
    int chapterId, {
    String language = 'en',
  }) async {
    final response = await apiClient.dio.get(
      '$_baseUrl/training/quiz/$chapterId',
      queryParameters: {'language': language},
    );
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> submitQuiz({
    required int chapterId,
    required Map<int, String> answers,
  }) async {
    final response = await apiClient.dio.post(
      '$_baseUrl/training/quiz/submit',
      data: {
        'chapter_id': chapterId,
        'answers': answers.map((k, v) => MapEntry(k.toString(), v)),
      },
    );
    return response.data as Map<String, dynamic>;
  }
}
