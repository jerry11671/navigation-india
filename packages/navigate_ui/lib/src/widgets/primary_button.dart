import 'package:flutter/material.dart';

class PrimaryButton extends StatefulWidget {
  const PrimaryButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.isFullWidth = true,
  });

  final String label;
  final VoidCallback? onPressed;
  final bool isFullWidth;

  @override
  State<PrimaryButton> createState() => _PrimaryButtonState();
}

class _PrimaryButtonState extends State<PrimaryButton> {
  bool _hovered = false;
  bool _pressed = false;

  @override
  Widget build(BuildContext context) {
    final accent = Theme.of(context).colorScheme.primary;
    final disabled = widget.onPressed == null;

    final glowOpacity = disabled
        ? 0.0
        : _pressed
            ? 0.45
            : _hovered
                ? 0.32
                : 0.22;

    final blur = _pressed
        ? 18.0
        : _hovered
            ? 26.0
            : 18.0;

    final decoration = BoxDecoration(
      color: disabled
          ? accent.withValues(alpha: 0.06)
          : accent.withValues(alpha: _pressed ? 0.18 : 0.14),
      borderRadius: BorderRadius.circular(14),
      border: Border.all(
        color: disabled
            ? accent.withValues(alpha: 0.25)
            : accent.withValues(alpha: 0.75),
        width: 1,
      ),
      boxShadow: disabled
          ? const []
          : [
              BoxShadow(
                color: accent.withValues(alpha: glowOpacity),
                blurRadius: blur,
                spreadRadius: 1,
              ),
            ],
    );

    final content = AnimatedContainer(
      duration: const Duration(milliseconds: 140),
      curve: Curves.easeOut,
      decoration: decoration,
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: widget.onPressed,
          borderRadius: BorderRadius.circular(14),
          onHover: (value) {
            if (_hovered == value) return;
            setState(() => _hovered = value);
          },
          onHighlightChanged: (value) {
            if (_pressed == value) return;
            setState(() => _pressed = value);
          },
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 16, horizontal: 16),
            child: Center(
              child: Text(
                widget.label,
                style: Theme.of(context).textTheme.labelLarge?.copyWith(
                      fontWeight: FontWeight.w600,
                      letterSpacing: 0.2,
                      color: disabled
                          ? Theme.of(context).disabledColor
                          : Theme.of(context).colorScheme.onSurface,
                    ),
              ),
            ),
          ),
        ),
      ),
    );

    if (!widget.isFullWidth) return content;

    return SizedBox(
      width: double.infinity,
      child: content,
    );
  }
}
