import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// SOS Emergency Screen
/// One-tap emergency trigger with location sharing
class SOSScreen extends ConsumerStatefulWidget {
  final String bookingId;
  final String? driverName;
  final String? vehicleNumber;

  const SOSScreen({
    super.key,
    required this.bookingId,
    this.driverName,
    this.vehicleNumber,
  });

  @override
  ConsumerState<SOSScreen> createState() => _SOSScreenState();
}

class _SOSScreenState extends ConsumerState<SOSScreen>
    with SingleTickerProviderStateMixin {
  late AnimationController _pulseController;
  late Animation<double> _pulseAnimation;

  bool _sosTriggered = false;
  bool _isTriggering = false;
  String? _sosId;
  String _status = 'ready';
  int _holdProgress = 0;

  final List<_SOSOption> _sosOptions = [
    _SOSOption(
      type: 'medical',
      icon: Icons.medical_services,
      label: 'Medical Emergency',
      color: Colors.red,
    ),
    _SOSOption(
      type: 'accident',
      icon: Icons.car_crash,
      label: 'Accident',
      color: Colors.orange,
    ),
    _SOSOption(
      type: 'harassment',
      icon: Icons.warning,
      label: 'Harassment',
      color: Colors.purple,
    ),
    _SOSOption(
      type: 'unsafe_driver',
      icon: Icons.person_off,
      label: 'Unsafe Driver',
      color: Colors.amber,
    ),
    _SOSOption(
      type: 'theft',
      icon: Icons.money_off,
      label: 'Theft',
      color: Colors.brown,
    ),
    _SOSOption(
      type: 'other',
      icon: Icons.help,
      label: 'Other Emergency',
      color: Colors.grey,
    ),
  ];

  @override
  void initState() {
    super.initState();
    _pulseController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1500),
    )..repeat(reverse: true);

    _pulseAnimation = Tween<double>(begin: 1.0, end: 1.15).animate(
      CurvedAnimation(parent: _pulseController, curve: Curves.easeInOut),
    );
  }

  @override
  void dispose() {
    _pulseController.dispose();
    super.dispose();
  }

  Future<void> _triggerSOS(String sosType) async {
    if (_isTriggering) return;

    setState(() {
      _isTriggering = true;
      _status = 'triggering';
    });

    // Haptic feedback
    HapticFeedback.heavyImpact();

    try {
      // TODO: Call SOS API
      // final response = await ref.read(sosServiceProvider).triggerSOS(
      //   bookingId: widget.bookingId,
      //   sosType: sosType,
      // );

      await Future.delayed(const Duration(seconds: 2));

      setState(() {
        _sosTriggered = true;
        _sosId = 'SOS${DateTime.now().millisecondsSinceEpoch}';
        _status = 'triggered';
      });

      // Vibrate pattern for confirmation
      HapticFeedback.vibrate();
    } catch (e) {
      setState(() {
        _status = 'error';
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Error triggering SOS: $e'),
            backgroundColor: Colors.red,
          ),
        );
      }
    } finally {
      setState(() => _isTriggering = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0F0F1A),
      appBar: AppBar(
        title: const Text('Emergency SOS'),
        backgroundColor: Colors.red.shade900,
        foregroundColor: Colors.white,
      ),
      body: _sosTriggered ? _buildSOSTriggeredView() : _buildSOSOptionsView(),
    );
  }

  Widget _buildSOSOptionsView() {
    return Column(
      children: [
        // Warning banner
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(16),
          color: Colors.red.shade900,
          child: const Column(
            children: [
              Icon(Icons.warning_amber, color: Colors.white, size: 32),
              SizedBox(height: 8),
              Text(
                'SELECT EMERGENCY TYPE',
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 18,
                  fontWeight: FontWeight.bold,
                ),
              ),
              SizedBox(height: 4),
              Text(
                'Help will be dispatched immediately',
                style: TextStyle(color: Colors.white70, fontSize: 12),
              ),
            ],
          ),
        ),

        // Booking info
        if (widget.driverName != null || widget.vehicleNumber != null)
          Container(
            margin: const EdgeInsets.all(16),
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: const Color(0xFF1A1A2E),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Row(
              children: [
                const Icon(Icons.directions_car, color: Colors.white54),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      if (widget.driverName != null)
                        Text(
                          widget.driverName!,
                          style: const TextStyle(
                            color: Colors.white,
                            fontWeight: FontWeight.w500,
                          ),
                        ),
                      if (widget.vehicleNumber != null)
                        Text(
                          widget.vehicleNumber!,
                          style: const TextStyle(color: Colors.white54, fontSize: 12),
                        ),
                    ],
                  ),
                ),
                Text(
                  'Booking: ${widget.bookingId.substring(0, 8)}...',
                  style: const TextStyle(color: Colors.white38, fontSize: 10),
                ),
              ],
            ),
          ),

        // SOS Options Grid
        Expanded(
          child: GridView.builder(
            padding: const EdgeInsets.all(16),
            gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 2,
              crossAxisSpacing: 12,
              mainAxisSpacing: 12,
              childAspectRatio: 1.2,
            ),
            itemCount: _sosOptions.length,
            itemBuilder: (context, index) {
              final option = _sosOptions[index];
              return _buildSOSOptionCard(option);
            },
          ),
        ),

        // Quick SOS Button
        Padding(
          padding: const EdgeInsets.all(16),
          child: ScaleTransition(
            scale: _pulseAnimation,
            child: GestureDetector(
              onTap: () => _triggerSOS('other'),
              child: Container(
                width: 120,
                height: 120,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: Colors.red,
                  boxShadow: [
                    BoxShadow(
                      color: Colors.red.withOpacity(0.5),
                      blurRadius: 20,
                      spreadRadius: 5,
                    ),
                  ],
                ),
                child: const Center(
                  child: Text(
                    'SOS',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 32,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),

        // Instructions
        Padding(
          padding: const EdgeInsets.only(bottom: 24),
          child: Text(
            'Tap SOS button or select emergency type above',
            style: TextStyle(color: Colors.white.withOpacity(0.5), fontSize: 12),
          ),
        ),
      ],
    );
  }

  Widget _buildSOSOptionCard(_SOSOption option) {
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: _isTriggering ? null : () => _triggerSOS(option.type),
        borderRadius: BorderRadius.circular(12),
        child: Container(
          decoration: BoxDecoration(
            color: const Color(0xFF1A1A2E),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: option.color.withOpacity(0.3)),
          ),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: option.color.withOpacity(0.2),
                  shape: BoxShape.circle,
                ),
                child: Icon(option.icon, color: option.color, size: 28),
              ),
              const SizedBox(height: 8),
              Text(
                option.label,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 12,
                  fontWeight: FontWeight.w500,
                ),
                textAlign: TextAlign.center,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildSOSTriggeredView() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            // Animated check
            Container(
              width: 120,
              height: 120,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: Colors.green.withOpacity(0.2),
                border: Border.all(color: Colors.green, width: 3),
              ),
              child: const Icon(
                Icons.check,
                color: Colors.green,
                size: 60,
              ),
            ),
            const SizedBox(height: 32),

            const Text(
              'HELP IS ON THE WAY',
              style: TextStyle(
                color: Colors.white,
                fontSize: 24,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 8),

            Text(
              'SOS ID: $_sosId',
              style: TextStyle(
                color: Colors.white.withOpacity(0.6),
                fontSize: 14,
              ),
            ),
            const SizedBox(height: 24),

            // Status updates
            _buildStatusItem(
              icon: Icons.location_on,
              label: 'Location shared with support team',
              isComplete: true,
            ),
            _buildStatusItem(
              icon: Icons.support_agent,
              label: 'Support team notified',
              isComplete: true,
            ),
            _buildStatusItem(
              icon: Icons.family_restroom,
              label: 'Emergency contacts alerted',
              isComplete: true,
            ),
            _buildStatusItem(
              icon: Icons.local_police,
              label: 'Police notified (if critical)',
              isComplete: false,
            ),

            const SizedBox(height: 32),

            // Call support button
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                onPressed: () {
                  // TODO: Call support
                },
                icon: const Icon(Icons.phone),
                label: const Text('Call Support Now'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: Colors.green,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 16),
                ),
              ),
            ),
            const SizedBox(height: 12),

            // Cancel SOS (if false alarm)
            TextButton(
              onPressed: () {
                showDialog(
                  context: context,
                  builder: (context) => AlertDialog(
                    backgroundColor: const Color(0xFF1A1A2E),
                    title: const Text(
                      'Cancel SOS?',
                      style: TextStyle(color: Colors.white),
                    ),
                    content: const Text(
                      'Only cancel if this was a false alarm. Misuse of SOS may result in account suspension.',
                      style: TextStyle(color: Colors.white70),
                    ),
                    actions: [
                      TextButton(
                        onPressed: () => Navigator.pop(context),
                        child: const Text('Keep Active'),
                      ),
                      TextButton(
                        onPressed: () {
                          Navigator.pop(context);
                          Navigator.pop(context);
                        },
                        child: const Text(
                          'Cancel SOS',
                          style: TextStyle(color: Colors.red),
                        ),
                      ),
                    ],
                  ),
                );
              },
              child: const Text(
                'Cancel SOS (False Alarm)',
                style: TextStyle(color: Colors.red),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStatusItem({
    required IconData icon,
    required String label,
    required bool isComplete,
  }) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Row(
        children: [
          Icon(
            isComplete ? Icons.check_circle : Icons.radio_button_unchecked,
            color: isComplete ? Colors.green : Colors.white38,
            size: 20,
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              label,
              style: TextStyle(
                color: isComplete ? Colors.white : Colors.white54,
                fontSize: 14,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _SOSOption {
  final String type;
  final IconData icon;
  final String label;
  final Color color;

  _SOSOption({
    required this.type,
    required this.icon,
    required this.label,
    required this.color,
  });
}
