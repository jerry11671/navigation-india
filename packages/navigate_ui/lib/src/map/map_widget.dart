import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:latlong2/latlong.dart';

final mapTileUrlTemplateProvider = Provider<String>((ref) {
  const template = String.fromEnvironment('MAP_TILE_URL_TEMPLATE');
  if (template.trim().isEmpty) {
    throw StateError(
      'Missing MAP_TILE_URL_TEMPLATE. Provide --dart-define=MAP_TILE_URL_TEMPLATE=... at build/run time, or override mapTileUrlTemplateProvider.',
    );
  }
  return template;
});

class MapWidget extends ConsumerWidget {
  const MapWidget({
    super.key,
    required this.markers,
    required this.currentLocation,
    this.tileUrlTemplate,
    this.initialZoom = 15,
    this.minZoom = 3,
    this.maxZoom = 19,
    this.showCurrentLocationMarker = true,
  });

  final List<Marker> markers;
  final LatLng? currentLocation;
  final String? tileUrlTemplate;
  final double initialZoom;
  final double minZoom;
  final double maxZoom;
  final bool showCurrentLocationMarker;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final template = tileUrlTemplate ?? ref.watch(mapTileUrlTemplateProvider);
    final center = currentLocation ?? const LatLng(0, 0);
    final accent = Theme.of(context).colorScheme.primary;

    final effectiveMarkers = <Marker>[
      if (showCurrentLocationMarker && currentLocation != null)
        Marker(
          point: currentLocation!,
          width: 18,
          height: 18,
          child: Container(
            decoration: BoxDecoration(
              color: accent.withValues(alpha: 0.9),
              shape: BoxShape.circle,
              boxShadow: [
                BoxShadow(
                  color: accent.withValues(alpha: 0.6),
                  blurRadius: 18,
                  spreadRadius: 2,
                ),
              ],
            ),
          ),
        ),
      ...markers,
    ];

    return FlutterMap(
      options: MapOptions(
        initialCenter: center,
        initialZoom: initialZoom,
        minZoom: minZoom,
        maxZoom: maxZoom,
        backgroundColor: Theme.of(context).scaffoldBackgroundColor,
      ),
      children: [
        TileLayer(
          urlTemplate: template,
          userAgentPackageName: 'navigate_ui',
        ),
        MarkerLayer(markers: effectiveMarkers),
      ],
    );
  }
}
