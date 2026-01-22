import 'dart:async';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Voice options for audio lessons
enum VoiceType {
  male30('male_30', 'Arjun', 30, 'male'),
  female25('female_25', 'Priya', 25, 'female');

  final String id;
  final String name;
  final int age;
  final String gender;

  const VoiceType(this.id, this.name, this.age, this.gender);
}

/// Audio playback state
enum AudioPlaybackState {
  idle,
  loading,
  playing,
  paused,
  completed,
  error,
}

/// Represents an audio lesson segment
class AudioSegment {
  final String id;
  final int moduleId;
  final int lessonId;
  final String title;
  final Map<String, String> titleLocalized;
  final Duration duration;
  final String audioUrlMale;
  final String audioUrlFemale;

  const AudioSegment({
    required this.id,
    required this.moduleId,
    required this.lessonId,
    required this.title,
    required this.titleLocalized,
    required this.duration,
    required this.audioUrlMale,
    required this.audioUrlFemale,
  });

  String getAudioUrl(VoiceType voice) {
    return voice.gender == 'male' ? audioUrlMale : audioUrlFemale;
  }
}

/// Audio player state
class AudioLessonState {
  final AudioPlaybackState playbackState;
  final AudioSegment? currentSegment;
  final VoiceType selectedVoice;
  final String selectedLanguage;
  final Duration currentPosition;
  final Duration totalDuration;
  final double playbackSpeed;
  final bool isBackgroundMode;
  final int? currentModuleId;
  final int? currentLessonId;
  final List<AudioSegment> playlist;
  final int playlistIndex;

  const AudioLessonState({
    this.playbackState = AudioPlaybackState.idle,
    this.currentSegment,
    this.selectedVoice = VoiceType.male30,
    this.selectedLanguage = 'en',
    this.currentPosition = Duration.zero,
    this.totalDuration = Duration.zero,
    this.playbackSpeed = 1.0,
    this.isBackgroundMode = false,
    this.currentModuleId,
    this.currentLessonId,
    this.playlist = const [],
    this.playlistIndex = 0,
  });

  AudioLessonState copyWith({
    AudioPlaybackState? playbackState,
    AudioSegment? currentSegment,
    VoiceType? selectedVoice,
    String? selectedLanguage,
    Duration? currentPosition,
    Duration? totalDuration,
    double? playbackSpeed,
    bool? isBackgroundMode,
    int? currentModuleId,
    int? currentLessonId,
    List<AudioSegment>? playlist,
    int? playlistIndex,
  }) {
    return AudioLessonState(
      playbackState: playbackState ?? this.playbackState,
      currentSegment: currentSegment ?? this.currentSegment,
      selectedVoice: selectedVoice ?? this.selectedVoice,
      selectedLanguage: selectedLanguage ?? this.selectedLanguage,
      currentPosition: currentPosition ?? this.currentPosition,
      totalDuration: totalDuration ?? this.totalDuration,
      playbackSpeed: playbackSpeed ?? this.playbackSpeed,
      isBackgroundMode: isBackgroundMode ?? this.isBackgroundMode,
      currentModuleId: currentModuleId ?? this.currentModuleId,
      currentLessonId: currentLessonId ?? this.currentLessonId,
      playlist: playlist ?? this.playlist,
      playlistIndex: playlistIndex ?? this.playlistIndex,
    );
  }

  double get progressPercent {
    if (totalDuration.inMilliseconds == 0) return 0;
    return currentPosition.inMilliseconds / totalDuration.inMilliseconds;
  }

  bool get isPlaying => playbackState == AudioPlaybackState.playing;
  bool get isPaused => playbackState == AudioPlaybackState.paused;
  bool get hasNext => playlistIndex < playlist.length - 1;
  bool get hasPrevious => playlistIndex > 0;
}

/// Audio lesson service provider
class AudioLessonNotifier extends StateNotifier<AudioLessonState> {
  final SharedPreferences? _prefs;
  Timer? _positionTimer;
  Timer? _saveProgressTimer;

