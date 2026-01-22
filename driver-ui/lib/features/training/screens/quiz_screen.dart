import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

import '../providers/training_provider.dart';
import '../widgets/futuristic_quiz_card.dart';

class QuizScreen extends ConsumerStatefulWidget {
  const QuizScreen({
    super.key,
    required this.chapterId,
  });

  final int chapterId;

  @override
  ConsumerState<QuizScreen> createState() => _QuizScreenState();
}

class _QuizScreenState extends ConsumerState<QuizScreen> {
  final Map<int, String> _selectedAnswers = {};
  bool _isSubmitting = false;
  Map<String, dynamic>? _result;
  
  // Anti-cheat timer (15 minutes default)
  Timer? _quizTimer;
  int _remainingSeconds = 900; // 15 minutes
  DateTime? _quizStartTime;
  
  @override
  void initState() {
    super.initState();
    _startQuizTimer();
  }
  
  void _startQuizTimer() {
    _quizStartTime = DateTime.now();
    _quizTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (mounted) {
        setState(() {
          _remainingSeconds--;
          if (_remainingSeconds <= 0) {
            _handleTimeExpired();
          }
        });
      }
    });
  }
  
  void _handleTimeExpired() {
    _quizTimer?.cancel();
    if (_result == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('⏱️ Time expired! Quiz auto-submitted.'),
          backgroundColor: Colors.orange,
        ),
      );
      // Auto-submit with current answers
      final quizAsync = ref.read(chapterQuizProvider(widget.chapterId));
      quizAsync.whenData((quiz) => _submitQuiz(quiz));
    }
  }
  
  @override
  void dispose() {
    _quizTimer?.cancel();
    super.dispose();
  }
  
  String _formatTime(int seconds) {
    final minutes = seconds ~/ 60;
    final secs = seconds % 60;
    return '${minutes.toString().padLeft(2, '0')}:${secs.toString().padLeft(2, '0')}';
  }

  @override
  Widget build(BuildContext context) {
    final quizAsync = ref.watch(chapterQuizProvider(widget.chapterId));

    return Scaffold(
      backgroundColor: NavigateColors.background,
      appBar: AppBar(
        elevation: 0,
        backgroundColor: NavigateColors.background,
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  colors: [
                    NavigateColors.primary,
                    NavigateColors.primary.withOpacity(0.7),
                  ],
                ),
                borderRadius: BorderRadius.circular(8),
              ),
              child: const Icon(Icons.quiz, size: 20, color: Colors.white),
            ),
            const SizedBox(width: 12),
            const Text(
              'Chapter Quiz',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
          ],
        ),
        leading: IconButton(
          icon: const Icon(Icons.close),
          onPressed: () {
            if (_result == null) {
              _showExitConfirmation(context);
            } else {
              context.pop();
            }
          },
        ),
        actions: [
          if (_result == null)
            Container(
              margin: const EdgeInsets.only(right: 16),
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
              decoration: BoxDecoration(
                color: _remainingSeconds < 120
                    ? NavigateColors.danger.withOpacity(0.1)
                    : NavigateColors.primary.withOpacity(0.1),
                borderRadius: BorderRadius.circular(20),
                border: Border.all(
                  color: _remainingSeconds < 120
                      ? NavigateColors.danger
                      : NavigateColors.primary,
                  width: 1.5,
                ),
              ),
              child: Row(
                children: [
                  Icon(
                    Icons.timer,
                    size: 18,
                    color: _remainingSeconds < 120
                        ? NavigateColors.danger
                        : NavigateColors.primary,
                  ),
                  const SizedBox(width: 6),
                  Text(
                    _formatTime(_remainingSeconds),
                    style: TextStyle(
                      fontWeight: FontWeight.bold,
                      fontSize: 16,
                      color: _remainingSeconds < 120
                          ? NavigateColors.danger
                          : NavigateColors.primary,
                    ),
                  ),
                ],
              ),
            ),
        ],
      ),
      body: quizAsync.when(
        data: (quiz) => _result != null
            ? _buildResultView(context, quiz)
            : _buildQuizView(context, quiz),
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.error_outline, size: 48, color: Colors.red),
              const SizedBox(height: 16),
              Text('Error loading quiz: $error'),
              const SizedBox(height: 16),
              PrimaryButton(
                label: 'Retry',
                onPressed: () => ref.invalidate(chapterQuizProvider(widget.chapterId)),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildQuizView(BuildContext context, ChapterQuiz quiz) {
    final allAnswered = _selectedAnswers.length == quiz.questions.length;

    return Column(
      children: [
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            gradient: LinearGradient(
              colors: [
                NavigateColors.primary.withOpacity(0.1),
                NavigateColors.background,
              ],
            ),
          ),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Progress',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: NavigateColors.textGray,
                      ),
                    ),
                    const SizedBox(height: 8),
                    ClipRRect(
                      borderRadius: BorderRadius.circular(10),
                      child: LinearProgressIndicator(
                        value: _selectedAnswers.length / quiz.questions.length,
                        minHeight: 8,
                        backgroundColor: NavigateColors.lightGray,
                        valueColor: AlwaysStoppedAnimation<Color>(
                          NavigateColors.primary,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 16),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                decoration: BoxDecoration(
                  color: NavigateColors.primary,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(
                  '${_selectedAnswers.length}/${quiz.questions.length}',
                  style: const TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.bold,
                    fontSize: 16,
                  ),
                ),
              ),
            ],
          ),
        ),
        Expanded(
          child: ListView.builder(
            padding: const EdgeInsets.all(20),
            itemCount: quiz.questions.length,
            itemBuilder: (context, index) {
              final question = quiz.questions[index];
              return FuturisticQuizCard(
                questionNumber: index + 1,
                totalQuestions: quiz.questions.length,
                questionText: question.questionText,
                options: question.options
                    .map((o) => QuizOption(id: o.id, text: o.text))
                    .toList(),
                selectedOptionId: _selectedAnswers[question.questionId],
                onOptionSelected: (optionId) {
                  setState(() {
                    _selectedAnswers[question.questionId] = optionId;
                  });
                },
              );
            },
          ),
        ),
        Container(
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
            boxShadow: [
              BoxShadow(
                color: Colors.black.withOpacity(0.1),
                blurRadius: 20,
                offset: const Offset(0, -4),
              ),
            ],
          ),
          child: SafeArea(
            child: Column(
              children: [
                if (!allAnswered)
                  Container(
                    padding: const EdgeInsets.all(12),
                    margin: const EdgeInsets.only(bottom: 12),
                    decoration: BoxDecoration(
                      color: NavigateColors.warning.withOpacity(0.1),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: NavigateColors.warning.withOpacity(0.3),
                      ),
                    ),
                    child: Row(
                      children: [
                        Icon(
                          Icons.info_outline,
                          color: NavigateColors.warning,
                          size: 20,
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            'Answer all questions to submit',
                            style: TextStyle(
                              color: NavigateColors.warning,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                SizedBox(
                  width: double.infinity,
                  height: 56,
                  child: ElevatedButton(
                    onPressed: allAnswered && !_isSubmitting
                        ? () => _submitQuiz(quiz)
                        : null,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: NavigateColors.primary,
                      disabledBackgroundColor: NavigateColors.lightGray,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(16),
                      ),
                      elevation: allAnswered ? 4 : 0,
                    ),
                    child: _isSubmitting
                        ? const SizedBox(
                            width: 24,
                            height: 24,
                            child: CircularProgressIndicator(
                              strokeWidth: 2,
                              valueColor: AlwaysStoppedAnimation<Color>(Colors.white),
                            ),
                          )
                        : Row(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              const Icon(Icons.check_circle, size: 24),
                              const SizedBox(width: 12),
                              Text(
                                'Submit Quiz',
                                style: const TextStyle(
                                  fontSize: 18,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ],
                          ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  void _showExitConfirmation(BuildContext context) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
        title: const Text('🚪 Exit Quiz?'),
        content: const Text(
          'Your progress will be lost if you exit now. Are you sure?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Stay'),
          ),
          ElevatedButton(
            onPressed: () {
              Navigator.pop(context);
              context.pop();
            },
            style: ElevatedButton.styleFrom(
              backgroundColor: NavigateColors.danger,
            ),
            child: const Text('Exit'),
          ),
        ],
      ),
    );
  }

  Future<void> _submitQuiz(ChapterQuiz quiz) async {
    setState(() {
      _isSubmitting = true;
    });

    try {
      final service = ref.read(trainingServiceProvider);
      final result = await service.submitQuiz(
        chapterId: widget.chapterId,
        answers: _selectedAnswers,
      );

      setState(() {
        _result = result;
        _isSubmitting = false;
      });

      ref.invalidate(driverProgressProvider);
      ref.invalidate(certificationStatusProvider);
    } catch (e) {
      setState(() {
        _isSubmitting = false;
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error submitting quiz: $e')),
        );
      }
    }
  }

  Widget _buildResultView(BuildContext context, ChapterQuiz quiz) {
    final passed = _result!['passed'] as bool? ?? false;
    final scorePercent = (_result!['score_percent'] as num?)?.toDouble() ?? 0;
    final correctCount = _result!['correct_count'] as int? ?? 0;
    final totalQuestions = _result!['total_questions'] as int? ?? 0;
    final passingScore = _result!['passing_score'] as int? ?? 70;
    final attemptsUsed = _result!['attempts_used'] as int? ?? 1;
    final maxAttempts = _result!['max_attempts'] as int? ?? 3;
    final explanations = _result!['explanations'] as Map<String, dynamic>? ?? {};
    final correctAnswers = _result!['correct_answers'] as Map<String, dynamic>? ?? {};

    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        children: [
          Container(
            padding: const EdgeInsets.all(32),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: passed
                    ? [
                        NavigateColors.success.withOpacity(0.1),
                        NavigateColors.background,
                      ]
                    : [
                        NavigateColors.danger.withOpacity(0.1),
                        NavigateColors.background,
                      ],
              ),
              borderRadius: BorderRadius.circular(24),
              border: Border.all(
                color: passed
                    ? NavigateColors.success.withOpacity(0.3)
                    : NavigateColors.danger.withOpacity(0.3),
                width: 2,
              ),
              boxShadow: [
                BoxShadow(
                  color: (passed ? NavigateColors.success : NavigateColors.danger)
                      .withOpacity(0.2),
                  blurRadius: 24,
                  offset: const Offset(0, 8),
                ),
              ],
            ),
            child: Column(
              children: [
                Container(
                  width: 100,
                  height: 100,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    gradient: LinearGradient(
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                      colors: passed
                          ? [NavigateColors.success, NavigateColors.success.withOpacity(0.7)]
                          : [NavigateColors.danger, NavigateColors.danger.withOpacity(0.7)],
                    ),
                    boxShadow: [
                      BoxShadow(
                        color: (passed ? NavigateColors.success : NavigateColors.danger)
                            .withOpacity(0.4),
                        blurRadius: 20,
                        offset: const Offset(0, 8),
                      ),
                    ],
                  ),
                  child: Icon(
                    passed ? Icons.check_circle_outline : Icons.cancel_outlined,
                    size: 60,
                    color: Colors.white,
                  ),
                ),
                const SizedBox(height: 24),
                Text(
                  passed ? '🎉 Excellent Work!' : '💪 Keep Trying!',
                  style: TextStyle(
                    fontSize: 28,
                    fontWeight: FontWeight.bold,
                    color: NavigateColors.textDark,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  passed
                      ? 'You passed the quiz!'
                      : 'You need $passingScore% to pass. Review and try again.',
                  style: TextStyle(
                    fontSize: 16,
                    color: NavigateColors.textGray,
                  ),
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 32),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                  children: [
                    _buildStatColumn(
                      context,
                      'Score',
                      '${scorePercent.toStringAsFixed(0)}%',
                      passed ? NavigateColors.success : NavigateColors.danger,
                    ),
                    Container(
                      width: 1,
                      height: 50,
                      color: NavigateColors.border,
                    ),
                    _buildStatColumn(
                      context,
                      'Correct',
                      '$correctCount/$totalQuestions',
                      NavigateColors.primary,
                    ),
                    Container(
                      width: 1,
                      height: 50,
                      color: NavigateColors.border,
                    ),
                    _buildStatColumn(
                      context,
                      'Attempts',
                      '$attemptsUsed/$maxAttempts',
                      NavigateColors.warning,
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 24),
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                colors: [
                  NavigateColors.primary.withOpacity(0.1),
                  NavigateColors.background,
                ],
              ),
              borderRadius: BorderRadius.circular(16),
            ),
            child: Row(
              children: [
                Icon(Icons.review, color: NavigateColors.primary, size: 24),
                const SizedBox(width: 12),
                Text(
                  '📋 Review Your Answers',
                  style: TextStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.bold,
                    color: NavigateColors.textDark,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          ...quiz.questions.asMap().entries.map((entry) {
            final index = entry.key;
            final q = entry.value;
            final correctAnswerId = correctAnswers[q.questionId.toString()]?.toString();
            final explanation = explanations[q.questionId.toString()]?.toString();
            
            return FuturisticQuizCard(
              questionNumber: index + 1,
              totalQuestions: quiz.questions.length,
              questionText: q.questionText,
              options: q.options.map((o) => QuizOption(id: o.id, text: o.text)).toList(),
              selectedOptionId: _selectedAnswers[q.questionId],
              onOptionSelected: (_) {},
              isReviewMode: true,
              correctOptionId: correctAnswerId,
              explanation: explanation,
            );
          }),
          const SizedBox(height: 24),
          SizedBox(
            width: double.infinity,
            child: PrimaryButton(
              label: passed ? 'Continue to Next Chapter →' : 'Try Again',
              onPressed: () {
                if (passed) {
                  context.go('/training');
                } else {
                  setState(() {
                    _selectedAnswers.clear();
                    _result = null;
                  });
                }
              },
            ),
          ),
          if (!passed && attemptsUsed >= maxAttempts) ...[
            const SizedBox(height: 12),
            Text(
              'Maximum attempts reached. Please review the chapter content.',
              style: TextStyle(color: Colors.red[600]),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 12),
            OutlinedButton(
              onPressed: () => context.go('/training/chapter/${widget.chapterId}'),
              child: const Text('Review Chapter'),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildStatColumn(BuildContext context, String label, String value, Color color) {
    return Column(
      children: [
        Text(
          value,
          style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                fontWeight: FontWeight.bold,
                color: color,
              ),
        ),
        Text(
          label,
          style: TextStyle(color: Colors.grey[600]),
        ),
      ],
    );
  }
}
