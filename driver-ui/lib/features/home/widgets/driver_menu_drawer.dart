import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';

import '../../training/providers/training_provider.dart';
import '../../training/widgets/training_theme.dart';

class DriverMenuDrawer extends ConsumerWidget {
  const DriverMenuDrawer({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final certStatusAsync = ref.watch(certificationStatusProvider);

    return Drawer(
      backgroundColor: TrainingTheme.background,
      child: SafeArea(
        child: Column(
          children: [
            _buildHeader(context),
            const SizedBox(height: 16),
            Expanded(
              child: ListView(
                padding: const EdgeInsets.symmetric(horizontal: 12),
                children: [
                  _buildMenuItem(
                    context,
                    icon: Icons.home_rounded,
                    label: 'Home',
                    onTap: () {
                      Navigator.pop(context);
                      context.go('/home');
                    },
                  ),
                  _buildMenuItem(
                    context,
                    icon: Icons.account_balance_wallet_rounded,
                    label: 'Wallet',
                    onTap: () {
                      Navigator.pop(context);
                      context.go('/wallet');
                    },
                  ),
                  _buildMenuItem(
                    context,
                    icon: Icons.directions_car_rounded,
                    label: 'Available Rides',
                    onTap: () {
                      Navigator.pop(context);
                      context.go('/available-rides');
                    },
                  ),
                  const SizedBox(height: 8),
                  const Divider(color: TrainingTheme.border),
                  const SizedBox(height: 8),
                  _buildLearningPortalItem(context, certStatusAsync),
                  const SizedBox(height: 8),
                  const Divider(color: TrainingTheme.border),
                  const SizedBox(height: 8),
                  _buildMenuItem(
                    context,
                    icon: Icons.headset_mic_rounded,
                    label: 'Support',
                    onTap: () {
                      Navigator.pop(context);
                      context.go('/support/chat');
                    },
                  ),
                  _buildMenuItem(
                    context,
                    icon: Icons.settings_rounded,
                    label: 'Settings',
                    onTap: () {
                      Navigator.pop(context);
                    },
                  ),
                ],
              ),
            ),
            _buildFooter(context),
          ],
        ),
      ),
    );
  }

  Widget _buildHeader(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [
            TrainingTheme.accent.withValues(alpha: 0.15),
            TrainingTheme.background,
          ],
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
        ),
      ),
      child: Row(
        children: [
          Container(
            width: 56,
            height: 56,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              gradient: TrainingTheme.accentGradient,
              boxShadow: TrainingTheme.glowShadow,
            ),
            child: const Icon(
              Icons.person_rounded,
              color: TrainingTheme.background,
              size: 28,
            ),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Driver Partner',
                  style: TrainingTheme.headingSmall,
                ),
                const SizedBox(height: 4),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: TrainingTheme.accent.withValues(alpha: 0.15),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(
                        Icons.verified,
                        color: TrainingTheme.accent,
                        size: 12,
                      ),
                      const SizedBox(width: 4),
                      Text(
                        'Verified',
                        style: TrainingTheme.labelAccent.copyWith(fontSize: 10),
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

  Widget _buildMenuItem(
    BuildContext context, {
    required IconData icon,
    required String label,
    required VoidCallback onTap,
    Widget? trailing,
  }) {
    return Container(
      margin: const EdgeInsets.only(bottom: 4),
      child: ListTile(
        onTap: onTap,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(12),
        ),
        leading: Container(
          padding: const EdgeInsets.all(8),
          decoration: BoxDecoration(
            color: TrainingTheme.surface,
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: TrainingTheme.border),
          ),
          child: Icon(icon, color: TrainingTheme.textHigh, size: 20),
        ),
        title: Text(
          label,
          style: const TextStyle(
            color: TrainingTheme.textHigh,
            fontWeight: FontWeight.w500,
          ),
        ),
        trailing: trailing ??
            const Icon(
              Icons.chevron_right,
              color: TrainingTheme.textMuted,
            ),
      ),
    );
  }

