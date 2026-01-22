import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'training_theme.dart';

class SessionProgress {
  SessionProgress({
    required this.chapterId,
    required this.scrollPosition,
    required this.timeSpentSeconds,
    required this.lastAccessedAt,
    this.isCompleted = false,
  });

  final int chapterId;
  final double scrollPosition;
  final int timeSpentSeconds;
  final DateTime lastAccessedAt;
  final bool isCompleted;

  Map<String, dynamic> toJson() => {
        'chapter_id': chapterId,
        'scroll_position': scrollPosition,
        'time_spent_seconds': timeSpentSeconds,
        'last_accessed_at': lastAccessedAt.toIso8601String(),
        'is_completed': isCompleted,
      };

  factory SessionProgress.fromJson(Map<String, dynamic> json) {
    return SessionProgress(
      chapterId: json['chapter_id'] as int,
      scrollPosition: (json['scroll_position'] as num).toDouble(),
      timeSpentSeconds: json['time_spent_seconds'] as int,
      lastAccessedAt: DateTime.parse(json['last_accessed_at'] as String),
      isCompleted: json['is_completed'] as bool? ?? false,
    );
  }

  SessionProgress copyWith({
    int? chapterId,
    double? scrollPosition,
    int? timeSpentSeconds,
    DateTime? lastAccessedAt,
    bool? isCompleted,
  }) {
    return SessionProgress(
      chapterId: chapterId ?? this.chapterId,
      scrollPosition: scrollPosition ?? this.scrollPosition,
      timeSpentSeconds: timeSpentSeconds ?? this.timeSpentSeconds,
      lastAccessedAt: lastAccessedAt ?? this.lastAccessedAt,
      isCompleted: isCompleted ?? this.isCompleted,
    );
  }

  String get formattedTime {
    final hours = timeSpentSeconds ~/ 3600;
    final minutes = (timeSpentSeconds % 3600) ~/ 60;
    final seconds = timeSpentSeconds % 60;
    if (hours > 0) {
      return '${hours}h ${minutes}m';
    } else if (minutes > 0) {
      return '${minutes}m ${seconds}s';
    }
    return '${seconds}s';
  }

  String get formattedLastAccessed {
    final now = DateTime.now();
    final diff = now.difference(lastAccessedAt);
    if (diff.inDays > 0) {
      return '${diff.inDays}d ago';
    } else if (diff.inHours > 0) {
      return '${diff.inHours}h ago';
    } else if (diff.inMinutes > 0) {
      return '${diff.inMinutes}m ago';
    }
    return 'Just now';
  }
}

class SessionTrackerState {
  SessionTrackerState({
    this.sessions = const {},
    this.totalTimeSpentSeconds = 0,
    this.lastChapterId,
  });

  final Map<int, SessionProgress> sessions;
  final int totalTimeSpentSeconds;
  final int? lastChapterId;

  SessionTrackerState copyWith({
    Map<int, SessionProgress>? sessions,
    int? totalTimeSpentSeconds,
    int? lastChapterId,
  }) {
    return SessionTrackerState(
      sessions: sessions ?? this.sessions,
      totalTimeSpentSeconds: totalTimeSpentSeconds ?? this.totalTimeSpentSeconds,
      lastChapterId: lastChapterId ?? this.lastChapterId,
    );
  }

  String get formattedTotalTime {
    final hours = totalTimeSpentSeconds ~/ 3600;
    final minutes = (totalTimeSpentSeconds % 3600) ~/ 60;
    if (hours > 0) {
      return '${hours}h ${minutes}m';
    }
    return '${minutes}m';
  }
}

class SessionTrackerNotifier extends StateNotifier<SessionTrackerState> {
  SessionTrackerNotifier() : super(SessionTrackerState()) {
    _loadFromStorage();
  }

  static const String _storageKey = 'training_session_progress';

  Future<void> _loadFromStorage() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final data = prefs.getString(_storageKey);
      if (data != null) {
        final json = jsonDecode(data) as Map<String, dynamic>;
        final sessions = <int, SessionProgress>{};
        final sessionsJson = json['sessions'] as Map<String, dynamic>? ?? {};
        for (final entry in sessionsJson.entries) {
          final chapterId = int.tryParse(entry.key);
          if (chapterId != null) {
            sessions[chapterId] =
                SessionProgress.fromJson(entry.value as Map<String, dynamic>);
          }
        }
        state = SessionTrackerState(
          sessions: sessions,
          totalTimeSpentSeconds: json['total_time_spent_seconds'] as int? ?? 0,
          lastChapterId: json['last_chapter_id'] as int?,
        );
      }
    } catch (e) {
      debugPrint('Error loading session progress: $e');
    }
  }

  Future<void> _saveToStorage() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final sessionsJson = <String, dynamic>{};
      for (final entry in state.sessions.entries) {
        sessionsJson[entry.key.toString()] = entry.value.toJson();
      }
      final data = jsonEncode({
        'sessions': sessionsJson,
        'total_time_spent_seconds': state.totalTimeSpentSeconds,
        'last_chapter_id': state.lastChapterId,
      });
      await prefs.setString(_storageKey, data);
    } catch (e) {
      debugPrint('Error saving session progress: $e');
    }
  }

  void updateProgress({
    required int chapterId,
    required double scrollPosition,
    required int timeSpentSeconds,
    bool isCompleted = false,
  }) {
    final existing = state.sessions[chapterId];
    final newProgress = SessionProgress(
      chapterId: chapterId,
      scrollPosition: scrollPosition,
      timeSpentSeconds: (existing?.timeSpentSeconds ?? 0) + timeSpentSeconds,
      lastAccessedAt: DateTime.now(),
      isCompleted: isCompleted || (existing?.isCompleted ?? false),
    );

    final newSessions = Map<int, SessionProgress>.from(state.sessions);
    newSessions[chapterId] = newProgress;

    final totalTime = newSessions.values
        .fold<int>(0, (sum, s) => sum + s.timeSpentSeconds);

    state = state.copyWith(
      sessions: newSessions,
      totalTimeSpentSeconds: totalTime,
      lastChapterId: chapterId,
    );

    _saveToStorage();
  }

  SessionProgress? getProgress(int chapterId) {
    return state.sessions[chapterId];
  }

  void markCompleted(int chapterId) {
    final existing = state.sessions[chapterId];
    if (existing != null) {
      final newSessions = Map<int, SessionProgress>.from(state.sessions);
      newSessions[chapterId] = existing.copyWith(isCompleted: true);
      state = state.copyWith(sessions: newSessions);
      _saveToStorage();
    }
  }

  void clearProgress() {
    state = SessionTrackerState();
    _saveToStorage();
  }
}

