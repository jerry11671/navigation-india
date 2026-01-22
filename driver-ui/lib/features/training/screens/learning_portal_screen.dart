import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../providers/training_provider.dart';
import '../widgets/session_tracker.dart';
import '../widgets/training_theme.dart';

class LearningPortalScreen extends ConsumerWidget {
  const LearningPortalScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final certStatusAsync = ref.watch(certificationStatusProvider);
    final progressAsync = ref.watch(driverProgressProvider);
    final languagesAsync = ref.watch(availableLanguagesProvider);
    final selectedLang = ref.watch(selectedLanguageProvider);
    final sessionTracker = ref.watch(sessionTrackerProvider);

    return Scaffold(
      backgroundColor: TrainingTheme.background,
      body: CustomScrollView(
        slivers: [
          _buildAppBar(context, ref, languagesAsync, selectedLang),
          SliverToBoxAdapter(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _buildHeroSection(context),
                  const SizedBox(height: 24),
                  certStatusAsync.when(
                    data: (status) => _buildProgressSection(context, status),
                    loading: () => _buildLoadingCard(),
                    error: (e, _) => _buildErrorCard(e.toString()),
                  ),
                  const SizedBox(height: 20),
                  if (sessionTracker.lastChapterId != null)
                    progressAsync.when(
                      data: (progress) {
                        final lastChapter = progress.chapters.firstWhere(
                          (c) => c.chapterId == sessionTracker.lastChapterId,
                          orElse: () => progress.chapters.first,
                        );
                        return ResumeSessionCard(
                          chapterTitle: lastChapter.title,
                          onResume: () => context.push(
                            '/training/chapter/${sessionTracker.lastChapterId}',
                          ),
                        );
                      },
                      loading: () => const SizedBox.shrink(),
                      error: (_, __) => const SizedBox.shrink(),
                    ),
                  const SessionStatsCard(),
                  const SizedBox(height: 24),
                  certStatusAsync.when(
                    data: (status) {
                      if (status.isReminder || status.isMandatory || status.isLockout) {
                        return Padding(
                          padding: const EdgeInsets.only(bottom: 20),
                          child: _buildEnforcementBanner(context, status),
                        );
                      }
                      return const SizedBox.shrink();
                    },
                    loading: () => const SizedBox.shrink(),
                    error: (_, __) => const SizedBox.shrink(),
                  ),
                  _buildSectionHeader(context, 'Your Learning Journey'),
                  const SizedBox(height: 16),
                ],
              ),
            ),
          ),
          progressAsync.when(
            data: (progress) => _buildChapterGrid(context, ref, progress),
            loading: () => const SliverToBoxAdapter(
              child: Center(child: CircularProgressIndicator()),
            ),
            error: (e, _) => SliverToBoxAdapter(
              child: _buildErrorCard(e.toString()),
            ),
          ),
          const SliverToBoxAdapter(
            child: SizedBox(height: 100),
          ),
        ],
      ),
    );
  }

  Widget _buildAppBar(
    BuildContext context,
    WidgetRef ref,
    AsyncValue<List<LanguageOption>> languagesAsync,
    String selectedLang,
  ) {
    return SliverAppBar(
      backgroundColor: TrainingTheme.background,
      expandedHeight: 60,
      floating: true,
      pinned: true,
      leading: IconButton(
        icon: Container(
          padding: const EdgeInsets.all(8),
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: TrainingTheme.surface,
            border: Border.all(color: TrainingTheme.border),
          ),
          child: const Icon(Icons.arrow_back, color: TrainingTheme.textHigh, size: 20),
        ),
        onPressed: () => context.go('/home'),
      ),
      title: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              gradient: TrainingTheme.accentGradient,
              borderRadius: BorderRadius.circular(8),
            ),
            child: const Icon(Icons.school_rounded, color: TrainingTheme.background, size: 20),
          ),
          const SizedBox(width: 12),
          const Text(
            'Learning Portal',
            style: TextStyle(
              color: TrainingTheme.textHigh,
              fontWeight: FontWeight.bold,
              fontSize: 18,
            ),
          ),
        ],
      ),
      actions: [
        languagesAsync.when(
          data: (languages) => PopupMenuButton<String>(
            icon: Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: TrainingTheme.surface,
                border: Border.all(color: TrainingTheme.border),
              ),
              child: const Icon(Icons.translate, color: TrainingTheme.accent, size: 20),
            ),
            color: TrainingTheme.surface,
            onSelected: (lang) {
              ref.read(selectedLanguageProvider.notifier).state = lang;
            },
            itemBuilder: (context) => languages
                .map((l) => PopupMenuItem(
                      value: l.code,
                      child: Row(
                        children: [
                          if (l.code == selectedLang)
                            const Icon(Icons.check, size: 18, color: TrainingTheme.accent)
                          else
                            const SizedBox(width: 18),
                          const SizedBox(width: 8),
                          Text(
                            l.nativeName,
                            style: const TextStyle(color: TrainingTheme.textHigh),
                          ),
                        ],
                      ),
                    ))
                .toList(),
          ),
          loading: () => const SizedBox.shrink(),
          error: (_, __) => const SizedBox.shrink(),
        ),
        const SizedBox(width: 8),
      ],
    );
  }

  Widget _buildHeroSection(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [
            TrainingTheme.accent.withValues(alpha: 0.15),
            TrainingTheme.surface,
          ],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: TrainingTheme.accent.withValues(alpha: 0.3),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Text('🎓', style: TextStyle(fontSize: 32)),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Navigate Driver Academy',
                      style: TrainingTheme.headingMedium,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Become a Professional Driver Partner',
                      style: TrainingTheme.bodyMedium,
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            decoration: BoxDecoration(
              color: TrainingTheme.accent.withValues(alpha: 0.1),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.verified, color: TrainingTheme.accent, size: 16),
                const SizedBox(width: 8),
                Text(
                  'Government Certified Training Program',
                  style: TrainingTheme.labelAccent,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildProgressSection(BuildContext context, CertificationStatus status) {
    final progress = status.totalProgressPercent / 100;

    return NeonBorder(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Overall Progress', style: TrainingTheme.bodyMedium),
                    const SizedBox(height: 4),
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        Text(
                          '${status.totalProgressPercent.toStringAsFixed(0)}',
                          style: TrainingTheme.headingLarge.copyWith(
                            color: TrainingTheme.accent,
                            fontSize: 36,
                          ),
                        ),
                        Padding(
                          padding: const EdgeInsets.only(bottom: 6),
                          child: Text(
                            '%',
                            style: TrainingTheme.headingSmall.copyWith(
                              color: TrainingTheme.accent,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
                _buildCircularProgress(progress),
              ],
            ),
            const SizedBox(height: 16),
            GlowingProgress(value: progress, height: 10),
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                _buildMiniStat(
                  icon: Icons.timer_outlined,
                  value: '${status.totalHoursRequired ?? 40}h',
                  label: 'Total',
                ),
                _buildMiniStat(
                  icon: Icons.check_circle_outline,
                  value: '${(progress * 40).toStringAsFixed(0)}h',
                  label: 'Done',
                  color: TrainingTheme.success,
                ),
                _buildMiniStat(
                  icon: Icons.calendar_today_outlined,
                  value: '${status.daysRemaining ?? '--'}',
                  label: 'Days Left',
                  color: (status.daysRemaining ?? 30) <= 4
                      ? TrainingTheme.error
                      : TrainingTheme.textMuted,
                ),
                if (status.totalQuizScorePercent != null)
                  _buildMiniStat(
                    icon: Icons.quiz_outlined,
                    value: '${status.totalQuizScorePercent!.toStringAsFixed(0)}%',
                    label: 'Quiz Avg',
                    color: TrainingTheme.progressQuiz,
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildCircularProgress(double progress) {
    return SizedBox(
      width: 70,
      height: 70,
      child: Stack(
        children: [
          SizedBox(
            width: 70,
            height: 70,
            child: CircularProgressIndicator(
              value: progress,
              strokeWidth: 6,
              backgroundColor: TrainingTheme.progressPending,
              valueColor: const AlwaysStoppedAnimation(TrainingTheme.accent),
            ),
          ),
          Center(
            child: Container(
              width: 54,
              height: 54,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: TrainingTheme.surface,
                boxShadow: [
                  BoxShadow(
                    color: TrainingTheme.accent.withValues(alpha: 0.2),
                    blurRadius: 10,
                    spreadRadius: 2,
                  ),
                ],
              ),
              child: Icon(
                progress >= 1.0 ? Icons.emoji_events : Icons.trending_up,
                color: TrainingTheme.accent,
                size: 24,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildMiniStat({
    required IconData icon,
    required String value,
    required String label,
    Color? color,
  }) {
    return Column(
      children: [
        Icon(icon, color: color ?? TrainingTheme.textMuted, size: 18),
        const SizedBox(height: 4),
        Text(
          value,
          style: TrainingTheme.headingSmall.copyWith(
            color: color ?? TrainingTheme.textHigh,
            fontSize: 16,
          ),
        ),
        Text(
          label,
          style: TrainingTheme.bodyMedium.copyWith(fontSize: 11),
        ),
      ],
    );
  }

  Widget _buildEnforcementBanner(BuildContext context, CertificationStatus status) {
    Color bannerColor;
    IconData bannerIcon;
    String bannerTitle;
    String bannerMessage;

    if (status.isLockout) {
      bannerColor = TrainingTheme.error;
      bannerIcon = Icons.block;
      bannerTitle = '🚫 Service Locked';
      bannerMessage = 'Complete your training to resume driving services.';
    } else if (status.isMandatory) {
      bannerColor = TrainingTheme.warning;
      bannerIcon = Icons.warning_amber;
      bannerTitle = '⚠️ Mandatory Training Period';
      bannerMessage = 'Complete at least 20% progress today to continue driving.';
    } else {
      bannerColor = TrainingTheme.info;
      bannerIcon = Icons.info_outline;
      bannerTitle = '📚 Training Reminder';
      bannerMessage = 'Complete your training before the deadline.';
    }

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: bannerColor.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: bannerColor.withValues(alpha: 0.4)),
        boxShadow: [
          BoxShadow(
            color: bannerColor.withValues(alpha: 0.2),
            blurRadius: 12,
            spreadRadius: 1,
          ),
        ],
      ),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: bannerColor.withValues(alpha: 0.2),
            ),
            child: Icon(bannerIcon, color: bannerColor, size: 24),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  bannerTitle,
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    color: bannerColor,
                    fontSize: 15,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  bannerMessage,
                  style: TextStyle(
                    color: bannerColor.withValues(alpha: 0.9),
                    fontSize: 13,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSectionHeader(BuildContext context, String title) {
    return Row(
      children: [
        Container(
          width: 4,
          height: 24,
          decoration: BoxDecoration(
            gradient: TrainingTheme.accentGradient,
            borderRadius: BorderRadius.circular(2),
          ),
        ),
        const SizedBox(width: 12),
        Text(title, style: TrainingTheme.headingMedium),
      ],
    );
  }

  Widget _buildChapterGrid(BuildContext context, WidgetRef ref, DriverProgress progress) {
    return SliverPadding(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      sliver: SliverGrid(
        gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
          crossAxisCount: 2,
          mainAxisSpacing: 12,
          crossAxisSpacing: 12,
          childAspectRatio: 0.85,
        ),
        delegate: SliverChildBuilderDelegate(
          (context, index) {
            final chapter = progress.chapters[index];
            return _ChapterCard(
              chapter: chapter,
              onTap: () => context.push('/training/chapter/${chapter.chapterId}'),
            );
          },
          childCount: progress.chapters.length,
        ),
      ),
    );
  }

  Widget _buildLoadingCard() {
    return Container(
      height: 150,
      decoration: BoxDecoration(
        color: TrainingTheme.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: TrainingTheme.border),
      ),
      child: const Center(
        child: CircularProgressIndicator(color: TrainingTheme.accent),
      ),
    );
  }

  Widget _buildErrorCard(String error) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: TrainingTheme.error.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: TrainingTheme.error.withValues(alpha: 0.3)),
      ),
      child: Row(
        children: [
          Icon(Icons.error_outline, color: TrainingTheme.error),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              'Error: $error',
              style: TextStyle(color: TrainingTheme.error),
            ),
          ),
        ],
      ),
    );
  }
}

class _ChapterCard extends StatelessWidget {
  const _ChapterCard({
    required this.chapter,
    required this.onTap,
  });

  final ChapterProgress chapter;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    Color statusColor;
    IconData statusIcon;
    String statusLabel;

    if (chapter.isCompleted) {
      statusColor = TrainingTheme.success;
      statusIcon = Icons.check_circle;
      statusLabel = 'COMPLETED';
    } else if (chapter.isQuizPending) {
      statusColor = TrainingTheme.progressQuiz;
      statusIcon = Icons.quiz;
      statusLabel = 'QUIZ PENDING';
    } else if (chapter.isInProgress) {
      statusColor = TrainingTheme.progressInProgress;
      statusIcon = Icons.play_circle;
      statusLabel = 'IN PROGRESS';
    } else {
      statusColor = TrainingTheme.textMuted;
      statusIcon = Icons.lock_outline;
      statusLabel = 'NOT STARTED';
    }

    return GestureDetector(
      onTap: onTap,
      child: Container(
        decoration: BoxDecoration(
          color: TrainingTheme.surface,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(
            color: chapter.isInProgress
                ? statusColor.withValues(alpha: 0.5)
                : TrainingTheme.border,
            width: chapter.isInProgress ? 1.5 : 1,
          ),
          boxShadow: chapter.isInProgress
              ? [
                  BoxShadow(
                    color: statusColor.withValues(alpha: 0.2),
                    blurRadius: 12,
                    spreadRadius: 1,
                  ),
                ]
              : null,
        ),
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    decoration: BoxDecoration(
                      color: statusColor.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      'CH ${chapter.chapterNumber}',
                      style: TextStyle(
                        color: statusColor,
                        fontWeight: FontWeight.bold,
                        fontSize: 11,
                      ),
                    ),
                  ),
                  Icon(statusIcon, color: statusColor, size: 22),
                ],
              ),
              const SizedBox(height: 10),
              Expanded(
                child: Text(
                  chapter.title,
                  style: TrainingTheme.headingSmall.copyWith(fontSize: 14),
                  maxLines: 3,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  Icon(Icons.timer_outlined, size: 12, color: TrainingTheme.textMuted),
                  const SizedBox(width: 4),
                  Text(
                    '${chapter.estimatedMinutes} min',
                    style: TrainingTheme.bodyMedium.copyWith(fontSize: 11),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 3),
                decoration: BoxDecoration(
                  color: statusColor.withValues(alpha: 0.1),
                  borderRadius: BorderRadius.circular(4),
                ),
                child: Text(
                  statusLabel,
                  style: TextStyle(
                    color: statusColor,
                    fontSize: 9,
                    fontWeight: FontWeight.w600,
                    letterSpacing: 0.5,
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
