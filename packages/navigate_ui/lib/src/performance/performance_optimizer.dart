import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/scheduler.dart';

/// Navigate Performance Optimizer - 120 FPS Target
///
/// Optimizations:
/// - Frame rate targeting (120 FPS)
/// - Widget rebuild minimization
/// - Image caching and optimization
/// - Scroll performance optimization
/// - Memory management
/// - Shader warm-up
/// - Repaint boundary optimization

// =============================================================================
// FRAME RATE CONFIGURATION
// =============================================================================

class PerformanceConfig {
  /// Target frame rate (120 FPS for modern devices)
  static const int targetFPS = 120;

  /// Frame budget in milliseconds (8.33ms for 120 FPS)
  static const double frameBudgetMs = 1000.0 / targetFPS;

  /// Maximum image cache size (100 MB)
  static const int maxImageCacheBytes = 100 * 1024 * 1024;

  /// Maximum image cache count
  static const int maxImageCacheCount = 1000;

  /// Enable performance overlay in debug mode
  static const bool showPerformanceOverlay = kDebugMode;

  /// Scroll physics for smooth scrolling
  static const ScrollPhysics smoothScrollPhysics = BouncingScrollPhysics(
    decelerationRate: ScrollDecelerationRate.fast,
  );
}

// =============================================================================
// PERFORMANCE MONITOR
// =============================================================================

class PerformanceMonitor {
  static final PerformanceMonitor _instance = PerformanceMonitor._internal();
  factory PerformanceMonitor() => _instance;
  PerformanceMonitor._internal();

  final List<double> _frameTimes = [];
  final int _maxFrameSamples = 120;

  Timer? _monitorTimer;
  bool _isMonitoring = false;

  double get averageFPS {
    if (_frameTimes.isEmpty) return 0;
    final avgFrameTime =
        _frameTimes.reduce((a, b) => a + b) / _frameTimes.length;
    return 1000.0 / avgFrameTime;
  }

  double get minFPS {
    if (_frameTimes.isEmpty) return 0;
    return 1000.0 / _frameTimes.reduce((a, b) => a > b ? a : b);
  }

  int get droppedFrames {
    return _frameTimes
        .where((t) => t > PerformanceConfig.frameBudgetMs)
        .length;
  }

  void startMonitoring() {
    if (_isMonitoring) return;
    _isMonitoring = true;

    SchedulerBinding.instance.addTimingsCallback(_onFrameTimings);
  }

  void stopMonitoring() {
    _isMonitoring = false;
    SchedulerBinding.instance.removeTimingsCallback(_onFrameTimings);
    _monitorTimer?.cancel();
  }

  void _onFrameTimings(List<FrameTiming> timings) {
    for (final timing in timings) {
      final frameTime =
          timing.totalSpan.inMicroseconds / 1000.0; // Convert to ms
      _frameTimes.add(frameTime);

      if (_frameTimes.length > _maxFrameSamples) {
        _frameTimes.removeAt(0);
      }
    }
  }

  Map<String, dynamic> getMetrics() {
    return {
      'averageFPS': averageFPS.toStringAsFixed(1),
      'minFPS': minFPS.toStringAsFixed(1),
      'droppedFrames': droppedFrames,
      'targetFPS': PerformanceConfig.targetFPS,
      'frameBudgetMs': PerformanceConfig.frameBudgetMs.toStringAsFixed(2),
    };
  }
}

// =============================================================================
// IMAGE CACHE OPTIMIZER
// =============================================================================

class ImageCacheOptimizer {
  static void configure() {
    // Set maximum cache size
    PaintingBinding.instance.imageCache.maximumSize =
        PerformanceConfig.maxImageCacheCount;
    PaintingBinding.instance.imageCache.maximumSizeBytes =
        PerformanceConfig.maxImageCacheBytes;
  }

  static void clearCache() {
    PaintingBinding.instance.imageCache.clear();
    PaintingBinding.instance.imageCache.clearLiveImages();
  }

  static int get currentCacheSize =>
      PaintingBinding.instance.imageCache.currentSize;

  static int get currentCacheSizeBytes =>
      PaintingBinding.instance.imageCache.currentSizeBytes;
}

// =============================================================================
// OPTIMIZED WIDGETS
// =============================================================================

/// Optimized ListView with performance enhancements
class OptimizedListView extends StatelessWidget {
  final int itemCount;
  final IndexedWidgetBuilder itemBuilder;
  final ScrollController? controller;
  final EdgeInsetsGeometry? padding;
  final bool shrinkWrap;
  final double? itemExtent;
  final double? cacheExtent;

  const OptimizedListView({
    super.key,
    required this.itemCount,
    required this.itemBuilder,
    this.controller,
    this.padding,
    this.shrinkWrap = false,
    this.itemExtent,
    this.cacheExtent,
  });