  static const String _keyVoice = 'audio_voice';
  static const String _keyLanguage = 'audio_language';
  static const String _keySpeed = 'audio_speed';
  static const String _keyLastModule = 'audio_last_module';
  static const String _keyLastLesson = 'audio_last_lesson';
  static const String _keyLastPosition = 'audio_last_position';

  AudioLessonNotifier(SharedPreferences prefs) : _prefs = prefs, super(const AudioLessonState()) {
    _loadSavedPreferences();
  }

  /// Empty constructor for loading state
  AudioLessonNotifier._empty() : _prefs = null, super(const AudioLessonState());

  void _loadSavedPreferences() {
    final prefs = _prefs;
    if (prefs == null) return;
    final voiceId = prefs.getString(_keyVoice) ?? 'male_30';
    final language = prefs.getString(_keyLanguage) ?? 'en';
    final speed = prefs.getDouble(_keySpeed) ?? 1.0;
    final lastModule = prefs.getInt(_keyLastModule);
    final lastLesson = prefs.getInt(_keyLastLesson);
    final lastPosition = prefs.getInt(_keyLastPosition) ?? 0;

    state = state.copyWith(
      selectedVoice: VoiceType.values.firstWhere(
        (v) => v.id == voiceId,
        orElse: () => VoiceType.male30,
      ),
      selectedLanguage: language,
      playbackSpeed: speed,
      currentModuleId: lastModule,
      currentLessonId: lastLesson,
      currentPosition: Duration(milliseconds: lastPosition),
    );
  }

  Future<void> _saveProgress() async {
    final prefs = _prefs;
    if (prefs == null) return;
    await prefs.setString(_keyVoice, state.selectedVoice.id);
    await prefs.setString(_keyLanguage, state.selectedLanguage);
    await prefs.setDouble(_keySpeed, state.playbackSpeed);
    if (state.currentModuleId != null) {
      await prefs.setInt(_keyLastModule, state.currentModuleId!);
    }
    if (state.currentLessonId != null) {
      await prefs.setInt(_keyLastLesson, state.currentLessonId!);
    }
    await prefs.setInt(_keyLastPosition, state.currentPosition.inMilliseconds);
  }

  /// Get current state (public accessor)
  AudioLessonState get currentState => state;

  /// Set voice type (male 30 or female 25)
  void setVoice(VoiceType voice) {
    state = state.copyWith(selectedVoice: voice);
    _saveProgress();
  }

  /// Set language
  void setLanguage(String language) {
    state = state.copyWith(selectedLanguage: language);
    _saveProgress();
  }

  /// Set playback speed
  void setPlaybackSpeed(double speed) {
    state = state.copyWith(playbackSpeed: speed.clamp(0.5, 2.0));
    _saveProgress();
  }

  /// Load a module's audio lessons
  Future<void> loadModule(int moduleId, List<AudioSegment> segments) async {
    state = state.copyWith(
      playlist: segments,
      playlistIndex: 0,
      currentModuleId: moduleId,
      playbackState: AudioPlaybackState.idle,
    );
  }

  /// Play audio lesson
  Future<void> play() async {
    if (state.playlist.isEmpty) return;

    state = state.copyWith(playbackState: AudioPlaybackState.loading);

    // Simulate loading audio (in real implementation, use just_audio or audioplayers)
    await Future.delayed(const Duration(milliseconds: 500));

    final segment = state.playlist[state.playlistIndex];
    state = state.copyWith(
      playbackState: AudioPlaybackState.playing,
      currentSegment: segment,
      currentLessonId: segment.lessonId,
      totalDuration: segment.duration,
    );

    _startPositionTimer();
    _startSaveProgressTimer();
  }

  /// Pause audio
  void pause() {
    if (state.playbackState != AudioPlaybackState.playing) return;

    state = state.copyWith(playbackState: AudioPlaybackState.paused);
    _stopPositionTimer();
    _saveProgress();
  }

  /// Resume audio
  void resume() {
    if (state.playbackState != AudioPlaybackState.paused) return;

    state = state.copyWith(playbackState: AudioPlaybackState.playing);
    _startPositionTimer();
  }

