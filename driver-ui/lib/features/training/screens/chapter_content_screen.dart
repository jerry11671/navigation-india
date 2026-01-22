import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

import '../providers/training_provider.dart';

class ChapterContentScreen extends ConsumerStatefulWidget {
  const ChapterContentScreen({
    super.key,
    required this.chapterId,
  });

  final int chapterId;

  @override
  ConsumerState<ChapterContentScreen> createState() => _ChapterContentScreenState();
}

class _ChapterContentScreenState extends ConsumerState<ChapterContentScreen> {
  final ScrollController _scrollController = ScrollController();
  Timer? _timeTracker;
  int _timeSpentSeconds = 0;
  bool _hasReachedBottom = false;
  double _scrollProgress = 0;

  @override
  void initState() {
    super.initState();
    _startTimeTracking();
    _scrollController.addListener(_onScroll);
  }

  @override
  void dispose() {
    _stopTimeTracking();
    _scrollController.dispose();
    super.dispose();
  }

  void _startTimeTracking() {
    _timeTracker = Timer.periodic(const Duration(seconds: 1), (_) {
      setState(() {
        _timeSpentSeconds++;
      });
    });
  }

  void _stopTimeTracking() {
    _timeTracker?.cancel();
    _timeTracker = null;
  }

  void _onScroll() {
    if (!_scrollController.hasClients) return;
    
    final maxScroll = _scrollController.position.maxScrollExtent;
    final currentScroll = _scrollController.position.pixels;
    
    if (maxScroll > 0) {
      setState(() {
        _scrollProgress = currentScroll / maxScroll;
        if (_scrollProgress >= 0.95) {
          _hasReachedBottom = true;
        }
      });
    }
  }

