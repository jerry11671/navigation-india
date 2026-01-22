import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_ui/navigate_ui.dart';

import 'mocks/mock_providers.dart';

/// Test app wrapper for driver E2E tests
/// Uses the SAME theme as the production app (driverTheme from navigate_ui)
class DriverTestApp extends StatelessWidget {
  const DriverTestApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ProviderScope(
      overrides: mockDriverProviderOverrides,
      child: MaterialApp(
        title: 'Navigate Driver Test',
        debugShowCheckedModeBanner: false,
        // Use the SAME theme as the real app
        theme: driverTheme(),
        darkTheme: driverTheme(),
        themeMode: ThemeMode.light,
        home: const DriverTestHomeScreen(),
      ),
    );
  }
}

/// Driver test home screen with navigation to all features
/// Uses NavigateColors from navigate_ui package for consistent styling
class DriverTestHomeScreen extends StatelessWidget {
  const DriverTestHomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Driver Dashboard'),
        actions: [
          // Notification bell
          Stack(
            children: [
              IconButton(
                icon: const Icon(Icons.notifications),
                onPressed: () => _navigateTo(context, const MockNotificationsScreen()),
              ),
              Positioned(
                right: 8,
                top: 8,
                child: Container(
                  padding: const EdgeInsets.all(4),
                  decoration: const BoxDecoration(
                    color: NavigateColors.danger,
                    shape: BoxShape.circle,
                  ),
                  child: const Text('3', style: TextStyle(fontSize: 10, color: Colors.white)),
                ),
              ),
            ],
          ),
          // Support chat
          IconButton(
            icon: const Icon(Icons.headset_mic),
            onPressed: () => _navigateTo(context, const MockChatScreen()),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Driver status card
            _buildStatusCard(context),
            const SizedBox(height: 16),

            // Quick actions
            _buildQuickActions(context),
            const SizedBox(height: 24),

            // Feature sections
            _buildSection(
              context,
              title: 'Ride Requests',
              icon: Icons.local_taxi,
              color: NavigateColors.driverPrimary,
              children: [
                _buildFeatureButton(
                  context,
                  label: 'Available Rides',
                  icon: Icons.list_alt,
                  onTap: () => _navigateTo(context, const MockRideRequestsScreen()),
                ),
                _buildFeatureButton(
                  context,
                  label: 'Active Ride',
                  icon: Icons.navigation,
                  onTap: () => _navigateTo(context, const MockActiveRideScreen()),
                ),
              ],
            ),
            const SizedBox(height: 16),

            _buildSection(
              context,
              title: 'Earnings & Invoices',
              icon: Icons.account_balance_wallet,
              color: NavigateColors.driverAccent,
              children: [
                _buildFeatureButton(
                  context,
                  label: 'Today\'s Earnings',
                  icon: Icons.monetization_on,
                  onTap: () => _navigateTo(context, const MockEarningsScreen()),
                ),
                _buildFeatureButton(
                  context,
                  label: 'Invoice History',
                  icon: Icons.receipt_long,
                  onTap: () => _navigateTo(context, const MockInvoiceHistoryScreen()),
                ),
              ],
            ),
            const SizedBox(height: 16),

            _buildSection(
              context,
              title: 'Training & Certification',
              icon: Icons.school,
              color: NavigateColors.info,
              children: [
                _buildFeatureButton(
                  context,
                  label: 'Learning Center',
                  icon: Icons.menu_book,
                  onTap: () => _navigateTo(context, const MockTrainingScreen()),
                ),
                _buildFeatureButton(
                  context,
                  label: 'My Certificates',
                  icon: Icons.workspace_premium,
                  onTap: () => _navigateTo(context, const MockCertificateScreen()),
                ),
              ],
            ),
          ],
        ),
      ),
      bottomNavigationBar: BottomNavigationBar(
        type: BottomNavigationBarType.fixed,
        selectedItemColor: NavigateColors.driverPrimary,
        unselectedItemColor: NavigateColors.driverTextSecondary,
        items: const [
          BottomNavigationBarItem(icon: Icon(Icons.home), label: 'Home'),
          BottomNavigationBarItem(icon: Icon(Icons.local_taxi), label: 'Rides'),
          BottomNavigationBarItem(icon: Icon(Icons.account_balance_wallet), label: 'Earnings'),
          BottomNavigationBarItem(icon: Icon(Icons.person), label: 'Profile'),
        ],
      ),
    );
  }

  Widget _buildStatusCard(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [NavigateColors.driverPrimary, NavigateColors.driverPrimaryLight],
        ),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        children: [
          Row(
            children: [
              CircleAvatar(
                radius: 30,
                backgroundColor: Colors.white,
                child: Icon(Icons.person, size: 40, color: NavigateColors.driverPrimary),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Rajesh Kumar',
                      style: TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.bold,
                        color: Colors.white,
                      ),
                    ),
                    Row(
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                          decoration: BoxDecoration(
                            color: NavigateColors.driverSecondary,
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Icon(Icons.star, size: 14, color: NavigateColors.driverTextPrimary),
                              const SizedBox(width: 4),
                              Text('Premium', style: TextStyle(fontSize: 12, color: NavigateColors.driverTextPrimary, fontWeight: FontWeight.bold)),
                            ],
                          ),
                        ),
                        const SizedBox(width: 8),
                        const Text('⭐ 4.9', style: TextStyle(color: Colors.white)),
                      ],
                    ),
                  ],
                ),
              ),
              Switch(
                value: true,
                onChanged: (_) {},
                activeColor: Colors.white,
              ),
            ],
          ),
          const SizedBox(height: 16),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceAround,
            children: [
              _buildStatItem('Today', '₹2,450', Icons.currency_rupee),
              _buildStatItem('Rides', '12', Icons.local_taxi),
              _buildStatItem('Hours', '6.5', Icons.access_time),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildStatItem(String label, String value, IconData icon) {
    return Column(
      children: [
        Icon(icon, color: Colors.white70, size: 20),
        const SizedBox(height: 4),
        Text(value, style: const TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.bold)),
        Text(label, style: const TextStyle(color: Colors.white70, fontSize: 12)),
      ],
    );
  }

  Widget _buildQuickActions(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: _buildQuickActionButton(
            context,
            icon: Icons.play_arrow,
            label: 'Go Online',
            color: NavigateColors.driverPrimary,
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: _buildQuickActionButton(
            context,
            icon: Icons.account_balance_wallet,
            label: 'Withdraw',
            color: NavigateColors.driverAccent,
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: _buildQuickActionButton(
            context,
            icon: Icons.sos,
            label: 'SOS',
            color: NavigateColors.danger,
          ),
        ),
      ],
    );
  }

  Widget _buildQuickActionButton(BuildContext context, {
    required IconData icon,
    required String label,
    required Color color,
  }) {
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 12),
      decoration: BoxDecoration(
        color: color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withOpacity(0.3)),
      ),
      child: Column(
        children: [
          Icon(icon, color: color, size: 28),
          const SizedBox(height: 4),
          Text(label, style: TextStyle(color: color, fontSize: 12)),
        ],
      ),
    );
  }

  Widget _buildSection(BuildContext context, {
    required String title,
    required IconData icon,
    required Color color,
    required List<Widget> children,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(icon, color: color, size: 20),
            const SizedBox(width: 8),
            Text(
              title,
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.bold,
                color: NavigateColors.driverTextPrimary,
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        ...children,
      ],
    );
  }

  Widget _buildFeatureButton(BuildContext context, {
    required String label,
    required IconData icon,
    required VoidCallback onTap,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: ListTile(
        onTap: onTap,
        leading: Icon(icon, color: NavigateColors.driverTextSecondary),
        title: Text(label, style: const TextStyle(color: NavigateColors.driverTextPrimary)),
        trailing: Icon(Icons.chevron_right, color: NavigateColors.driverTextSecondary),
        tileColor: NavigateColors.driverPrimary.withOpacity(0.05),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
    );
  }

  void _navigateTo(BuildContext context, Widget screen) {
    Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
  }
}

