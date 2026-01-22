import 'dart:async';
import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';
import 'package:latlong2/latlong.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

final realtimeLocationServiceProvider = Provider<RealtimeLocationService>((ref) {
  return RealtimeLocationService();
});

class RealtimeLocationService {
  WebSocketChannel? _channel;
  final _locationController = StreamController<LocationUpdate>.broadcast();
  Timer? _reconnectTimer;
  Timer? _pingTimer;
  bool _isConnecting = false;

  Stream<LocationUpdate> get locationStream => _locationController.stream;

  Future<void> connectToTracking({
    required String entityType,
    required String entityId,
    String baseUrl = 'ws://localhost:8091',
  }) async {
    if (_isConnecting) return;
    _isConnecting = true;

    try {
      await _channel?.sink.close();

      final url = '$baseUrl/ws/track/$entityType/$entityId';
      _channel = WebSocketChannel.connect(Uri.parse(url));

      _channel!.stream.listen(
        (data) {
          try {
            final json = jsonDecode(data);
            
            if (json['type'] == 'pong' || json['type'] == 'keepalive') {
              return;
            }

            final update = LocationUpdate.fromJson(json);
            _locationController.add(update);
          } catch (e) {
            print('Error parsing location update: $e');
          }
        },
        onError: (error) {
          print('WebSocket error: $error');
          _scheduleReconnect(entityType, entityId, baseUrl);
        },
        onDone: () {
          print('WebSocket closed');
          _scheduleReconnect(entityType, entityId, baseUrl);
        },
      );

      _startPingTimer();
    } catch (e) {
      print('Connection error: $e');
      _scheduleReconnect(entityType, entityId, baseUrl);
    } finally {
      _isConnecting = false;
    }
  }

  void _startPingTimer() {
    _pingTimer?.cancel();
    _pingTimer = Timer.periodic(const Duration(seconds: 25), (_) {
      try {
        _channel?.sink.add(jsonEncode({'type': 'ping'}));
      } catch (e) {
        print('Ping failed: $e');
      }
    });
  }

  void _scheduleReconnect(String entityType, String entityId, String baseUrl) {
    _reconnectTimer?.cancel();
    _reconnectTimer = Timer(const Duration(seconds: 5), () {
      connectToTracking(
        entityType: entityType,
        entityId: entityId,
        baseUrl: baseUrl,
      );
    });
  }

  void disconnect() {
    _reconnectTimer?.cancel();
    _pingTimer?.cancel();
    _channel?.sink.close();
    _channel = null;
  }

  void dispose() {
    disconnect();
    _locationController.close();
  }
}

class LocationUpdate {
  final String driverId;
  final LatLng position;
  final double heading;
  final double speed;
  final DateTime timestamp;
  final double accuracy;

  LocationUpdate({
    required this.driverId,
    required this.position,
    required this.heading,
    required this.speed,
    required this.timestamp,
    required this.accuracy,
  });

  factory LocationUpdate.fromJson(Map<String, dynamic> json) {
    return LocationUpdate(
      driverId: json['driver_id'] ?? '',
      position: LatLng(
        json['lat']?.toDouble() ?? 0.0,
        json['lon']?.toDouble() ?? 0.0,
      ),
      heading: json['heading']?.toDouble() ?? 0.0,
      speed: json['speed']?.toDouble() ?? 0.0,
      timestamp: DateTime.tryParse(json['timestamp'] ?? '') ?? DateTime.now(),
      accuracy: json['accuracy']?.toDouble() ?? 10.0,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'driver_id': driverId,
      'lat': position.latitude,
      'lon': position.longitude,
      'heading': heading,
      'speed': speed,
      'timestamp': timestamp.toIso8601String(),
      'accuracy': accuracy,
    };
  }
}