  /// Toggle play/pause
  void togglePlayPause() {
    if (state.isPlaying) {
      pause();
    } else if (state.isPaused) {
      resume();
    } else {
      play();
    }
  }

  /// Stop audio
  void stop() {
    state = state.copyWith(
      playbackState: AudioPlaybackState.idle,
      currentPosition: Duration.zero,
    );
    _stopPositionTimer();
    _stopSaveProgressTimer();
    _saveProgress();
  }

  /// Seek to position
  void seekTo(Duration position) {
    state = state.copyWith(currentPosition: position);
  }

  /// Seek forward by seconds
  void seekForward(int seconds) {
    final newPosition = state.currentPosition + Duration(seconds: seconds);
    if (newPosition < state.totalDuration) {
      state = state.copyWith(currentPosition: newPosition);
    }
  }

  /// Seek backward by seconds
  void seekBackward(int seconds) {
    final newPosition = state.currentPosition - Duration(seconds: seconds);
    state = state.copyWith(
      currentPosition: newPosition.isNegative ? Duration.zero : newPosition,
    );
  }

  /// Play next lesson
  Future<void> playNext() async {
    if (!state.hasNext) return;

    state = state.copyWith(
      playlistIndex: state.playlistIndex + 1,
      currentPosition: Duration.zero,
    );
    await play();
  }

  /// Play previous lesson
  Future<void> playPrevious() async {
    if (!state.hasPrevious) return;

    state = state.copyWith(
      playlistIndex: state.playlistIndex - 1,
      currentPosition: Duration.zero,
    );
    await play();
  }

  /// Enable background mode (for driving)
  void enableBackgroundMode() {
    state = state.copyWith(isBackgroundMode: true);
  }

  /// Disable background mode
  void disableBackgroundMode() {
    state = state.copyWith(isBackgroundMode: false);
  }

  void _startPositionTimer() {
    _positionTimer?.cancel();
    _positionTimer = Timer.periodic(
      Duration(milliseconds: (1000 / state.playbackSpeed).round()),
      (_) {
        if (state.playbackState == AudioPlaybackState.playing) {
          final newPosition = state.currentPosition + const Duration(seconds: 1);
          if (newPosition >= state.totalDuration) {
            _onLessonComplete();
          } else {
            state = state.copyWith(currentPosition: newPosition);
          }
        }
      },
    );
  }

  void _stopPositionTimer() {
    _positionTimer?.cancel();
    _positionTimer = null;
  }

  void _startSaveProgressTimer() {
    _saveProgressTimer?.cancel();
    _saveProgressTimer = Timer.periodic(
      const Duration(seconds: 30),
      (_) => _saveProgress(),
    );
  }

  void _stopSaveProgressTimer() {
    _saveProgressTimer?.cancel();
    _saveProgressTimer = null;
  }

  void _onLessonComplete() {
    if (state.hasNext) {
      playNext();
    } else {
      state = state.copyWith(
        playbackState: AudioPlaybackState.completed,
        currentPosition: state.totalDuration,
      );
      _stopPositionTimer();
      _saveProgress();
    }
  }

  @override
  void dispose() {
    _stopPositionTimer();
    _stopSaveProgressTimer();
    _saveProgress();
    super.dispose();
  }
}

/// Shared preferences provider
final _sharedPrefsProvider = FutureProvider<SharedPreferences>((ref) async {
  return await SharedPreferences.getInstance();
});

/// Provider for audio lesson service - properly exposes state
final audioLessonProvider =
    StateNotifierProvider<AudioLessonNotifier, AudioLessonState>((ref) {
  final prefsAsync = ref.watch(_sharedPrefsProvider);
  return prefsAsync.when(
    data: (prefs) => AudioLessonNotifier(prefs),
    loading: () => AudioLessonNotifier._empty(),
    error: (_, __) => AudioLessonNotifier._empty(),
  );
});

/// Provider that properly initializes with SharedPreferences (for async init)
final audioLessonServiceProvider = FutureProvider<AudioLessonNotifier>((ref) async {
  final prefs = await SharedPreferences.getInstance();
  return AudioLessonNotifier(prefs);
});
