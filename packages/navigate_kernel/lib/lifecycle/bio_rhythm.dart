import 'dart:async';

import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:hive_flutter/hive_flutter.dart';

import '../core/arch/kernel_arch.dart';

typedef BioRhythmHook = Future<void> Function(WidgetRef ref);

final bioRhythmHibernateHooksProvider = Provider<List<BioRhythmHook>>((ref) {
  return const <BioRhythmHook>[];
});

final bioRhythmReviveHooksProvider = Provider<List<BioRhythmHook>>((ref) {
  return const <BioRhythmHook>[];
});

class BioRhythmObserver extends ConsumerStatefulWidget {
  const BioRhythmObserver({
    super.key,
    required this.child,
    this.storageBoxName = 'navigate_core',
  });

  final Widget child;
  final String storageBoxName;

  @override
  ConsumerState<BioRhythmObserver> createState() => _BioRhythmObserverState();
}

class _BioRhythmObserverState extends ConsumerState<BioRhythmObserver> with WidgetsBindingObserver {
  bool _hibernating = false;
  bool _reviving = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused) {
      unawaited(_hibernate());
      return;
    }

    if (state == AppLifecycleState.resumed) {
      unawaited(_revive());
    }
  }

  Future<void> _hibernate() async {
    if (_hibernating) return;
    _hibernating = true;

    try {
      await ref.read(mapsArchProvider).hibernate();
      await _flushHive();
      await _runHooks(ref.read(bioRhythmHibernateHooksProvider));
      _clearImageCache();
    } finally {
      _hibernating = false;
    }
  }

  Future<void> _revive() async {
    if (_reviving) return;
    _reviving = true;

    try {
      await ref.read(mapsArchProvider).revive();
      await _runHooks(ref.read(bioRhythmReviveHooksProvider));
    } finally {
      _reviving = false;
    }
  }

  Future<void> _flushHive() async {
    if (!Hive.isBoxOpen(widget.storageBoxName)) return;
    await Hive.box<String>(widget.storageBoxName).flush();
  }

  Future<void> _runHooks(List<BioRhythmHook> hooks) async {
    for (final hook in hooks) {
      await hook(ref);
    }
  }

  void _clearImageCache() {
    final cache = PaintingBinding.instance.imageCache;
    cache.clear();
    cache.clearLiveImages();
  }

  @override
  Widget build(BuildContext context) {
    return widget.child;
  }
}
