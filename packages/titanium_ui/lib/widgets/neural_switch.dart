import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';

class NeuralSwitch extends StatelessWidget {
  const NeuralSwitch({
    super.key,
    required this.value,
    required this.onChanged,
    this.size = const Size(40, 24),
    this.glowColor,
  });

  final bool value;
  final ValueChanged<bool>? onChanged;
  final Size size;
  final Color? glowColor;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final accent = glowColor ?? theme.colorScheme.primary;
    final disabled = onChanged == null;

    final borderRadius = BorderRadius.circular(size.height * 0.5);

    final base = Container(
      width: size.width,
      height: size.height,
      decoration: BoxDecoration(
        borderRadius: borderRadius,
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: value
              ? [
                  accent.withValues(alpha: 0.32),
                  accent.withValues(alpha: 0.08),
                ]
              : [
                  Colors.white.withValues(alpha: 0.08),
                  Colors.white.withValues(alpha: 0.02),
                ],
        ),
        border: Border.all(
          color: value
              ? accent.withValues(alpha: 0.85)
              : Colors.white.withValues(alpha: 0.16),
          width: 1,
        ),
        boxShadow: value
            ? [
                BoxShadow(
                  color: accent.withValues(alpha: 0.55),
                  blurRadius: 18,
                  spreadRadius: 0,
                ),
              ]
            : const [],
      ),
      child: Stack(
        children: [
          Align(
            alignment: Alignment.center,
            child: Icon(
              Icons.psychology_alt_rounded,
              size: 14,
              color: value
                  ? accent.withValues(alpha: 0.95)
                  : Colors.white.withValues(alpha: 0.55),
            ),
          ),
          AnimatedAlign(
            alignment: value ? Alignment.centerRight : Alignment.centerLeft,
            duration: const Duration(milliseconds: 220),
            curve: Curves.easeOutCubic,
            child: Padding(
              padding: const EdgeInsets.all(3),
              child: Container(
                width: size.height - 6,
                height: size.height - 6,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: value
                      ? accent.withValues(alpha: 0.95)
                      : Colors.white.withValues(alpha: 0.62),
                  boxShadow: [
                    BoxShadow(
                      color: value
                          ? accent.withValues(alpha: 0.45)
                          : Colors.black.withValues(alpha: 0.35),
                      blurRadius: value ? 10 : 6,
                      spreadRadius: 0,
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );

    final animated = value && !disabled
        ? base
            .animate(onPlay: (controller) => controller.repeat(reverse: true))
            .scale(
              begin: const Offset(1.0, 1.0),
              end: const Offset(1.03, 1.03),
              duration: 1200.ms,
              curve: Curves.easeInOut,
            )
        : base;

    final child = Opacity(
      opacity: disabled ? 0.55 : 1,
      child: animated,
    );

    return RepaintBoundary(
      child: Semantics(
        toggled: value,
        button: true,
        child: GestureDetector(
          onTap: onChanged == null ? null : () => onChanged!(!value),
          behavior: HitTestBehavior.opaque,
          child: child,
        ),
      ),
    );
  }
}
