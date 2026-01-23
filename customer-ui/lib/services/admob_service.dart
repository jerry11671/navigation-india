import 'package:flutter/foundation.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';
import 'dart:io';

/// AdMob Service for Navigate Customer App
/// Handles all ad loading, showing, and reward callbacks
class AdMobService {
  static final AdMobService _instance = AdMobService._internal();
  factory AdMobService() => _instance;
  AdMobService._internal();

  // iOS Ad Unit IDs
  static const String _iosAppId = 'ca-app-pub-1815914103006405~6497651542';
  static const String _iosRewardedId = 'ca-app-pub-1815914103006405/8719833667';
  static const String _iosInterstitialId = 'ca-app-pub-1815914103006405/1943011634';
  static const String _iosNativeId = 'ca-app-pub-1815914103006405/7003766622';
  static const String _iosBannerId = 'ca-app-pub-1815914103006405/2465416509';

  // Android Ad Unit IDs
  static const String _androidAppId = 'ca-app-pub-1815914103006405~7583502500';
  static const String _androidRewardedId = 'ca-app-pub-1815914103006405/3299986022';
  static const String _androidInterstitialId = 'ca-app-pub-1815914103006405/1962853620';
  static const String _androidNativeId = 'ca-app-pub-1815914103006405/3994459904';
  static const String _androidBannerId = 'ca-app-pub-1815914103006405/8360741016';

  // Current platform ad unit IDs
  String get rewardedAdUnitId => Platform.isIOS ? _iosRewardedId : _androidRewardedId;
  String get interstitialAdUnitId => Platform.isIOS ? _iosInterstitialId : _androidInterstitialId;
  String get nativeAdUnitId => Platform.isIOS ? _iosNativeId : _androidNativeId;
  String get bannerAdUnitId => Platform.isIOS ? _iosBannerId : _androidBannerId;

  bool _isInitialized = false;
  RewardedAd? _rewardedAd;
  InterstitialAd? _interstitialAd;

  /// Initialize AdMob SDK
  Future<void> initialize() async {
    if (_isInitialized) return;

    try {
      await MobileAds.instance.initialize();
      _isInitialized = true;
      debugPrint('✅ AdMob initialized successfully');

      // Pre-load rewarded ad
      _loadRewardedAd();
    } catch (e) {
      debugPrint('❌ AdMob initialization failed: $e');
    }
  }

  /// Load Rewarded Ad (for ride credits)
  void _loadRewardedAd() {
    RewardedAd.load(
      adUnitId: rewardedAdUnitId,
      request: const AdRequest(),
      rewardedAdLoadCallback: RewardedAdLoadCallback(
        onAdLoaded: (ad) {
          _rewardedAd = ad;
          debugPrint('✅ Rewarded ad loaded');
        },
        onAdFailedToLoad: (error) {
          debugPrint('❌ Rewarded ad failed to load: $error');
          _rewardedAd = null;
        },
      ),
    );
  }

  /// Show Rewarded Ad with callback
  Future<bool> showRewardedAd({
    required Function(int amount) onUserEarnedReward,
  }) async {
    if (_rewardedAd == null) {
      debugPrint('⚠️ Rewarded ad not ready');
      _loadRewardedAd(); // Try to load for next time
      return false;
    }

    bool earnedReward = false;

    _rewardedAd!.fullScreenContentCallback = FullScreenContentCallback(
      onAdDismissedFullScreenContent: (ad) {
        ad.dispose();
        _rewardedAd = null;
        _loadRewardedAd(); // Load next ad
      },
      onAdFailedToShowFullScreenContent: (ad, error) {
        debugPrint('❌ Rewarded ad failed to show: $error');
        ad.dispose();
        _rewardedAd = null;
        _loadRewardedAd();
      },
    );

    await _rewardedAd!.show(
      onUserEarnedReward: (ad, reward) {
        earnedReward = true;
        onUserEarnedReward(reward.amount.toInt());
        debugPrint('✅ User earned reward: ${reward.amount} ${reward.type}');
      },
    );

    return earnedReward;
  }

  /// Load Interstitial Ad
  Future<void> loadInterstitialAd() async {
    await InterstitialAd.load(
      adUnitId: interstitialAdUnitId,
      request: const AdRequest(),
      adLoadCallback: InterstitialAdLoadCallback(
        onAdLoaded: (ad) {
          _interstitialAd = ad;
          debugPrint('✅ Interstitial ad loaded');
        },
        onAdFailedToLoad: (error) {
          debugPrint('❌ Interstitial ad failed to load: $error');
          _interstitialAd = null;
        },
      ),
    );
  }

  /// Show Interstitial Ad (after ride completion)
  Future<void> showInterstitialAd() async {
    if (_interstitialAd == null) {
      debugPrint('⚠️ Interstitial ad not ready');
      await loadInterstitialAd();
      return;
    }

    _interstitialAd!.fullScreenContentCallback = FullScreenContentCallback(
      onAdDismissedFullScreenContent: (ad) {
        ad.dispose();
        _interstitialAd = null;
        loadInterstitialAd(); // Load next ad
      },
      onAdFailedToShowFullScreenContent: (ad, error) {
        debugPrint('❌ Interstitial ad failed to show: $error');
        ad.dispose();
        _interstitialAd = null;
        loadInterstitialAd();
      },
    );

    await _interstitialAd!.show();
  }

  /// Create Banner Ad Widget
  BannerAd createBannerAd({
    required Function(Ad ad) onAdLoaded,
    required Function(Ad ad, LoadAdError error) onAdFailedToLoad,
  }) {
    return BannerAd(
      adUnitId: bannerAdUnitId,
      size: AdSize.banner,
      request: const AdRequest(),
      listener: BannerAdListener(
        onAdLoaded: onAdLoaded,
        onAdFailedToLoad: onAdFailedToLoad,
      ),
    );
  }

  /// Dispose ads
  void dispose() {
    _rewardedAd?.dispose();
    _interstitialAd?.dispose();
  }
}
