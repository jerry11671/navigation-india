import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

import '../controllers/unified_booking_controller.dart';
import '../models/vehicle_model.dart';

/// Cargo Details Screen
/// Collects cargo information and recipient details for Phase 3 bookings
class CargoDetailsScreen extends ConsumerStatefulWidget {
  final String vehicleId;
  final double? pickupLat;
  final double? pickupLng;
  final double? dropLat;
  final double? dropLng;

  const CargoDetailsScreen({
    super.key,
    required this.vehicleId,
    this.pickupLat,
    this.pickupLng,
    this.dropLat,
    this.dropLng,
  });

  @override
  ConsumerState<CargoDetailsScreen> createState() => _CargoDetailsScreenState();
}

class _CargoDetailsScreenState extends ConsumerState<CargoDetailsScreen> {
  final _formKey = GlobalKey<FormState>();
  
  // Cargo details
  final _descriptionController = TextEditingController();
  final _valueController = TextEditingController();
  final _weightController = TextEditingController();
  
  // Recipient details
  final _recipientNameController = TextEditingController();
  final _recipientPhoneController = TextEditingController();
  final _alternatePhoneController = TextEditingController();
  final _deliveryInstructionsController = TextEditingController();
  
  String _relationship = 'other';
  bool _otpFallback = false;
  bool _isLoading = false;
  
  // E-way bill warning
  bool get _needsEwayBill {
    final value = double.tryParse(_valueController.text) ?? 0;
    return value > 50000;
  }

