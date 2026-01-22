import 'package:dio/dio.dart';
import 'package:latlong2/latlong.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../map/advanced_map_widget.dart';

final routeServiceProvider = Provider<RouteService>((ref) {
  return RouteService();
});

class RouteService {
  final Dio _dio = Dio(
    BaseOptions(
      connectTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 30),
    ),
  );

  Future<List<RoutePolyline>> calculateRoutes({
    required LatLng origin,
    required LatLng destination,
    bool includeAlternates = true,
    String baseUrl = 'http://localhost:8989',
  }) async {
    try {
      final response = await _dio.get(
        '$baseUrl/route',
        queryParameters: {
          'point': [
            '${origin.latitude},${origin.longitude}',
            '${destination.latitude},${destination.longitude}',
          ],
          'type': 'json',
          'algorithm': 'alternative_route',
          'alternative_route.max_paths': includeAlternates ? 3 : 1,
        },
      );

      final data = response.data;
      final paths = data['paths'] as List;

      return paths.map((path) {
        final coordinates = _decodePolyline(path['points']);
        final distanceKm = (path['distance'] as num).toDouble() / 1000.0;
        final durationSeconds = ((path['time'] as num).toDouble() / 1000.0).round();

        return RoutePolyline(
          points: coordinates,
          distanceKm: distanceKm,
          durationSeconds: durationSeconds,
        );
      }).toList();
    } catch (e) {
      throw Exception('Route calculation failed: $e');
    }
  }

  Future<RoutePolyline> calculateOptimizedRoute({
    required LatLng origin,
    required LatLng destination,
    String profile = 'car',
    String baseUrl = 'http://localhost:8002',
  }) async {
    try {
      final response = await _dio.post(
        '$baseUrl/route',
        data: {
          'locations': [
            {'lat': origin.latitude, 'lon': origin.longitude},
            {'lat': destination.latitude, 'lon': destination.longitude},
          ],
          'costing': profile,
          'directions_options': {'units': 'kilometers'},
        },
      );

      final trip = response.data['trip'];
      final summary = trip['summary'];
      final shape = trip['legs'][0]['shape'] as List;

      final points = shape.map((coord) {
        return LatLng(
          coord['lat'].toDouble(),
          coord['lon'].toDouble(),
        );
      }).toList();

      return RoutePolyline(
        points: points,
        distanceKm: summary['length'].toDouble(),
        durationSeconds: summary['time'].round(),
      );
    } catch (e) {
      throw Exception('Valhalla route calculation failed: $e');
    }
  }

  List<LatLng> _decodePolyline(dynamic encoded) {
    if (encoded is String) {
      return _decodePolylineString(encoded);
    } else if (encoded is Map) {
      return _decodePolylineCoordinates(encoded['coordinates']);
    }
    return [];
  }

  List<LatLng> _decodePolylineString(String encoded) {
    final points = <LatLng>[];
    int index = 0;
    int lat = 0;
    int lng = 0;

    while (index < encoded.length) {
      int result = 0;
      int shift = 0;
      int b;
      do {
        b = encoded.codeUnitAt(index++) - 63;
        result |= (b & 0x1f) << shift;
        shift += 5;
      } while (b >= 0x20);
      int dlat = ((result & 1) != 0 ? ~(result >> 1) : (result >> 1));
      lat += dlat;

      shift = 0;
      result = 0;
      do {
        b = encoded.codeUnitAt(index++) - 63;
        result |= (b & 0x1f) << shift;
        shift += 5;
      } while (b >= 0x20);
      int dlng = ((result & 1) != 0 ? ~(result >> 1) : (result >> 1));
      lng += dlng;

      points.add(LatLng(lat / 1e5, lng / 1e5));
    }

    return points;
  }

  List<LatLng> _decodePolylineCoordinates(List coordinates) {
    return coordinates.map((coord) {
      return LatLng(
        coord[1].toDouble(),
        coord[0].toDouble(),
      );
    }).toList();
  }
}
