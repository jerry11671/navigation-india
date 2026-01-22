import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

/// Driver Booking Request Screen
/// Shows incoming booking request with customer details, verification requirements,
/// and compliance checks for Phase 3-5 bookings
class BookingRequestScreen extends ConsumerStatefulWidget {
  final String bookingId;
  final Map<String, dynamic> bookingData;

  const BookingRequestScreen({
    super.key,
    required this.bookingId,
    required this.bookingData,
  });

  @override
  ConsumerState<BookingRequestScreen> createState() =>
      _BookingRequestScreenState();
}

class _BookingRequestScreenState extends ConsumerState<BookingRequestScreen> {
  bool _purposeAcknowledged = false;
  bool _documentsVerified = false;
  bool _isLoading = false;
  String? _rejectReason;

  // Extract data from booking
  String get _vehicleName => widget.bookingData['vehicle_name'] ?? 'Vehicle';
  int get _phase => widget.bookingData['phase'] ?? 1;
  double get _fare => (widget.bookingData['fare'] ?? 0).toDouble();
  double get _distance => (widget.bookingData['distance_km'] ?? 0).toDouble();
  String get _customerName => widget.bookingData['customer_name'] ?? 'Customer';
  String get _pickupAddress => widget.bookingData['pickup_address'] ?? 'Pickup';
  String get _dropAddress => widget.bookingData['drop_address'] ?? 'Drop';
  bool get _isAuction => widget.bookingData['is_auction'] ?? false;
  double? get _bidAmount => widget.bookingData['bid_amount']?.toDouble();
  
  // Phase 3+ specific
  String? get _cargoDescription => widget.bookingData['cargo_description'];
  double? get _cargoValue => widget.bookingData['cargo_value']?.toDouble();
  String? get _recipientName => widget.bookingData['recipient_name'];
  bool get _needsEwayBill => (_cargoValue ?? 0) > 50000;
  
