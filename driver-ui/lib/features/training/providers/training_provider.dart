import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_core/navigate_core.dart';

import '../../../core/services/training_service.dart';

final trainingServiceProvider = Provider<TrainingService>((ref) {
  final apiClient = ref.watch(apiClientProvider);
  return TrainingService(apiClient: apiClient);
});

final selectedLanguageProvider = StateProvider<String>((ref) => 'en');

final certificationStatusProvider =
    FutureProvider.autoDispose<CertificationStatus>((ref) async {
  final service = ref.watch(trainingServiceProvider);
  final data = await service.getCertificationStatus();
  return CertificationStatus.fromJson(data);
});

final lockoutCheckProvider =
    FutureProvider.autoDispose<LockoutStatus>((ref) async {
  final service = ref.watch(trainingServiceProvider);
  final data = await service.checkLockout();
  return LockoutStatus.fromJson(data);
});

final moduleOverviewProvider =
    FutureProvider.autoDispose<ModuleOverview>((ref) async {
  final service = ref.watch(trainingServiceProvider);
  final language = ref.watch(selectedLanguageProvider);
  final data = await service.getModuleOverview(language: language);
  return ModuleOverview.fromJson(data);
});

final driverProgressProvider =
    FutureProvider.autoDispose<DriverProgress>((ref) async {
  final service = ref.watch(trainingServiceProvider);
  final language = ref.watch(selectedLanguageProvider);
  final data = await service.getDriverProgress(language: language);
  return DriverProgress.fromJson(data);
});

final chapterContentProvider =
    FutureProvider.autoDispose.family<ChapterContent, int>((ref, chapterId) async {
  final service = ref.watch(trainingServiceProvider);
  final language = ref.watch(selectedLanguageProvider);
  final data = await service.getChapterContent(chapterId, language: language);
  return ChapterContent.fromJson(data);
});

final chapterQuizProvider =
    FutureProvider.autoDispose.family<ChapterQuiz, int>((ref, chapterId) async {
  final service = ref.watch(trainingServiceProvider);
  final language = ref.watch(selectedLanguageProvider);
  final data = await service.getChapterQuiz(chapterId, language: language);
  return ChapterQuiz.fromJson(data);
});

final availableLanguagesProvider =
    FutureProvider<List<LanguageOption>>((ref) async {
  final service = ref.watch(trainingServiceProvider);
  final data = await service.getAvailableLanguages();
  return data.map((e) => LanguageOption.fromJson(e)).toList();
});

// Models

class CertificationStatus {
  CertificationStatus({
    this.certificationId,
    this.moduleCode,
    required this.status,
    this.cycleStartDate,
    this.cycleEndDate,
    this.daysRemaining,
    required this.totalProgressPercent,
    this.totalQuizScorePercent,
    required this.enforcementLevel,
    required this.canDrive,
    this.message,
    this.totalHoursRequired,
  });

  final int? certificationId;
  final String? moduleCode;
  final String status;
  final String? cycleStartDate;
  final String? cycleEndDate;
  final int? daysRemaining;
  final double totalProgressPercent;
  final double? totalQuizScorePercent;
  final String enforcementLevel;
  final bool canDrive;
  final String? message;
  final int? totalHoursRequired;

  factory CertificationStatus.fromJson(Map<String, dynamic> json) {
    return CertificationStatus(
      certificationId: json['certification_id'] as int?,
      moduleCode: json['module_code'] as String?,
      status: json['status'] as String? ?? 'unknown',
      cycleStartDate: json['cycle_start_date'] as String?,
      cycleEndDate: json['cycle_end_date'] as String?,
      daysRemaining: json['days_remaining'] as int?,
      totalProgressPercent: (json['total_progress_percent'] as num?)?.toDouble() ?? 0,
      totalQuizScorePercent: (json['total_quiz_score_percent'] as num?)?.toDouble(),
      enforcementLevel: json['enforcement_level'] as String? ?? 'none',
      canDrive: json['can_drive'] as bool? ?? true,
      message: json['message'] as String?,
      totalHoursRequired: json['total_hours_required'] as int?,
    );
  }

  bool get isReminder => enforcementLevel == 'reminder';
  bool get isMandatory => enforcementLevel == 'mandatory';
  bool get isLockout => enforcementLevel == 'lockout';
  bool get isCompleted => status == 'completed';
}

class LockoutStatus {
  LockoutStatus({
    required this.lockedOut,
    required this.enforcementLevel,
    required this.progressPercent,
    this.daysRemaining,
    required this.message,
  });