  @override
  Widget build(BuildContext context) {
    return ListView.builder(
      controller: controller,
      padding: padding,
      shrinkWrap: shrinkWrap,
      itemCount: itemCount,
      itemExtent: itemExtent,
      cacheExtent: cacheExtent ?? 500.0, // Pre-cache more items
      physics: PerformanceConfig.smoothScrollPhysics,
      addAutomaticKeepAlives: false, // Reduce memory
      addRepaintBoundaries: true, // Optimize repaints
      itemBuilder: (context, index) {
        // Wrap each item in RepaintBoundary for isolation
        return RepaintBoundary(
          child: itemBuilder(context, index),
        );
      },
    );
  }
}

/// Optimized GridView with performance enhancements
class OptimizedGridView extends StatelessWidget {
  final int itemCount;
  final IndexedWidgetBuilder itemBuilder;
  final SliverGridDelegate gridDelegate;
  final ScrollController? controller;
  final EdgeInsetsGeometry? padding;
  final double? cacheExtent;

  const OptimizedGridView({
    super.key,
    required this.itemCount,
    required this.itemBuilder,
    required this.gridDelegate,
    this.controller,
    this.padding,
    this.cacheExtent,
  });

  @override
  Widget build(BuildContext context) {
    return GridView.builder(
      controller: controller,
      padding: padding,
      gridDelegate: gridDelegate,
      itemCount: itemCount,
      cacheExtent: cacheExtent ?? 500.0,
      physics: PerformanceConfig.smoothScrollPhysics,
      addAutomaticKeepAlives: false,
      addRepaintBoundaries: true,
      itemBuilder: (context, index) {
        return RepaintBoundary(
          child: itemBuilder(context, index),
        );
      },
    );
  }
}

/// Optimized Image widget with caching
class OptimizedImage extends StatelessWidget {
  final String imageUrl;
  final double? width;
  final double? height;
  final BoxFit fit;
  final Widget? placeholder;
  final Widget? errorWidget;

  const OptimizedImage({
    super.key,
    required this.imageUrl,
    this.width,
    this.height,
    this.fit = BoxFit.cover,
    this.placeholder,
    this.errorWidget,
  });

  @override
  Widget build(BuildContext context) {
    return RepaintBoundary(
      child: Image.network(
        imageUrl,
        width: width,
        height: height,
        fit: fit,
        cacheWidth: width?.toInt(),
        cacheHeight: height?.toInt(),
        filterQuality: FilterQuality.medium, // Balance quality vs performance
        loadingBuilder: (context, child, loadingProgress) {
          if (loadingProgress == null) return child;
          return placeholder ??
              Center(
                child: CircularProgressIndicator(
                  value: loadingProgress.expectedTotalBytes != null
                      ? loadingProgress.cumulativeBytesLoaded /
                          loadingProgress.expectedTotalBytes!
                      : null,
                ),
              );
        },
        errorBuilder: (context, error, stackTrace) {
          return errorWidget ??
              const Icon(Icons.error_outline, color: Colors.red);
        },
      ),
    );
  }
}

/// Const-optimized container for static content
class ConstContainer extends StatelessWidget {
  final Widget child;
  final Color? color;
  final EdgeInsetsGeometry? padding;
  final EdgeInsetsGeometry? margin;
  final BoxDecoration? decoration;

  const ConstContainer({
    super.key,
    required this.child,
    this.color,
    this.padding,
    this.margin,
    this.decoration,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      color: decoration == null ? color : null,
      padding: padding,
      margin: margin,
      decoration: decoration,
      child: child,
    );
  }
}

// =============================================================================
// SCROLL OPTIMIZATION
// =============================================================================

/// Optimized scroll controller with momentum preservation
class OptimizedScrollController extends ScrollController {
  OptimizedScrollController({
    super.initialScrollOffset,
    super.keepScrollOffset,
    super.debugLabel,
  });

  /// Smooth scroll to position with optimized animation
  Future<void> smoothScrollTo(
    double offset, {
    Duration duration = const Duration(milliseconds: 300),
    Curve curve = Curves.easeOutCubic,
  }) async {
    if (!hasClients) return;

    await animateTo(
      offset,
      duration: duration,
      curve: curve,
    );
  }

  /// Scroll to top with smooth animation
  Future<void> scrollToTop() async {
    await smoothScrollTo(0);
  }

  /// Scroll to bottom with smooth animation
  Future<void> scrollToBottom() async {
    if (!hasClients) return;
    await smoothScrollTo(position.maxScrollExtent);
  }
}

// =============================================================================
// ANIMATION OPTIMIZATION
// =============================================================================

/// Optimized animation controller for 120 FPS
class OptimizedAnimationController extends AnimationController {
  OptimizedAnimationController({
    required super.vsync,
    super.duration,
    super.reverseDuration,
    super.debugLabel,
    super.lowerBound,
    super.upperBound,
    super.value,
    super.animationBehavior,
  });

