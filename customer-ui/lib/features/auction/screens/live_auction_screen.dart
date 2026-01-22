import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_customer/core/network/api_config.dart';
import 'package:navigate_ui/navigate_ui.dart';

import '../../matching/hero_card.dart';

class LiveAuctionScreen extends ConsumerStatefulWidget {
  const LiveAuctionScreen({super.key, required this.auctionId});

  final String auctionId;

  @override
  ConsumerState<LiveAuctionScreen> createState() => _LiveAuctionScreenState();
}

class _LiveAuctionScreenState extends ConsumerState<LiveAuctionScreen>
    with SingleTickerProviderStateMixin {
  WebSocket? _socket;
  StreamSubscription<dynamic>? _socketSubscription;

  bool _connecting = true;
  String? _lastError;

  final List<Map<String, dynamic>> _events = <Map<String, dynamic>>[];

  int _selectedIndex = 0;

  late final AnimationController _radarController;

  @override
  void initState() {
    super.initState();
    _radarController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 2100),
    )..repeat();

    unawaited(_connect());
  }

  @override
  void dispose() {
    unawaited(_socketSubscription?.cancel());
    unawaited(_socket?.close());
    _radarController.dispose();
    super.dispose();
  }

  String? _extractAuctionId(Map<String, dynamic> msg) {
    final direct = msg['auction_id'] ?? msg['auctionId'] ?? msg['ride_id'] ?? msg['rideId'];
    if (direct != null) return direct.toString();

    final payload = msg['payload'];
    if (payload is Map) {
      final nested = payload['auction_id'] ??
          payload['auctionId'] ??
          payload['ride_id'] ??
          payload['rideId'];
      if (nested != null) return nested.toString();
    }

    return null;
  }

  Future<void> _connect() async {
    try {
      await _socketSubscription?.cancel();
      await _socket?.close();
    } catch (_) {
      // Ignore cleanup errors
    }

    setState(() {
      _connecting = true;
      _lastError = null;
    });

    final rawUrl = ref.read(apiConfigProvider).auctionSocketUrl.trim();
    if (rawUrl.isEmpty) {
      setState(() {
        _connecting = false;
        _lastError = 'AUCTION_SOCKET_URL is not configured.';
      });
      return;
    }

    try {
      final socket = await WebSocket.connect(rawUrl);
      socket.pingInterval = const Duration(seconds: 15);

      _socket = socket;
      _socketSubscription = socket.listen(
        _handleSocketMessage,
        onError: (error) {
          if (!mounted) return;
          setState(() {
            _lastError = error.toString();
          });
        },
        onDone: () {
          if (!mounted) return;
          setState(() {
            _lastError ??= 'Connection closed.';
          });
        },
        cancelOnError: false,
      );

      if (!mounted) return;
      setState(() {
        _connecting = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _connecting = false;
        _lastError = e.toString();
      });
    }
  }

  void _handleSocketMessage(dynamic raw) {
    String text;
    if (raw is String) {
      text = raw;
    } else if (raw is List<int>) {
      text = utf8.decode(raw);
    } else {
      return;
    }

    dynamic decoded;
    try {
      decoded = jsonDecode(text);
    } catch (_) {
      return;
    }

    if (decoded is! Map) return;

    final msg = Map<String, dynamic>.from(decoded);
    final maybeId = _extractAuctionId(msg);
    if (maybeId != null && maybeId.trim().isNotEmpty && maybeId != widget.auctionId) {
      return;
    }

    final payload = msg['payload'] is Map
        ? Map<String, dynamic>.from(msg['payload'] as Map)
        : msg;

    final typeValue = msg['type'];
    if (typeValue != null && !payload.containsKey('type')) {
      payload['type'] = typeValue;
    }

    if (!mounted) return;

    setState(() {
      _events.insert(0, payload);
      if (_events.length > 15) {
        _events.removeRange(15, _events.length);
      }
      if (_selectedIndex >= _events.length) {
        _selectedIndex = 0;
      }
    });
  }

  String? _readString(Map<String, dynamic> event, List<String> keys) {
    for (final key in keys) {
      final value = event[key];
      final text = value?.toString().trim();
      if (text != null && text.isNotEmpty) return text;
    }
    return null;
  }

  double? _readDouble(Map<String, dynamic> event, List<String> keys) {
    for (final key in keys) {
      final value = event[key];
      if (value is num) return value.toDouble();
      final parsed = double.tryParse((value ?? '').toString());
      if (parsed != null) return parsed;
    }
    return null;
  }

  Future<void> _showEventDetails(Map<String, dynamic> event) async {
    final pretty = const JsonEncoder.withIndent('  ').convert(event);
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (context) {
        final maxHeight = MediaQuery.sizeOf(context).height * 0.82;
        return SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: ConstrainedBox(
              constraints: BoxConstraints(maxHeight: maxHeight),
              child: GlassCard(
                child: SingleChildScrollView(
                  child: SelectableText(
                    pretty,
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                          fontFamily: 'monospace',
                          height: 1.3,
                        ),
                  ),
                ),
              ),
            ),
          ),
        );
      },
    );
  }

  void _acceptSelected() {
    if (_events.isEmpty) return;

    final event = _events[_selectedIndex];
    final rideId = _readString(event, const ['ride_uuid', 'ride_id', 'rideId', 'auction_id', 'auctionId']);
    final driverId = _readString(event, const ['driver_id', 'driverId']);

    if (driverId == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Accept bid is not available for this update yet.'),
        ),
      );
      return;
    }

    final vehicle = _readString(
          event,
          const [
            'vehicle',
            'car',
            'car_model',
            'carModel',
            'vehicle_model',
          ],
        ) ??
        'Neon Sedan';

    final plate = _readString(
          event,
          const [
            'plate',
            'plate_number',
            'plateNumber',
            'vehicle_plate',
          ],
        ) ??
        'NEO-${driverId.toUpperCase()}';

    final rating = _readDouble(
          event,
          const ['rating', 'driver_rating', 'driverRating'],
        ) ??
        4.9;

    final etaMinutesRaw = _readDouble(
      event,
      const ['eta_minutes', 'etaMinutes', 'eta_min', 'etaMin'],
    );
    final etaMinutes = etaMinutesRaw?.round();

    final distanceKm = _readDouble(
      event,
      const ['distance_km', 'distanceKm', 'distance'],
    );

    final fareEstimate = _readDouble(
      event,
      const [
        'bid_price',
        'bidPrice',
        'price',
        'fare',
        'fare_estimate',
        'customer_bid',
      ],
    );

    ref.read(incomingHeroProvider.notifier).setHero(
          IncomingHero(
            id: driverId,
            name: 'Hero $driverId',
            vehicle: vehicle,
            plate: plate,
            rating: rating,
            etaMinutes: etaMinutes,
            distanceKm: distanceKm,
            fareEstimate: fareEstimate,
            progress: 0.18,
          ),
        );

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Accepted hero $driverId${rideId == null ? '' : ' for ride $rideId'}.'),
      ),
    );

    if (Navigator.of(context).canPop()) {
      Navigator.of(context).pop();
    } else {
      context.go('/home');
    }
  }

  @override
  Widget build(BuildContext context) {
    final accent = Theme.of(context).colorScheme.primary;

    final selectedEvent = _events.isEmpty
        ? null
        : _events[math.min(_selectedIndex, _events.length - 1)];

    return Scaffold(
      appBar: AppBar(
        title: const Text('Live Auction'),
      ),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 520),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  GlassCard(
                    child: Column(
                      children: [
                        Text(
                          'Auction ID',
                          style: Theme.of(context).textTheme.labelMedium?.copyWith(
                                color: Colors.white.withValues(alpha: 0.7),
                                fontWeight: FontWeight.w600,
                              ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          widget.auctionId,
                          style: Theme.of(context).textTheme.titleMedium?.copyWith(
                                fontWeight: FontWeight.w700,
                              ),
                          textAlign: TextAlign.center,
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 16),
                  GlassCard(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        AnimatedBuilder(
                          animation: _radarController,
                          builder: (context, _) {
                            return CustomPaint(
                              painter: _RadarPainter(
                                color: accent,
                                progress: _radarController.value,
                              ),
                              child: const SizedBox(
                                width: 220,
                                height: 220,
                              ),
                            );
                          },
                        ),
                        const SizedBox(height: 14),
                        Text(
                          _connecting
                              ? 'Connecting to live auction...'
                              : _events.isEmpty
                                  ? 'Searching for drivers...'
                                  : 'Bid update received',
                          style: Theme.of(context).textTheme.titleSmall?.copyWith(
                                fontWeight: FontWeight.w700,
                              ),
                          textAlign: TextAlign.center,
                        ),
                        if (_lastError != null && !_connecting) ...[
                          const SizedBox(height: 10),
                          Text(
                            _lastError!,
                            style: Theme.of(context).textTheme.bodySmall?.copyWith(
                                  color: Colors.redAccent,
                                  fontWeight: FontWeight.w600,
                                ),
                            textAlign: TextAlign.center,
                          ),
                          const SizedBox(height: 12),
                          PrimaryButton(
                            label: 'Retry',
                            onPressed: _connecting ? null : () => unawaited(_connect()),
                          ),
                        ],
                      ],
                    ),
                  ),
                  const SizedBox(height: 16),
                  Expanded(
                    child: GlassCard(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(
                            'Bids',
                            style: Theme.of(context).textTheme.labelLarge?.copyWith(
                                  fontWeight: FontWeight.w700,
                                ),
                          ),
                          const SizedBox(height: 12),
                          Expanded(
                            child: _events.isEmpty
                                ? Center(
                                    child: Text(
                                      'Waiting for bids...',
                                      style: Theme.of(context).textTheme.bodyMedium,
                                    ),
                                  )
                                : ListView.separated(
                                    itemCount: _events.length,
                                    separatorBuilder: (context, index) => const SizedBox(height: 10),
                                    itemBuilder: (context, index) {
                                      final event = _events[index];
                                      final rideId = _readString(event, const [
                                        'ride_uuid',
                                        'ride_id',
                                        'rideId',
                                        'auction_id',
                                        'auctionId',
                                      ]);
                                      final driverId =
                                          _readString(event, const ['driver_id', 'driverId']);
                                      final statusValue = _readString(
                                        event,
                                        const ['status', 'state', 'phase', 'type'],
                                      );
                                      final price = _readDouble(
                                        event,
                                        const [
                                          'bid_price',
                                          'bidPrice',
                                          'price',
                                          'fare',
                                          'fare_estimate',
                                          'customer_bid',
                                          'driver_floor',
                                        ],
                                      );

                                      final selected = index == _selectedIndex;

                                      final title = driverId != null
                                          ? 'Driver $driverId'
                                          : rideId != null
                                              ? 'Ride $rideId'
                                              : 'Bid update';
                                      final subtitleParts = <String>[];
                                      if (price != null) {
                                        subtitleParts.add('₹${price.toStringAsFixed(0)}');
                                      }
                                      if (statusValue != null) {
                                        subtitleParts.add(statusValue);
                                      }

                                      return InkWell(
                                        borderRadius: BorderRadius.circular(14),
                                        onTap: () {
                                          setState(() {
                                            _selectedIndex = index;
                                          });
                                        },
                                        child: Container(
                                          padding: const EdgeInsets.all(12),
                                          decoration: BoxDecoration(
                                            color: selected
                                                ? accent.withValues(alpha: 0.10)
                                                : Colors.white.withValues(alpha: 0.04),
                                            borderRadius: BorderRadius.circular(14),
                                            border: Border.all(
                                              color: selected
                                                  ? accent.withValues(alpha: 0.55)
                                                  : Colors.white.withValues(alpha: 0.12),
                                              width: 1,
                                            ),
                                          ),
                                          child: Row(
                                            children: [
                                              Expanded(
                                                child: Column(
                                                  crossAxisAlignment:
                                                      CrossAxisAlignment.start,
                                                  children: [
                                                    Text(
                                                      title,
                                                      style: Theme.of(context)
                                                          .textTheme
                                                          .titleSmall
                                                          ?.copyWith(
                                                            fontWeight:
                                                                FontWeight.w700,
                                                          ),
                                                    ),
                                                    const SizedBox(height: 4),
                                                    Text(
                                                      subtitleParts.isEmpty
                                                          ? 'Tap for details'
                                                          : subtitleParts.join(' • '),
                                                      style: Theme.of(context)
                                                          .textTheme
                                                          .bodySmall
                                                          ?.copyWith(
                                                            color: Colors.white
                                                                .withValues(
                                                              alpha: 0.78,
                                                            ),
                                                          ),
                                                    ),
                                                  ],
                                                ),
                                              ),
                                              const SizedBox(width: 8),
                                              IconButton(
                                                tooltip: 'Details',
                                                onPressed: () => unawaited(
                                                  _showEventDetails(event),
                                                ),
                                                icon: Icon(
                                                  Icons.code_rounded,
                                                  color: accent,
                                                ),
                                              ),
                                            ],
                                          ),
                                        ),
                                      );
                                    },
                                  ),
                          ),
                          const SizedBox(height: 12),
                          PrimaryButton(
                            label: 'Accept Selected Bid',
                            onPressed: selectedEvent == null ? null : _acceptSelected,
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _RadarPainter extends CustomPainter {
  _RadarPainter({required this.color, required this.progress});

  final Color color;
  final double progress;

  @override
  void paint(Canvas canvas, Size size) {
    final center = size.center(Offset.zero);
    final radius = size.shortestSide / 2;

    final fill = Paint()
      ..style = PaintingStyle.fill
      ..color = color.withValues(alpha: 0.06);

    canvas.drawCircle(center, radius, fill);

    final ringPaint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2;

    for (var i = 0; i < 3; i++) {
      final phase = (progress + i / 3) % 1.0;
      final ringRadius = radius * phase;
      ringPaint.color = color.withValues(alpha: (1.0 - phase) * 0.32);
      canvas.drawCircle(center, ringRadius, ringPaint);
    }

    final sweepPaint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3
      ..strokeCap = StrokeCap.round
      ..color = color.withValues(alpha: 0.7);

    final angle = (-math.pi / 2) + (progress * math.pi * 2);
    canvas.drawArc(
      Rect.fromCircle(center: center, radius: radius * 0.98),
      angle,
      math.pi / 5,
      false,
      sweepPaint,
    );

    canvas.drawCircle(
      center,
      4,
      Paint()..color = color.withValues(alpha: 0.9),
    );
  }

  @override
  bool shouldRepaint(covariant _RadarPainter oldDelegate) {
    return oldDelegate.progress != progress || oldDelegate.color != color;
  }
}
