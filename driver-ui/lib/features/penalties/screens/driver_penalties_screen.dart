import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Driver Penalties Screen
/// Shows all penalties, payment options, and 30-day clearance deadline
class DriverPenaltiesScreen extends ConsumerStatefulWidget {
  const DriverPenaltiesScreen({super.key});

  @override
  ConsumerState<DriverPenaltiesScreen> createState() =>
      _DriverPenaltiesScreenState();
}

class _DriverPenaltiesScreenState extends ConsumerState<DriverPenaltiesScreen>
    with SingleTickerProviderStateMixin {
  late TabController _tabController;

  // Mock data - replace with API call
  final List<_Penalty> _penalties = [
    _Penalty(
      id: 'PEN001',
      type: 'dropping_rider_midway',
      amount: 2000,
      description: 'Dropped rider before destination without valid reason',
      status: 'pending',
      createdAt: DateTime.now().subtract(const Duration(days: 5)),
      dueDate: DateTime.now().add(const Duration(days: 25)),
      bookingId: 'BKG12345',
    ),
    _Penalty(
      id: 'PEN002',
      type: 'misbehavior',
      amount: 500,
      description: 'Customer complaint about rude behavior',
      status: 'overdue',
      createdAt: DateTime.now().subtract(const Duration(days: 35)),
      dueDate: DateTime.now().subtract(const Duration(days: 5)),
      bookingId: 'BKG12300',
    ),
    _Penalty(
      id: 'PEN003',
      type: 'cancellation',
      amount: 100,
      description: 'Cancelled booking after acceptance',
      status: 'paid',
      createdAt: DateTime.now().subtract(const Duration(days: 10)),
      dueDate: DateTime.now().add(const Duration(days: 20)),
      paidAt: DateTime.now().subtract(const Duration(days: 8)),
      bookingId: 'BKG12200',
    ),
  ];

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 3, vsync: this);
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  List<_Penalty> get _pendingPenalties =>
      _penalties.where((p) => p.status == 'pending' || p.status == 'overdue').toList();

  List<_Penalty> get _paidPenalties =>
      _penalties.where((p) => p.status == 'paid').toList();

  double get _totalPending =>
      _pendingPenalties.fold(0, (sum, p) => sum + p.amount);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0F0F1A),
      appBar: AppBar(
        title: const Text('Penalties & Deductions'),
        backgroundColor: const Color(0xFF1A1A2E),
        foregroundColor: Colors.white,
        bottom: TabBar(
          controller: _tabController,
          indicatorColor: const Color(0xFFFF6B35),
          labelColor: Colors.white,
          unselectedLabelColor: Colors.white54,
          tabs: [
            Tab(text: 'Pending (${_pendingPenalties.length})'),
            Tab(text: 'Paid (${_paidPenalties.length})'),
            const Tab(text: 'Policy'),
          ],
        ),
      ),
      body: Column(
        children: [
          // Total pending banner
          if (_totalPending > 0)
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(16),
              color: Colors.red.shade900,
              child: Row(
                children: [
                  const Icon(Icons.warning, color: Colors.white),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Total Pending Penalties',
                          style: TextStyle(color: Colors.white70, fontSize: 12),
                        ),
                        Text(
                          '₹${_totalPending.toStringAsFixed(0)}',
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 24,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                  ),
                  ElevatedButton(
                    onPressed: () => _showPayAllDialog(),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: Colors.white,
                      foregroundColor: Colors.red.shade900,
                    ),
                    child: const Text('Pay All'),
                  ),
                ],
              ),
            ),

          // Tab content
          Expanded(
            child: TabBarView(
              controller: _tabController,
              children: [
                _buildPendingTab(),
                _buildPaidTab(),
                _buildPolicyTab(),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildPendingTab() {
    if (_pendingPenalties.isEmpty) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.check_circle, color: Colors.green.shade400, size: 64),
            const SizedBox(height: 16),
            const Text(
              'No Pending Penalties',
              style: TextStyle(color: Colors.white, fontSize: 18),
            ),
            Text(
              'Keep up the good work!',
              style: TextStyle(color: Colors.white.withOpacity(0.6)),
            ),
          ],
        ),
      );
    }

    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: _pendingPenalties.length,
      itemBuilder: (context, index) {
        final penalty = _pendingPenalties[index];
        return _buildPenaltyCard(penalty);
      },
    );
  }

  Widget _buildPaidTab() {
    if (_paidPenalties.isEmpty) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.receipt_long, color: Colors.white.withOpacity(0.3), size: 64),
            const SizedBox(height: 16),
            Text(
              'No Payment History',
              style: TextStyle(color: Colors.white.withOpacity(0.6)),
            ),
          ],
        ),
      );
    }

    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: _paidPenalties.length,
      itemBuilder: (context, index) {
        final penalty = _paidPenalties[index];
        return _buildPenaltyCard(penalty, isPaid: true);
      },
    );
  }

  Widget _buildPolicyTab() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _buildPolicySection(
            'Penalty Clearance Period',
            'You have 30 BUSINESS DAYS to clear any penalty from the date of issuance. '
            'Failure to pay within this period will result in:',
            [
              'Account suspension',
              'Legal action',
              'Credit score impact',
              'Police complaint (for serious violations)',
            ],
            Colors.red,
          ),
          const SizedBox(height: 16),

          _buildPolicySection(
            'Navigate\'s Right to Deduct',
            'Navigate can deduct any amount as per compliance from your earnings or wallet for:',
            [
              'Misbehavior with customers',
              'Dropping rider/cargo midway',
              'Illegal activity during ride',
              'Non-compliance with platform rules',
              'Damage to customer property',
              'Any violation of driver agreement',
            ],
            Colors.orange,
          ),
          const SizedBox(height: 16),

          _buildPolicySection(
            'Penalty Amounts',
            'Standard penalty amounts by violation type:',
            [
              'Cancellation: ₹100',
              'Misbehavior: ₹500',
              'Route deviation: ₹200',
              'Overcharging: ₹500',
              'Safety violation: ₹1,000',
              'Dropping rider midway: ₹2,000',
              'Intoxication: ₹3,000',
              'Document fraud: ₹5,000',
              'Harassment: ₹5,000',
              'Illegal activity: ₹10,000',
            ],
            Colors.amber,
          ),
          const SizedBox(height: 16),

          _buildPolicySection(
            'Dispute Process',
            'If you believe a penalty was issued incorrectly:',
            [
              'Dispute within 7 days of issuance',
              'Provide evidence supporting your case',
              'Review completed within 14 days',
              'Navigate\'s decision is final',
            ],
            Colors.blue,
          ),
          const SizedBox(height: 16),

          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.red.withOpacity(0.1),
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: Colors.red.withOpacity(0.3)),
            ),
            child: Row(
              children: [
                const Icon(Icons.gavel, color: Colors.red),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'Unpaid penalties after 30 days will result in legal proceedings. '
                    'Outstanding penalties remain payable even after account termination.',
                    style: TextStyle(
                      color: Colors.white.withOpacity(0.8),
                      fontSize: 12,
                    ),
                  ),
                ),
              ],
            ),
          ),

          const SizedBox(height: 24),

          // Terms link
          Center(
            child: TextButton(
              onPressed: () {
                // TODO: Navigate to full driver agreement
              },
              child: const Text(
                'View Full Driver Agreement',
                style: TextStyle(color: Color(0xFFFF6B35)),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildPenaltyCard(_Penalty penalty, {bool isPaid = false}) {
    final isOverdue = penalty.status == 'overdue';
    final daysRemaining = penalty.dueDate.difference(DateTime.now()).inDays;

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      decoration: BoxDecoration(
        color: const Color(0xFF1A1A2E),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: isOverdue
              ? Colors.red
              : isPaid
                  ? Colors.green.withOpacity(0.3)
                  : Colors.orange.withOpacity(0.3),
        ),
      ),
      child: Column(
        children: [
          // Header
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: isOverdue
                  ? Colors.red.withOpacity(0.2)
                  : isPaid
                      ? Colors.green.withOpacity(0.1)
                      : Colors.orange.withOpacity(0.1),
              borderRadius: const BorderRadius.vertical(top: Radius.circular(11)),
            ),
            child: Row(
              children: [
                Icon(
                  _getPenaltyIcon(penalty.type),
                  color: isOverdue
                      ? Colors.red
                      : isPaid
                          ? Colors.green
                          : Colors.orange,
                  size: 20,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    _getPenaltyTitle(penalty.type),
                    style: const TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: isOverdue
                        ? Colors.red
                        : isPaid
                            ? Colors.green
                            : Colors.orange,
                    borderRadius: BorderRadius.circular(4),
                  ),
                  child: Text(
                    isOverdue
                        ? 'OVERDUE'
                        : isPaid
                            ? 'PAID'
                            : 'PENDING',
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 10,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
              ],
            ),
          ),

          // Content
          Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  penalty.description,
                  style: TextStyle(
                    color: Colors.white.withOpacity(0.8),
                    fontSize: 13,
                  ),
                ),
                const SizedBox(height: 12),

                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Amount',
                          style: TextStyle(
                            color: Colors.white.withOpacity(0.5),
                            fontSize: 10,
                          ),
                        ),
                        Text(
                          '₹${penalty.amount.toStringAsFixed(0)}',
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 20,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                    if (!isPaid)
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.end,
                        children: [
                          Text(
                            isOverdue ? 'Overdue by' : 'Days remaining',
                            style: TextStyle(
                              color: Colors.white.withOpacity(0.5),
                              fontSize: 10,
                            ),
                          ),
                          Text(
                            isOverdue
                                ? '${daysRemaining.abs()} days'
                                : '$daysRemaining days',
                            style: TextStyle(
                              color: isOverdue ? Colors.red : Colors.orange,
                              fontSize: 16,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ],
                      ),
                    if (isPaid && penalty.paidAt != null)
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.end,
                        children: [
                          Text(
                            'Paid on',
                            style: TextStyle(
                              color: Colors.white.withOpacity(0.5),
                              fontSize: 10,
                            ),
                          ),
                          Text(
                            '${penalty.paidAt!.day}/${penalty.paidAt!.month}/${penalty.paidAt!.year}',
                            style: const TextStyle(
                              color: Colors.green,
                              fontSize: 14,
                            ),
                          ),
                        ],
                      ),
                  ],
                ),

                if (!isPaid) ...[
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Expanded(
                        child: OutlinedButton(
                          onPressed: () => _showDisputeDialog(penalty),
                          style: OutlinedButton.styleFrom(
                            foregroundColor: Colors.white,
                            side: const BorderSide(color: Colors.white24),
                          ),
                          child: const Text('Dispute'),
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: ElevatedButton(
                          onPressed: () => _showPayDialog(penalty),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: const Color(0xFFFF6B35),
                            foregroundColor: Colors.white,
                          ),
                          child: const Text('Pay Now'),
                        ),
                      ),
                    ],
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildPolicySection(
    String title,
    String description,
    List<String> items,
    Color accentColor,
  ) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF1A1A2E),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: accentColor.withOpacity(0.3)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: TextStyle(
              color: accentColor,
              fontSize: 16,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            description,
            style: TextStyle(
              color: Colors.white.withOpacity(0.8),
              fontSize: 13,
            ),
          ),
          const SizedBox(height: 12),
          ...items.map((item) => Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(Icons.circle, color: accentColor, size: 8),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        item,
                        style: TextStyle(
                          color: Colors.white.withOpacity(0.7),
                          fontSize: 12,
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

  IconData _getPenaltyIcon(String type) {
    switch (type) {
      case 'cancellation':
        return Icons.cancel;
      case 'misbehavior':
        return Icons.mood_bad;
      case 'dropping_rider_midway':
        return Icons.person_off;
      case 'route_deviation':
        return Icons.wrong_location;
      case 'overcharging':
        return Icons.money_off;
      case 'safety_violation':
        return Icons.health_and_safety;
      case 'illegal_activity':
        return Icons.gavel;
      case 'harassment':
        return Icons.warning;
      default:
        return Icons.error;
    }
  }

  String _getPenaltyTitle(String type) {
    switch (type) {
      case 'cancellation':
        return 'Booking Cancellation';
      case 'misbehavior':
        return 'Misbehavior';
      case 'dropping_rider_midway':
        return 'Dropped Rider Midway';
      case 'route_deviation':
        return 'Route Deviation';
      case 'overcharging':
        return 'Overcharging';
      case 'safety_violation':
        return 'Safety Violation';
      case 'illegal_activity':
        return 'Illegal Activity';
      case 'harassment':
        return 'Harassment';
      default:
        return 'Penalty';
    }
  }

  void _showPayDialog(_Penalty penalty) {
    showModalBottomSheet(
      context: context,
      backgroundColor: const Color(0xFF1A1A2E),
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(16)),
      ),
      builder: (context) => Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              'Pay Penalty',
              style: TextStyle(
                color: Colors.white,
                fontSize: 18,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 16),
            Text(
              '₹${penalty.amount.toStringAsFixed(0)}',
              style: const TextStyle(
                color: Color(0xFFFF6B35),
                fontSize: 32,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 24),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: () {
                  Navigator.pop(context);
                  // TODO: Process payment
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(
                      content: Text('Payment processing...'),
                      backgroundColor: Colors.orange,
                    ),
                  );
                },
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFFFF6B35),
                  padding: const EdgeInsets.symmetric(vertical: 16),
                ),
                child: const Text('Pay with Wallet'),
              ),
            ),
            const SizedBox(height: 12),
            SizedBox(
              width: double.infinity,
              child: OutlinedButton(
                onPressed: () {
                  Navigator.pop(context);
                  // TODO: Open UPI payment
                },
                style: OutlinedButton.styleFrom(
                  foregroundColor: Colors.white,
                  side: const BorderSide(color: Colors.white24),
                  padding: const EdgeInsets.symmetric(vertical: 16),
                ),
                child: const Text('Pay with UPI'),
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _showDisputeDialog(_Penalty penalty) {
    final controller = TextEditingController();

    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: const Color(0xFF1A1A2E),
        title: const Text(
          'Dispute Penalty',
          style: TextStyle(color: Colors.white),
        ),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Explain why you believe this penalty was issued incorrectly:',
              style: TextStyle(color: Colors.white.withOpacity(0.7), fontSize: 12),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: controller,
              maxLines: 4,
              style: const TextStyle(color: Colors.white),
              decoration: InputDecoration(
                hintText: 'Enter your reason...',
                hintStyle: TextStyle(color: Colors.white.withOpacity(0.3)),
                filled: true,
                fillColor: Colors.white.withOpacity(0.05),
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(8),
                  borderSide: BorderSide.none,
                ),
              ),
            ),
            const SizedBox(height: 12),
            Text(
              'Note: Disputes must be filed within 7 days. Navigate\'s decision is final.',
              style: TextStyle(color: Colors.orange.withOpacity(0.8), fontSize: 10),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () {
              Navigator.pop(context);
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(
                  content: Text('Dispute submitted. Review in 14 days.'),
                  backgroundColor: Colors.blue,
                ),
              );
            },
            style: ElevatedButton.styleFrom(
              backgroundColor: const Color(0xFFFF6B35),
            ),
            child: const Text('Submit Dispute'),
          ),
        ],
      ),
    );
  }

  void _showPayAllDialog() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: const Color(0xFF1A1A2E),
        title: const Text(
          'Pay All Penalties',
          style: TextStyle(color: Colors.white),
        ),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              'Total Amount',
              style: TextStyle(color: Colors.white.withOpacity(0.6)),
            ),
            Text(
              '₹${_totalPending.toStringAsFixed(0)}',
              style: const TextStyle(
                color: Color(0xFFFF6B35),
                fontSize: 32,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 16),
            Text(
              'This will clear all ${_pendingPenalties.length} pending penalties.',
              style: TextStyle(color: Colors.white.withOpacity(0.7), fontSize: 12),
              textAlign: TextAlign.center,
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () {
              Navigator.pop(context);
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(
                  content: Text('Processing payment...'),
                  backgroundColor: Colors.orange,
                ),
              );
            },
            style: ElevatedButton.styleFrom(
              backgroundColor: const Color(0xFFFF6B35),
            ),
            child: const Text('Pay All'),
          ),
        ],
      ),
    );
  }
}

class _Penalty {
  final String id;
  final String type;
  final double amount;
  final String description;
  final String status;
  final DateTime createdAt;
  final DateTime dueDate;
  final DateTime? paidAt;
  final String? bookingId;

  _Penalty({
    required this.id,
    required this.type,
    required this.amount,
    required this.description,
    required this.status,
    required this.createdAt,
    required this.dueDate,
    this.paidAt,
    this.bookingId,
  });
}