  // Verification requirements
  bool get _requiresPurposeAck => _phase >= 3;
  bool get _requiresDocVerify => _phase >= 3;
  bool get _canReject => _phase >= 3;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: NavigateColors.driverBackground,
      appBar: AppBar(
        title: const Text('New Booking Request'),
        backgroundColor: NavigateColors.driverPrimary,
        foregroundColor: Colors.white,
      ),
      body: SingleChildScrollView(
        child: Column(
          children: [
            // Fare header
            _buildFareHeader(),
            
            // Route info
            _buildRouteCard(),
            
            // Customer info
            _buildCustomerCard(),
            
            // Cargo details (Phase 3)
            if (_phase == 3) _buildCargoCard(),
            
            // Verification requirements
            if (_requiresPurposeAck || _requiresDocVerify)
              _buildVerificationCard(),
            
            // Compliance warnings
            if (_needsEwayBill) _buildComplianceWarning(),
            
            const SizedBox(height: 100), // Space for bottom bar
          ],
        ),
      ),
      bottomNavigationBar: _buildBottomBar(),
    );
  }

  Widget _buildFareHeader() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [
            NavigateColors.driverPrimary,
            NavigateColors.driverPrimaryLight,
          ],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
      ),
      child: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    _vehicleName,
                    style: const TextStyle(
                      color: Colors.white70,
                      fontSize: 14,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '₹${_fare.toStringAsFixed(0)}',
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 32,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ],
              ),
              Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 6,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.white.withOpacity(0.2),
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: Text(
                      'Phase $_phase',
                      style: const TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    '${_distance.toStringAsFixed(1)} km',
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 16,
                    ),
                  ),
                ],
              ),
            ],
          ),
          if (_isAuction && _bidAmount != null) ...[
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.white.withOpacity(0.1),
                borderRadius: BorderRadius.circular(8),
              ),
              child: Row(
                children: [
                  const Icon(Icons.gavel, color: Colors.white, size: 20),
                  const SizedBox(width: 8),
                  Text(
                    'Auction Bid: ₹${_bidAmount!.toStringAsFixed(0)}',
                    style: const TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildRouteCard() {
    return Card(
      margin: const EdgeInsets.all(16),
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: Colors.grey.shade200),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            Column(
              children: [
                Container(
                  width: 12,
                  height: 12,
                  decoration: BoxDecoration(
                    color: NavigateColors.success,
                    shape: BoxShape.circle,
                  ),
                ),
                Container(
                  width: 2,
                  height: 40,
                  color: Colors.grey.shade300,
                ),
                Container(
                  width: 12,
                  height: 12,
                  decoration: BoxDecoration(
                    color: NavigateColors.danger,
                    shape: BoxShape.circle,
                  ),
                ),
              ],
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'PICKUP',
                    style: TextStyle(
                      fontSize: 10,
                      color: NavigateColors.driverTextSecondary,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  Text(
                    _pickupAddress,
                    style: const TextStyle(fontWeight: FontWeight.w500),
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'DROP',
                    style: TextStyle(
                      fontSize: 10,
                      color: NavigateColors.driverTextSecondary,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  Text(
                    _dropAddress,
                    style: const TextStyle(fontWeight: FontWeight.w500),
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildCustomerCard() {
    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 16),
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: Colors.grey.shade200),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            CircleAvatar(
              radius: 24,
              backgroundColor: NavigateColors.driverPrimary.withOpacity(0.1),
              child: Icon(
                Icons.person,
                color: NavigateColors.driverPrimary,
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    _customerName,
                    style: const TextStyle(
                      fontWeight: FontWeight.w600,
                      fontSize: 16,
                    ),
                  ),
                  Row(
                    children: [
                      Icon(
                        Icons.verified,
                        size: 14,
                        color: NavigateColors.success,
                      ),
                      const SizedBox(width: 4),
                      Text(
                        'Verified Customer',
                        style: TextStyle(
                          color: NavigateColors.driverTextSecondary,
                          fontSize: 12,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            IconButton(
              onPressed: () {
                // TODO: Call customer
              },
              icon: Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: NavigateColors.driverPrimary.withOpacity(0.1),
                  shape: BoxShape.circle,
                ),
                child: Icon(
                  Icons.phone,
                  color: NavigateColors.driverPrimary,
                  size: 20,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildCargoCard() {
    return Card(
      margin: const EdgeInsets.all(16),
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: NavigateColors.segmentLcv.withOpacity(0.3)),
      ),
      color: NavigateColors.segmentLcv.withOpacity(0.05),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(Icons.inventory_2, color: NavigateColors.segmentLcv),
                const SizedBox(width: 8),
                const Text(
                  'Cargo Details',
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    fontSize: 16,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            if (_cargoDescription != null) ...[
              Text(
                'Description',
                style: TextStyle(
                  fontSize: 12,
                  color: NavigateColors.driverTextSecondary,
                ),
              ),
              Text(
                _cargoDescription!,
                style: const TextStyle(fontWeight: FontWeight.w500),
              ),
              const SizedBox(height: 8),
            ],
            if (_cargoValue != null) ...[
              Text(
                'Declared Value',
                style: TextStyle(
                  fontSize: 12,
                  color: NavigateColors.driverTextSecondary,
                ),
              ),
              Text(
                '₹${_cargoValue!.toStringAsFixed(0)}',
                style: const TextStyle(
                  fontWeight: FontWeight.bold,
                  fontSize: 18,
                ),
              ),
              const SizedBox(height: 8),
            ],
            if (_recipientName != null) ...[
              const Divider(),
              Row(
                children: [
                  Icon(
                    Icons.person_pin,
                    color: NavigateColors.driverTextSecondary,
                    size: 20,
                  ),
                  const SizedBox(width: 8),
                  Text(
                    'Deliver to: $_recipientName',
                    style: const TextStyle(fontWeight: FontWeight.w500),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildVerificationCard() {
    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 16),
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: NavigateColors.warning.withOpacity(0.3)),
      ),
      color: NavigateColors.warning.withOpacity(0.05),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(Icons.verified_user, color: NavigateColors.warning),
                const SizedBox(width: 8),
                const Text(
                  'Verification Required',
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    fontSize: 16,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            
            // Purpose acknowledgment
            if (_requiresPurposeAck)
              CheckboxListTile(
                value: _purposeAcknowledged,
                onChanged: (value) {
                  setState(() {
                    _purposeAcknowledged = value ?? false;
                  });
                },
                title: const Text('I understand the booking purpose'),
                subtitle: Text(
                  'Customer has provided valid reason for this booking',
                  style: TextStyle(
                    fontSize: 12,
                    color: NavigateColors.driverTextSecondary,
                  ),
                ),
                controlAffinity: ListTileControlAffinity.leading,
                contentPadding: EdgeInsets.zero,
                activeColor: NavigateColors.driverPrimary,
              ),
            
            // Document verification
            if (_requiresDocVerify)
              CheckboxListTile(
                value: _documentsVerified,
                onChanged: (value) {
                  setState(() {
                    _documentsVerified = value ?? false;
                  });
                },
                title: const Text('Customer documents verified'),
                subtitle: Text(
                  'I will verify customer ID at pickup',
                  style: TextStyle(
                    fontSize: 12,
                    color: NavigateColors.driverTextSecondary,
                  ),
                ),
                controlAffinity: ListTileControlAffinity.leading,
                contentPadding: EdgeInsets.zero,
                activeColor: NavigateColors.driverPrimary,
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildComplianceWarning() {
    return Container(
      margin: const EdgeInsets.all(16),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: NavigateColors.danger.withOpacity(0.1),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: NavigateColors.danger),
      ),
      child: Row(
        children: [
          Icon(Icons.warning, color: NavigateColors.danger, size: 32),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'E-way Bill Required',
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    color: NavigateColors.danger,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  'Cargo value exceeds ₹50,000. Verify E-way bill before pickup.',
                  style: TextStyle(
                    fontSize: 12,
                    color: NavigateColors.driverTextSecondary,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildBottomBar() {
    final canAccept = !_requiresPurposeAck || _purposeAcknowledged;
    final canAcceptDocs = !_requiresDocVerify || _documentsVerified;
    final isReady = canAccept && canAcceptDocs;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.1),
            blurRadius: 8,
            offset: const Offset(0, -2),
          ),
        ],
      ),
      child: SafeArea(
        child: Row(
          children: [
            // Reject button (Phase 3+)
            if (_canReject)
              Expanded(
                child: OutlinedButton(
                  onPressed: _isLoading ? null : _showRejectDialog,
                  style: OutlinedButton.styleFrom(
                    foregroundColor: NavigateColors.danger,
                    side: BorderSide(color: NavigateColors.danger),
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                  child: const Text('Reject'),
                ),
              ),
            if (_canReject) const SizedBox(width: 12),
            
            // Accept button
            Expanded(
              flex: 2,
              child: ElevatedButton(
                onPressed: _isLoading || !isReady ? null : _acceptBooking,
                style: ElevatedButton.styleFrom(
                  backgroundColor: NavigateColors.driverPrimary,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                child: _isLoading
                    ? const SizedBox(
                        height: 20,
                        width: 20,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          valueColor: AlwaysStoppedAnimation<Color>(Colors.white),
                        ),
                      )
                    : Text(
                        isReady ? 'Accept Booking' : 'Complete Verification',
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

  void _showRejectDialog() {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (context) => Padding(
        padding: EdgeInsets.only(
          bottom: MediaQuery.of(context).viewInsets.bottom,
        ),
        child: Container(
          padding: const EdgeInsets.all(20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Reject Booking',
                style: TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                'Select a reason for rejection. Serious concerns will be flagged for review.',
                style: TextStyle(
                  color: NavigateColors.driverTextSecondary,
                ),
              ),
              const SizedBox(height: 16),
              
              _buildRejectOption(
                'incomplete_documents',
                'Incomplete Documents',
                'Customer cannot provide required documents',
                Icons.description,
              ),
              _buildRejectOption(
                'suspicious_cargo',
                'Suspicious Cargo',
                'Cargo appears suspicious or undeclared',
                Icons.warning,
                isSerious: true,
              ),
              _buildRejectOption(
                'customer_uncooperative',
                'Customer Uncooperative',
                'Customer is not cooperating with verification',
                Icons.person_off,
              ),
              _buildRejectOption(
                'legal_compliance_concern',
                'Legal Compliance Concern',
                'Potential legal or regulatory issue',
                Icons.gavel,
                isSerious: true,
              ),
              _buildRejectOption(
                'overweight_oversize',
                'Overweight/Oversize',
                'Cargo exceeds vehicle capacity',
                Icons.scale,
              ),
              
              const SizedBox(height: 16),
              
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: _rejectReason != null ? _rejectBooking : null,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: NavigateColors.danger,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                  child: const Text('Confirm Rejection'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildRejectOption(
    String value,
    String title,
    String subtitle,
    IconData icon, {
    bool isSerious = false,
  }) {
    final isSelected = _rejectReason == value;
    
    return GestureDetector(
      onTap: () {
        setState(() {
          _rejectReason = value;
        });
        Navigator.pop(context);
        _showRejectDialog(); // Reopen to show selection
      },
      child: Container(
        margin: const EdgeInsets.only(bottom: 8),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: isSelected
              ? NavigateColors.danger.withOpacity(0.1)
              : Colors.grey.shade50,
          borderRadius: BorderRadius.circular(8),
          border: Border.all(
            color: isSelected ? NavigateColors.danger : Colors.grey.shade200,
          ),
        ),
        child: Row(
          children: [
            Icon(
              icon,
              color: isSerious ? NavigateColors.danger : NavigateColors.driverTextSecondary,
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Text(
                        title,
                        style: const TextStyle(fontWeight: FontWeight.w600),
                      ),
                      if (isSerious) ...[
                        const SizedBox(width: 8),
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 6,
                            vertical: 2,
                          ),
                          decoration: BoxDecoration(
                            color: NavigateColors.danger,
                            borderRadius: BorderRadius.circular(4),
                          ),
                          child: const Text(
                            'FLAGGED',
                            style: TextStyle(
                              color: Colors.white,
                              fontSize: 10,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                  Text(
                    subtitle,
                    style: TextStyle(
                      fontSize: 12,
                      color: NavigateColors.driverTextSecondary,
                    ),
                  ),
                ],
              ),
            ),
            if (isSelected)
              Icon(Icons.check_circle, color: NavigateColors.danger),
          ],
        ),
      ),
    );
  }

  void _acceptBooking() async {
    setState(() {
      _isLoading = true;
    });

    try {
      // TODO: Call API to accept booking
      await Future.delayed(const Duration(seconds: 1));
      
      if (mounted) {
        // Navigate to touch verification
        context.push('/touch-verification', extra: {
          'sessionId': 'TCH${widget.bookingId}',
          'bookingId': widget.bookingId,
          'purpose': _phase == 3 ? 'cargo_pickup' : 'ride_pickup',
          'otherPartyName': _customerName,
          'otherPartyRole': 'customer',
        });
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Error: $e'),
            backgroundColor: NavigateColors.danger,
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  void _rejectBooking() async {
    if (_rejectReason == null) return;

    Navigator.pop(context); // Close bottom sheet
    
    setState(() {
      _isLoading = true;
    });

    try {
      // TODO: Call API to reject booking
      await Future.delayed(const Duration(seconds: 1));
      
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Booking rejected. Thank you for protecting our reputation.'),
          ),
        );
        context.pop();
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Error: $e'),
            backgroundColor: NavigateColors.danger,
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }
}
