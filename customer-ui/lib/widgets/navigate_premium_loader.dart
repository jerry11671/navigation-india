import 'package:flutter/material.dart';
import 'dart:math' as math;

/// Navigate India Premium Loader
/// Hallmark quality - distinctive, premium, unforgettable
/// Implements everywhere in the system for consistent branding
class NavigatePremiumLoader extends StatefulWidget {
  final String? message;
  final double size;
  final bool showLogo;

  const NavigatePremiumLoader({
    Key? key,
    this.message,
    this.size = 120.0,
    this.showLogo = true,
  }) : super(key: key);

  @override
  State<NavigatePremiumLoader> createState() => _NavigatePremiumLoaderState();
}

class _NavigatePremiumLoaderState extends State<NavigatePremiumLoader>
    with TickerProviderStateMixin {
  late AnimationController _spinController;
  late AnimationController _pulseController;
  late AnimationController _waveController;
  
  late Animation<double> _spinAnimation;
  late Animation<double> _pulseAnimation;
  late Animation<double> _waveAnimation;

  @override
  void initState() {
    super.initState();
    
    // Spin animation - outer ring
    _spinController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 2000),
    )..repeat();
    
    _spinAnimation = Tween<double>(
      begin: 0,
      end: 2 * math.pi,
    ).animate(CurvedAnimation(
      parent: _spinController,
      curve: Curves.linear,
    ));
    
    // Pulse animation - inner glow
    _pulseController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1500),
    )..repeat(reverse: true);
    
    _pulseAnimation = Tween<double>(
      begin: 0.8,
      end: 1.0,
    ).animate(CurvedAnimation(
      parent: _pulseController,
      curve: Curves.easeInOut,
    ));
    
    // Wave animation - ripple effect
    _waveController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 2500),
    )..repeat();
    
    _waveAnimation = Tween<double>(
      begin: 0,
      end: 1,
    ).animate(CurvedAnimation(
      parent: _waveController,
      curve: Curves.easeOut,
    ));
  }

  @override
  void dispose() {
    _spinController.dispose();
    _pulseController.dispose();
    _waveController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final primaryColor = theme.primaryColor;
    final isDark = theme.brightness == Brightness.dark;
    
    return Column(
      mainAxisSize: MainAxisSize.min,
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        // Animated loader
        SizedBox(
          width: widget.size,
          height: widget.size,
          child: Stack(
            alignment: Alignment.center,
            children: [
              // Wave ripple effect
              AnimatedBuilder(
                animation: _waveAnimation,
                builder: (context, child) {
                  return CustomPaint(
                    size: Size(widget.size, widget.size),
                    painter: WaveRipplePainter(
                      progress: _waveAnimation.value,
                      color: primaryColor,
                    ),
                  );
                },
              ),
              
              // Spinning outer ring
              AnimatedBuilder(
                animation: _spinAnimation,
                builder: (context, child) {
                  return CustomPaint(
                    size: Size(widget.size, widget.size),
                    painter: SpinningRingPainter(
                      rotation: _spinAnimation.value,
                      color: primaryColor,
                    ),
                  );
                },
              ),
              
              // Pulsing center logo
              if (widget.showLogo)
                AnimatedBuilder(
                  animation: _pulseAnimation,
                  builder: (context, child) {
                    return Transform.scale(
                      scale: _pulseAnimation.value,
                      child: Container(
                        width: widget.size * 0.4,
                        height: widget.size * 0.4,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          gradient: RadialGradient(
                            colors: [
                              primaryColor,
                              primaryColor.withOpacity(0.6),
                            ],
                          ),
                          boxShadow: [
                            BoxShadow(
                              color: primaryColor.withOpacity(0.5),
                              blurRadius: 20,
                              spreadRadius: 5,
                            ),
                          ],
                        ),
                        child: Center(
                          child: Icon(
                            Icons.navigation_rounded,
                            size: widget.size * 0.2,
                            color: Colors.white,
                          ),
                        ),
                      ),
                    );
                  },
                ),
            ],
          ),
        ),
        
        // Loading message
        if (widget.message != null) ...[
          const SizedBox(height: 24),
          AnimatedBuilder(
            animation: _pulseAnimation,
            builder: (context, child) {
              return Opacity(
                opacity: 0.6 + (_pulseAnimation.value - 0.8) * 2,
                child: Text(
                  widget.message!,
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                    color: isDark ? Colors.white70 : Colors.black87,
                    letterSpacing: 0.5,
                  ),
                  textAlign: TextAlign.center,
                ),
              );
            },
          ),
        ],
      ],
    );
  }
}