  final bool lockedOut;
  final String enforcementLevel;
  final double progressPercent;
  final int? daysRemaining;
  final String message;

  factory LockoutStatus.fromJson(Map<String, dynamic> json) {
    return LockoutStatus(
      lockedOut: json['locked_out'] as bool? ?? false,
      enforcementLevel: json['enforcement_level'] as String? ?? 'none',
      progressPercent: (json['progress_percent'] as num?)?.toDouble() ?? 0,
      daysRemaining: json['days_remaining'] as int?,
      message: json['message'] as String? ?? '',
    );
  }
}

class ModuleOverview {
  ModuleOverview({
    required this.moduleId,
    required this.moduleCode,
    required this.version,
    required this.totalHours,
    required this.totalChapters,
    required this.totalEstimatedMinutes,
    required this.validityMonths,
    required this.passingScorePercent,
    required this.quizIntervalPercent,
    required this.chapters,
    required this.language,
  });

  final int moduleId;
  final String moduleCode;
  final int version;
  final int totalHours;
  final int totalChapters;
  final int totalEstimatedMinutes;
  final int validityMonths;
  final int passingScorePercent;
  final int quizIntervalPercent;
  final List<ChapterSummary> chapters;
  final String language;

  factory ModuleOverview.fromJson(Map<String, dynamic> json) {
    return ModuleOverview(
      moduleId: json['module_id'] as int? ?? 0,
      moduleCode: json['module_code'] as String? ?? '',
      version: json['version'] as int? ?? 1,
      totalHours: json['total_hours'] as int? ?? 40,
      totalChapters: json['total_chapters'] as int? ?? 0,
      totalEstimatedMinutes: json['total_estimated_minutes'] as int? ?? 0,
      validityMonths: json['validity_months'] as int? ?? 6,
      passingScorePercent: json['passing_score_percent'] as int? ?? 70,
      quizIntervalPercent: json['quiz_interval_percent'] as int? ?? 10,
      chapters: (json['chapters'] as List? ?? [])
          .map((e) => ChapterSummary.fromJson(e as Map<String, dynamic>))
          .toList(),
      language: json['language'] as String? ?? 'en',
    );
  }
}

class ChapterSummary {
  ChapterSummary({
    required this.chapterId,
    required this.chapterNumber,
    required this.estimatedMinutes,
    required this.title,
  });

  final int chapterId;
  final int chapterNumber;
  final int estimatedMinutes;
  final String title;

  factory ChapterSummary.fromJson(Map<String, dynamic> json) {
    return ChapterSummary(
      chapterId: json['chapter_id'] as int? ?? 0,
      chapterNumber: json['chapter_number'] as int? ?? 0,
      estimatedMinutes: json['estimated_minutes'] as int? ?? 30,
      title: json['title'] as String? ?? '',
    );
  }
}

class DriverProgress {
  DriverProgress({
    required this.certificationId,
    required this.moduleId,
    required this.status,
    required this.totalProgressPercent,
    required this.cycleStartDate,
    required this.cycleEndDate,
    required this.enforcementLevel,
    required this.chapters,
    required this.language,
  });

  final int certificationId;
  final int moduleId;
  final String status;
  final double totalProgressPercent;
  final String cycleStartDate;
  final String cycleEndDate;
  final String enforcementLevel;
  final List<ChapterProgress> chapters;
  final String language;

  factory DriverProgress.fromJson(Map<String, dynamic> json) {
    return DriverProgress(
      certificationId: json['certification_id'] as int? ?? 0,
      moduleId: json['module_id'] as int? ?? 0,
      status: json['status'] as String? ?? 'not_started',
      totalProgressPercent: (json['total_progress_percent'] as num?)?.toDouble() ?? 0,
      cycleStartDate: json['cycle_start_date'] as String? ?? '',
      cycleEndDate: json['cycle_end_date'] as String? ?? '',
      enforcementLevel: json['enforcement_level'] as String? ?? 'none',
      chapters: (json['chapters'] as List? ?? [])
          .map((e) => ChapterProgress.fromJson(e as Map<String, dynamic>))
          .toList(),
      language: json['language'] as String? ?? 'en',
    );
  }
}

class ChapterProgress {
  ChapterProgress({
    required this.chapterId,
    required this.chapterNumber,
    required this.estimatedMinutes,
    required this.title,
    required this.status,
    required this.timeSpentSeconds,
    this.quizScorePercent,
    required this.quizPassed,
  });

