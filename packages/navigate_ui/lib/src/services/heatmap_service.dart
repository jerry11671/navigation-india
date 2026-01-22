import 'package:dio/dio.dart';
import 'package:latlong2/latlong.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../map/advanced_map_widget.dart';

final heatmapServiceProvider = Provider<HeatmapService>((ref) {
  return HeatmapService();
});

class HeatmapService {
  final Dio _dio = Dio(
    BaseOptions(
      connectTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 30),
    ),
  );

  Future<List<HeatmapPoint>> getDemandHeatmap({
    required LatLng southWest,
    required LatLng northEast,
    String timeWindow = 'current',
    String baseUrl = 'http://localhost:8092',
  }) async {
    try {
      final bounds = '${southWest.latitude},${southWest.longitude},'
          '${northEast.latitude},${northEast.longitude}';

      final response = await _dio.get(
        '$baseUrl/heatmap/demand',
        queryParameters: {
          'bounds': bounds,
          'time_window': timeWindow,
        },
      );

      final features = response.data['features'] as List;
      
      return features.map((feature) {
        final coords = feature['geometry']['coordinates'] as List;
        final intensity = feature['properties']['intensity'] as num;
        
        return HeatmapPoint(
          position: LatLng(coords[1].toDouble(), coords[0].toDouble()),
          intensity: _normalizeIntensity(intensity.toDouble()),
        );
      }).toList();
    } catch (e) {
      print('Error fetching demand heatmap: $e');
      return [];
    }
  }

  Future<List<HeatmapPoint>> getTrafficHeatmap({
    required LatLng southWest,
    required LatLng northEast,
    String baseUrl = 'http://localhost:8092',
  }) async {
    try {
      final bounds = '${southWest.latitude},${southWest.longitude},'
          '${northEast.latitude},${northEast.longitude}';

      final response = await _dio.get(
        '$baseUrl/heatmap/traffic',
        queryParameters: {'bounds': bounds},
      );

      final features = response.data['features'] as List;
      
      return features.map((feature) {
        final coords = feature['geometry']['coordinates'] as List;
        final congestion = feature['properties']['congestion'] as num;
        
        return HeatmapPoint(
          position: LatLng(coords[1].toDouble(), coords[0].toDouble()),
          intensity: congestion.toDouble() / 100.0,
        );
      }).toList();
    } catch (e) {
      print('Error fetching traffic heatmap: $e');
      return [];
    }
  }

  Future<void> recordDemand({
    required LatLng location,
    String baseUrl = 'http://localhost:8092',
  }) async {
    try {
      await _dio.post(
        '$baseUrl/heatmap/record-demand',
        data: {
          'lat': location.latitude,
          'lon': location.longitude,
          'timestamp': DateTime.now().toIso8601String(),
        },
      );
    } catch (e) {
      print('Error recording demand: $e');
    }
  }

  Future<void> recordTraffic({
    required LatLng location,
    required double speed,
    String baseUrl = 'http://localhost:8092',
  }) async {
    try {
      await _dio.post(
        '$baseUrl/heatmap/record-traffic',
        data: {
          'lat': location.latitude,
          'lon': location.longitude,
          'speed': speed,
          'timestamp': DateTime.now().toIso8601String(),
        },
      );
    } catch (e) {
      print('Error recording traffic: $e');
    }
  }

  double _normalizeIntensity(double value) {
    return (value / 100.0).clamp(0.0, 1.0);
  }
}