/// Spinning ring painter
class SpinningRingPainter extends CustomPainter {
  final double rotation;
  final Color color;

  SpinningRingPainter({
    required this.rotation,
    required this.color,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = size.width / 2 - 10;
    
    final paint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 4
      ..strokeCap = StrokeCap.round;
    
    // Draw gradient arc
    final rect = Rect.fromCircle(center: center, radius: radius);
    
    // Create gradient
    final gradient = SweepGradient(
      colors: [
        color.withOpacity(0.0),
        color.withOpacity(0.5),
        color,
        color.withOpacity(0.5),
        color.withOpacity(0.0),
      ],
      stops: const [0.0, 0.3, 0.5, 0.7, 1.0],
      transform: GradientRotation(rotation),
    );
    
    paint.shader = gradient.createShader(rect);
    
    canvas.drawCircle(center, radius, paint);
  }

  @override
  bool shouldRepaint(SpinningRingPainter oldDelegate) =>
      rotation != oldDelegate.rotation || color != oldDelegate.color;
}

/// Wave ripple painter
class WaveRipplePainter extends CustomPainter {
  final double progress;
  final Color color;

  WaveRipplePainter({
    required this.progress,
    required this.color,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final maxRadius = size.width / 2;
    
    // Draw 3 ripple waves
    for (int i = 0; i < 3; i++) {
      final waveProgress = (progress + i * 0.33) % 1.0;
      final radius = maxRadius * waveProgress;
      final opacity = (1.0 - waveProgress) * 0.3;
      
      final paint = Paint()
        ..color = color.withOpacity(opacity)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2;
      
      canvas.drawCircle(center, radius, paint);
    }
  }

  @override
  bool shouldRepaint(WaveRipplePainter oldDelegate) =>
      progress != oldDelegate.progress || color != oldDelegate.color;
}

/// Full-screen loader overlay
class NavigateLoaderOverlay extends StatelessWidget {
  final String? message;
  final bool isLoading;

  const NavigateLoaderOverlay({
    Key? key,
    this.message,
    this.isLoading = true,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    if (!isLoading) return const SizedBox.shrink();
    
    return Container(
      color: Colors.black.withOpacity(0.7),
      child: Center(
        child: NavigatePremiumLoader(
          message: message ?? 'Loading...',
        ),
      ),
    );
  }
}

/// Inline loader (for small spaces)
class NavigateInlineLoader extends StatelessWidget {
  final double size;
  final Color? color;

  const NavigateInlineLoader({
    Key? key,
    this.size = 24.0,
    this.color,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    final effectiveColor = color ?? Theme.of(context).primaryColor;
    
    return SizedBox(
      width: size,
      height: size,
      child: CircularProgressIndicator(
        strokeWidth: 2.5,
        valueColor: AlwaysStoppedAnimation<Color>(effectiveColor),
      ),
    );
  }
}

/// Usage Examples:

// Example 1: Full-screen loader
/*
if (isLoading) {
  return Scaffold(
    body: NavigateLoaderOverlay(
      message: 'Loading your ride...',
      isLoading: true,
    ),
  );
}
*/

// Example 2: Center loader in a widget
/*
Center(
  child: NavigatePremiumLoader(
    message: 'Finding nearby drivers...',
    size: 100,
  ),
)
*/

// Example 3: Inline loader in button
/*
ElevatedButton(
  onPressed: isLoading ? null : onSubmit,
  child: isLoading
      ? NavigateInlineLoader(size: 16, color: Colors.white)
      : Text('Submit'),
)
*/

// Example 4: In list item
/*
ListTile(
  title: Text('Loading data'),
  trailing: NavigateInlineLoader(size: 20),
)
*/