// ============================================================================
// MOCK SCREENS FOR TESTING
// ============================================================================

/// Mock ride requests screen
class MockRideRequestsScreen extends StatelessWidget {
  const MockRideRequestsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Available Rides')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _buildRideRequestCard(
            type: 'Passenger',
            color: const Color(0xFF2196F3),
            icon: Icons.directions_car,
            pickup: 'MG Road Metro Station',
            drop: 'Koramangala 5th Block',
            distance: '8.5 km',
            estimatedFare: '₹180-220',
          ),
          _buildRideRequestCard(
            type: 'Cargo',
            color: const Color(0xFFFF9800),
            icon: Icons.local_shipping,
            pickup: 'Jayanagar 4th Block',
            drop: 'Electronic City Phase 1',
            distance: '15.2 km',
            estimatedFare: '₹350-420',
          ),
          _buildRideRequestCard(
            type: 'Passenger+Cargo',
            color: const Color(0xFF9C27B0),
            icon: Icons.airport_shuttle,
            pickup: 'Indiranagar 100ft Road',
            drop: 'Whitefield Main Road',
            distance: '12.8 km',
            estimatedFare: '₹280-350',
          ),
        ],
      ),
    );
  }

  Widget _buildRideRequestCard({
    required String type,
    required Color color,
    required IconData icon,
    required String pickup,
    required String drop,
    required String distance,
    required String estimatedFare,
  }) {
    return Card(
      margin: const EdgeInsets.only(bottom: 16),
      color: color.withOpacity(0.1),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: color.withOpacity(0.3)),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(
                    color: color.withOpacity(0.2),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Icon(icon, color: color),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(type, style: TextStyle(color: color, fontWeight: FontWeight.bold)),
                      Text(distance, style: const TextStyle(color: Colors.white70, fontSize: 12)),
                    ],
                  ),
                ),
                Text(estimatedFare, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 16)),
              ],
            ),
            const Divider(height: 24),
            Row(
              children: [
                const Icon(Icons.my_location, color: Colors.green, size: 16),
                const SizedBox(width: 8),
                Expanded(child: Text(pickup, style: const TextStyle(color: Colors.white70))),
              ],
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                const Icon(Icons.location_on, color: Colors.red, size: 16),
                const SizedBox(width: 8),
                Expanded(child: Text(drop, style: const TextStyle(color: Colors.white70))),
              ],
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    onPressed: () {},
                    style: OutlinedButton.styleFrom(foregroundColor: Colors.white70),
                    child: const Text('Ignore'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: ElevatedButton(
                    onPressed: () {},
                    style: ElevatedButton.styleFrom(backgroundColor: color),
                    child: const Text('Place Bid'),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

/// Mock active ride screen
class MockActiveRideScreen extends StatelessWidget {
  const MockActiveRideScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Active Ride')),
      body: Column(
        children: [
          // Map placeholder
          Container(
            height: 300,
            color: Colors.grey[900],
            child: const Center(child: Icon(Icons.map, size: 100, color: Colors.white24)),
          ),
          Expanded(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                children: [
                  // Ride status
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: Colors.green.withOpacity(0.1),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: Colors.green.withOpacity(0.3)),
                    ),
                    child: const Row(
                      children: [
                        Icon(Icons.navigation, color: Colors.green),
                        SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text('Navigating to Pickup', style: TextStyle(color: Colors.green, fontWeight: FontWeight.bold)),
                              Text('ETA: 5 mins', style: TextStyle(color: Colors.white70)),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                  const Spacer(),
                  // Action buttons
                  Row(
                    children: [
                      Expanded(
                        child: ElevatedButton.icon(
                          onPressed: () {},
                          icon: const Icon(Icons.call),
                          label: const Text('Call'),
                          style: ElevatedButton.styleFrom(backgroundColor: Colors.blue),
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: ElevatedButton.icon(
                          onPressed: () {},
                          icon: const Icon(Icons.check_circle),
                          label: const Text('Arrived'),
                          style: ElevatedButton.styleFrom(backgroundColor: Colors.green),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// Mock notifications screen
class MockNotificationsScreen extends StatelessWidget {
  const MockNotificationsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Notifications')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _buildNotification(
            title: 'Payment Issue',
            body: 'Your last payout failed. Please update bank details.',
            priority: 'critical',
            color: Colors.red,
            time: '2 mins ago',
          ),
          _buildNotification(
            title: 'New Ride Request',
            body: 'Passenger ride available near you - ₹180',
            priority: 'high',
            color: Colors.orange,
            time: '5 mins ago',
          ),
          _buildNotification(
            title: 'Training Reminder',
            body: 'Complete your safety training by tomorrow',
            priority: 'medium',
            color: Colors.blue,
            time: '1 hour ago',
          ),
          _buildNotification(
            title: 'Weekend Bonus',
            body: 'Earn 2x incentives this weekend!',
            priority: 'low',
            color: Colors.grey,
            time: '3 hours ago',
          ),
        ],
      ),
    );
  }

  Widget _buildNotification({
    required String title,
    required String body,
    required String priority,
    required Color color,
    required String time,
  }) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      color: color.withOpacity(0.1),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: color.withOpacity(0.3)),
      ),
      child: ListTile(
        leading: Container(
          width: 4,
          height: 40,
          decoration: BoxDecoration(
            color: color,
            borderRadius: BorderRadius.circular(2),
          ),
        ),
        title: Text(title, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
        subtitle: Text(body, style: const TextStyle(color: Colors.white70)),
        trailing: Text(time, style: const TextStyle(color: Colors.white54, fontSize: 12)),
      ),
    );
  }
}

/// Mock chat screen
class MockChatScreen extends StatefulWidget {
  const MockChatScreen({super.key});

  @override
  State<MockChatScreen> createState() => _MockChatScreenState();
}

class _MockChatScreenState extends State<MockChatScreen> {
  final _controller = TextEditingController();
  final List<Map<String, dynamic>> _messages = [
    {'text': 'Hello! How can I help you today?', 'isBot': true},
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Support Chat'),
        backgroundColor: const Color(0xFF00C853),
      ),
      body: Column(
        children: [
          Expanded(
            child: ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: _messages.length,
              itemBuilder: (context, index) {
                final msg = _messages[index];
                return _buildMessage(msg['text'], msg['isBot']);
              },
            ),
          ),
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.grey[900],
              border: Border(top: BorderSide(color: Colors.grey[800]!)),
            ),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _controller,
                    decoration: const InputDecoration(
                      hintText: 'Type a message...',
                      border: OutlineInputBorder(),
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                IconButton(
                  icon: const Icon(Icons.send, color: Color(0xFF00C853)),
                  onPressed: _sendMessage,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildMessage(String text, bool isBot) {
    return Align(
      alignment: isBot ? Alignment.centerLeft : Alignment.centerRight,
      child: Container(
        margin: const EdgeInsets.only(bottom: 12),
        padding: const EdgeInsets.all(12),
        constraints: const BoxConstraints(maxWidth: 280),
        decoration: BoxDecoration(
          color: isBot ? Colors.grey[800] : const Color(0xFF00C853),
          borderRadius: BorderRadius.circular(16),
        ),
        child: Text(text, style: const TextStyle(color: Colors.white)),
      ),
    );
  }

  void _sendMessage() {
    if (_controller.text.isEmpty) return;
    
    final text = _controller.text;
    setState(() {
      _messages.add({'text': text, 'isBot': false});
    });
    _controller.clear();

    // Simulate bot response
    Future.delayed(const Duration(milliseconds: 500), () {
      String response;
      if (text.toLowerCase().contains('accident') || text.toLowerCase().contains('emergency')) {
        response = '🚨 Emergency detected. Priority Support alerted. Stay safe!';
      } else if (text.toLowerCase().contains('money') || text.toLowerCase().contains('unpaid')) {
        response = 'Connecting you to a Finance Specialist...';
      } else if (text.toLowerCase().contains('earnings')) {
        response = 'You can view your earnings in the Earnings tab. Your current balance is ₹2,450.';
      } else {
        response = 'I understand. Let me connect you with a support agent.';
      }
      setState(() {
        _messages.add({'text': response, 'isBot': true});
      });
    });
  }
}

/// Mock earnings screen
class MockEarningsScreen extends StatelessWidget {
  const MockEarningsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Earnings')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            // Balance card
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                gradient: const LinearGradient(colors: [Color(0xFFFF9800), Color(0xFFFFB74D)]),
                borderRadius: BorderRadius.circular(16),
              ),
              child: Column(
                children: [
                  const Text('Available Balance', style: TextStyle(color: Colors.white70)),
                  const SizedBox(height: 8),
                  const Text('₹12,450', style: TextStyle(color: Colors.white, fontSize: 36, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 16),
                  ElevatedButton(
                    onPressed: () {},
                    style: ElevatedButton.styleFrom(backgroundColor: Colors.white, foregroundColor: Colors.orange),
                    child: const Text('Withdraw'),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),
            // Today's summary
            const Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text('Today\'s Summary', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 16)),
              ],
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                _buildSummaryCard('Gross', '₹2,800', Colors.green),
                const SizedBox(width: 12),
                _buildSummaryCard('Tax', '₹350', Colors.red),
                const SizedBox(width: 12),
                _buildSummaryCard('Net', '₹2,450', Colors.blue),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSummaryCard(String label, String value, Color color) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: color.withOpacity(0.1),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: color.withOpacity(0.3)),
        ),
        child: Column(
          children: [
            Text(value, style: TextStyle(color: color, fontSize: 18, fontWeight: FontWeight.bold)),
            const SizedBox(height: 4),
            Text(label, style: const TextStyle(color: Colors.white70, fontSize: 12)),
          ],
        ),
      ),
    );
  }
}

/// Mock invoice history screen
class MockInvoiceHistoryScreen extends StatelessWidget {
  const MockInvoiceHistoryScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Invoice History')),
      body: ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: 10,
        itemBuilder: (context, index) {
          return Card(
            margin: const EdgeInsets.only(bottom: 12),
            child: ListTile(
              leading: const Icon(Icons.receipt, color: Colors.orange),
              title: Text('Invoice #NAV/2026/00${10 - index}'),
              subtitle: Text('Jan ${17 - index}, 2026 • ₹${180 + index * 20}'),
              trailing: IconButton(
                icon: const Icon(Icons.download),
                onPressed: () {},
              ),
            ),
          );
        },
      ),
    );
  }
}

