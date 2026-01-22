import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

class MyRidesScreen extends ConsumerStatefulWidget {
  const MyRidesScreen({super.key});

  @override
  ConsumerState<MyRidesScreen> createState() => _MyRidesScreenState();
}

class _MyRidesScreenState extends ConsumerState<MyRidesScreen> with SingleTickerProviderStateMixin {
  late TabController _mainTabController;
  int _selectedTab = 0;

  @override
  void initState() {
    super.initState();
    _mainTabController = TabController(length: 2, vsync: this);
  }

  @override
  void dispose() {
    _mainTabController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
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
          'My Rides & Deliveries',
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
            color: Colors.white,
            child: Row(
              children: [
                Expanded(
                  child: _buildMainTab('Passenger', 0),
                ),
                Expanded(
                  child: _buildMainTab('Packages', 1),
                ),
              ],
            ),
          ),
          Container(
            height: 48,
            color: Colors.white,
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Row(
              children: [
                _buildSubTab('All', 0),
                const SizedBox(width: 24),
                _buildSubTab('Upcoming', 1),
                const SizedBox(width: 24),
                _buildSubTab('Completed', 2),
                const SizedBox(width: 24),
                _buildSubTab('Cancelled', 3),
              ],
            ),
          ),
          const Divider(height: 1, color: Color(0xFFE5E7EB)),
          Expanded(
            child: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'Upcoming Rides',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w600,
                        color: Color(0xFF1F2937),
                      ),
                    ),
                    Container(),
                  ],
                ),
                const SizedBox(height: 12),
                _buildRideCard(
                  context,
                  pickup: '123, ABC Street, Near XYZ Tower',
                  destination: '123, XYZ Street, near ABC Tower',
                  price: '₹12',
                  date: 'Feb 21',
                  onTap: () => context.push('/rides/upcoming-detail'),
                ),
                const SizedBox(height: 12),
                _buildRideCard(
                  context,
                  pickup: '123, ABC Street, Near XYZ Tower',
                  destination: '123, XYZ Street, near ABC Tower',
                  price: '₹12',
                  date: 'Feb 21',
                  onTap: () => context.push('/rides/upcoming-detail'),
                ),
                const SizedBox(height: 24),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'Completed Rides',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w600,
                        color: Color(0xFF1F2937),
                      ),
                    ),
                    TextButton(
                      onPressed: () {},
                      child: const Text(
                        'Clear Rides',
                        style: TextStyle(
                          fontSize: 13,
                          color: Color(0xFF3B82F6),
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                _buildRideCard(
                  context,
                  pickup: '123, ABC Street, Near XYZ Tower',
                  destination: '123, XYZ Street, near ABC Tower',
                  price: '₹12',
                  date: 'Feb 21',
                  onTap: () => context.push('/rides/completed-detail'),
                ),
                const SizedBox(height: 12),
                _buildRideCard(
                  context,
                  pickup: '123, ABC Street, Near XYZ Tower',
                  destination: '123, XYZ Street, near ABC Tower',
                  price: '₹12',
                  date: 'Feb 21',
                  onTap: () => context.push('/rides/completed-detail'),
                ),
                const SizedBox(height: 12),
                _buildRideCard(
                  context,
                  pickup: '123, ABC Street, Near XYZ Tower',
                  destination: '123, XYZ Street, near ABC Tower',
                  price: '₹12',
                  date: 'Feb 21',
                  onTap: () => context.push('/rides/completed-detail'),
                ),
                const SizedBox(height: 12),
                _buildRideCard(
                  context,
                  pickup: '123, ABC Street, Near XYZ Tower',
                  destination: '123, XYZ Street, near ABC Tower',
                  price: '₹12',
                  date: 'Feb 21',
                  onTap: () => context.push('/rides/completed-detail'),
                ),
                const SizedBox(height: 12),
                _buildRideCard(
                  context,
                  pickup: '123, ABC Street, Near XYZ Tower',
                  destination: '123, XYZ Street, near ABC Tower',
                  price: '₹12',
                  date: 'Feb 21',
                  onTap: () => context.push('/rides/completed-detail'),
                ),
              ],
            ),
          ),
          _buildBottomNav(context, 1),
        ],
      ),
    );
  }

  Widget _buildMainTab(String label, int index) {
    final isSelected = _selectedTab == index;
    return InkWell(
      onTap: () => setState(() => _selectedTab = index),
      child: Container(
        height: 48,
        decoration: BoxDecoration(
          color: isSelected ? const Color(0xFF1F2937) : Colors.white,
          border: Border(
            bottom: BorderSide(
              color: isSelected ? const Color(0xFF1F2937) : const Color(0xFFE5E7EB),
              width: 2,
            ),
          ),
        ),
        child: Center(
          child: Text(
            label,
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w600,
              color: isSelected ? Colors.white : const Color(0xFF6B7280),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildSubTab(String label, int index) {
    final isSelected = index == 0;
    return Text(
      label,
      style: TextStyle(
        fontSize: 14,
        fontWeight: isSelected ? FontWeight.w600 : FontWeight.w400,
        color: isSelected ? const Color(0xFF1F2937) : const Color(0xFF6B7280),
      ),
    );
  }

  Widget _buildRideCard(
    BuildContext context, {
    required String pickup,
    required String destination,
    required String price,
    required String date,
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
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Pickup location',
                      style: TextStyle(
                        fontSize: 11,
                        color: Color(0xFF9CA3AF),
                      ),
                    ),
                  ],
                ),
                Text(
                  price,
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                    color: Color(0xFF1F2937),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              pickup,
              style: const TextStyle(
                fontSize: 13,
                color: Color(0xFF1F2937),
                fontWeight: FontWeight.w500,
              ),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
            const SizedBox(height: 12),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Text(
                  'Destination',
                  style: TextStyle(
                    fontSize: 11,
                    color: Color(0xFF9CA3AF),
                  ),
                ),
                Text(
                  date,
                  style: const TextStyle(
                    fontSize: 13,
                    color: Color(0xFF6B7280),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              destination,
              style: const TextStyle(
                fontSize: 13,
                color: Color(0xFF1F2937),
                fontWeight: FontWeight.w500,
              ),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildBottomNav(BuildContext context, int currentIndex) {
    return Container(
      height: 70,
      decoration: const BoxDecoration(
        color: Colors.white,
        border: Border(
          top: BorderSide(color: Color(0xFFE5E7EB), width: 1),
        ),
      ),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceAround,
        children: [
          _buildNavItem(
            icon: Icons.person,
            label: 'My Profile',
            isSelected: currentIndex == 0,
          ),
          _buildNavItem(
            icon: Icons.luggage_outlined,
            label: 'Passenger',
            isSelected: currentIndex == 1,
          ),
          _buildNavItem(
            icon: Icons.local_shipping_outlined,
            label: 'Logistics',
            isSelected: currentIndex == 2,
          ),
        ],
      ),
    );
  }

  Widget _buildNavItem({
    required IconData icon,
    required String label,
    required bool isSelected,
  }) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(
          icon,
          size: 24,
          color: isSelected ? const Color(0xFF3B82F6) : const Color(0xFF6B7280),
        ),
        const SizedBox(height: 4),
        Text(
          label,
          style: TextStyle(
            fontSize: 12,
            color: isSelected ? const Color(0xFF3B82F6) : const Color(0xFF6B7280),
            fontWeight: isSelected ? FontWeight.w600 : FontWeight.w400,
          ),
        ),
      ],
    );
  }
}
