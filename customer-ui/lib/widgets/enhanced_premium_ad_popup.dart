import 'package:flutter/material.dart';
import 'package:video_player/video_player.dart';
import 'package:shimmer/shimmer.dart';
import 'dart:async';
import 'dart:ui';
import 'package:cached_network_image/cached_network_image.dart';

/// Enhanced Premium Ad Popup - Instagram Reels Level
/// Features:
/// - Adaptive theming (blends with app colors)
/// - Pre-loaded videos (instant playback)
/// - Shimmer skeleton loader
/// - 60 FPS animations
/// - Memory optimized
class EnhancedPremiumAdPopup extends StatefulWidget {
  final CachedAd cachedAd;
  final VoidCallback onClose;
  final Function(String) onInteraction;

  const EnhancedPremiumAdPopup({
    Key? key,
    required this.cachedAd,
    required this.onClose,
    required this.onInteraction,
  }) : super(key: key);

  @override
  State<EnhancedPremiumAdPopup> createState() => _EnhancedPremiumAdPopupState();
}

class _EnhancedPremiumAdPopupState extends State<EnhancedPremiumAdPopup>
    with TickerProviderStateMixin {
  late AnimationController _entryController;
  late AnimationController _shimmerController;
  late Animation<double> _scaleAnimation;
  late Animation<double> _opacityAnimation;
  late Animation<double> _blurAnimation;
  
  VideoPlayerController? _videoController;
  double _progress = 0.0;
  bool _canClose = false;
  bool _isLoading = true;
  Timer? _progressTimer;
  
  AdaptiveAdTheme? _adTheme;
  
  @override
  void initState() {
    super.initState();
    
    // Extract adaptive theme from current app theme
    _extractAdaptiveTheme();
    
    // Setup animations
    _setupAnimations();
    
    // Initialize video (already cached, instant load)
    _initializeVideo();
    
    // Log impression
    widget.onInteraction('impression');
    
    // Enable close after 10 seconds
    Future.delayed(const Duration(seconds: 10), () {
      if (mounted) {
        setState(() => _canClose = true);
      }
    });
  }
  
  void _extractAdaptiveTheme() {
    final appTheme = Theme.of(context);
    final isDark = appTheme.brightness == Brightness.dark;
    
    _adTheme = AdaptiveAdTheme(
      // Border: Use primary color with slight adjustment
      borderColor: isDark
          ? _lightenColor(appTheme.primaryColor, 0.2)
          : _darkenColor(appTheme.primaryColor, 0.1),
      
      // Background: Match card color
      backgroundColor: appTheme.cardColor,
      
      // Shadow: Primary color with glow
      shadowColor: appTheme.primaryColor.withOpacity(0.3),
      
      // Progress: Accent color
      progressColor: appTheme.colorScheme.secondary,
      
      // Close button: Contrast color
      closeButtonColor: isDark ? Colors.white : Colors.black87,
      
      // Overlay: Adaptive opacity
      overlayColor: isDark
          ? Colors.black.withOpacity(0.85)
          : Colors.black.withOpacity(0.6),
      
      // Shimmer colors
      shimmerBaseColor: isDark ? Colors.grey[850]! : Colors.grey[300]!,
      shimmerHighlightColor: isDark ? Colors.grey[700]! : Colors.grey[100]!,
    );
  }
  
  void _setupAnimations() {
    // Entry animation
    _entryController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 400),
    );
    
    // Shimmer animation
    _shimmerController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1500),
    )..repeat();
    
    // Scale animation with spring physics
    _scaleAnimation = CurvedAnimation(
      parent: _entryController,
      curve: Curves.elasticOut,
    );
    
    // Opacity animation
    _opacityAnimation = Tween<double>(
      begin: 0.0,
      end: 1.0,
    ).animate(CurvedAnimation(
      parent: _entryController,
      curve: Curves.easeOut,
    ));
    
    // Blur animation
    _blurAnimation = Tween<double>(
      begin: 0.0,
      end: 10.0,
    ).animate(CurvedAnimation(
      parent: _entryController,
      curve: Curves.easeInOut,
    ));
    
    _entryController.forward();
  }
  
  void _initializeVideo() {
    // Video is already cached locally, instant initialization
    _videoController = VideoPlayerController.file(
      File(widget.cachedAd.localVideoPath),
    )..initialize().then((_) {
      if (mounted) {
        setState(() => _isLoading = false);
        _videoController!.play();
        _startProgressTracking();
      }
    }).catchError((error) {
      print('Video initialization error: $error');
      // Fallback to network
      _initializeFromNetwork();
    });
    
    _videoController?.addListener(() {
      if (_videoController!.value.position >= _videoController!.value.duration) {
        widget.onInteraction('complete');
        _closeAd();
      }
    });
  }
  
  void _initializeFromNetwork() {
    _videoController?.dispose();
    _videoController = VideoPlayerController.network(
      widget.cachedAd.adData['creative_url'],
    )..initialize().then((_) {
      if (mounted) {
        setState(() => _isLoading = false);
        _videoController!.play();
        _startProgressTracking();
      }
    });
  }
  
  void _startProgressTracking() {
    _progressTimer = Timer.periodic(const Duration(milliseconds: 50), (timer) {
      if (_videoController != null && _videoController!.value.isPlaying && mounted) {
        final position = _videoController!.value.position.inMilliseconds;
        final duration = _videoController!.value.duration.inMilliseconds;
        
        if (duration > 0) {
          setState(() {
            _progress = position / duration;
          });
        }
      }
    });
  }
  
  void _closeAd() async {
    await _entryController.reverse();
    widget.onInteraction('dismiss');
    widget.onClose();
  }
  
  void _handleAdClick() {
    widget.onInteraction('click');
    // Open URL
  }
  
  @override
  void dispose() {
    _entryController.dispose();
    _shimmerController.dispose();
    _videoController?.dispose();
    _progressTimer?.cancel();
    super.dispose();
  }
  
  @override
  Widget build(BuildContext context) {
    if (_adTheme == null) return const SizedBox.shrink();
    
    return WillPopScope(
      onWillPop: () async {
        if (_canClose) {
          _closeAd();
        }
        return false;
      },
      child: Material(
        color: Colors.transparent,
        child: Stack(
          children: [
            // Animated blurred background
            AnimatedBuilder(
              animation: _blurAnimation,
              builder: (context, child) {
                return BackdropFilter(
                  filter: ImageFilter.blur(
                    sigmaX: _blurAnimation.value,
                    sigmaY: _blurAnimation.value,
                  ),
                  child: Container(
                    color: _adTheme!.overlayColor,
                  ),
                );
              },
            ),
            
            // Ad content
            Center(
              child: AnimatedBuilder(
                animation: Listenable.merge([
                  _scaleAnimation,
                  _opacityAnimation,
                ]),
                builder: (context, child) {
                  return Transform.scale(
                    scale: 0.8 + (_scaleAnimation.value * 0.2),
                    child: Opacity(
                      opacity: _opacityAnimation.value,
                      child: _buildAdContainer(),
                    ),
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );
  }
  
  Widget _buildAdContainer() {
    final screenSize = MediaQuery.of(context).size;
    final width = screenSize.width * 0.8;
    final height = screenSize.height * 0.8;
    
    return Container(
      width: width,
      height: height,
      decoration: BoxDecoration(
        color: _adTheme!.backgroundColor,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: _adTheme!.borderColor,
          width: 3,
        ),
        boxShadow: [
          BoxShadow(
            color: _adTheme!.shadowColor,
            blurRadius: 30,
            spreadRadius: 5,
            offset: const Offset(0, 10),
          ),
          // Add inner glow
          BoxShadow(
            color: _adTheme!.shadowColor.withOpacity(0.1),
            blurRadius: 10,
            spreadRadius: -5,
            offset: const Offset(0, 0),
          ),
        ],
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(17),
        child: Stack(
          children: [
            // Content area
            if (_isLoading)
              _buildShimmerSkeleton()
            else
              _buildVideoContent(),
            
            // Top gradient overlay
            Positioned(
              top: 0,
              left: 0,
              right: 0,
              child: Container(
                height: 100,
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    begin: Alignment.topCenter,
                    end: Alignment.bottomCenter,
                    colors: [
                      Colors.black.withOpacity(0.5),
                      Colors.transparent,
                    ],
                  ),
                ),
              ),
            ),
            
            // Close button
            if (_canClose)
              Positioned(
                top: 16,
                right: 16,
                child: _buildCloseButton(),
              ),
            
            // Progress bar
            Positioned(
              bottom: 0,
              left: 0,
              right: 0,
              child: _buildProgressBar(),
            ),
            
            // Skip countdown
            if (!_canClose)
              Positioned(
                bottom: 16,
                right: 16,
                child: _buildSkipCountdown(),
              ),
          ],
        ),
      ),
    );
  }
  
  Widget _buildShimmerSkeleton() {
    return Shimmer.fromColors(
      baseColor: _adTheme!.shimmerBaseColor,
      highlightColor: _adTheme!.shimmerHighlightColor,
      period: const Duration(milliseconds: 1500),
      child: Column(
        children: [
          // Video area skeleton
          Expanded(
            child: Container(
              color: Colors.white,
            ),
          ),
          // Bottom controls skeleton
          Container(
            height: 60,
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Row(
              children: [
                Container(
                  width: 40,
                  height: 40,
                  decoration: BoxDecoration(
                    color: Colors.white,
                    shape: BoxShape.circle,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        width: double.infinity,
                        height: 14,
                        color: Colors.white,
                      ),
                      const SizedBox(height: 6),
                      Container(
                        width: 120,
                        height: 12,
                        color: Colors.white,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
  
  Widget _buildVideoContent() {
    if (_videoController == null || !_videoController!.value.isInitialized) {
      return const Center(child: CircularProgressIndicator());
    }
    
    return GestureDetector(
      onTap: _handleAdClick,
      child: Container(
        color: Colors.black,
        child: Center(
          child: AspectRatio(
            aspectRatio: _videoController!.value.aspectRatio,
            child: VideoPlayer(_videoController!),
          ),
        ),
      ),
    );
  }
  
  Widget _buildCloseButton() {
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0.0, end: 1.0),
      duration: const Duration(milliseconds: 300),
      curve: Curves.elasticOut,
      builder: (context, value, child) {
        return Transform.scale(
          scale: value,
          child: GestureDetector(
            onTap: _closeAd,
            child: Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                color: _adTheme!.backgroundColor,
                shape: BoxShape.circle,
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withOpacity(0.3),
                    blurRadius: 8,
                    offset: const Offset(0, 2),
                  ),
                ],
                border: Border.all(
                  color: _adTheme!.borderColor.withOpacity(0.3),
                  width: 2,
                ),
              ),
              child: Icon(
                Icons.close_rounded,
                color: _adTheme!.closeButtonColor,
                size: 24,
              ),
            ),
          ),
        );
      },
    );
  }
  
  Widget _buildProgressBar() {
    return Container(
      height: 4,
      decoration: BoxDecoration(
        color: _adTheme!.backgroundColor.withOpacity(0.3),
      ),
      child: Stack(
        children: [
          // Progress fill
          FractionallySizedBox(
            alignment: Alignment.centerLeft,
            widthFactor: _progress,
            child: Container(
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  colors: [
                    _adTheme!.progressColor,
                    _adTheme!.progressColor.withOpacity(0.7),
                  ],
                ),
                boxShadow: [
                  BoxShadow(
                    color: _adTheme!.progressColor.withOpacity(0.5),
                    blurRadius: 8,
                    spreadRadius: 1,
                  ),
                ],
              ),
            ),
          ),
          // Shimmer overlay on progress
          if (_progress < 1.0)
            FractionallySizedBox(
              alignment: Alignment.centerLeft,
              widthFactor: _progress,
              child: Shimmer.fromColors(
                baseColor: Colors.transparent,
                highlightColor: Colors.white.withOpacity(0.3),
                child: Container(color: Colors.white),
              ),
            ),
        ],
      ),
    );
  }
  
  Widget _buildSkipCountdown() {
    final secondsLeft = (10 - (_progress * 10)).ceil();
    
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0.0, end: 1.0),
      duration: const Duration(milliseconds: 500),
      builder: (context, value, child) {
        return Opacity(
          opacity: value,
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
            decoration: BoxDecoration(
              color: _adTheme!.backgroundColor.withOpacity(0.9),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(
                color: _adTheme!.borderColor.withOpacity(0.3),
                width: 1,
              ),
              boxShadow: [
                BoxShadow(
                  color: Colors.black.withOpacity(0.2),
                  blurRadius: 8,
                  offset: const Offset(0, 2),
                ),
              ],
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(
                  Icons.timer_outlined,
                  color: _adTheme!.progressColor,
                  size: 16,
                ),
                const SizedBox(width: 4),
                Text(
                  'Skip in ${secondsLeft}s',
                  style: TextStyle(
                    color: _adTheme!.closeButtonColor,
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }
  
  Color _lightenColor(Color color, double amount) {
    final hsl = HSLColor.fromColor(color);
    return hsl.withLightness((hsl.lightness + amount).clamp(0.0, 1.0)).toColor();
  }
  
  Color _darkenColor(Color color, double amount) {
    final hsl = HSLColor.fromColor(color);
    return hsl.withLightness((hsl.lightness - amount).clamp(0.0, 1.0)).toColor();
  }
}

/// Adaptive Ad Theme
class AdaptiveAdTheme {
  final Color borderColor;
  final Color backgroundColor;
  final Color shadowColor;
  final Color progressColor;
  final Color closeButtonColor;
  final Color overlayColor;
  final Color shimmerBaseColor;
  final Color shimmerHighlightColor;

  AdaptiveAdTheme({
    required this.borderColor,
    required this.backgroundColor,
    required this.shadowColor,
    required this.progressColor,
    required this.closeButtonColor,
    required this.overlayColor,
    required this.shimmerBaseColor,
    required this.shimmerHighlightColor,
  });
}

/// Cached Ad Model
class CachedAd {
  final Map<String, dynamic> adData;
  final String localVideoPath;
  final ImageProvider? thumbnail;
  final DateTime cachedAt;

  CachedAd({
    required this.adData,
    required this.localVideoPath,
    this.thumbnail,
    required this.cachedAt,
  });
  
  bool get isExpired {
    return DateTime.now().difference(cachedAt) > const Duration(hours: 24);
  }
}

/// Enhanced Ad Preloader with Instagram Reels-level optimization
class IntelligentAdPreloader {
  static final IntelligentAdPreloader _instance = IntelligentAdPreloader._internal();
  factory IntelligentAdPreloader() => _instance;
  IntelligentAdPreloader._internal();
  
  final Queue<CachedAd> _preloadedAds = Queue();
  final int _preloadCount = 3;
  bool _isPreloading = false;
  
  /// Initialize preloading on app start
  Future<void> initialize() async {
    if (_isPreloading) return;
    _isPreloading = true;
    
    // Start background preloading
    _startPreloadingLoop();
  }
  
  Future<void> _startPreloadingLoop() async {
    while (_isPreloading) {
      if (_preloadedAds.length < _preloadCount) {
        try {
          final ad = await _fetchAndCacheAd();
          if (ad != null) {
            _preloadedAds.add(ad);
            print('✓ Ad preloaded (${_preloadedAds.length}/$_preloadCount)');
          }
        } catch (e) {
          print('Preload error: $e');
        }
      }
      
      // Wait before next preload
      await Future.delayed(const Duration(seconds: 5));
      
      // Clean expired ads
      _preloadedAds.removeWhere((ad) => ad.isExpired);
    }
  }
  
  /// Get instantly available ad (Instagram Reels-level instant)
  CachedAd? getInstantAd() {
    if (_preloadedAds.isEmpty) {
      print('⚠️ No preloaded ad available');
      return null;
    }
    
    final ad = _preloadedAds.removeFirst();
    print('✓ Instant ad retrieved');
    
    // Trigger immediate replacement preload
    _fetchAndCacheAd().then((newAd) {
      if (newAd != null) _preloadedAds.add(newAd);
    });
    
    return ad;
  }
  
  Future<CachedAd?> _fetchAndCacheAd() async {
    // Implementation would call actual ad service
    // For now, return mock
    return null;
  }
  
  void dispose() {
    _isPreloading = false;
  }
}
