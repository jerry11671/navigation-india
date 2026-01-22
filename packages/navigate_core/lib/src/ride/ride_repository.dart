import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../api/api_client.dart';
import '../config/app_config.dart';

class Location {
  const Location({
    required this.lat,
    required this.lon,
    this.address,
  });

  final double lat;
  final double lon;
  final String? address;

  Map<String, dynamic> toJson() {
    final out = <String, dynamic>{
      'lat': lat,
      'lon': lon,
    };
    final trimmedAddress = address?.trim();
    if (trimmedAddress != null && trimmedAddress.isNotEmpty) {
      out['address'] = trimmedAddress;
    }
    return out;
  }
}

abstract class RideRepository {
  Future<String> createIntent(Location origin, Location dest, bool autoBid);
}

class RideRepositoryImpl implements RideRepository {
  RideRepositoryImpl(this._apiClient, this._config);

  final ApiClient _apiClient;
  final AppConfig _config;

  @override
  Future<String> createIntent(Location origin, Location dest, bool autoBid) async {
    try {
      final url = _config.joinNegotiatorPath('/bid/intent');
      final response = await _apiClient.dio.post<Map<String, dynamic>>(
        url,
        data: {
          'auto_bid': autoBid,
          'origin': origin.toJson(),
          'dest': dest.toJson(),
        },
      );

      final payload = response.data;
      if (payload == null) {
        throw StateError('createIntent failed: empty response');
      }

      final direct = payload['auction_id'] ?? payload['auctionId'];
      if (direct != null && direct.toString().trim().isNotEmpty) {
        return direct.toString().trim();
      }

      final nested = payload['data'];
      if (nested is Map) {
        final nestedAuctionId = nested['auction_id'] ?? nested['auctionId'];
        if (nestedAuctionId != null && nestedAuctionId.toString().trim().isNotEmpty) {
          return nestedAuctionId.toString().trim();
        }
      }

      throw StateError('createIntent failed: auction_id missing from response');
    } catch (e) {
      throw StateError('createIntent failed: $e');
    }
  }
}

final rideRepositoryProvider = Provider<RideRepository>((ref) {
  final apiClient = ref.read(apiClientProvider);
  final config = ref.read(appConfigProvider);
  return RideRepositoryImpl(apiClient, config);
});
