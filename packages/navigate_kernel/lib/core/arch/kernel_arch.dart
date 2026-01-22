import 'package:flutter_riverpod/flutter_riverpod.dart';

abstract class MapsArch {
  const MapsArch();

  Future<void> hibernate();
  Future<void> revive();
}

class NoopMapsArch extends MapsArch {
  const NoopMapsArch();

  @override
  Future<void> hibernate() async {}

  @override
  Future<void> revive() async {}
}

final mapsArchProvider = Provider<MapsArch>((ref) {
  return const NoopMapsArch();
});
