import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../services/audio_lesson_service.dart';
import 'training_theme.dart';

/// Compact floating audio player that doesn't hinder navigation
/// Can be minimized to a small pill when driving
class FloatingAudioPlayer extends ConsumerStatefulWidget {
  final VoidCallback? onExpand;
  final VoidCallback? onClose;

  const FloatingAudioPlayer({
    super.key,
    this.onExpand,
    this.onClose,
  });

  @override
  ConsumerState<FloatingAudioPlayer> createState() => _FloatingAudioPlayerState();
}

class _FloatingAudioPlayerState extends ConsumerState<FloatingAudioPlayer>
    with SingleTickerProviderStateMixin {
  bool _isMinimized = false;
  late AnimationController _animController;

  @override
  void initState() {
    super.initState();
    _animController = AnimationController(
      duration: const Duration(milliseconds: 200),
      vsync: this,
    );
  }

  @override
  void dispose() {
    _animController.dispose();
    super.dispose();
  }

  void _toggleMinimize() {
    setState(() {
      _isMinimized = !_isMinimized;
    });
    if (_isMinimized) {
      _animController.forward();
    } else {
      _animController.reverse();
    }
  }

  @override
  Widget build(BuildContext context) {
    return ref.watch(audioLessonServiceProvider).when(
      data: (notifier) => _buildPlayer(context, notifier),
      loading: () => const SizedBox.shrink(),
      error: (_, __) => const SizedBox.shrink(),
    );
  }

  Widget _buildPlayer(BuildContext context, AudioLessonNotifier notifier) {
    final state = notifier.currentState;
    if (state.playbackState == AudioPlaybackState.idle) {
      return const SizedBox.shrink();
    }
    if (_isMinimized) {
      return _buildMinimizedPlayer(state, notifier);
    }
    return _buildExpandedPlayer(state, notifier);
  }

  /// Minimized pill-shaped player for driving mode
  Widget _buildMinimizedPlayer(AudioLessonState state, AudioLessonNotifier notifier) {
    return Positioned(
      bottom: 100,
      right: 16,
      child: GestureDetector(
        onTap: _toggleMinimize,
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: TrainingTheme.cardBackground,
            borderRadius: BorderRadius.circular(24),
            border: Border.all(
              color: state.isPlaying ? TrainingTheme.accent : TrainingTheme.accent.withOpacity(0.5),
              width: 2,
            ),
            boxShadow: [
              BoxShadow(
                color: TrainingTheme.accent.withOpacity(0.3),
                blurRadius: 12,
                spreadRadius: 2,
              ),
            ],
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              // Animated playing indicator
              if (state.isPlaying)
                _buildPlayingIndicator()
              else
                Icon(
                  Icons.pause_circle_filled,
                  color: TrainingTheme.accent,
                  size: 24,
                ),
              const SizedBox(width: 8),
              // Quick play/pause button
              GestureDetector(
                onTap: () => notifier.togglePlayPause(),
                child: Container(
                  padding: const EdgeInsets.all(4),
                  decoration: BoxDecoration(
                    color: TrainingTheme.accent.withOpacity(0.2),
                    shape: BoxShape.circle,
                  ),
                  child: Icon(
                    state.isPlaying ? Icons.pause : Icons.play_arrow,
                    color: TrainingTheme.accent,
                    size: 20,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  /// Expanded player with full controls
  Widget _buildExpandedPlayer(AudioLessonState state, AudioLessonNotifier notifier) {
    return Positioned(
      bottom: 0,
      left: 0,
      right: 0,
      child: Container(
        margin: const EdgeInsets.all(16),
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: TrainingTheme.cardBackground,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: TrainingTheme.accent.withOpacity(0.3)),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withOpacity(0.5),
              blurRadius: 20,
              offset: const Offset(0, -5),
            ),
          ],
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            // Header with minimize and close
            Row(
              children: [
                // Voice selector
                _buildVoiceSelector(state, notifier),
                const Spacer(),
                // Minimize button
                IconButton(
                  icon: const Icon(Icons.minimize, color: TrainingTheme.textSecondary),
                  onPressed: _toggleMinimize,
                  tooltip: 'Minimize',
                ),
                // Close button
                IconButton(
                  icon: const Icon(Icons.close, color: TrainingTheme.textSecondary),
                  onPressed: () {
                    notifier.stop();
                    widget.onClose?.call();
                  },
                  tooltip: 'Close',
                ),
              ],
            ),

            const SizedBox(height: 8),

            // Current lesson title
            if (state.currentSegment != null)
              Text(
                state.currentSegment!.titleLocalized[state.selectedLanguage] ??
                    state.currentSegment!.title,
                style: const TextStyle(
                  color: TrainingTheme.textPrimary,
                  fontSize: 16,
                  fontWeight: FontWeight.w600,
                ),
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                textAlign: TextAlign.center,
              ),

            const SizedBox(height: 12),

            // Progress bar
            _buildProgressBar(state, notifier),

            const SizedBox(height: 8),

            // Time display
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  _formatDuration(state.currentPosition),
                  style: const TextStyle(
                    color: TrainingTheme.textSecondary,
                    fontSize: 12,
                  ),
                ),
                Text(
                  _formatDuration(state.totalDuration),
                  style: const TextStyle(
                    color: TrainingTheme.textSecondary,
                    fontSize: 12,
                  ),
                ),
              ],
            ),

            const SizedBox(height: 12),

            // Playback controls
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                // Speed control
                _buildSpeedButton(state, notifier),

                const SizedBox(width: 16),

                // Previous
                IconButton(
                  icon: Icon(
                    Icons.skip_previous,
                    color: state.hasPrevious
                        ? TrainingTheme.textPrimary
                        : TrainingTheme.textSecondary.withOpacity(0.3),
                  ),
                  onPressed: state.hasPrevious ? () => notifier.playPrevious() : null,
                ),

                // Rewind 10s
                IconButton(
                  icon: const Icon(Icons.replay_10, color: TrainingTheme.textPrimary),
                  onPressed: () => notifier.seekBackward(10),
                ),

                // Play/Pause (large)
                GestureDetector(
                  onTap: () => notifier.togglePlayPause(),
                  child: Container(
                    width: 56,
                    height: 56,
                    decoration: BoxDecoration(
                      gradient: TrainingTheme.accentGradient,
                      shape: BoxShape.circle,
                      boxShadow: [
                        BoxShadow(
                          color: TrainingTheme.accent.withOpacity(0.4),
                          blurRadius: 12,
                          spreadRadius: 2,
                        ),
                      ],
                    ),
                    child: Icon(
                      state.isPlaying ? Icons.pause : Icons.play_arrow,
                      color: TrainingTheme.background,
                      size: 32,
                    ),
                  ),
                ),

                // Forward 10s
                IconButton(
                  icon: const Icon(Icons.forward_10, color: TrainingTheme.textPrimary),
                  onPressed: () => notifier.seekForward(10),
                ),

                // Next
                IconButton(
                  icon: Icon(
                    Icons.skip_next,
                    color: state.hasNext
                        ? TrainingTheme.textPrimary
                        : TrainingTheme.textSecondary.withOpacity(0.3),
                  ),
                  onPressed: state.hasNext ? () => notifier.playNext() : null,
                ),

                const SizedBox(width: 16),

                // Background mode toggle
                IconButton(
                  icon: Icon(
                    state.isBackgroundMode ? Icons.directions_car : Icons.directions_car_outlined,
                    color: state.isBackgroundMode
                        ? TrainingTheme.accent
                        : TrainingTheme.textSecondary,
                  ),
                  onPressed: () {
                    if (state.isBackgroundMode) {
                      notifier.disableBackgroundMode();
                    } else {
                      notifier.enableBackgroundMode();
                      _toggleMinimize();
                    }
                  },
                  tooltip: 'Driving Mode',
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildVoiceSelector(AudioLessonState state, AudioLessonNotifier notifier) {
    return PopupMenuButton<VoiceType>(
      initialValue: state.selectedVoice,
      onSelected: (voice) => notifier.setVoice(voice),
      itemBuilder: (context) => VoiceType.values.map((voice) {
        return PopupMenuItem(
          value: voice,
          child: Row(
            children: [
              Icon(
                voice.gender == 'male' ? Icons.person : Icons.person_outline,
                color: state.selectedVoice == voice
                    ? TrainingTheme.accent
                    : TrainingTheme.textSecondary,
              ),
              const SizedBox(width: 8),
              Text(
                '${voice.name} (${voice.age})',
                style: TextStyle(
                  color: state.selectedVoice == voice
                      ? TrainingTheme.accent
                      : TrainingTheme.textPrimary,
                ),
              ),
            ],
          ),
        );
      }).toList(),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
        decoration: BoxDecoration(
          color: TrainingTheme.accent.withOpacity(0.1),
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: TrainingTheme.accent.withOpacity(0.3)),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              state.selectedVoice.gender == 'male' ? Icons.person : Icons.person_outline,
              color: TrainingTheme.accent,
              size: 16,
            ),
            const SizedBox(width: 4),
            Text(
              state.selectedVoice.name,
              style: const TextStyle(
                color: TrainingTheme.accent,
                fontSize: 12,
                fontWeight: FontWeight.w500,
              ),
            ),
            const Icon(Icons.arrow_drop_down, color: TrainingTheme.accent, size: 16),
          ],
        ),
      ),
    );
  }

  Widget _buildProgressBar(AudioLessonState state, AudioLessonNotifier notifier) {
    return SliderTheme(
      data: SliderThemeData(
        trackHeight: 4,
        thumbShape: const RoundSliderThumbShape(enabledThumbRadius: 6),
        overlayShape: const RoundSliderOverlayShape(overlayRadius: 12),
        activeTrackColor: TrainingTheme.accent,
        inactiveTrackColor: TrainingTheme.accent.withOpacity(0.2),
        thumbColor: TrainingTheme.accent,
        overlayColor: TrainingTheme.accent.withOpacity(0.2),
      ),
      child: Slider(
        value: state.progressPercent.clamp(0.0, 1.0),
        onChanged: (value) {
          final position = Duration(
            milliseconds: (value * state.totalDuration.inMilliseconds).round(),
          );
          notifier.seekTo(position);
        },
      ),
    );
  }

  Widget _buildSpeedButton(AudioLessonState state, AudioLessonNotifier notifier) {
    return PopupMenuButton<double>(
      initialValue: state.playbackSpeed,
      onSelected: (speed) => notifier.setPlaybackSpeed(speed),
      itemBuilder: (context) => [0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0].map((speed) {
        return PopupMenuItem(
          value: speed,
          child: Text(
            '${speed}x',
            style: TextStyle(
              color: state.playbackSpeed == speed
                  ? TrainingTheme.accent
                  : TrainingTheme.textPrimary,
              fontWeight: state.playbackSpeed == speed ? FontWeight.bold : FontWeight.normal,
            ),
          ),
        );
      }).toList(),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
        decoration: BoxDecoration(
          color: TrainingTheme.accent.withOpacity(0.1),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Text(
          '${state.playbackSpeed}x',
          style: const TextStyle(
            color: TrainingTheme.accent,
            fontSize: 12,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
    );
  }

  Widget _buildPlayingIndicator() {
    return SizedBox(
      width: 24,
      height: 24,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceEvenly,
        children: List.generate(3, (index) {
          return TweenAnimationBuilder<double>(
            tween: Tween(begin: 0.3, end: 1.0),
            duration: Duration(milliseconds: 300 + (index * 100)),
            builder: (context, value, child) {
              return Container(
                width: 4,
                height: 16 * value,
                decoration: BoxDecoration(
                  color: TrainingTheme.accent,
                  borderRadius: BorderRadius.circular(2),
                ),
              );
            },
          );
        }),
      ),
    );
  }

  String _formatDuration(Duration duration) {
    final hours = duration.inHours;
    final minutes = duration.inMinutes.remainder(60);
    final seconds = duration.inSeconds.remainder(60);

    if (hours > 0) {
      return '${hours.toString().padLeft(2, '0')}:${minutes.toString().padLeft(2, '0')}:${seconds.toString().padLeft(2, '0')}';
    }
    return '${minutes.toString().padLeft(2, '0')}:${seconds.toString().padLeft(2, '0')}';
  }
}

/// Mini floating play/pause button for overlay on any screen
class MiniAudioControl extends ConsumerWidget {
  const MiniAudioControl({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return ref.watch(audioLessonServiceProvider).when(
      data: (notifier) {
        final state = notifier.currentState;
        if (state.playbackState == AudioPlaybackState.idle) {
          return const SizedBox.shrink();
        }

        return Positioned(
          top: MediaQuery.of(context).padding.top + 60,
          right: 16,
          child: GestureDetector(
            onTap: () => notifier.togglePlayPause(),
            child: Container(
              width: 48,
              height: 48,
              decoration: BoxDecoration(
                color: TrainingTheme.cardBackground,
                shape: BoxShape.circle,
                border: Border.all(
                  color: state.isPlaying
                      ? TrainingTheme.accent
                      : TrainingTheme.accent.withOpacity(0.5),
                  width: 2,
                ),
                boxShadow: [
                  BoxShadow(
                    color: TrainingTheme.accent.withOpacity(0.3),
                    blurRadius: 8,
                  ),
                ],
              ),
              child: Icon(
                state.isPlaying ? Icons.pause : Icons.play_arrow,
                color: TrainingTheme.accent,
                size: 24,
              ),
            ),
          ),
        );
      },
      loading: () => const SizedBox.shrink(),
      error: (_, __) => const SizedBox.shrink(),
    );
  }
}