  Future<void> _recordProgress({bool completed = false}) async {
    final service = ref.read(trainingServiceProvider);
    try {
      await service.recordProgress(
        chapterId: widget.chapterId,
        timeSpentSeconds: _timeSpentSeconds,
        completed: completed,
      );
      ref.invalidate(driverProgressProvider);
      ref.invalidate(certificationStatusProvider);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error saving progress: $e')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final contentAsync = ref.watch(chapterContentProvider(widget.chapterId));

    return PopScope(
      onPopInvokedWithResult: (didPop, _) {
        if (didPop) {
          _recordProgress();
        }
      },
      child: Scaffold(
        appBar: AppBar(
          title: contentAsync.when(
            data: (content) => Text(
              'Chapter ${content.chapterNumber}',
              style: const TextStyle(fontSize: 16),
            ),
            loading: () => const Text('Loading...'),
            error: (_, __) => const Text('Error'),
          ),
          actions: [
            Padding(
              padding: const EdgeInsets.only(right: 16),
              child: Center(
                child: Row(
                  children: [
                    const Icon(Icons.timer_outlined, size: 18),
                    const SizedBox(width: 4),
                    Text(_formatTime(_timeSpentSeconds)),
                  ],
                ),
              ),
            ),
          ],
        ),
        body: contentAsync.when(
          data: (content) => _buildContent(context, content),
          loading: () => const Center(child: CircularProgressIndicator()),
          error: (error, _) => Center(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Icon(Icons.error_outline, size: 48, color: Colors.red),
                const SizedBox(height: 16),
                Text('Error: $error'),
                const SizedBox(height: 16),
                PrimaryButton(
                  label: 'Retry',
                  onPressed: () => ref.invalidate(chapterContentProvider(widget.chapterId)),
                ),
              ],
            ),
          ),
        ),
        bottomNavigationBar: contentAsync.when(
          data: (content) => _buildBottomBar(context, content),
          loading: () => null,
          error: (_, __) => null,
        ),
      ),
    );
  }

  Widget _buildContent(BuildContext context, ChapterContent content) {
    final sections = content.sections;

    return Column(
      children: [
        LinearProgressIndicator(
          value: _scrollProgress,
          minHeight: 3,
          backgroundColor: Colors.grey[300],
        ),
        Expanded(
          child: SingleChildScrollView(
            controller: _scrollController,
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  content.title,
                  style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                        fontWeight: FontWeight.bold,
                      ),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Icon(Icons.timer_outlined, size: 16, color: Colors.grey[600]),
                    const SizedBox(width: 4),
                    Text(
                      '${content.estimatedMinutes} min read',
                      style: TextStyle(color: Colors.grey[600]),
                    ),
                    if (content.hasQuiz) ...[
                      const SizedBox(width: 16),
                      Icon(Icons.quiz, size: 16, color: Colors.grey[600]),
                      const SizedBox(width: 4),
                      Text(
                        '${content.quizQuestionCount} quiz questions',
                        style: TextStyle(color: Colors.grey[600]),
                      ),
                    ],
                  ],
                ),
                const SizedBox(height: 24),
                ...sections.map((section) => _buildSection(context, section)),
                const SizedBox(height: 100),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildSection(BuildContext context, dynamic section) {
    if (section is! Map<String, dynamic>) return const SizedBox.shrink();

    final type = section['type'] as String? ?? '';
    
    switch (type) {
      case 'heading':
        final level = section['level'] as int? ?? 1;
        final text = section['text'] as String? ?? '';
        return Padding(
          padding: const EdgeInsets.only(top: 24, bottom: 12),
          child: Text(
            text,
            style: Theme.of(context).textTheme.titleLarge?.copyWith(
                  fontWeight: FontWeight.bold,
                  fontSize: level == 1 ? 24 : (level == 2 ? 20 : 18),
                ),
          ),
        );

      case 'paragraph':
        final text = section['text'] as String? ?? '';
        return Padding(
          padding: const EdgeInsets.only(bottom: 16),
          child: Text(
            text,
            style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                  height: 1.6,
                ),
          ),
        );

      case 'list':
        final items = (section['items'] as List?)?.cast<String>() ?? [];
        return Padding(
          padding: const EdgeInsets.only(bottom: 16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: items
                .map((item) => Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text('• ', style: TextStyle(fontSize: 18)),
                          Expanded(
                            child: Text(
                              item,
                              style: Theme.of(context).textTheme.bodyLarge,
                            ),
                          ),
                        ],
                      ),
                    ))
                .toList(),
          ),
        );

      case 'numbered_list':
        final items = (section['items'] as List?)?.cast<String>() ?? [];
        return Padding(
          padding: const EdgeInsets.only(bottom: 16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: items
                .asMap()
                .entries
                .map((entry) => Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          SizedBox(
                            width: 24,
                            child: Text(
                              '${entry.key + 1}.',
                              style: const TextStyle(fontWeight: FontWeight.bold),
                            ),
                          ),
                          Expanded(
                            child: Text(
                              entry.value,
                              style: Theme.of(context).textTheme.bodyLarge,
                            ),
                          ),
                        ],
                      ),
                    ))
                .toList(),
          ),
        );

      case 'callout':
        final style = section['style'] as String? ?? 'info';
        final text = section['text'] as String? ?? '';
        
        Color bgColor;
        Color borderColor;
        IconData icon;
        
        switch (style) {
          case 'warning':
            bgColor = Colors.orange.withValues(alpha: 0.1);
            borderColor = Colors.orange;
            icon = Icons.warning_amber;
            break;
          case 'danger':
            bgColor = Colors.red.withValues(alpha: 0.1);
            borderColor = Colors.red;
            icon = Icons.error_outline;
            break;
          case 'tip':
            bgColor = Colors.green.withValues(alpha: 0.1);
            borderColor = Colors.green;
            icon = Icons.lightbulb_outline;
            break;
          default:
            bgColor = Colors.blue.withValues(alpha: 0.1);
            borderColor = Colors.blue;
            icon = Icons.info_outline;
        }
        
        return Container(
          margin: const EdgeInsets.only(bottom: 16),
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: bgColor,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: borderColor.withValues(alpha: 0.3)),
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(icon, color: borderColor),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  text,
                  style: TextStyle(color: borderColor, height: 1.5),
                ),
              ),
            ],
          ),
        );

      case 'table':
        final headers = (section['headers'] as List?)?.cast<String>() ?? [];
        final rows = (section['rows'] as List?)
                ?.map((r) => (r as List).cast<String>())
                .toList() ??
            [];
        
        return Container(
          margin: const EdgeInsets.only(bottom: 16),
          decoration: BoxDecoration(
            border: Border.all(color: Colors.grey[300]!),
            borderRadius: BorderRadius.circular(8),
          ),
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: DataTable(
              headingRowColor: WidgetStateProperty.all(Colors.grey[100]),
              columns: headers
                  .map((h) => DataColumn(
                        label: Text(
                          h,
                          style: const TextStyle(fontWeight: FontWeight.bold),
                        ),
                      ))
                  .toList(),
              rows: rows
                  .map((row) => DataRow(
                        cells: row.map((cell) => DataCell(Text(cell))).toList(),
                      ))
                  .toList(),
            ),
          ),
        );

      case 'image':
        final url = section['url'] as String? ?? '';
        final alt = section['alt'] as String? ?? '';
        return Container(
          margin: const EdgeInsets.only(bottom: 16),
          child: Column(
            children: [
              Container(
                height: 200,
                decoration: BoxDecoration(
                  color: Colors.grey[200],
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Center(
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(Icons.image, size: 48, color: Colors.grey[400]),
                      const SizedBox(height: 8),
                      Text(
                        alt.isNotEmpty ? alt : 'Image: $url',
                        style: TextStyle(color: Colors.grey[600]),
                        textAlign: TextAlign.center,
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        );

      default:
        return const SizedBox.shrink();
    }
  }

  Widget _buildBottomBar(BuildContext context, ChapterContent content) {
    final canComplete = _hasReachedBottom && _timeSpentSeconds >= 60;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Theme.of(context).scaffoldBackgroundColor,
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.1),
            blurRadius: 8,
            offset: const Offset(0, -2),
          ),
        ],
      ),
      child: SafeArea(
        child: Row(
          children: [
            if (content.prevChapterId != null)
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () {
                    _recordProgress();
                    context.go('/training/chapter/${content.prevChapterId}');
                  },
                  icon: const Icon(Icons.arrow_back),
                  label: const Text('Previous'),
                ),
              ),
            if (content.prevChapterId != null) const SizedBox(width: 12),
            Expanded(
              flex: 2,
              child: content.hasQuiz
                  ? PrimaryButton(
                      label: canComplete ? 'Take Quiz 📝' : 'Read to unlock quiz',
                      onPressed: canComplete
                          ? () {
                              _recordProgress(completed: true);
                              context.push('/training/quiz/${widget.chapterId}');
                            }
                          : null,
                    )
                  : PrimaryButton(
                      label: canComplete
                          ? (content.nextChapterId != null ? 'Next Chapter →' : 'Complete ✓')
                          : 'Read to continue',
                      onPressed: canComplete
                          ? () {
                              _recordProgress(completed: true);
                              if (content.nextChapterId != null) {
                                context.go('/training/chapter/${content.nextChapterId}');
                              } else {
                                context.go('/training');
                              }
                            }
                          : null,
                    ),
            ),
          ],
        ),
      ),
    );
  }

  String _formatTime(int seconds) {
    final minutes = seconds ~/ 60;
    final secs = seconds % 60;
    return '${minutes.toString().padLeft(2, '0')}:${secs.toString().padLeft(2, '0')}';
  }
}