  final int chapterId;
  final int chapterNumber;
  final int estimatedMinutes;
  final String title;
  final String status;
  final int timeSpentSeconds;
  final double? quizScorePercent;
  final bool quizPassed;

  factory ChapterProgress.fromJson(Map<String, dynamic> json) {
    return ChapterProgress(
      chapterId: json['chapter_id'] as int? ?? 0,
      chapterNumber: json['chapter_number'] as int? ?? 0,
      estimatedMinutes: json['estimated_minutes'] as int? ?? 30,
      title: json['title'] as String? ?? '',
      status: json['status'] as String? ?? 'not_started',
      timeSpentSeconds: json['time_spent_seconds'] as int? ?? 0,
      quizScorePercent: (json['quiz_score_percent'] as num?)?.toDouble(),
      quizPassed: json['quiz_passed'] as bool? ?? false,
    );
  }

  bool get isCompleted => status == 'completed';
  bool get isInProgress => status == 'in_progress';
  bool get isQuizPending => status == 'quiz_pending';
  bool get isNotStarted => status == 'not_started';
}

class ChapterContent {
  ChapterContent({
    required this.chapterId,
    required this.moduleId,
    required this.chapterNumber,
    required this.estimatedMinutes,
    required this.title,
    required this.content,
    required this.language,
    required this.hasQuiz,
    required this.quizQuestionCount,
    this.prevChapterId,
    this.nextChapterId,
  });

  final int chapterId;
  final int moduleId;
  final int chapterNumber;
  final int estimatedMinutes;
  final String title;
  final Map<String, dynamic> content;
  final String language;
  final bool hasQuiz;
  final int quizQuestionCount;
  final int? prevChapterId;
  final int? nextChapterId;

  factory ChapterContent.fromJson(Map<String, dynamic> json) {
    return ChapterContent(
      chapterId: json['chapter_id'] as int? ?? 0,
      moduleId: json['module_id'] as int? ?? 0,
      chapterNumber: json['chapter_number'] as int? ?? 0,
      estimatedMinutes: json['estimated_minutes'] as int? ?? 30,
      title: json['title'] as String? ?? '',
      content: json['content'] as Map<String, dynamic>? ?? {},
      language: json['language'] as String? ?? 'en',
      hasQuiz: json['has_quiz'] as bool? ?? false,
      quizQuestionCount: json['quiz_question_count'] as int? ?? 0,
      prevChapterId: json['prev_chapter_id'] as int?,
      nextChapterId: json['next_chapter_id'] as int?,
    );
  }

  List<dynamic> get sections => content['sections'] as List? ?? [];
}

class ChapterQuiz {
  ChapterQuiz({
    required this.chapterId,
    required this.language,
    required this.questions,
    required this.passingScorePercent,
  });

  final int chapterId;
  final String language;
  final List<QuizQuestion> questions;
  final int passingScorePercent;

  factory ChapterQuiz.fromJson(Map<String, dynamic> json) {
    return ChapterQuiz(
      chapterId: json['chapter_id'] as int? ?? 0,
      language: json['language'] as String? ?? 'en',
      questions: (json['questions'] as List? ?? [])
          .map((e) => QuizQuestion.fromJson(e as Map<String, dynamic>))
          .toList(),
      passingScorePercent: json['passing_score_percent'] as int? ?? 70,
    );
  }
}

class QuizQuestion {
  QuizQuestion({
    required this.questionId,
    required this.questionText,
    required this.options,
  });

  final int questionId;
  final String questionText;
  final List<QuizOption> options;

  factory QuizQuestion.fromJson(Map<String, dynamic> json) {
    return QuizQuestion(
      questionId: json['question_id'] as int? ?? 0,
      questionText: json['question_text'] as String? ?? '',
      options: (json['options'] as List? ?? [])
          .map((e) => QuizOption.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class QuizOption {
  QuizOption({
    required this.id,
    required this.text,
  });

  final String id;
  final String text;

  factory QuizOption.fromJson(Map<String, dynamic> json) {
    return QuizOption(
      id: json['id'] as String? ?? '',
      text: json['text'] as String? ?? '',
    );
  }
}

class LanguageOption {
  LanguageOption({
    required this.code,
    required this.name,
    required this.nativeName,
  });

  final String code;
  final String name;
  final String nativeName;

  factory LanguageOption.fromJson(Map<String, dynamic> json) {
    return LanguageOption(
      code: json['code'] as String? ?? 'en',
      name: json['name'] as String? ?? 'English',
      nativeName: json['native_name'] as String? ?? 'English',
    );
  }
}