final sessionTrackerProvider =
    StateNotifierProvider<SessionTrackerNotifier, SessionTrackerState>((ref) {
  return SessionTrackerNotifier();
});

class ResumeSessionCard extends ConsumerWidget {
  const ResumeSessionCard({
    super.key,
    required this.onResume,
    required this.chapterTitle,
  });

  final VoidCallback onResume;
  final String chapterTitle;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final tracker = ref.watch(sessionTrackerProvider);
    final lastChapterId = tracker.lastChapterId;

    if (lastChapterId == null) return const SizedBox.shrink();

    final session = tracker.sessions[lastChapterId];
    if (session == null || session.isCompleted) return const SizedBox.shrink();

    return Container(
      margin: const EdgeInsets.only(bottom: 16),
      child: NeonBorder(
        color: TrainingTheme.progressInProgress,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              Container(
                width: 48,
                height: 48,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  gradient: LinearGradient(
                    colors: [
                      TrainingTheme.progressInProgress,
                      TrainingTheme.progressInProgress.withValues(alpha: 0.6),
                    ],
                  ),
                ),
                child: const Icon(
                  Icons.play_arrow_rounded,
                  color: Colors.white,
                  size: 28,
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Continue Learning',
                      style: TrainingTheme.labelAccent.copyWith(
                        color: TrainingTheme.progressInProgress,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      chapterTitle,
                      style: TrainingTheme.headingSmall,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                    const SizedBox(height: 4),
                    Row(
                      children: [
                        Icon(
                          Icons.timer_outlined,
                          size: 14,
                          color: TrainingTheme.textMuted,
                        ),
                        const SizedBox(width: 4),
                        Text(
                          session.formattedTime,
                          style: TrainingTheme.bodyMedium,
                        ),
                        const SizedBox(width: 12),
                        Icon(
                          Icons.access_time,
                          size: 14,
                          color: TrainingTheme.textMuted,
                        ),
                        const SizedBox(width: 4),
                        Text(
                          session.formattedLastAccessed,
                          style: TrainingTheme.bodyMedium,
                        ),
                      ],
                    ),
                  ],
                ),
              ),
              IconButton(
                onPressed: onResume,
                icon: Container(
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: TrainingTheme.progressInProgress.withValues(alpha: 0.2),
                  ),
                  child: Icon(
                    Icons.arrow_forward_rounded,
                    color: TrainingTheme.progressInProgress,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class SessionStatsCard extends ConsumerWidget {
  const SessionStatsCard({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final tracker = ref.watch(sessionTrackerProvider);
    final completedCount =
        tracker.sessions.values.where((s) => s.isCompleted).length;
    final inProgressCount =
        tracker.sessions.values.where((s) => !s.isCompleted).length;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: TrainingTheme.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: TrainingTheme.border),
      ),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceAround,
        children: [
          _StatItem(
            icon: Icons.timer_outlined,
            value: tracker.formattedTotalTime,
            label: 'Time Spent',
            color: TrainingTheme.accent,
          ),
          Container(
            width: 1,
            height: 40,
            color: TrainingTheme.border,
          ),
          _StatItem(
            icon: Icons.check_circle_outline,
            value: '$completedCount',
            label: 'Completed',
            color: TrainingTheme.success,
          ),
          Container(
            width: 1,
            height: 40,
            color: TrainingTheme.border,
          ),
          _StatItem(
            icon: Icons.play_circle_outline,
            value: '$inProgressCount',
            label: 'In Progress',
            color: TrainingTheme.progressInProgress,
          ),
        ],
      ),
    );
  }
}

class _StatItem extends StatelessWidget {
  const _StatItem({
    required this.icon,
    required this.value,
    required this.label,
    required this.color,
  });

  final IconData icon;
  final String value;
  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Icon(icon, color: color, size: 24),
        const SizedBox(height: 4),
        Text(
          value,
          style: TrainingTheme.headingSmall.copyWith(color: color),
        ),
        Text(
          label,
          style: TrainingTheme.bodyMedium.copyWith(fontSize: 11),
        ),
      ],
    );
  }
}
