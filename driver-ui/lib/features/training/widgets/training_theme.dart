import 'package:flutter/material.dart';

class TrainingTheme {
  TrainingTheme._();

  // Driver UI Color Palette - Futuristic Dark Theme
  static const Color accent = Color(0xFF00FFD1);
  static const Color accentGlow = Color(0x4000FFD1);
  static const Color background = Color(0xFF050505);
  static const Color surface = Color(0xFF0B0B0B);
  static const Color surfaceLight = Color(0xFF121212);
  static const Color border = Color(0x1AFFFFFF);
  static const Color textHigh = Color(0xFFEFEFEF);
  static const Color textMuted = Color(0xFF9B9B9B);
  
  // Aliases for consistency
  static const Color textPrimary = textHigh;
  static const Color textSecondary = textMuted;
  static const Color cardBackground = surface;

  // Progress Colors
  static const Color progressComplete = Color(0xFF00FFD1);
  static const Color progressInProgress = Color(0xFF00A3FF);
  static const Color progressPending = Color(0xFF3A3A3A);
  static const Color progressQuiz = Color(0xFFFFB800);

  // Status Colors
  static const Color success = Color(0xFF00FF88);
  static const Color warning = Color(0xFFFFB800);
  static const Color error = Color(0xFFFF4757);
  static const Color info = Color(0xFF00A3FF);

  // Badge Colors
  static const Color badgeGold = Color(0xFFFFD700);
  static const Color badgeSilver = Color(0xFFC0C0C0);
  static const Color badgeBronze = Color(0xFFCD7F32);
  static const Color badgePlatinum = Color(0xFFE5E4E2);

  // Gradient for futuristic effects
  static const LinearGradient accentGradient = LinearGradient(
    colors: [Color(0xFF00FFD1), Color(0xFF00A3FF)],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const LinearGradient darkGradient = LinearGradient(
    colors: [Color(0xFF0B0B0B), Color(0xFF050505)],
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
  );

  static const LinearGradient glowGradient = LinearGradient(
    colors: [Color(0x0000FFD1), Color(0x4000FFD1), Color(0x0000FFD1)],
    stops: [0.0, 0.5, 1.0],
    begin: Alignment.centerLeft,
    end: Alignment.centerRight,
  );

  // Box Shadows for depth
  static List<BoxShadow> get glowShadow => [
        BoxShadow(
          color: accent.withValues(alpha: 0.3),
          blurRadius: 20,
          spreadRadius: 2,
        ),
      ];

  static List<BoxShadow> get subtleShadow => [
        BoxShadow(
          color: Colors.black.withValues(alpha: 0.5),
          blurRadius: 10,
          offset: const Offset(0, 4),
        ),
      ];

  // Text Styles
  static TextStyle get headingLarge => const TextStyle(
        fontSize: 28,
        fontWeight: FontWeight.bold,
        color: textHigh,
        letterSpacing: -0.5,
      );

  static TextStyle get headingMedium => const TextStyle(
        fontSize: 22,
        fontWeight: FontWeight.bold,
        color: textHigh,
        letterSpacing: -0.3,
      );

  static TextStyle get headingSmall => const TextStyle(
        fontSize: 18,
        fontWeight: FontWeight.w600,
        color: textHigh,
      );

  static TextStyle get bodyLarge => const TextStyle(
        fontSize: 16,
        fontWeight: FontWeight.normal,
        color: textHigh,
        height: 1.6,
      );

  static TextStyle get bodyMedium => const TextStyle(
        fontSize: 14,
        fontWeight: FontWeight.normal,
        color: textMuted,
        height: 1.5,
      );

  static TextStyle get labelAccent => const TextStyle(
        fontSize: 12,
        fontWeight: FontWeight.w600,
        color: accent,
        letterSpacing: 1.2,
      );

  static TextStyle get mono => const TextStyle(
        fontFamily: 'JetBrains Mono',
        fontSize: 14,
        color: accent,
      );
}

class NeonBorder extends StatelessWidget {
  const NeonBorder({
    super.key,
    required this.child,
    this.color = TrainingTheme.accent,
    this.borderRadius = 16,
    this.glowIntensity = 0.3,
    this.borderWidth = 1.5,
  });