  Widget _buildLearningPortalItem(
    BuildContext context,
    AsyncValue<CertificationStatus> certStatusAsync,
  ) {
    return certStatusAsync.when(
      data: (status) {
        final hasUrgentTraining =
            status.isReminder || status.isMandatory || status.isLockout;

        return Container(
          margin: const EdgeInsets.only(bottom: 4),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(12),
            gradient: hasUrgentTraining
                ? LinearGradient(
                    colors: [
                      TrainingTheme.accent.withValues(alpha: 0.1),
                      TrainingTheme.surface,
                    ],
                  )
                : null,
            border: hasUrgentTraining
                ? Border.all(color: TrainingTheme.accent.withValues(alpha: 0.3))
                : null,
          ),
          child: ListTile(
            onTap: () {
              Navigator.pop(context);
              context.go('/training');
            },
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(12),
            ),
            leading: Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                gradient: TrainingTheme.accentGradient,
                borderRadius: BorderRadius.circular(8),
                boxShadow: [
                  BoxShadow(
                    color: TrainingTheme.accent.withValues(alpha: 0.3),
                    blurRadius: 8,
                    spreadRadius: 1,
                  ),
                ],
              ),
              child: const Icon(
                Icons.school_rounded,
                color: TrainingTheme.background,
                size: 20,
              ),
            ),
            title: Row(
              children: [
                const Text(
                  'Learning Portal',
                  style: TextStyle(
                    color: TrainingTheme.textHigh,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                if (hasUrgentTraining) ...[
                  const SizedBox(width: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                    decoration: BoxDecoration(
                      color: status.isLockout
                          ? TrainingTheme.error
                          : status.isMandatory
                              ? TrainingTheme.warning
                              : TrainingTheme.info,
                      borderRadius: BorderRadius.circular(4),
                    ),
                    child: Text(
                      status.isLockout
                          ? '!'
                          : status.isMandatory
                              ? '!!'
                              : 'NEW',
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 9,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                ],
              ],
            ),
            subtitle: Text(
              '${status.totalProgressPercent.toStringAsFixed(0)}% complete',
              style: TextStyle(
                color: TrainingTheme.accent,
                fontSize: 12,
              ),
            ),
            trailing: Stack(
              alignment: Alignment.center,
              children: [
                SizedBox(
                  width: 36,
                  height: 36,
                  child: CircularProgressIndicator(
                    value: status.totalProgressPercent / 100,
                    strokeWidth: 3,
                    backgroundColor: TrainingTheme.progressPending,
                    valueColor: AlwaysStoppedAnimation(
                      status.isLockout
                          ? TrainingTheme.error
                          : TrainingTheme.accent,
                    ),
                  ),
                ),
                Text(
                  '${status.totalProgressPercent.toStringAsFixed(0)}',
                  style: const TextStyle(
                    color: TrainingTheme.textHigh,
                    fontSize: 10,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ],
            ),
          ),
        );
      },
      loading: () => _buildMenuItem(
        context,
        icon: Icons.school_rounded,
        label: 'Learning Portal',
        onTap: () {
          Navigator.pop(context);
          context.go('/training');
        },
      ),
      error: (_, __) => _buildMenuItem(
        context,
        icon: Icons.school_rounded,
        label: 'Learning Portal',
        onTap: () {
          Navigator.pop(context);
          context.go('/training');
        },
      ),
    );
  }

  Widget _buildFooter(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      child: Column(
        children: [
          const Divider(color: TrainingTheme.border),
          const SizedBox(height: 12),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(
                Icons.verified_user,
                color: TrainingTheme.accent,
                size: 16,
              ),
              const SizedBox(width: 8),
              Text(
                'Navigate Driver v1.0.0',
                style: TrainingTheme.bodyMedium.copyWith(fontSize: 12),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
