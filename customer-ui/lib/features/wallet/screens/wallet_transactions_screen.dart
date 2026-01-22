import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

class WalletTransactionsScreen extends ConsumerWidget {
  const WalletTransactionsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back, color: Color(0xFF1F2937)),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text(
          'Transactions',
          style: TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.w600,
            color: Color(0xFF1F2937),
          ),
        ),
      ),
      body: Column(
        children: [
          Container(
            height: 48,
            color: Colors.white,
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Row(
              children: [
                _buildTab('All', true),
                const SizedBox(width: 24),
                _buildTab('Completed', false),
                const SizedBox(width: 24),
                _buildTab('Pending', false),
                const SizedBox(width: 24),
                _buildTab('Failed', false),
              ],
            ),
          ),
          const Divider(height: 1, color: Color(0xFFE5E7EB)),
          Expanded(
            child: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                const Text(
                  'Recent Transactions',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                    color: Color(0xFF1F2937),
                  ),
                ),
                const SizedBox(height: 16),
                _buildTransactionCard(
                  context,
                  title: 'Ride Payment',
                  date: 'Nov 15, 2024 • 10:30 AM',
                  amount: '₹75',
                  status: 'Completed',
                  statusColor: const Color(0xFF10B981),
                  onTap: () => context.push('/wallet/transaction-detail'),
                ),
                const SizedBox(height: 12),
                _buildTransactionCard(
                  context,
                  title: 'Ride Payment',
                  date: 'Nov 14, 2024 • 08:45 AM',
                  amount: '₹75',
                  status: 'Completed',
                  statusColor: const Color(0xFF10B981),
                  onTap: () => context.push('/wallet/transaction-detail'),
                ),
                const SizedBox(height: 12),
                _buildTransactionCard(
                  context,
                  title: 'Ride Payment',
                  date: 'Nov 13, 2024 • 06:15 PM',
                  amount: '₹75',
                  status: 'Completed',
                  statusColor: const Color(0xFF10B981),
                  onTap: () => context.push('/wallet/transaction-detail'),
                ),
                const SizedBox(height: 12),
                _buildTransactionCard(
                  context,
                  title: 'Ride Payment',
                  date: 'Nov 12, 2024 • 02:20 PM',
                  amount: '₹75',
                  status: 'Completed',
                  statusColor: const Color(0xFF10B981),
                  onTap: () => context.push('/wallet/transaction-detail'),
                ),
                const SizedBox(height: 12),
                _buildTransactionCard(
                  context,
                  title: 'Refer Earn',
                  date: 'Nov 11, 2024 • 11:00 AM',
                  amount: '₹75',
                  status: 'Credited',
                  statusColor: const Color(0xFF3B82F6),
                  onTap: () => context.push('/wallet/transaction-detail'),
                ),
                const SizedBox(height: 12),
                _buildTransactionCard(
                  context,
                  title: 'Ride Payment',
                  date: 'Nov 10, 2024 • 09:30 AM',
                  amount: '-₹75',
                  status: 'Completed',
                  statusColor: const Color(0xFF10B981),
                  onTap: () => context.push('/wallet/transaction-detail'),
                ),
                const SizedBox(height: 12),
                _buildTransactionCard(
                  context,
                  title: 'Ride Payment',
                  date: 'Nov 09, 2024 • 05:45 PM',
                  amount: '₹75',
                  status: 'Completed',
                  statusColor: const Color(0xFF10B981),
                  onTap: () => context.push('/wallet/transaction-detail'),
                ),
                const SizedBox(height: 12),
                _buildTransactionCard(
                  context,
                  title: 'Ride Payment',
                  date: 'Nov 08, 2024 • 03:15 PM',
                  amount: '₹75',
                  status: 'Completed',
                  statusColor: const Color(0xFF10B981),
                  onTap: () => context.push('/wallet/transaction-detail'),
                ),
                const SizedBox(height: 12),
                _buildTransactionCard(
                  context,
                  title: 'Ride Payment',
                  date: 'Nov 07, 2024 • 12:00 PM',
                  amount: '₹75',
                  status: 'Completed',
                  statusColor: const Color(0xFF10B981),
                  onTap: () => context.push('/wallet/transaction-detail'),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildTab(String label, bool isSelected) {
    return Text(
      label,
      style: TextStyle(
        fontSize: 14,
        fontWeight: isSelected ? FontWeight.w600 : FontWeight.w400,
        color: isSelected ? const Color(0xFF1F2937) : const Color(0xFF6B7280),
      ),
    );
  }

  Widget _buildTransactionCard(
    BuildContext context, {
    required String title,
    required String date,
    required String amount,
    required String status,
    required Color statusColor,
    required VoidCallback onTap,
  }) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(8),
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: Colors.white,
          border: Border.all(color: const Color(0xFFE5E7EB)),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: const TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w600,
                      color: Color(0xFF1F2937),
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    date,
                    style: const TextStyle(
                      fontSize: 12,
                      color: Color(0xFF9CA3AF),
                    ),
                  ),
                ],
              ),
            ),
            Column(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                Text(
                  amount,
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                    color: Color(0xFF1F2937),
                  ),
                ),
                const SizedBox(height: 4),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                  decoration: BoxDecoration(
                    color: statusColor.withOpacity(0.1),
                    borderRadius: BorderRadius.circular(4),
                  ),
                  child: Text(
                    status,
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                      color: statusColor,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(width: 8),
            const Icon(
              Icons.chevron_right,
              size: 20,
              color: Color(0xFF9CA3AF),
            ),
          ],
        ),
      ),
    );
  }
}
