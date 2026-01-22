import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

class GoldPremiumApplicationScreen extends ConsumerStatefulWidget {
  const GoldPremiumApplicationScreen({Key? key}) : super(key: key);

  @override
  ConsumerState<GoldPremiumApplicationScreen> createState() =>
      _GoldPremiumApplicationScreenState();
}

class _GoldPremiumApplicationScreenState
    extends ConsumerState<GoldPremiumApplicationScreen> {
  final List<Map<String, dynamic>> selectedVehicles = [];
  bool isExpedited = false;
  bool agreeToTerms = false;
  bool loading = false;

  double get totalAmount {
    double base = selectedVehicles.length * 250.0;
    if (isExpedited) base += 2500.0;
    return base;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: NavigateColors.background,
      appBar: AppBar(
        title: const Text('Gold Premium Membership'),
        backgroundColor: Colors.white,
        elevation: 0,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _buildBenefitsCard(),
            const SizedBox(height: 20),
            _buildPricingCard(),
            const SizedBox(height: 20),
            _buildVehicleSelectionCard(),
            const SizedBox(height: 20),
            _buildExpeditedOption(),
            const SizedBox(height: 20),
            _buildPriceBreakdown(),
            const SizedBox(height: 20),
            _buildTermsCheckbox(),
            const SizedBox(height: 24),
            _buildApplyButton(),
          ],
        ),
      ),
    );
  }

  Widget _buildBenefitsCard() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [Color(0xFF3B82F6), Color(0xFF2563EB)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Text(
                '🌟 Gold Premium',
                style: TextStyle(
                  fontSize: 24,
                  fontWeight: FontWeight.bold,
                  color: Colors.white,
                ),
              ),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                decoration: BoxDecoration(
                  color: const Color(0xFFF59E0B),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: const Text(
                  'EXCLUSIVE',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 10,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          _buildBenefitItem('✓ Delegate vehicles to other drivers'),
          _buildBenefitItem('✓ Manage multiple vehicles from one account'),
          _buildBenefitItem('✓ Priority customer support'),
          _buildBenefitItem('✓ Advanced fleet management tools'),
          _buildBenefitItem('✓ Detailed earnings analytics'),
        ],
      ),
    );
  }

  Widget _buildBenefitItem(String text) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Text(
        text,
        style: const TextStyle(
          color: Colors.white,
          fontSize: 14,
          height: 1.4,
        ),
      ),
    );
  }

  Widget _buildPricingCard() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: NavigateColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Pricing',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: NavigateColors.textDark,
            ),
          ),
          const SizedBox(height: 12),
          _buildPricingRow('Per Vehicle', '₹250/year'),
          _buildPricingRow('Expedited Processing', '₹2,500 (Optional)'),
          _buildPricingRow('Annual Renewal', '₹25/vehicle'),
          const SizedBox(height: 8),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: const Color(0xFFEEF2FF),
              borderRadius: BorderRadius.circular(8),
            ),
            child: const Row(
              children: [
                Icon(Icons.info_outline, color: Color(0xFF3B82F6), size: 20),
                SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Standard processing: 15 days. Expedited: 24 hours',
                    style: TextStyle(
                      fontSize: 12,
                      color: Color(0xFF1E40AF),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildPricingRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            label,
            style: const TextStyle(
              fontSize: 14,
              color: NavigateColors.textGray,
            ),
          ),
          Text(
            value,
            style: const TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w600,
              color: NavigateColors.textDark,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildVehicleSelectionCard() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: NavigateColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Select Vehicles',
                style: TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.bold,
                  color: NavigateColors.textDark,
                ),
              ),
              Text(
                '${selectedVehicles.length} selected',
                style: const TextStyle(
                  fontSize: 14,
                  color: NavigateColors.textGray,
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          const Text(
            'Minimum 2 vehicles required',
            style: TextStyle(
              fontSize: 12,
              color: NavigateColors.textGray,
            ),
          ),
          const SizedBox(height: 16),
          TextButton.icon(
            onPressed: _selectVehicles,
            icon: const Icon(Icons.add_circle_outline),
            label: const Text('Add Vehicles'),
            style: TextButton.styleFrom(
              foregroundColor: NavigateColors.primaryBlue,
            ),
          ),
          if (selectedVehicles.isNotEmpty) ...[
            const SizedBox(height: 12),
            ...selectedVehicles.map((v) => _buildVehicleItem(v)),
          ],
        ],
      ),
    );
  }

  Widget _buildVehicleItem(Map<String, dynamic> vehicle) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: NavigateColors.lightGray,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        children: [
          const Icon(Icons.directions_car, color: NavigateColors.primaryBlue),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  vehicle['registration'] ?? 'Unknown',
                  style: const TextStyle(
                    fontWeight: FontWeight.w600,
                    color: NavigateColors.textDark,
                  ),
                ),
                Text(
                  vehicle['model'] ?? 'Unknown Model',
                  style: const TextStyle(
                    fontSize: 12,
                    color: NavigateColors.textGray,
                  ),
                ),
              ],
            ),
          ),
          IconButton(
            icon: const Icon(Icons.close, size: 20),
            onPressed: () {
              setState(() {
                selectedVehicles.remove(vehicle);
              });
            },
          ),
        ],
      ),
    );
  }

  Widget _buildExpeditedOption() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: isExpedited ? const Color(0xFFF59E0B) : NavigateColors.border,
          width: isExpedited ? 2 : 1,
        ),
      ),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Row(
                  children: [
                    Text(
                      '⚡ Expedited Processing',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.bold,
                        color: NavigateColors.textDark,
                      ),
                    ),
                    SizedBox(width: 8),
                    Text(
                      '24 hrs',
                      style: TextStyle(
                        fontSize: 12,
                        color: Color(0xFFF59E0B),
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 4),
                const Text(
                  'Get approved within 24 hours instead of 15 days',
                  style: TextStyle(
                    fontSize: 12,
                    color: NavigateColors.textGray,
                  ),
                ),
                const SizedBox(height: 8),
                const Text(
                  '+ ₹2,500',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: Color(0xFFF59E0B),
                  ),
                ),
              ],
            ),
          ),
          Switch(
            value: isExpedited,
            onChanged: (value) {
              setState(() {
                isExpedited = value;
              });
            },
            activeColor: const Color(0xFFF59E0B),
          ),
        ],
      ),
    );
  }

  Widget _buildPriceBreakdown() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFFF3F4F6),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        children: [
          _buildBreakdownRow(
            'Base (${selectedVehicles.length} vehicles × ₹250)',
            selectedVehicles.length * 250.0,
          ),
          if (isExpedited) ...[
            const SizedBox(height: 8),
            _buildBreakdownRow('Expedited Processing', 2500.0),
          ],
          const Divider(height: 24),
          _buildBreakdownRow('Total Amount', totalAmount, isTotal: true),
        ],
      ),
    );
  }

  Widget _buildBreakdownRow(String label, double amount, {bool isTotal = false}) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(
          label,
          style: TextStyle(
            fontSize: isTotal ? 16 : 14,
            fontWeight: isTotal ? FontWeight.bold : FontWeight.normal,
            color: NavigateColors.textDark,
          ),
        ),
        Text(
          '₹${amount.toStringAsFixed(2)}',
          style: TextStyle(
            fontSize: isTotal ? 20 : 14,
            fontWeight: isTotal ? FontWeight.bold : FontWeight.w600,
            color: isTotal ? NavigateColors.primaryBlue : NavigateColors.textDark,
          ),
        ),
      ],
    );
  }

  Widget _buildTermsCheckbox() {
    return Row(
      children: [
        Checkbox(
          value: agreeToTerms,
          onChanged: (value) {
            setState(() {
              agreeToTerms = value ?? false;
            });
          },
          activeColor: NavigateColors.primaryBlue,
        ),
        Expanded(
          child: GestureDetector(
            onTap: () {
              setState(() {
                agreeToTerms = !agreeToTerms;
              });
            },
            child: const Text(
              'I agree to the Gold Premium Terms & Conditions',
              style: TextStyle(
                fontSize: 14,
                color: NavigateColors.textDark,
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildApplyButton() {
    final canApply = selectedVehicles.length >= 2 && agreeToTerms;

    return NavigateButton(
      text: loading ? 'Processing...' : 'Apply for Gold Premium',
      onPressed: canApply && !loading ? _submitApplication : null,
      disabled: !canApply || loading,
    );
  }

  void _selectVehicles() {
    // TODO: Show vehicle picker dialog
    // For now, add dummy vehicle
    setState(() {
      selectedVehicles.add({
        'id': selectedVehicles.length + 1,
        'registration': 'KA01AB${1234 + selectedVehicles.length}',
        'model': 'Maruti Swift',
      });
    });
  }

  Future<void> _submitApplication() async {
    setState(() {
      loading = true;
    });

    try {
      // TODO: Call API to submit Gold Premium application
      await Future.delayed(const Duration(seconds: 2));

      if (!mounted) return;

      showDialog(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('✓ Application Submitted'),
          content: Text(
            isExpedited
                ? 'Your Gold Premium application will be processed within 24 hours.'
                : 'Your Gold Premium application will be auto-approved in 15 days.',
          ),
          actions: [
            TextButton(
              onPressed: () {
                Navigator.of(context).pop();
                Navigator.of(context).pop();
              },
              child: const Text('OK'),
            ),
          ],
        ),
      );
    } catch (e) {
      if (!mounted) return;
      
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Error: $e')),
      );
    } finally {
      if (mounted) {
        setState(() {
          loading = false;
        });
      }
    }
  }
}