/// Mock training screen
class MockTrainingScreen extends StatelessWidget {
  const MockTrainingScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Learning Center'),
        backgroundColor: Colors.blue,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            // Progress card
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.blue.withOpacity(0.1),
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: Colors.blue.withOpacity(0.3)),
              ),
              child: Column(
                children: [
                  const Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text('Overall Progress', style: TextStyle(color: Colors.white)),
                      Text('75%', style: TextStyle(color: Colors.blue, fontWeight: FontWeight.bold)),
                    ],
                  ),
                  const SizedBox(height: 8),
                  LinearProgressIndicator(
                    value: 0.75,
                    backgroundColor: Colors.grey[800],
                    valueColor: const AlwaysStoppedAnimation(Colors.blue),
                  ),
                  const SizedBox(height: 12),
                  const Text('30 hours completed • 10 hours remaining', style: TextStyle(color: Colors.white70, fontSize: 12)),
                ],
              ),
            ),
            const SizedBox(height: 24),
            // Chapters
            _buildChapter('Road Safety Basics', 'Completed', 1.0, Colors.green),
            _buildChapter('Customer Service', 'Completed', 1.0, Colors.green),
            _buildChapter('Navigation Skills', 'In Progress', 0.6, Colors.orange),
            _buildChapter('Emergency Procedures', 'Locked', 0.0, Colors.grey),
          ],
        ),
      ),
    );
  }

  Widget _buildChapter(String title, String status, double progress, Color color) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: ListTile(
        leading: CircularProgressIndicator(
          value: progress,
          backgroundColor: Colors.grey[800],
          valueColor: AlwaysStoppedAnimation(color),
          strokeWidth: 3,
        ),
        title: Text(title, style: const TextStyle(color: Colors.white)),
        subtitle: Text(status, style: TextStyle(color: color)),
        trailing: Icon(
          progress == 1.0 ? Icons.check_circle : Icons.play_circle,
          color: color,
        ),
      ),
    );
  }
}

