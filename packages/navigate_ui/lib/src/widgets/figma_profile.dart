import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';

class DriverProfileHeader extends StatelessWidget {
  final String name;
  final String phone;
  final String? avatarUrl;
  final VoidCallback? onEditAvatar;

  const DriverProfileHeader({super.key, required this.name, required this.phone, this.avatarUrl, this.onEditAvatar});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Stack(
          children: [
            Container(
              width: 100,
              height: 100,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(color: NavigateColors.border, width: 2),
                image: avatarUrl != null ? DecorationImage(image: NetworkImage(avatarUrl!), fit: BoxFit.cover) : null,
              ),
              child: avatarUrl == null ? const Icon(Icons.person, size: 50, color: NavigateColors.textGray) : null,
            ),
            if (onEditAvatar != null)
              Positioned(
                bottom: 0,
                right: 0,
                child: GestureDetector(
                  onTap: onEditAvatar,
                  child: Container(
                    width: 28,
                    height: 28,
                    decoration: BoxDecoration(color: Colors.white, shape: BoxShape.circle, border: Border.all(color: NavigateColors.border)),
                    child: const Icon(Icons.edit, size: 14, color: NavigateColors.primaryBlue),
                  ),
                ),
              ),
          ],
        ),
        const SizedBox(height: 16),
        Text(name, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w600, color: NavigateColors.textDark)),
        const SizedBox(height: 4),
        Text(phone, style: const TextStyle(fontSize: 14, color: NavigateColors.textGray)),
      ],
    );
  }
}

class ProfileStatsRow extends StatelessWidget {
  final String earnings;
  final String rating;
  final String tier;
  final String ridesCompleted;
  final bool showWeekToggle;

  const ProfileStatsRow({super.key, required this.earnings, required this.rating, required this.tier, required this.ridesCompleted, this.showWeekToggle = true});

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(child: _StatCard(title: 'Total\nEarnings', value: '₹$earnings', suffix: 'INR', showToggle: showWeekToggle)),
        const SizedBox(width: 8),
        Expanded(child: _RatingCard(rating: rating, tier: tier)),
        const SizedBox(width: 8),
        Expanded(child: _StatCard(title: 'Rides\nCompleted', value: ridesCompleted, suffix: 'Rides', showToggle: showWeekToggle)),
      ],
    );
  }
}

class _StatCard extends StatelessWidget {
  final String title;
  final String value;
  final String suffix;
  final bool showToggle;

  const _StatCard({required this.title, required this.value, required this.suffix, this.showToggle = true});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: NavigateColors.border)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(child: Text(title, style: const TextStyle(fontSize: 11, color: NavigateColors.textGray))),
              const Icon(Icons.info_outline, size: 14, color: NavigateColors.textLightGray),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(value, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700, color: NavigateColors.textDark)),
              const SizedBox(width: 4),
              Padding(padding: const EdgeInsets.only(bottom: 2), child: Text(suffix, style: const TextStyle(fontSize: 11, color: NavigateColors.textGray))),
            ],
          ),
          if (showToggle) ...[
            const SizedBox(height: 8),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              decoration: BoxDecoration(color: NavigateColors.lightGray, borderRadius: BorderRadius.circular(12)),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Text('week', style: TextStyle(fontSize: 10, color: NavigateColors.textGray)),
                  const SizedBox(width: 4),
                  Container(width: 16, height: 16, decoration: const BoxDecoration(color: NavigateColors.primaryBlue, shape: BoxShape.circle)),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _RatingCard extends StatelessWidget {
  final String rating;
  final String tier;

  const _RatingCard({required this.rating, required this.tier});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: NavigateColors.border)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Expanded(child: Text('Rating & Tier', style: TextStyle(fontSize: 11, color: NavigateColors.textGray))),
              Container(
                width: 32,
                height: 32,
                decoration: BoxDecoration(color: NavigateColors.primaryBlue, shape: BoxShape.circle, border: Border.all(color: NavigateColors.primaryBlueDark, width: 2)),
                child: const Center(child: Text('\$', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 14))),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(rating, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700, color: NavigateColors.textDark)),
              const Padding(padding: EdgeInsets.only(bottom: 2), child: Text('/5', style: TextStyle(fontSize: 11, color: NavigateColors.textGray))),
            ],
          ),
          const SizedBox(height: 4),
          Text('#$tier', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: NavigateColors.warning)),
        ],
      ),
    );
  }
}

class ProfileMenuItem extends StatelessWidget {
  final IconData icon;
  final String title;
  final VoidCallback? onTap;

  const ProfileMenuItem({super.key, required this.icon, required this.title, this.onTap});

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
        child: Row(
          children: [
            Icon(icon, size: 22, color: NavigateColors.textGray),
            const SizedBox(width: 16),
            Expanded(child: Text(title, style: const TextStyle(fontSize: 15, color: NavigateColors.textDark))),
            const Icon(Icons.chevron_right, color: NavigateColors.textLightGray),
          ],
        ),
      ),
    );
  }
}
