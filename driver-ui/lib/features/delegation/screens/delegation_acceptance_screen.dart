import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

class DelegationAcceptanceScreen extends ConsumerStatefulWidget {
  final int delegationId;
  
  const DelegationAcceptanceScreen({
    Key? key,
    required this.delegationId,
  }) : super(key: key);

  @override
  ConsumerState<DelegationAcceptanceScreen> createState() =>
      _DelegationAcceptanceScreenState();
}

class _DelegationAcceptanceScreenState
    extends ConsumerState<DelegationAcceptanceScreen> {
  Map<String, dynamic>? delegationData;
  bool loading = true;
  bool agreeToTerms = false;
  bool agreeToLiability = false;
  String? signatureData;

  @override
  void initState() {
    super.initState();
    _loadDelegation();
  }

  Future<void> _loadDelegation() async {
    setState(() {
      loading = true;
    });

    try {
      // TODO: Load delegation details from API
      await Future.delayed(const Duration(seconds: 1));
      
      setState(() {
        delegationData = {
          'id': widget.delegationId,
          'owner': {
            'name': 'Rajesh Kumar',
            'phone': '+91 98765 43210',
            'rating': 4.8,
          },
          'vehicle': {
            'registration': 'KA01AB1234',
            'manufacturer': 'Maruti',
            'model': 'Swift',
            'year': 2020,
            'color': 'White',
            'type': 'Hatchback',
          },
          'delegation_period': {
            'start': '2026-01-25 00:00',
            'end': '2026-03-25 23:59',
          },
          'commission_rate': 5.0,
          'terms': [
            'You are responsible for all traffic violations during delegation period',
            'Vehicle must be returned in same condition',
            'Insurance is provided by vehicle owner',
            'You must maintain valid driving license',
            'Owner can cancel delegation with 48 hours notice',
            'All ride earnings will be split as per commission rate',
          ],
        });
        loading = false;
      });
    } catch (e) {
      setState(() {
        loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (loading) {
      return Scaffold(
        backgroundColor: NavigateColors.background,
        body: const Center(
          child: CircularProgressIndicator(),
        ),
      );
    }

    return Scaffold(
      backgroundColor: NavigateColors.background,
      appBar: AppBar(
        title: const Text('Vehicle Delegation Request'),
        backgroundColor: Colors.white,
        elevation: 0,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _buildStatusBanner(),
            const SizedBox(height: 20),
            _buildOwnerCard(),
            const SizedBox(height: 20),
            _buildVehicleCard(),
            const SizedBox(height: 20),
            _buildDelegationPeriodCard(),
            const SizedBox(height: 20),
            _buildCommissionCard(),
            const SizedBox(height: 20),
            _buildTermsCard(),
            const SizedBox(height: 20),
            _buildAgreementChecks(),
            const SizedBox(height: 20),
            _buildDigitalSignature(),
            const SizedBox(height: 24),
            _buildActionButtons(),
          ],
        ),
      ),
    );
  }

  Widget _buildStatusBanner() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFFFEF3C7),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFF59E0B)),
      ),
      child: const Row(
        children: [
          Icon(Icons.info, color: Color(0xFFF59E0B)),
          SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Action Required',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: Color(0xFF92400E),
                  ),
                ),
                SizedBox(height: 4),
                Text(
                  'Review and accept this delegation request',
                  style: TextStyle(
                    fontSize: 13,
                    color: Color(0xFF92400E),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildOwnerCard() {
    final owner = delegationData?['owner'] ?? {};
    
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
            'Vehicle Owner',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: NavigateColors.textDark,
            ),
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              CircleAvatar(
                radius: 30,
                backgroundColor: NavigateColors.primaryBlue,
                child: Text(
                  owner['name']?.substring(0, 1) ?? 'U',
                  style: const TextStyle(
                    fontSize: 24,
                    fontWeight: FontWeight.bold,
                    color: Colors.white,
                  ),
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      owner['name'] ?? 'Unknown',
                      style: const TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.bold,
                        color: NavigateColors.textDark,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      owner['phone'] ?? 'No phone',
                      style: const TextStyle(
                        fontSize: 14,
                        color: NavigateColors.textGray,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Row(
                      children: [
                        const Icon(
                          Icons.star,
                          size: 16,
                          color: Color(0xFFF59E0B),
                        ),
                        const SizedBox(width: 4),
                        Text(
                          '${owner['rating'] ?? 0.0} Rating',
                          style: const TextStyle(
                            fontSize: 13,
                            color: NavigateColors.textGray,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildVehicleCard() {
    final vehicle = delegationData?['vehicle'] ?? {};
    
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
            'Vehicle Details',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: NavigateColors.textDark,
            ),
          ),
          const SizedBox(height: 16),
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: NavigateColors.lightGray,
              borderRadius: BorderRadius.circular(8),
            ),
            child: Row(
              children: [
                const Icon(
                  Icons.directions_car,
                  size: 48,
                  color: NavigateColors.primaryBlue,
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        vehicle['registration'] ?? 'Unknown',
                        style: const TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                          color: NavigateColors.textDark,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        '${vehicle['manufacturer']} ${vehicle['model']}',
                        style: const TextStyle(
                          fontSize: 14,
                          color: NavigateColors.textGray,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        '${vehicle['year']} • ${vehicle['color']} • ${vehicle['type']}',
                        style: const TextStyle(
                          fontSize: 12,
                          color: NavigateColors.textGray,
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

  Widget _buildDelegationPeriodCard() {
    final period = delegationData?['delegation_period'] ?? {};
    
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
            'Delegation Period',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: NavigateColors.textDark,
            ),
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: _buildDateBox('Start Date', period['start'] ?? 'N/A'),
              ),
              const SizedBox(width: 12),
              const Icon(Icons.arrow_forward, color: NavigateColors.textGray),
              const SizedBox(width: 12),
              Expanded(
                child: _buildDateBox('End Date', period['end'] ?? 'N/A'),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: const Color(0xFFEEF2FF),
              borderRadius: BorderRadius.circular(8),
            ),
            child: const Row(
              children: [
                Icon(Icons.calendar_today, size: 16, color: Color(0xFF3B82F6)),
                SizedBox(width: 8),
                Text(
                  'Duration: 60 days',
                  style: TextStyle(
                    fontSize: 13,
                    color: Color(0xFF1E40AF),
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildDateBox(String label, String date) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: NavigateColors.lightGray,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: const TextStyle(
              fontSize: 11,
              color: NavigateColors.textGray,
              fontWeight: FontWeight.w500,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            date,
            style: const TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.bold,
              color: NavigateColors.textDark,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildCommissionCard() {
    final commission = delegationData?['commission_rate'] ?? 0.0;
    final yourEarnings = 100 - commission;
    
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
            'Earnings Split',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: NavigateColors.textDark,
            ),
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: const Color(0xFFD1FAE5),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Column(
                    children: [
                      const Text(
                        'You Keep',
                        style: TextStyle(
                          fontSize: 12,
                          color: Color(0xFF065F46),
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        '$yourEarnings%',
                        style: const TextStyle(
                          fontSize: 24,
                          fontWeight: FontWeight.bold,
                          color: Color(0xFF065F46),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: NavigateColors.lightGray,
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Column(
                    children: [
                      const Text(
                        'Owner Gets',
                        style: TextStyle(
                          fontSize: 12,
                          color: NavigateColors.textGray,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        '$commission%',
                        style: const TextStyle(
                          fontSize: 24,
                          fontWeight: FontWeight.bold,
                          color: NavigateColors.textDark,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildTermsCard() {
    final terms = (delegationData?['terms'] as List?) ?? [];
    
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
            'Terms & Conditions',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: NavigateColors.textDark,
            ),
          ),
          const SizedBox(height: 16),
          ...terms.map((term) => Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Icon(
                  Icons.check_circle,
                  size: 20,
                  color: NavigateColors.primaryBlue,
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    term,
                    style: const TextStyle(
                      fontSize: 13,
                      color: NavigateColors.textDark,
                      height: 1.4,
                    ),
                  ),
                ),
              ],
            ),
          )),
        ],
      ),
    );
  }

  Widget _buildAgreementChecks() {
    return Column(
      children: [
        _buildCheckbox(
          'I agree to all terms and conditions above',
          agreeToTerms,
          (value) => setState(() => agreeToTerms = value ?? false),
        ),
        const SizedBox(height: 12),
        _buildCheckbox(
          'I accept full liability for any damages or violations during delegation period',
          agreeToLiability,
          (value) => setState(() => agreeToLiability = value ?? false),
        ),
      ],
    );
  }

  Widget _buildCheckbox(String text, bool value, Function(bool?) onChanged) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(
          color: value ? NavigateColors.primaryBlue : NavigateColors.border,
          width: value ? 2 : 1,
        ),
      ),
      child: Row(
        children: [
          Checkbox(
            value: value,
            onChanged: onChanged,
            activeColor: NavigateColors.primaryBlue,
          ),
          Expanded(
            child: GestureDetector(
              onTap: () => onChanged(!value),
              child: Text(
                text,
                style: const TextStyle(
                  fontSize: 14,
                  color: NavigateColors.textDark,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildDigitalSignature() {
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
            'Digital Signature',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: NavigateColors.textDark,
            ),
          ),
          const SizedBox(height: 12),
          Container(
            height: 150,
            decoration: BoxDecoration(
              color: NavigateColors.lightGray,
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: NavigateColors.border),
            ),
            child: Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Icon(Icons.draw, size: 32, color: NavigateColors.textGray),
                  const SizedBox(height: 8),
                  TextButton(
                    onPressed: () {
                      // TODO: Open signature pad
                      setState(() {
                        signatureData = 'SIGNED_${DateTime.now().millisecondsSinceEpoch}';
                      });
                    },
                    child: Text(
                      signatureData == null ? 'Tap to Sign' : 'Signed ✓',
                      style: TextStyle(
                        color: signatureData == null
                            ? NavigateColors.primaryBlue
                            : NavigateColors.successGreen,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildActionButtons() {
    final canAccept = agreeToTerms && agreeToLiability && signatureData != null;
    
    return Column(
      children: [
        NavigateButton(
          text: 'Accept Delegation',
          onPressed: canAccept ? _acceptDelegation : null,
          disabled: !canAccept,
        ),
        const SizedBox(height: 12),
        NavigateOutlinedButton(
          text: 'Reject',
          onPressed: _rejectDelegation,
        ),
      ],
    );
  }

  Future<void> _acceptDelegation() async {
    try {
      // TODO: Call API to accept delegation
      await Future.delayed(const Duration(seconds: 1));

      if (!mounted) return;

      showDialog(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('✓ Delegation Accepted'),
          content: const Text(
            'You can now start accepting rides with this vehicle. The delegation will be active from the start date.',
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
    }
  }

  Future<void> _rejectDelegation() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Reject Delegation?'),
        content: const Text('Are you sure you want to reject this delegation request?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            style: TextButton.styleFrom(foregroundColor: Colors.red),
            child: const Text('Reject'),
          ),
        ],
      ),
    );

    if (confirmed != true || !mounted) return;

    try {
      // TODO: Call API to reject delegation
      await Future.delayed(const Duration(seconds: 1));

      if (!mounted) return;

      Navigator.of(context).pop();
    } catch (e) {
      if (!mounted) return;
      
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Error: $e')),
      );
    }
  }
}
