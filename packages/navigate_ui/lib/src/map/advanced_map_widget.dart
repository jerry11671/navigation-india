import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:latlong2/latlong.dart';
import 'dart:async';
import 'dart:math' as math;

class AdvancedMapWidget extends ConsumerStatefulWidget {
  const AdvancedMapWidget({
    super.key,
    required this.initialCenter,
    this.routePolyline,
    this.alternateRoutes = const [],
    this.driverMarkers = const [],
    this.heatmapPoints = const [],
    this.showTraffic = false,
    this.onMapTap,
    this.onMapLongPress,
    this.animateToPosition,
    this.darkMode = false,
    this.clusterMarkers = true,
  });

  final LatLng initialCenter;
  final RoutePolyline? routePolyline;
  final List<RoutePolyline> alternateRoutes;
  final List<AnimatedMarker> driverMarkers;
  final List<HeatmapPoint> heatmapPoints;
  final bool showTraffic;
  final Function(LatLng)? onMapTap;
  final Function(LatLng)? onMapLongPress;
  final Stream<LatLng>? animateToPosition;
  final bool darkMode;
  final bool clusterMarkers;

  @override
  ConsumerState<AdvancedMapWidget> createState() => _AdvancedMapWidgetState();
}

class _AdvancedMapWidgetState extends ConsumerState<AdvancedMapWidget>
    with TickerProviderStateMixin {
  late MapController _mapController;
  StreamSubscription? _animationSubscription;
  final Map<String, AnimationController> _markerAnimations = {};
  final Map<String, LatLng> _markerPositions = {};

  @override
  void initState() {
    super.initState();
    _mapController = MapController();
    
    if (widget.animateToPosition != null) {
      _animationSubscription = widget.animateToPosition!.listen((position) {
        _animateToPosition(position);
      });
    }
  }

  @override
  void dispose() {
    _animationSubscription?.cancel();
    for (var controller in _markerAnimations.values) {
      controller.dispose();
    }
    super.dispose();
  }

  void _animateToPosition(LatLng target) {
    _mapController.move(target, _mapController.camera.zoom);
  }

  List<Marker> _buildClusteredMarkers() {
    if (!widget.clusterMarkers || widget.driverMarkers.length < 50) {
      return widget.driverMarkers.map((m) => _buildAnimatedMarker(m)).toList();
    }

    final clusters = _clusterMarkers(widget.driverMarkers);
    return clusters.map((cluster) {
      if (cluster.markers.length == 1) {
        return _buildAnimatedMarker(cluster.markers.first);
      }
      return _buildClusterMarker(cluster);
    }).toList();
  }

  Marker _buildAnimatedMarker(AnimatedMarker animMarker) {
    final key = animMarker.id;
    
    if (_markerPositions.containsKey(key)) {
      final oldPos = _markerPositions[key]!;
      if (oldPos != animMarker.position) {
        _animateMarker(key, oldPos, animMarker.position);
      }
    } else {
      _markerPositions[key] = animMarker.position;
    }

    return Marker(
      point: _markerPositions[key] ?? animMarker.position,
      width: 40,
      height: 40,
      child: Transform.rotate(
        angle: animMarker.heading * math.pi / 180,
        child: animMarker.customWidget ??
            Icon(
              Icons.navigation,
              color: animMarker.color,
              size: 30,
            ),
      ),
    );
  }

  void _animateMarker(String key, LatLng from, LatLng to) {
    _markerAnimations[key]?.dispose();
    
    final controller = AnimationController(
      duration: const Duration(milliseconds: 500),
      vsync: this,
    );
    
    final animation = Tween<double>(begin: 0, end: 1).animate(
      CurvedAnimation(parent: controller, curve: Curves.easeInOut),
    );

    animation.addListener(() {
      setState(() {
        _markerPositions[key] = LatLng(
          from.latitude + (to.latitude - from.latitude) * animation.value,
          from.longitude + (to.longitude - from.longitude) * animation.value,
        );
      });
    });

    controller.forward();
    _markerAnimations[key] = controller;
  }

  Marker _buildClusterMarker(MarkerCluster cluster) {
    return Marker(
      point: cluster.center,
      width: 60,
      height: 60,
      child: Container(
        decoration: BoxDecoration(
          color: Colors.blue.withOpacity(0.7),
          shape: BoxShape.circle,
          border: Border.all(color: Colors.white, width: 3),
        ),
        child: Center(
          child: Text(
            '${cluster.markers.length}',
            style: const TextStyle(
              color: Colors.white,
              fontWeight: FontWeight.bold,
              fontSize: 16,
            ),
          ),
        ),
      ),
    );
  }

  List<MarkerCluster> _clusterMarkers(List<AnimatedMarker> markers) {
    const clusterRadius = 0.01;
    final clusters = <MarkerCluster>[];
    final processed = <String>{};

    for (var marker in markers) {
      if (processed.contains(marker.id)) continue;

      final cluster = MarkerCluster(
        center: marker.position,
        markers: [marker],
      );

      for (var other in markers) {
        if (other.id == marker.id || processed.contains(other.id)) continue;

        final distance = _calculateDistance(marker.position, other.position);
        if (distance < clusterRadius) {
          cluster.markers.add(other);
          processed.add(other.id);
        }
      }

      processed.add(marker.id);
      clusters.add(cluster);
    }

    return clusters;
  }

  double _calculateDistance(LatLng p1, LatLng p2) {
    final lat = p1.latitude - p2.latitude;
    final lon = p1.longitude - p2.longitude;
    return math.sqrt(lat * lat + lon * lon);
  }

  @override
  Widget build(BuildContext context) {
    final tileUrl = widget.darkMode
        ? 'http://localhost:8090/styles/dark/{z}/{x}/{y}.pbf'
        : 'http://localhost:8090/styles/light/{z}/{x}/{y}.pbf';

    final layers = <Widget>[
      TileLayer(
        urlTemplate: tileUrl,
        userAgentPackageName: 'navigate_ui',
        tileProvider: CachedTileProvider(),
      ),
    ];

    if (widget.showTraffic && widget.heatmapPoints.isNotEmpty) {
      layers.add(_buildHeatmapLayer());
    }

    if (widget.alternateRoutes.isNotEmpty) {
      for (var route in widget.alternateRoutes) {
        layers.add(_buildPolylineLayer(route, isAlternate: true));
      }
    }

    if (widget.routePolyline != null) {
      layers.add(_buildPolylineLayer(widget.routePolyline!));
      layers.add(_buildRouteMarkersLayer(widget.routePolyline!));
    }

    layers.add(MarkerLayer(markers: _buildClusteredMarkers()));

    return FlutterMap(
      mapController: _mapController,
      options: MapOptions(
        initialCenter: widget.initialCenter,
        initialZoom: 14,
        minZoom: 3,
        maxZoom: 19,
        onTap: (_, pos) => widget.onMapTap?.call(pos),
        onLongPress: (_, pos) => widget.onMapLongPress?.call(pos),
      ),
      children: layers,
    );
  }

  Widget _buildPolylineLayer(RoutePolyline route, {bool isAlternate = false}) {
    return PolylineLayer(
      polylines: [
        Polyline(
          points: route.points,
          strokeWidth: isAlternate ? 4.0 : 6.0,
          color: isAlternate 
              ? Colors.grey.withOpacity(0.5)
              : route.color ?? Colors.blue,
          borderStrokeWidth: isAlternate ? 0 : 2,
          borderColor: Colors.white.withOpacity(0.5),
          gradientColors: route.gradientColors,
        ),
      ],
    );
  }

  Widget _buildRouteMarkersLayer(RoutePolyline route) {
    return MarkerLayer(
      markers: [
        if (route.points.isNotEmpty)
          Marker(
            point: route.points.first,
            width: 40,
            height: 40,
            child: Container(
              decoration: const BoxDecoration(
                color: Colors.green,
                shape: BoxShape.circle,
              ),
              child: const Icon(Icons.location_on, color: Colors.white, size: 24),
            ),
          ),
        if (route.points.length > 1)
          Marker(
            point: route.points.last,
            width: 40,
            height: 40,
            child: Container(
              decoration: const BoxDecoration(
                color: Colors.red,
                shape: BoxShape.circle,
              ),
              child: const Icon(Icons.location_on, color: Colors.white, size: 24),
            ),
          ),
      ],
    );
  }

  Widget _buildHeatmapLayer() {
    return CircleLayer(
      circles: widget.heatmapPoints.map((point) {
        return CircleMarker(
          point: point.position,
          radius: point.intensity * 50,
          color: _getHeatmapColor(point.intensity).withOpacity(0.3),
          borderColor: _getHeatmapColor(point.intensity),
          borderStrokeWidth: 2,
        );
      }).toList(),
    );
  }

  Color _getHeatmapColor(double intensity) {
    if (intensity < 0.3) return Colors.green;
    if (intensity < 0.6) return Colors.yellow;
    if (intensity < 0.8) return Colors.orange;
    return Colors.red;
  }
}

class RoutePolyline {
  final List<LatLng> points;
  final Color? color;
  final List<Color>? gradientColors;
  final double distanceKm;
  final int durationSeconds;

  const RoutePolyline({
    required this.points,
    this.color,
    this.gradientColors,
    required this.distanceKm,
    required this.durationSeconds,
  });
}

class AnimatedMarker {
  final String id;
  final LatLng position;
  final double heading;
  final Color color;
  final Widget? customWidget;

  const AnimatedMarker({
    required this.id,
    required this.position,
    this.heading = 0,
    this.color = Colors.blue,
    this.customWidget,
  });
}

class HeatmapPoint {
  final LatLng position;
  final double intensity;

  const HeatmapPoint({
    required this.position,
    required this.intensity,
  });
}

class MarkerCluster {
  final LatLng center;
  final List<AnimatedMarker> markers;

  MarkerCluster({
    required this.center,
    required this.markers,
  });
}

class CachedTileProvider extends TileProvider {
  @override
  ImageProvider getImage(TileCoordinates coordinates, TileLayer options) {
    final url = getTileUrl(coordinates, options);
    return NetworkImage(url);
  }
}
