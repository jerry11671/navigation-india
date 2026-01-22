import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:navigate_ui/navigate_ui.dart';

/// Futuristic quiz card with Navigate color palette and anti-cheat measures
class FuturisticQuizCard extends StatefulWidget {
  const FuturisticQuizCard({
    super.key,
    required this.questionNumber,
    required this.totalQuestions,
    required this.questionText,
    required this.options,
    required this.selectedOptionId,
    required this.onOptionSelected,
    this.isReviewMode = false,
    this.correctOptionId,
    this.explanation,
  });

  final int questionNumber;
  final int totalQuestions;
  final String questionText;
  final List<QuizOption> options;
  final String? selectedOptionId;
  final Function(String) onOptionSelected;
  final bool isReviewMode;
  final String? correctOptionId;
  final String? explanation;

  @override
  State<FuturisticQuizCard> createState() => _FuturisticQuizCardState();
}

class _FuturisticQuizCardState extends State<FuturisticQuizCard>
    with SingleTickerProviderStateMixin {
  late AnimationController _animationController;
  late Animation<double> _fadeAnimation;

  @override
  void initState() {
    super.initState();
    _animationController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 400),
    );
    _fadeAnimation = CurvedAnimation(
      parent: _animationController,
      curve: Curves.easeInOut,
    );
    _animationController.forward();
  }

  @override
  void dispose() {
    _animationController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return FadeTransition(
      opacity: _fadeAnimation,
      child: Container(
        margin: const EdgeInsets.only(bottom: 20),
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [
              NavigateColors.primary.withOpacity(0.05),
              NavigateColors.background,
              NavigateColors.primary.withOpacity(0.03),
            ],
          ),
          borderRadius: BorderRadius.circular(20),
          border: Border.all(
            color: NavigateColors.primary.withOpacity(0.2),
            width: 1.5,
          ),
          boxShadow: [
            BoxShadow(
              color: NavigateColors.primary.withOpacity(0.1),
              blurRadius: 20,
              offset: const Offset(0, 8),
            ),
          ],
        ),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(20),
          child: Container(
            decoration: BoxDecoration(
              border: Border.all(
                color: Colors.white.withOpacity(0.1),
                width: 1,
              ),
              borderRadius: BorderRadius.circular(20),
            ),
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _buildQuestionHeader(context),
                  const SizedBox(height: 20),
                  _buildQuestionText(context),
                  const SizedBox(height: 24),
                  ...widget.options.map((option) => _buildOptionTile(context, option)),
                  if (widget.isReviewMode && widget.explanation != null) ...[
                    const SizedBox(height: 20),
                    _buildExplanation(context),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildQuestionHeader(BuildContext context) {
    return Row(
      children: [
        Container(
          width: 48,
          height: 48,
          decoration: BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [
                NavigateColors.primary,
                NavigateColors.primary.withOpacity(0.7),
              ],
            ),
            shape: BoxShape.circle,
            boxShadow: [
              BoxShadow(
                color: NavigateColors.primary.withOpacity(0.4),
                blurRadius: 12,
                offset: const Offset(0, 4),
              ),
            ],
          ),
          child: Center(
            child: Text(
              '${widget.questionNumber}',
              style: const TextStyle(
                color: Colors.white,
                fontSize: 20,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
        ),
        const SizedBox(width: 16),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Question ${widget.questionNumber}',
                style: TextStyle(
                  color: NavigateColors.textGray,
                  fontSize: 12,
                  fontWeight: FontWeight.w500,
                  letterSpacing: 1.2,
                ),
              ),
              const SizedBox(height: 2),
              Row(
                children: [
                  Expanded(
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(10),
                      child: LinearProgressIndicator(
                        value: widget.questionNumber / widget.totalQuestions,
                        minHeight: 6,
                        backgroundColor: NavigateColors.lightGray,
                        valueColor: AlwaysStoppedAnimation<Color>(
                          NavigateColors.primary,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Text(
                    '${widget.questionNumber}/${widget.totalQuestions}',
                    style: TextStyle(
                      color: NavigateColors.textGray,
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildQuestionText(BuildContext context) {
    return SelectionArea(
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: Colors.white.withOpacity(0.5),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: NavigateColors.border,
          ),
        ),
        child: Text(
          widget.questionText,
          style: const TextStyle(
            fontSize: 16,
            fontWeight: FontWeight.w600,
            height: 1.5,
            color: NavigateColors.textDark,
          ),
        ),
      ),
    );
  }

  Widget _buildOptionTile(BuildContext context, QuizOption option) {
    final isSelected = widget.selectedOptionId == option.id;
    final isCorrect = widget.isReviewMode && widget.correctOptionId == option.id;
    final isWrong = widget.isReviewMode &&
        isSelected &&
        widget.correctOptionId != option.id;

    Color borderColor;
    Color backgroundColor;
    Color textColor;
    IconData? statusIcon;
    Color? statusIconColor;

    if (widget.isReviewMode) {
      if (isCorrect) {
        borderColor = NavigateColors.success;
        backgroundColor = NavigateColors.success.withOpacity(0.1);
        textColor = NavigateColors.success;
        statusIcon = Icons.check_circle;
        statusIconColor = NavigateColors.success;
      } else if (isWrong) {
        borderColor = NavigateColors.danger;
        backgroundColor = NavigateColors.danger.withOpacity(0.1);
        textColor = NavigateColors.danger;
        statusIcon = Icons.cancel;
        statusIconColor = NavigateColors.danger;
      } else {
        borderColor = NavigateColors.border;
        backgroundColor = Colors.transparent;
        textColor = NavigateColors.textGray;
      }
    } else {
      if (isSelected) {
        borderColor = NavigateColors.primary;
        backgroundColor = NavigateColors.primary.withOpacity(0.1);
        textColor = NavigateColors.primary;
      } else {
        borderColor = NavigateColors.border;
        backgroundColor = Colors.transparent;
        textColor = NavigateColors.textDark;
      }
    }

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: widget.isReviewMode
              ? null
              : () {
                  HapticFeedback.lightImpact();
                  widget.onOptionSelected(option.id);
                },
          borderRadius: BorderRadius.circular(16),
          child: Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: backgroundColor,
              borderRadius: BorderRadius.circular(16),
              border: Border.all(
                color: borderColor,
                width: isSelected || isCorrect ? 2 : 1.5,
              ),
              boxShadow: isSelected
                  ? [
                      BoxShadow(
                        color: NavigateColors.primary.withOpacity(0.2),
                        blurRadius: 8,
                        offset: const Offset(0, 4),
                      ),
                    ]
                  : null,
            ),
            child: Row(
              children: [
                Container(
                  width: 28,
                  height: 28,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: isSelected || isCorrect || isWrong
                        ? borderColor
                        : Colors.transparent,
                    border: Border.all(
                      color: borderColor,
                      width: 2,
                    ),
                  ),
                  child: isSelected || isCorrect || isWrong
                      ? Icon(
                          statusIcon ?? Icons.check,
                          size: 18,
                          color: Colors.white,
                        )
                      : null,
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: Text(
                    option.text,
                    style: TextStyle(
                      fontSize: 15,
                      fontWeight:
                          isSelected || isCorrect ? FontWeight.w600 : FontWeight.w500,
                      color: textColor,
                      height: 1.4,
                    ),
                  ),
                ),
                if (statusIcon != null)
                  Icon(
                    statusIcon,
                    color: statusIconColor,
                    size: 24,
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildExplanation(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            NavigateColors.primary.withOpacity(0.1),
            NavigateColors.primary.withOpacity(0.05),
          ],
        ),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: NavigateColors.primary.withOpacity(0.3),
        ),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: NavigateColors.primary,
              borderRadius: BorderRadius.circular(8),
            ),
            child: const Icon(
              Icons.lightbulb,
              color: Colors.white,
              size: 20,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Explanation',
                  style: TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.bold,
                    color: NavigateColors.primary,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  widget.explanation!,
                  style: TextStyle(
                    fontSize: 14,
                    color: NavigateColors.textDark,
                    height: 1.5,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class QuizOption {
  final String id;
  final String text;

  QuizOption({required this.id, required this.text});
}