  @override
  void dispose() {
    _descriptionController.dispose();
    _valueController.dispose();
    _weightController.dispose();
    _recipientNameController.dispose();
    _recipientPhoneController.dispose();
    _alternatePhoneController.dispose();
    _deliveryInstructionsController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: NavigateColors.customerBackground,
      appBar: AppBar(
        title: const Text('Cargo Details'),
        backgroundColor: NavigateColors.customerPrimary,
        foregroundColor: Colors.white,
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Cargo Information Section
            _buildSectionHeader('Cargo Information', Icons.inventory_2),
            const SizedBox(height: 12),
            _buildCargoInfoCard(),
            
            const SizedBox(height: 24),
            
            // Recipient Section
            _buildSectionHeader('Recipient Details', Icons.person),
            const SizedBox(height: 12),
            _buildRecipientCard(),
            
            const SizedBox(height: 24),
            
            // E-way Bill Warning
            if (_needsEwayBill) _buildEwayWarning(),
            
            const SizedBox(height: 24),
            
            // Compliance Notice
            _buildComplianceNotice(),
            
            const SizedBox(height: 32),
          ],
        ),
      ),
      bottomNavigationBar: _buildBottomBar(),
    );
  }

  Widget _buildSectionHeader(String title, IconData icon) {
    return Row(
      children: [
        Container(
          padding: const EdgeInsets.all(8),
          decoration: BoxDecoration(
            color: NavigateColors.customerPrimary.withOpacity(0.1),
            borderRadius: BorderRadius.circular(8),
          ),
          child: Icon(
            icon,
            color: NavigateColors.customerPrimary,
            size: 20,
          ),
        ),
        const SizedBox(width: 12),
        Text(
          title,
          style: const TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.bold,
          ),
        ),
      ],
    );
  }

  Widget _buildCargoInfoCard() {
    return Card(
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: Colors.grey.shade200),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            // Description
            TextFormField(
              controller: _descriptionController,
              decoration: const InputDecoration(
                labelText: 'Cargo Description *',
                hintText: 'e.g., Electronics, Furniture, Documents',
                prefixIcon: Icon(Icons.description),
              ),
              validator: (value) {
                if (value == null || value.isEmpty) {
                  return 'Please describe your cargo';
                }
                return null;
              },
              maxLines: 2,
            ),
            const SizedBox(height: 16),
            
            // Value and Weight row
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: _valueController,
                    decoration: const InputDecoration(
                      labelText: 'Cargo Value (₹) *',
                      hintText: '0',
                      prefixIcon: Icon(Icons.currency_rupee),
                    ),
                    keyboardType: TextInputType.number,
                    inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                    validator: (value) {
                      if (value == null || value.isEmpty) {
                        return 'Required';
                      }
                      return null;
                    },
                    onChanged: (_) => setState(() {}),
                  ),
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: TextFormField(
                    controller: _weightController,
                    decoration: const InputDecoration(
                      labelText: 'Weight (kg)',
                      hintText: '0',
                      prefixIcon: Icon(Icons.scale),
                    ),
                    keyboardType: TextInputType.number,
                    inputFormatters: [
                      FilteringTextInputFormatter.allow(RegExp(r'[\d.]')),
                    ],
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildRecipientCard() {
    return Card(
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: Colors.grey.shade200),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Info banner
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: NavigateColors.info.withOpacity(0.1),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: NavigateColors.info.withOpacity(0.3)),
              ),
              child: Row(
                children: [
                  Icon(Icons.info_outline, color: NavigateColors.info, size: 20),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      'Recipient must have Navigate app to verify delivery via touch',
                      style: TextStyle(
                        color: NavigateColors.info,
                        fontSize: 12,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            
            // Name
            TextFormField(
              controller: _recipientNameController,
              decoration: const InputDecoration(
                labelText: 'Recipient Name *',
                hintText: 'Full name',
                prefixIcon: Icon(Icons.person_outline),
              ),
              validator: (value) {
                if (value == null || value.isEmpty) {
                  return 'Recipient name required';
                }
                return null;
              },
              textCapitalization: TextCapitalization.words,
            ),
            const SizedBox(height: 16),
            
            // Phone
            TextFormField(
              controller: _recipientPhoneController,
              decoration: const InputDecoration(
                labelText: 'Recipient Phone *',
                hintText: '+91 98765 43210',
                prefixIcon: Icon(Icons.phone),
              ),
              keyboardType: TextInputType.phone,
              validator: (value) {
                if (value == null || value.isEmpty) {
                  return 'Phone number required';
                }
                // Validate Indian phone format
                final cleaned = value.replaceAll(RegExp(r'[\s-]'), '');
                if (!RegExp(r'^(\+91)?[6-9]\d{9}$').hasMatch(cleaned)) {
                  return 'Enter valid Indian phone number';
                }
                return null;
              },
            ),
            const SizedBox(height: 16),
            
            // Alternate Phone
            TextFormField(
              controller: _alternatePhoneController,
              decoration: const InputDecoration(
                labelText: 'Alternate Phone (Optional)',
                hintText: '+91 98765 43210',
                prefixIcon: Icon(Icons.phone_android),
              ),
              keyboardType: TextInputType.phone,
            ),
            const SizedBox(height: 16),
            
            // Relationship dropdown
            DropdownButtonFormField<String>(
              value: _relationship,
              decoration: const InputDecoration(
                labelText: 'Relationship',
                prefixIcon: Icon(Icons.people),
              ),
              items: const [
                DropdownMenuItem(value: 'self', child: Text('Self')),
                DropdownMenuItem(value: 'family', child: Text('Family')),
                DropdownMenuItem(value: 'friend', child: Text('Friend')),
                DropdownMenuItem(value: 'business', child: Text('Business')),
                DropdownMenuItem(value: 'other', child: Text('Other')),
              ],
              onChanged: (value) {
                setState(() {
                  _relationship = value ?? 'other';
                });
              },
            ),
            const SizedBox(height: 16),
            
            // Delivery Instructions
            TextFormField(
              controller: _deliveryInstructionsController,
              decoration: const InputDecoration(
                labelText: 'Delivery Instructions (Optional)',
                hintText: 'e.g., Call before arriving, Leave at reception',
                prefixIcon: Icon(Icons.note),
              ),
              maxLines: 2,
            ),
            const SizedBox(height: 16),
            
            // OTP Fallback option
            SwitchListTile(
              value: _otpFallback,
              onChanged: (value) {
                setState(() {
                  _otpFallback = value;
                });
              },
              title: const Text('Allow OTP fallback'),
              subtitle: Text(
                'If touch verification fails, allow OTP-based delivery confirmation',
                style: TextStyle(
                  fontSize: 12,
                  color: NavigateColors.customerTextSecondary,
                ),
              ),
              contentPadding: EdgeInsets.zero,
              activeColor: NavigateColors.customerPrimary,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildEwayWarning() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: NavigateColors.warning.withOpacity(0.1),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: NavigateColors.warning),
      ),
      child: Row(
        children: [
          Icon(Icons.warning_amber, color: NavigateColors.warning, size: 32),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'E-way Bill Required',
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    color: NavigateColors.warning,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  'Cargo value exceeds ₹50,000. E-way bill is mandatory for GST compliance.',
                  style: TextStyle(
                    fontSize: 12,
                    color: NavigateColors.customerTextSecondary,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildComplianceNotice() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.grey.shade100,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.verified_user, color: NavigateColors.success, size: 20),
              const SizedBox(width: 8),
              const Text(
                'Compliance & Verification',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
            ],
          ),
          const SizedBox(height: 12),
          _buildComplianceItem('Driver will verify cargo documents at pickup'),
          _buildComplianceItem('Photos will be taken for audit trail'),
          _buildComplianceItem('Recipient must verify delivery via touch'),
          _buildComplianceItem('Digital payment only - no cash accepted'),
        ],
      ),
    );
  }

  Widget _buildComplianceItem(String text) {
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            Icons.check_circle,
            size: 16,
            color: NavigateColors.success,
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              text,
              style: TextStyle(
                fontSize: 13,
                color: NavigateColors.customerTextSecondary,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildBottomBar() {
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
        child: SizedBox(
          width: double.infinity,
          child: ElevatedButton(
            onPressed: _isLoading ? null : _proceedToConfirm,
            style: ElevatedButton.styleFrom(
              backgroundColor: NavigateColors.customerPrimary,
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
                : const Text(
                    'Continue to Payment',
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

  void _proceedToConfirm() {
    if (!_formKey.currentState!.validate()) {
      return;
    }

    setState(() {
      _isLoading = true;
    });

    // Format phone number
    String phone = _recipientPhoneController.text.replaceAll(RegExp(r'[\s-]'), '');
    if (!phone.startsWith('+91')) {
      phone = '+91$phone';
    }

    final recipient = CargoRecipient(
      phone: phone,
      name: _recipientNameController.text.trim(),
      relationship: _relationship,
      alternatePhone: _alternatePhoneController.text.isNotEmpty
          ? _alternatePhoneController.text.trim()
          : null,
      deliveryInstructions: _deliveryInstructionsController.text.isNotEmpty
          ? _deliveryInstructionsController.text.trim()
          : null,
      otpFallback: _otpFallback,
    );

    // Navigate to confirmation
    context.push('/booking/confirm', extra: {
      'vehicleId': widget.vehicleId,
      'pickupLat': widget.pickupLat,
      'pickupLng': widget.pickupLng,
      'dropLat': widget.dropLat,
      'dropLng': widget.dropLng,
      'cargoDescription': _descriptionController.text.trim(),
      'cargoValue': double.tryParse(_valueController.text) ?? 0,
      'cargoWeightKg': double.tryParse(_weightController.text),
      'recipient': recipient.toJson(),
    });

    setState(() {
      _isLoading = false;
    });
  }
}