/// Mock certificate screen
class MockCertificateScreen extends StatelessWidget {
  const MockCertificateScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('My Certificates'),
        backgroundColor: Colors.amber,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            // Certificate card
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                gradient: const LinearGradient(colors: [Color(0xFFFFD700), Color(0xFFFFA000)]),
                borderRadius: BorderRadius.circular(16),
                boxShadow: [
                  BoxShadow(color: Colors.amber.withOpacity(0.3), blurRadius: 20, offset: const Offset(0, 10)),
                ],
              ),
              child: Column(
                children: [
                  const Icon(Icons.workspace_premium, size: 60, color: Colors.white),
                  const SizedBox(height: 12),
                  const Text('Professional Driver', style: TextStyle(color: Colors.white, fontSize: 24, fontWeight: FontWeight.bold)),
                  const Text('Certificate', style: TextStyle(color: Colors.white70, fontSize: 16)),
                  const SizedBox(height: 16),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                    decoration: BoxDecoration(
                      color: Colors.white.withOpacity(0.2),
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: const Text('Valid until: Jul 17, 2026', style: TextStyle(color: Colors.white)),
                  ),
                  const SizedBox(height: 16),
                  ElevatedButton.icon(
                    onPressed: () {},
                    icon: const Icon(Icons.download),
                    label: const Text('Download PDF'),
                    style: ElevatedButton.styleFrom(backgroundColor: Colors.white, foregroundColor: Colors.amber),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),
            // Premium benefits
            const Text('Premium Benefits', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 16)),
            const SizedBox(height: 12),
            _buildBenefit('Priority ride assignments'),
            _buildBenefit('Lower commission rates'),
            _buildBenefit('Exclusive incentives'),
            _buildBenefit('Premium badge visibility'),
          ],
        ),
      ),
    );
  }

  Widget _buildBenefit(String text) {
    return ListTile(
      leading: const Icon(Icons.check_circle, color: Colors.amber),
      title: Text(text, style: const TextStyle(color: Colors.white)),
    );
  }
}
