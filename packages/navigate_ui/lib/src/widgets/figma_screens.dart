import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';

class ThankYouScreen extends StatelessWidget {
  final String title;
  final String subtitle;
  final String description;
  final String bottomText;
  final VoidCallback? onTap;

  const ThankYouScreen({
    super.key,
    this.title = 'Thank You !',
    this.subtitle = 'Your Submission has been\nReceived.',
    this.description = 'You can track the progress anytime from\nyour Profile section.\nProcessing will take approximately 7-10\nbusiness days.\nWe\'ll notify you with updates as things\nmove forward.',
    this.bottomText = 'Tap anywhere to go to Homepage.',
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Scaffold(
        backgroundColor: NavigateColors.warning,
        body: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(32),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Spacer(),
                Text(title, style: const TextStyle(fontSize: 32, fontWeight: FontWeight.w700, color: Colors.white)),
                const SizedBox(height: 24),
                Container(
                  width: 80,
                  height: 80,
                  decoration: BoxDecoration(shape: BoxShape.circle, border: Border.all(color: Colors.white, width: 3)),
                  child: const Icon(Icons.check, color: Colors.white, size: 48),
                ),
                const SizedBox(height: 24),
                Text(subtitle, textAlign: TextAlign.center, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600, color: Colors.white)),
                const SizedBox(height: 16),
                Text(description, textAlign: TextAlign.center, style: const TextStyle(fontSize: 14, color: Colors.white70, height: 1.5)),
                const Spacer(),
                Text(bottomText, style: const TextStyle(fontSize: 14, color: Colors.white70)),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class NavigateBottomNav extends StatelessWidget {
  final int currentIndex;
  final ValueChanged<int> onTap;
  final List<NavigateBottomNavItem> items;

  const NavigateBottomNav({super.key, required this.currentIndex, required this.onTap, required this.items});

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(color: Colors.white, boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.05), blurRadius: 10, offset: const Offset(0, -2))]),
      child: SafeArea(
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceAround,
            children: List.generate(items.length, (index) {
              final item = items[index];
              final isSelected = index == currentIndex;
              return GestureDetector(
                onTap: () => onTap(index),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(item.icon, color: isSelected ? NavigateColors.primaryBlue : NavigateColors.textGray, size: 24),
                    const SizedBox(height: 4),
                    Text(item.label, style: TextStyle(fontSize: 11, color: isSelected ? NavigateColors.primaryBlue : NavigateColors.textGray, fontWeight: isSelected ? FontWeight.w600 : FontWeight.w400)),
                    if (isSelected) Container(margin: const EdgeInsets.only(top: 4), width: 20, height: 2, color: NavigateColors.primaryBlue),
                  ],
                ),
              );
            }),
          ),
        ),
      ),
    );
  }
}

class NavigateBottomNavItem {
  final IconData icon;
  final String label;
  const NavigateBottomNavItem({required this.icon, required this.label});
}

class BidPlacedOverlay extends StatelessWidget {
  final VoidCallback? onDismiss;

  const BidPlacedOverlay({super.key, this.onDismiss});

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onDismiss,
      child: Container(
        color: NavigateColors.success,
        child: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text('Bid\nPlaced', textAlign: TextAlign.center, style: TextStyle(fontSize: 32, fontWeight: FontWeight.w700, color: Colors.white)),
              const SizedBox(height: 16),
              Container(
                width: 60,
                height: 60,
                decoration: BoxDecoration(shape: BoxShape.circle, border: Border.all(color: Colors.white, width: 3)),
                child: const Icon(Icons.check, color: Colors.white, size: 36),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
