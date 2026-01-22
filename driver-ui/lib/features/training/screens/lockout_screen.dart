import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

import '../providers/training_provider.dart';

class LockoutScreen extends ConsumerWidget {
  const LockoutScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final lockoutAsync = ref.watch(lockoutCheckProvider);

    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: lockoutAsync.when(
            data: (lockout) => _buildLockoutContent(context, ref, lockout),
            loading: () => const Center(child: CircularProgressIndicator()),
            error: (error, _) => Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Icon(Icons.error_outline, size: 48, color: Colors.red),
                  const SizedBox(height: 16),
                  Text('Error: $error'),
                  const SizedBox(height: 16),
                  PrimaryButton(
                    label: 'Retry',
                    onPressed: () => ref.invalidate(lockoutCheckProvider),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildLockoutContent(BuildContext context, WidgetRef ref, LockoutStatus lockout) {
    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        const Spacer(),
        Container(
          width: 120,
          height: 120,
          decoration: BoxDecoration(
            color: Colors.red.withValues(alpha: 0.1),
            shape: BoxShape.circle,
          ),
          child: const Icon(
            Icons.block,
            size: 64,
            color: Colors.red,
          ),
        ),
        const SizedBox(height: 32),
        Text(
          '🚫 Service Temporarily Locked',
          style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                fontWeight: FontWeight.bold,
                color: Colors.red,
              ),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 16),
        Text(
          lockout.message.isNotEmpty
              ? lockout.message
              : 'Complete your mandatory training to resume driving services.',
          style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                color: Colors.grey[700],
              ),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 32),
        GlassCard(
          child: Column(
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text(
                    'Training Progress',
                    style: TextStyle(fontWeight: FontWeight.w600),
                  ),
                  Text(
                    '${lockout.progressPercent.toStringAsFixed(1)}%',
                    style: TextStyle(
                      fontWeight: FontWeight.bold,
                      color: Theme.of(context).colorScheme.primary,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              ClipRRect(
                borderRadius: BorderRadius.circular(8),
                child: LinearProgressIndicator(
                  value: lockout.progressPercent / 100,
                  minHeight: 12,
                  backgroundColor: Colors.grey[300],
                ),
              ),
              if (lockout.daysRemaining != null) ...[
                const SizedBox(height: 12),
                Row(
                  children: [
                    Icon(Icons.timer_outlined, size: 18, color: Colors.grey[600]),
                    const SizedBox(width: 8),
                    Text(
                      '${lockout.daysRemaining} days remaining',
                      style: TextStyle(color: Colors.grey[600]),
                    ),
                  ],
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 24),
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.orange.withValues(alpha: 0.1),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: Colors.orange.withValues(alpha: 0.3)),
          ),
          child: Row(
            children: [
              const Icon(Icons.info_outline, color: Colors.orange),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  lockout.enforcementLevel == 'mandatory'
                      ? 'Complete at least 20% progress today to unlock driving.'
                      : 'Complete 100% of training to resume services.',
                  style: const TextStyle(color: Colors.orange),
                ),
              ),
            ],
          ),
        ),
        const Spacer(),
        SizedBox(
          width: double.infinity,
          child: PrimaryButton(
            label: '📚 Go to Learning Center',
            onPressed: () => context.go('/training'),
          ),
        ),
        const SizedBox(height: 12),
        TextButton(
          onPressed: () => ref.invalidate(lockoutCheckProvider),
          child: const Text('Refresh Status'),
        ),
      ],
    );
  }
}