  final Widget child;
  final Color color;
  final double borderRadius;
  final double glowIntensity;
  final double borderWidth;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(borderRadius),
        boxShadow: [
          BoxShadow(
            color: color.withValues(alpha: glowIntensity),
            blurRadius: 12,
            spreadRadius: 1,
          ),
        ],
      ),
      child: Container(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(borderRadius),
          border: Border.all(
            color: color.withValues(alpha: 0.8),
            width: borderWidth,
          ),
          color: TrainingTheme.surface,
        ),
        child: child,
      ),
    );
  }
}

class GlowingProgress extends StatelessWidget {
  const GlowingProgress({
    super.key,
    required this.value,
    this.height = 8,
    this.backgroundColor,
    this.foregroundColor,
    this.showGlow = true,
  });

  final double value;
  final double height;
  final Color? backgroundColor;
  final Color? foregroundColor;
  final bool showGlow;

  @override
  Widget build(BuildContext context) {
    final bgColor = backgroundColor ?? TrainingTheme.progressPending;
    final fgColor = foregroundColor ?? TrainingTheme.accent;

    return Container(
      height: height,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(height / 2),
        color: bgColor,
      ),
      child: Stack(
        children: [
          FractionallySizedBox(
            widthFactor: value.clamp(0.0, 1.0),
            child: Container(
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(height / 2),
                gradient: LinearGradient(
                  colors: [fgColor, fgColor.withValues(alpha: 0.8)],
                ),
                boxShadow: showGlow
                    ? [
                        BoxShadow(
                          color: fgColor.withValues(alpha: 0.5),
                          blurRadius: 8,
                          spreadRadius: 1,
                        ),
                      ]
                    : null,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class PulsingDot extends StatefulWidget {
  const PulsingDot({
    super.key,
    this.color = TrainingTheme.accent,
    this.size = 12,
  });

  final Color color;
  final double size;

  @override
  State<PulsingDot> createState() => _PulsingDotState();
}

class _PulsingDotState extends State<PulsingDot>
    with SingleTickerProviderStateMixin {
  late AnimationController _controller;
  late Animation<double> _animation;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      duration: const Duration(milliseconds: 1500),
      vsync: this,
    )..repeat(reverse: true);
    _animation = Tween<double>(begin: 0.4, end: 1.0).animate(
      CurvedAnimation(parent: _controller, curve: Curves.easeInOut),
    );
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _animation,
      builder: (context, child) {
        return Container(
          width: widget.size,
          height: widget.size,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: widget.color,
            boxShadow: [
              BoxShadow(
                color: widget.color.withValues(alpha: _animation.value * 0.6),
                blurRadius: widget.size,
                spreadRadius: _animation.value * 2,
              ),
            ],
          ),
        );
      },
    );
  }
}

class HexagonalBadge extends StatelessWidget {
  const HexagonalBadge({
    super.key,
    required this.icon,
    this.color = TrainingTheme.accent,
    this.size = 48,
    this.isUnlocked = true,
  });

  final IconData icon;
  final Color color;
  final double size;
  final bool isUnlocked;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        gradient: isUnlocked
            ? LinearGradient(
                colors: [color, color.withValues(alpha: 0.7)],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              )
            : null,
        color: isUnlocked ? null : TrainingTheme.progressPending,
        boxShadow: isUnlocked
            ? [
                BoxShadow(
                  color: color.withValues(alpha: 0.4),
                  blurRadius: 12,
                  spreadRadius: 2,
                ),
              ]
            : null,
      ),
      child: Icon(
        icon,
        color: isUnlocked ? TrainingTheme.background : TrainingTheme.textMuted,
        size: size * 0.5,
      ),
    );
  }
}
