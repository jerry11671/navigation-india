import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

import '../providers/training_provider.dart';

class TrainingHomeScreen extends ConsumerWidget {
  const TrainingHomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final certStatusAsync = ref.watch(certificationStatusProvider);
    final progressAsync = ref.watch(driverProgressProvider);
    final languagesAsync = ref.watch(availableLanguagesProvider);
    final selectedLang = ref.watch(selectedLanguageProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('📚 Learning Center'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () => context.go('/home'),
        ),
        actions: [
          languagesAsync.when(
            data: (languages) => PopupMenuButton<String>(
              icon: const Icon(Icons.language),
              tooltip: 'Change Language',
              onSelected: (lang) {
                ref.read(selectedLanguageProvider.notifier).state = lang;
              },
              itemBuilder: (context) => languages
                  .map((l) => PopupMenuItem(
                        value: l.code,
                        child: Row(
                          children: [
                            if (l.code == selectedLang)
                              const Icon(Icons.check, size: 18),
                            if (l.code != selectedLang) const SizedBox(width: 18),
                            const SizedBox(width: 8),
                            Text('${l.nativeName} (${l.name})'),
                          ],
                        ),
                      ))
                  .toList(),
            ),
            loading: () => const SizedBox.shrink(),
            error: (_, __) => const SizedBox.shrink(),
          ),
        ],
      ),
      body: certStatusAsync.when(
        data: (certStatus) => _buildContent(context, ref, certStatus, progressAsync),
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.error_outline, size: 48, color: Colors.red),
              const SizedBox(height: 16),
              Text('Error loading training status: $error'),
              const SizedBox(height: 16),
              PrimaryButton(
                label: 'Retry',
                onPressed: () => ref.invalidate(certificationStatusProvider),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildContent(
    BuildContext context,
    WidgetRef ref,
    CertificationStatus certStatus,
    AsyncValue<DriverProgress> progressAsync,
  ) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _buildStatusCard(context, certStatus),
          const SizedBox(height: 16),
          _buildProgressCard(context, certStatus),
          const SizedBox(height: 16),
          if (certStatus.isReminder || certStatus.isMandatory || certStatus.isLockout)
            _buildEnforcementBanner(context, certStatus),
          const SizedBox(height: 16),
          Text(
            'Chapters',
            style: Theme.of(context).textTheme.titleLarge?.copyWith(
                  fontWeight: FontWeight.bold,
                ),
          ),
          const SizedBox(height: 12),
          progressAsync.when(
            data: (progress) => _buildChapterList(context, ref, progress),
            loading: () => const Center(child: CircularProgressIndicator()),
            error: (error, _) => Text('Error: $error'),
          ),
        ],
      ),
    );
  }

  Widget _buildStatusCard(BuildContext context, CertificationStatus status) {
    final theme = Theme.of(context);
    
    String statusEmoji;
    String statusText;
    Color statusColor;
    
    switch (status.status) {
      case 'completed':
        statusEmoji = '✅';
        statusText = 'Completed';
        statusColor = Colors.green;
        break;
      case 'in_progress':
        statusEmoji = '📖';
        statusText = 'In Progress';
        statusColor = Colors.blue;
        break;
      case 'not_started':
        statusEmoji = '🆕';
        statusText = 'Not Started';
        statusColor = Colors.orange;
        break;
      default:
        statusEmoji = '📚';
        statusText = status.status;
        statusColor = Colors.grey;
    }

    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Text(statusEmoji, style: const TextStyle(fontSize: 32)),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Training Status',
                      style: theme.textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    Text(
                      statusText,
                      style: theme.textTheme.bodyLarge?.copyWith(
                        color: statusColor,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ),
              if (status.daysRemaining != null)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                  decoration: BoxDecoration(
                    color: status.daysRemaining! <= 4
                        ? Colors.red.withValues(alpha: 0.2)
                        : Colors.blue.withValues(alpha: 0.2),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    '${status.daysRemaining} days left',
                    style: TextStyle(
                      color: status.daysRemaining! <= 4 ? Colors.red : Colors.blue,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
            ],
          ),
          if (status.totalHoursRequired != null) ...[
            const SizedBox(height: 8),
            Text(
              '${status.totalHoursRequired} hours of mandatory training',
              style: theme.textTheme.bodySmall?.copyWith(
                color: Colors.grey[600],
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildProgressCard(BuildContext context, CertificationStatus status) {
    final progress = status.totalProgressPercent / 100;
    
    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Overall Progress',
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.bold,
                    ),
              ),
              Text(
                '${status.totalProgressPercent.toStringAsFixed(1)}%',
                style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.bold,
                      color: Theme.of(context).colorScheme.primary,
                    ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: LinearProgressIndicator(
              value: progress,
              minHeight: 12,
              backgroundColor: Colors.grey[300],
            ),
          ),
          if (status.totalQuizScorePercent != null) ...[
            const SizedBox(height: 8),
            Text(
              'Average Quiz Score: ${status.totalQuizScorePercent!.toStringAsFixed(1)}%',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildEnforcementBanner(BuildContext context, CertificationStatus status) {
    Color bannerColor;
    IconData bannerIcon;
    String bannerTitle;
    String bannerMessage;

    if (status.isLockout) {
      bannerColor = Colors.red;
      bannerIcon = Icons.block;
      bannerTitle = '🚫 Service Locked';
      bannerMessage = 'Complete your training to resume driving services.';
    } else if (status.isMandatory) {
      bannerColor = Colors.orange;
      bannerIcon = Icons.warning_amber;
      bannerTitle = '⚠️ Mandatory Training Period';
      bannerMessage = 'Complete at least 20% progress today to continue driving.';
    } else {
      bannerColor = Colors.blue;
      bannerIcon = Icons.info_outline;
      bannerTitle = '📚 Training Reminder';
      bannerMessage = 'Complete your training before the deadline.';
    }

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: bannerColor.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: bannerColor.withValues(alpha: 0.3)),
      ),
      child: Row(
        children: [
          Icon(bannerIcon, color: bannerColor, size: 32),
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
                    fontSize: 16,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  bannerMessage,
                  style: TextStyle(color: bannerColor.withValues(alpha: 0.8)),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildChapterList(BuildContext context, WidgetRef ref, DriverProgress progress) {
    return ListView.separated(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      itemCount: progress.chapters.length,
      separatorBuilder: (_, __) => const SizedBox(height: 8),
      itemBuilder: (context, index) {
        final chapter = progress.chapters[index];
        return _ChapterTile(
          chapter: chapter,
          onTap: () => context.push('/training/chapter/${chapter.chapterId}'),
        );
      },
    );
  }
}

class _ChapterTile extends StatelessWidget {
  const _ChapterTile({
    required this.chapter,
    required this.onTap,
  });

  final ChapterProgress chapter;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    IconData statusIcon;
    Color statusColor;

    if (chapter.isCompleted) {
      statusIcon = Icons.check_circle;
      statusColor = Colors.green;
    } else if (chapter.isQuizPending) {
      statusIcon = Icons.quiz;
      statusColor = Colors.orange;
    } else if (chapter.isInProgress) {
      statusIcon = Icons.play_circle_outline;
      statusColor = Colors.blue;
    } else {
      statusIcon = Icons.circle_outlined;
      statusColor = Colors.grey;
    }

    return GlassCard(
      padding: EdgeInsets.zero,
      child: ListTile(
        onTap: onTap,
        leading: Icon(statusIcon, color: statusColor, size: 28),
        title: Text(
          chapter.title,
          style: const TextStyle(fontWeight: FontWeight.w500),
        ),
        subtitle: Row(
          children: [
            Icon(Icons.timer_outlined, size: 14, color: Colors.grey[600]),
            const SizedBox(width: 4),
            Text(
              '${chapter.estimatedMinutes} min',
              style: TextStyle(color: Colors.grey[600], fontSize: 12),
            ),
            if (chapter.quizScorePercent != null) ...[
              const SizedBox(width: 12),
              Icon(Icons.quiz, size: 14, color: Colors.grey[600]),
              const SizedBox(width: 4),
              Text(
                '${chapter.quizScorePercent!.toStringAsFixed(0)}%',
                style: TextStyle(
                  color: chapter.quizPassed ? Colors.green : Colors.orange,
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
          ],
        ),
        trailing: const Icon(Icons.chevron_right),
      ),
    );
  }
}