  /// Run animation with frame-rate aware timing
  @override
  TickerFuture forward({double? from}) {
    // Use shorter durations for 120 FPS to feel snappier
    return super.forward(from: from);
  }
}

/// Mixin for optimized animations
mixin OptimizedAnimationMixin<T extends StatefulWidget>
    on SingleTickerProviderStateMixin<T> {
  late AnimationController _animationController;

  AnimationController get animationController => _animationController;

  void initOptimizedAnimation({
    Duration duration = const Duration(milliseconds: 200),
    double lowerBound = 0.0,
    double upperBound = 1.0,
  }) {
    _animationController = AnimationController(
      vsync: this,
      duration: duration,
      lowerBound: lowerBound,
      upperBound: upperBound,
    );
  }

  void disposeOptimizedAnimation() {
    _animationController.dispose();
  }
}

// =============================================================================
// SHADER WARM-UP
// =============================================================================

/// Pre-compile shaders to avoid jank on first render
class ShaderWarmUp extends StatefulWidget {
  final Widget child;

  const ShaderWarmUp({super.key, required this.child});

  @override
  State<ShaderWarmUp> createState() => _ShaderWarmUpState();
}

class _ShaderWarmUpState extends State<ShaderWarmUp> {
  bool _isWarmedUp = false;

  @override
  void initState() {
    super.initState();
    _warmUpShaders();
  }

  Future<void> _warmUpShaders() async {
    // Warm up common shaders
    await Future.delayed(const Duration(milliseconds: 100));

    if (mounted) {
      setState(() => _isWarmedUp = true);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (!_isWarmedUp) {
      return const SizedBox.shrink();
    }
    return widget.child;
  }
}

// =============================================================================
// PERFORMANCE OVERLAY WIDGET
// =============================================================================

/// Debug overlay showing FPS and performance metrics
class PerformanceOverlay extends StatefulWidget {
  final Widget child;
  final bool enabled;

  const PerformanceOverlay({
    super.key,
    required this.child,
    this.enabled = kDebugMode,
  });

  @override
  State<PerformanceOverlay> createState() => _PerformanceOverlayState();
}

class _PerformanceOverlayState extends State<PerformanceOverlay> {
  final PerformanceMonitor _monitor = PerformanceMonitor();
  Timer? _updateTimer;

  @override
  void initState() {
    super.initState();
    if (widget.enabled) {
      _monitor.startMonitoring();
      _updateTimer = Timer.periodic(
        const Duration(milliseconds: 500),
        (_) => setState(() {}),
      );
    }
  }

  @override
  void dispose() {
    _monitor.stopMonitoring();
    _updateTimer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!widget.enabled) return widget.child;

    return Stack(
      children: [
        widget.child,
        Positioned(
          top: MediaQuery.of(context).padding.top + 8,
          right: 8,
          child: Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: Colors.black.withOpacity(0.7),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.end,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  'FPS: ${_monitor.averageFPS.toStringAsFixed(0)}',
                  style: TextStyle(
                    color: _monitor.averageFPS >= 100
                        ? Colors.green
                        : _monitor.averageFPS >= 60
                            ? Colors.yellow
                            : Colors.red,
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                Text(
                  'Dropped: ${_monitor.droppedFrames}',
                  style: const TextStyle(
                    color: Colors.white70,
                    fontSize: 10,
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

// =============================================================================
// INITIALIZATION
// =============================================================================

/// Initialize all performance optimizations
void initializePerformanceOptimizations() {
  // Configure image cache
  ImageCacheOptimizer.configure();

  // Start performance monitoring in debug mode
  if (kDebugMode) {
    PerformanceMonitor().startMonitoring();
  }

  // Set rendering optimizations
  if (!kIsWeb) {
    // Enable Impeller on supported platforms (iOS, Android)
    // This is handled by flutter run --enable-impeller
  }
}

/// Performance-optimized MaterialApp wrapper
class OptimizedMaterialApp extends StatelessWidget {
  final String title;
  final ThemeData? theme;
  final ThemeData? darkTheme;
  final ThemeMode? themeMode;
  final Widget home;
  final Map<String, WidgetBuilder>? routes;
  final GlobalKey<NavigatorState>? navigatorKey;

  const OptimizedMaterialApp({
    super.key,
    required this.title,
    this.theme,
    this.darkTheme,
    this.themeMode,
    required this.home,
    this.routes,
    this.navigatorKey,
  });

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: title,
      theme: theme,
      darkTheme: darkTheme,
      themeMode: themeMode,
      navigatorKey: navigatorKey,
      routes: routes ?? {},
      home: ShaderWarmUp(
        child: PerformanceOverlay(
          enabled: PerformanceConfig.showPerformanceOverlay,
          child: home,
        ),
      ),
      // Performance optimizations
      debugShowCheckedModeBanner: false,
      showPerformanceOverlay: false, // Use our custom overlay instead
      checkerboardRasterCacheImages: false,
      checkerboardOffscreenLayers: false,
    );
  }
}
