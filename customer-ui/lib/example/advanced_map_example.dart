import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:latlong2/latlong.dart';
import 'package:navigate_ui/navigate_ui.dart';

class AdvancedMapExample extends ConsumerStatefulWidget {
  const AdvancedMapExample({super.key});

  @override
  ConsumerState<AdvancedMapExample> createState() => _AdvancedMapExampleState();
}

class _AdvancedMapExampleState extends ConsumerState<AdvancedMapExample> {
  late RealtimeLocationService _locationService;
  final List<AnimatedMarker> _driverMarkers = [];
  RoutePolyline? _currentRoute;
  List<RoutePolyline> _alternateRoutes = [];
  List<HeatmapPoint> _heatmapPoints = [];
  bool _showTraffic = false;
  bool _darkMode = false;

  final _origin = const LatLng(28.6139, 77.2090);
  final _destination = const LatLng(28.5355, 77.3910);

  @override
  void initState() {
    super.initState();
    _initializeServices();
    _loadRoutes();
    _loadHeatmap();
  }

  void _initializeServices() {
    _locationService = ref.read(realtimeLocationServiceProvider);
    
    _locationService.connectToTracking(
      entityType: 'driver',
      entityId: 'test_driver_1',
      baseUrl: 'ws://localhost:8091',
    );

    _locationService.locationStream.listen((update) {
      setState(() {
        final existingIndex = _driverMarkers.indexWhere(
          (m) => m.id == update.driverId,
        );

        final marker = AnimatedMarker(
          id: update.driverId,
          position: update.position,
          heading: update.heading,
          color: Colors.blue,
        );

        if (existingIndex >= 0) {
          _driverMarkers[existingIndex] = marker;
        } else {
          _driverMarkers.add(marker);
        }
      });
    });
  }

  Future<void> _loadRoutes() async {
    try {
      final routeService = ref.read(routeServiceProvider);
      
      final routes = await routeService.calculateRoutes(
        origin: _origin,
        destination: _destination,
        includeAlternates: true,
        baseUrl: 'http://localhost:8989',
      );

      setState(() {
        if (routes.isNotEmpty) {
          _currentRoute = RoutePolyline(
            points: routes.first.points,
            color: Colors.blue,
            distanceKm: routes.first.distanceKm,
            durationSeconds: routes.first.durationSeconds,
          );

          if (routes.length > 1) {
            _alternateRoutes = routes.skip(1).map((r) => RoutePolyline(
              points: r.points,
              color: Colors.grey.withOpacity(0.5),
              distanceKm: r.distanceKm,
              durationSeconds: r.durationSeconds,
            )).toList();
          }
        }
      });
    } catch (e) {
      debugPrint('Error loading routes: $e');
    }
  }

  Future<void> _loadHeatmap() async {
    try {
      final heatmapService = ref.read(heatmapServiceProvider);
      
      final points = await heatmapService.getDemandHeatmap(
        southWest: const LatLng(28.4, 77.0),
        northEast: const LatLng(28.9, 77.4),
        timeWindow: 'current',
        baseUrl: 'http://localhost:8092',
      );

      setState(() {
        _heatmapPoints = points;
      });
    } catch (e) {
      debugPrint('Error loading heatmap: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('God-Level Maps Demo'),
        actions: [
          IconButton(
            icon: Icon(_showTraffic ? Icons.traffic : Icons.traffic_outlined),
            onPressed: () => setState(() => _showTraffic = !_showTraffic),
            tooltip: 'Toggle Traffic',
          ),
          IconButton(
            icon: Icon(_darkMode ? Icons.light_mode : Icons.dark_mode),
            onPressed: () => setState(() => _darkMode = !_darkMode),
            tooltip: 'Toggle Dark Mode',
          ),
        ],
      ),
      body: Stack(
        children: [
          AdvancedMapWidget(
            initialCenter: _origin,
            routePolyline: _currentRoute,
            alternateRoutes: _alternateRoutes,
            driverMarkers: _driverMarkers,
            heatmapPoints: _showTraffic ? _heatmapPoints : [],
            showTraffic: _showTraffic,
            darkMode: _darkMode,
            clusterMarkers: true,
            onMapTap: (position) {
              debugPrint('Tapped at: ${position.latitude}, ${position.longitude}');
            },
          ),
          
          if (_currentRoute != null)
            Positioned(
              top: 16,
              left: 16,
              right: 16,
              child: Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Row(
                        children: [
                          const Icon(Icons.directions_car, color: Colors.blue),
                          const SizedBox(width: 8),
                          Text(
                            '${_currentRoute!.distanceKm.toStringAsFixed(1)} km',
                            style: const TextStyle(
                              fontSize: 18,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                          const SizedBox(width: 16),
                          const Icon(Icons.access_time, size: 20),
                          const SizedBox(width: 4),
                          Text(
                            '${(_currentRoute!.durationSeconds / 60).round()} min',
                            style: const TextStyle(fontSize: 16),
                          ),
                        ],
                      ),
                      if (_alternateRoutes.isNotEmpty) ...[
                        const SizedBox(height: 8),
                        Text(
                          '${_alternateRoutes.length} alternate routes available',
                          style: TextStyle(
                            fontSize: 12,
                            color: Colors.grey[600],
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
            ),
          
          Positioned(
            bottom: 16,
            left: 16,
            child: Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Row(
                      children: [
                        Container(
                          width: 12,
                          height: 12,
                          decoration: const BoxDecoration(
                            color: Colors.green,
                            shape: BoxShape.circle,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Text('${_driverMarkers.length} Drivers Online'),
                      ],
                    ),
                    if (_showTraffic && _heatmapPoints.isNotEmpty) ...[
                      const SizedBox(height: 8),
                      Text(
                        '${_heatmapPoints.length} Traffic Points',
                        style: const TextStyle(fontSize: 12),
                      ),
                    ],
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () async {
          await _loadRoutes();
          await _loadHeatmap();
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Data refreshed')),
          );
        },
        child: const Icon(Icons.refresh),
      ),
    );
  }

  @override
  void dispose() {
    _locationService.dispose();
    super.dispose();
  }
}
