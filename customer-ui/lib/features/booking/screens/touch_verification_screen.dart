import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

/// Touch Verification Screen
/// Apple-style proximity verification for ride pickup/drop and cargo delivery
class TouchVerificationScreen extends ConsumerStatefulWidget {
  final String sessionId;
  final String bookingId;
  final String purpose; // ride_pickup, ride_drop, cargo_pickup, cargo_delivery
  final String otherPartyName;
  final String? otherPartyRole; // driver, customer, sender, recipient

  const TouchVerificationScreen({
    super.key,
    required this.sessionId,
    required this.bookingId,
    required this.purpose,
    required this.otherPartyName,
    this.otherPartyRole,
  });

  @override
  ConsumerState<TouchVerificationScreen> createState() =>
      _TouchVerificationScreenState();
}

class _TouchVerificationScreenState
    extends ConsumerState<TouchVerificationScreen>
    with SingleTickerProviderStateMixin {
  late AnimationController _pulseController;
  late Animation<double> _pulseAnimation;
  
  TouchMode _selectedMode = TouchMode.nfc;
  TouchStatus _status = TouchStatus.waiting;
  int _remainingSeconds = 60;
  Timer? _countdownTimer;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _pulseController = AnimationController(
      duration: const Duration(milliseconds: 1500),
      vsync: this,
    )..repeat(reverse: true);
    
    _pulseAnimation = Tween<double>(begin: 1.0, end: 1.2).animate(
      CurvedAnimation(parent: _pulseController, curve: Curves.easeInOut),
    );
    
    _startCountdown();
    _initializeTouchMode();
  }

  @override
  void dispose() {
    _pulseController.dispose();
    _countdownTimer?.cancel();
    super.dispose();
  }

  void _startCountdown() {
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (_remainingSeconds <= 0) {
        timer.cancel();
        setState(() {
          _status = TouchStatus.expired;
        });
      } else {
        setState(() {
          _remainingSeconds--;
        });
      }
    });
  }

  void _initializeTouchMode() {
    // TODO: Check device capabilities and initialize NFC/BLE
    setState(() {
      _status = TouchStatus.ready;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: NavigateColors.customerBackground,
      appBar: AppBar(
        title: Text(_getTitle()),
        backgroundColor: NavigateColors.customerPrimary,
        foregroundColor: Colors.white,
        actions: [
          TextButton(
            onPressed: _showHelpDialog,
            child: const Text(
              'Help',
              style: TextStyle(color: Colors.white),
            ),
          ),
        ],
      ),
      body: Column(
        children: [
          // Status header
          _buildStatusHeader(),
          
          // Main content
          Expanded(
            child: _buildMainContent(),
          ),
          
          // Mode selector
          _buildModeSelector(),
          
          // Bottom actions
          _buildBottomActions(),
        ],
      ),
    );
  }

  Widget _buildStatusHeader() {
    Color statusColor;
    String statusText;
    IconData statusIcon;

    switch (_status) {
      case TouchStatus.waiting:
        statusColor = NavigateColors.warning;
        statusText = 'Waiting for ${widget.otherPartyName}...';
        statusIcon = Icons.hourglass_empty;
        break;
      case TouchStatus.ready:
        statusColor = NavigateColors.info;
        statusText = 'Ready to verify';
        statusIcon = Icons.touch_app;
        break;
      case TouchStatus.verifying:
        statusColor = NavigateColors.customerPrimary;
        statusText = 'Verifying...';
        statusIcon = Icons.sync;
        break;
      case TouchStatus.verified:
        statusColor = NavigateColors.success;
        statusText = 'Verified!';
        statusIcon = Icons.check_circle;
        break;
      case TouchStatus.failed:
        statusColor = NavigateColors.danger;
        statusText = 'Verification failed';
        statusIcon = Icons.error;
        break;
      case TouchStatus.expired:
        statusColor = NavigateColors.customerTextSecondary;
        statusText = 'Session expired';
        statusIcon = Icons.timer_off;
        break;
    }

    return Container(
      padding: const EdgeInsets.all(16),
      color: statusColor.withOpacity(0.1),
      child: Row(
        children: [
          Icon(statusIcon, color: statusColor),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              statusText,
              style: TextStyle(
                color: statusColor,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
          if (_status != TouchStatus.verified && _status != TouchStatus.expired)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              decoration: BoxDecoration(
                color: _remainingSeconds <= 10
                    ? NavigateColors.danger.withOpacity(0.1)
                    : Colors.white,
                borderRadius: BorderRadius.circular(20),
                border: Border.all(
                  color: _remainingSeconds <= 10
                      ? NavigateColors.danger
                      : Colors.grey.shade300,
                ),
              ),
              child: Text(
                '${_remainingSeconds}s',
                style: TextStyle(
                  fontWeight: FontWeight.bold,
                  color: _remainingSeconds <= 10
                      ? NavigateColors.danger
                      : NavigateColors.customerTextPrimary,
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildMainContent() {
    if (_status == TouchStatus.verified) {
      return _buildVerifiedContent();
    }
    
    if (_status == TouchStatus.expired) {
      return _buildExpiredContent();
    }
    
    if (_status == TouchStatus.failed) {
      return _buildFailedContent();
    }

    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          // Animated touch indicator
          AnimatedBuilder(
            animation: _pulseAnimation,
            builder: (context, child) {
              return Transform.scale(
                scale: _pulseAnimation.value,
                child: Container(
                  width: 180,
                  height: 180,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    gradient: RadialGradient(
                      colors: [
                        NavigateColors.customerPrimary.withOpacity(0.3),
                        NavigateColors.customerPrimary.withOpacity(0.1),
                        Colors.transparent,
                      ],
                    ),
                  ),
                  child: Center(
                    child: Container(
                      width: 120,
                      height: 120,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: NavigateColors.customerPrimary,
                        boxShadow: [
                          BoxShadow(
                            color: NavigateColors.customerPrimary.withOpacity(0.4),
                            blurRadius: 20,
                            spreadRadius: 5,
                          ),
                        ],
                      ),
                      child: Icon(
                        _getModeIcon(),
                        size: 48,
                        color: Colors.white,
                      ),
                    ),
                  ),
                ),
              );
            },
          ),
          const SizedBox(height: 32),
          
          // Instructions
          Text(
            _getInstructions(),
            style: const TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.w600,
            ),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 8),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 32),
            child: Text(
              _getSubInstructions(),
              style: TextStyle(
                color: NavigateColors.customerTextSecondary,
                fontSize: 14,
              ),
              textAlign: TextAlign.center,
            ),
          ),
          
          const SizedBox(height: 24),
          
          // Other party info
          Container(
            margin: const EdgeInsets.symmetric(horizontal: 32),
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: Colors.grey.shade200),
            ),
            child: Row(
              children: [
                CircleAvatar(
                  backgroundColor: NavigateColors.customerPrimary.withOpacity(0.1),
                  child: Icon(
                    _getOtherPartyIcon(),
                    color: NavigateColors.customerPrimary,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        widget.otherPartyName,
                        style: const TextStyle(fontWeight: FontWeight.w600),
                      ),
                      Text(
                        widget.otherPartyRole ?? 'Verifying party',
                        style: TextStyle(
                          color: NavigateColors.customerTextSecondary,
                          fontSize: 12,
                        ),
                      ),
                    ],
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: NavigateColors.success.withOpacity(0.1),
                    borderRadius: BorderRadius.circular(4),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Container(
                        width: 8,
                        height: 8,
                        decoration: BoxDecoration(
                          color: NavigateColors.success,
                          shape: BoxShape.circle,
                        ),
                      ),
                      const SizedBox(width: 4),
                      Text(
                        'Online',
                        style: TextStyle(
                          color: NavigateColors.success,
                          fontSize: 12,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildVerifiedContent() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            width: 120,
            height: 120,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: NavigateColors.success,
            ),
            child: const Icon(
              Icons.check,
              size: 64,
              color: Colors.white,
            ),
          ),
          const SizedBox(height: 24),
          const Text(
            'Verification Complete!',
            style: TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            _getVerifiedMessage(),
            style: TextStyle(
              color: NavigateColors.customerTextSecondary,
              fontSize: 16,
            ),
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
  }

  Widget _buildExpiredContent() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(
            Icons.timer_off,
            size: 80,
            color: NavigateColors.customerTextSecondary,
          ),
          const SizedBox(height: 24),
          const Text(
            'Session Expired',
            style: TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            'The verification session has timed out.\nPlease request a new session.',
            style: TextStyle(
              color: NavigateColors.customerTextSecondary,
              fontSize: 16,
            ),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 24),
          ElevatedButton(
            onPressed: _requestNewSession,
            style: ElevatedButton.styleFrom(
              backgroundColor: NavigateColors.customerPrimary,
              foregroundColor: Colors.white,
            ),
            child: const Text('Request New Session'),
          ),
        ],
      ),
    );
  }

  Widget _buildFailedContent() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(
            Icons.error_outline,
            size: 80,
            color: NavigateColors.danger,
          ),
          const SizedBox(height: 24),
          const Text(
            'Verification Failed',
            style: TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            _errorMessage ?? 'Something went wrong. Please try again.',
            style: TextStyle(
              color: NavigateColors.customerTextSecondary,
              fontSize: 16,
            ),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 24),
          ElevatedButton(
            onPressed: _retryVerification,
            style: ElevatedButton.styleFrom(
              backgroundColor: NavigateColors.customerPrimary,
              foregroundColor: Colors.white,
            ),
            child: const Text('Try Again'),
          ),
        ],
      ),
    );
  }

  Widget _buildModeSelector() {
    if (_status == TouchStatus.verified || _status == TouchStatus.expired) {
      return const SizedBox.shrink();
    }

    return Container(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Verification Mode',
            style: TextStyle(
              fontWeight: FontWeight.w600,
              color: NavigateColors.customerTextSecondary,
            ),
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              _buildModeOption(TouchMode.nfc, 'NFC', Icons.nfc),
              const SizedBox(width: 8),
              _buildModeOption(TouchMode.ble, 'Bluetooth', Icons.bluetooth),
              const SizedBox(width: 8),
              _buildModeOption(TouchMode.qr, 'QR Code', Icons.qr_code),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildModeOption(TouchMode mode, String label, IconData icon) {
    final isSelected = _selectedMode == mode;
    
    return Expanded(
      child: GestureDetector(
        onTap: () {
          setState(() {
            _selectedMode = mode;
          });
        },
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 12),
          decoration: BoxDecoration(
            color: isSelected
                ? NavigateColors.customerPrimary.withOpacity(0.1)
                : Colors.white,
            borderRadius: BorderRadius.circular(8),
            border: Border.all(
              color: isSelected
                  ? NavigateColors.customerPrimary
                  : Colors.grey.shade300,
            ),
          ),
          child: Column(
            children: [
              Icon(
                icon,
                color: isSelected
                    ? NavigateColors.customerPrimary
                    : NavigateColors.customerTextSecondary,
              ),
              const SizedBox(height: 4),
              Text(
                label,
                style: TextStyle(
                  fontSize: 12,
                  color: isSelected
                      ? NavigateColors.customerPrimary
                      : NavigateColors.customerTextSecondary,
                  fontWeight: isSelected ? FontWeight.w600 : FontWeight.normal,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildBottomActions() {
    if (_status == TouchStatus.verified) {
      return Container(
        padding: const EdgeInsets.all(16),
        child: SafeArea(
          child: SizedBox(
            width: double.infinity,
            child: ElevatedButton(
              onPressed: () => context.go('/'),
              style: ElevatedButton.styleFrom(
                backgroundColor: NavigateColors.success,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(vertical: 16),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
              ),
              child: const Text(
                'Continue',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ),
          ),
        ),
      );
    }

    return Container(
      padding: const EdgeInsets.all(16),
      child: SafeArea(
        child: Row(
          children: [
            Expanded(
              child: OutlinedButton(
                onPressed: _cancelVerification,
                style: OutlinedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                child: const Text('Cancel'),
              ),
            ),
            const SizedBox(width: 16),
            Expanded(
              flex: 2,
              child: ElevatedButton(
                onPressed: _status == TouchStatus.ready ? _simulateVerification : null,
                style: ElevatedButton.styleFrom(
                  backgroundColor: NavigateColors.customerPrimary,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                child: Text(
                  _selectedMode == TouchMode.qr ? 'Show QR Code' : 'Start Touch',
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  String _getTitle() {
    switch (widget.purpose) {
      case 'ride_pickup':
        return 'Verify Pickup';
      case 'ride_drop':
        return 'Verify Drop';
      case 'cargo_pickup':
        return 'Verify Cargo Pickup';
      case 'cargo_delivery':
        return 'Verify Delivery';
      default:
        return 'Touch Verification';
    }
  }

  IconData _getModeIcon() {
    switch (_selectedMode) {
      case TouchMode.nfc:
        return Icons.nfc;
      case TouchMode.ble:
        return Icons.bluetooth;
      case TouchMode.qr:
        return Icons.qr_code;
    }
  }

  String _getInstructions() {
    switch (_selectedMode) {
      case TouchMode.nfc:
        return 'Touch phones back-to-back';
      case TouchMode.ble:
        return 'Keep phones within 2 meters';
      case TouchMode.qr:
        return 'Scan QR code';
    }
  }

  String _getSubInstructions() {
    switch (_selectedMode) {
      case TouchMode.nfc:
        return 'Hold your phone against ${widget.otherPartyName}\'s phone for 2 seconds';
      case TouchMode.ble:
        return 'Ensure Bluetooth is enabled on both devices';
      case TouchMode.qr:
        return 'Show your QR code or scan ${widget.otherPartyName}\'s code';
    }
  }

  IconData _getOtherPartyIcon() {
    switch (widget.otherPartyRole) {
      case 'driver':
        return Icons.drive_eta;
      case 'customer':
        return Icons.person;
      case 'sender':
        return Icons.inventory;
      case 'recipient':
        return Icons.person_pin;
      default:
        return Icons.person;
    }
  }

  String _getVerifiedMessage() {
    switch (widget.purpose) {
      case 'ride_pickup':
        return 'Ride started. Have a safe journey!';
      case 'ride_drop':
        return 'Ride completed. Payment processing.';
      case 'cargo_pickup':
        return 'Cargo received. Proceeding to delivery.';
      case 'cargo_delivery':
        return 'Delivery confirmed. Proof generated.';
      default:
        return 'Verification successful.';
    }
  }

  void _showHelpDialog() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('How Touch Verification Works'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _buildHelpItem(Icons.nfc, 'NFC', 'Touch phones back-to-back. Works within 4cm.'),
            const SizedBox(height: 12),
            _buildHelpItem(Icons.bluetooth, 'Bluetooth', 'Keep phones within 2 meters. Enable Bluetooth.'),
            const SizedBox(height: 12),
            _buildHelpItem(Icons.qr_code, 'QR Code', 'Scan the other party\'s QR code or show yours.'),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Got it'),
          ),
        ],
      ),
    );
  }

  Widget _buildHelpItem(IconData icon, String title, String description) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 24, color: NavigateColors.customerPrimary),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: const TextStyle(fontWeight: FontWeight.bold)),
              Text(
                description,
                style: TextStyle(
                  fontSize: 12,
                  color: NavigateColors.customerTextSecondary,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  void _simulateVerification() {
    setState(() {
      _status = TouchStatus.verifying;
    });
    
    // Simulate verification delay
    Future.delayed(const Duration(seconds: 2), () {
      if (mounted) {
        setState(() {
          _status = TouchStatus.verified;
        });
        _countdownTimer?.cancel();
      }
    });
  }

  void _requestNewSession() {
    setState(() {
      _remainingSeconds = 60;
      _status = TouchStatus.ready;
    });
    _startCountdown();
  }

  void _retryVerification() {
    setState(() {
      _status = TouchStatus.ready;
      _errorMessage = null;
    });
  }

  void _cancelVerification() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Cancel Verification?'),
        content: const Text('Are you sure you want to cancel this verification?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('No'),
          ),
          TextButton(
            onPressed: () {
              Navigator.pop(context);
              context.pop();
            },
            child: Text(
              'Yes, Cancel',
              style: TextStyle(color: NavigateColors.danger),
            ),
          ),
        ],
      ),
    );
  }
}

enum TouchMode { nfc, ble, qr }

enum TouchStatus { waiting, ready, verifying, verified, failed, expired }
