import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';
import 'package:fl_chart/fl_chart.dart';

class EarningsScreen extends StatefulWidget {
  const EarningsScreen({super.key});

  @override
  State<EarningsScreen> createState() => _EarningsScreenState();
}

class _EarningsScreenState extends State<EarningsScreen> {
  int _selectedPeriod = 0; // 0: Weekly, 1: Monthly

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back, color: NavigateColors.textDark),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text(
          'My Earnings',
          style: TextStyle(
            color: NavigateColors.textDark,
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                gradient: const LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: [
                    NavigateColors.primaryBlue,
                    NavigateColors.primaryBlueDark,
                  ],
                ),
                borderRadius: BorderRadius.circular(16),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Total Earnings',
                    style: TextStyle(
                      fontSize: 13,
                      color: Colors.white70,
                    ),
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    '₹12,450',
                    style: TextStyle(
                      fontSize: 32,
                      fontWeight: FontWeight.w700,
                      color: Colors.white,
                    ),
                  ),
                  const SizedBox(height: 16),
                  Row(
                    children: [
                      Expanded(
                        child: _buildStatItem('Rides', '45'),
                      ),
                      Container(
                        width: 1,
                        height: 30,
                        color: Colors.white30,
                      ),
                      Expanded(
                        child: _buildStatItem('Hours', '38'),
                      ),
                      Container(
                        width: 1,
                        height: 30,
                        color: Colors.white30,
                      ),
                      Expanded(
                        child: _buildStatItem('Avg/Ride', '₹277'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),
            NavigateTabSelector(
              tabs: const ['Weekly', 'Monthly'],
              selectedIndex: _selectedPeriod,
              onTabSelected: (index) => setState(() => _selectedPeriod = index),
            ),
            const SizedBox(height: 24),
            Container(
              height: 250,
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: NavigateColors.border),
              ),
              child: _selectedPeriod == 0
                  ? _buildWeeklyChart()
                  : _buildMonthlyChart(),
            ),
            const SizedBox(height: 24),
            const Text(
              'Recent Earnings',
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w600,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 16),
            _buildEarningItem(
              date: 'Today',
              rides: 8,
              amount: '₹1,240',
              icon: Icons.today,
            ),
            const SizedBox(height: 12),
            _buildEarningItem(
              date: 'Yesterday',
              rides: 12,
              amount: '₹1,680',
              icon: Icons.calendar_today,
            ),
            const SizedBox(height: 12),
            _buildEarningItem(
              date: '16 Jan, 2026',
              rides: 10,
              amount: '₹1,450',
              icon: Icons.calendar_today,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStatItem(String label, String value) {
    return Column(
      children: [
        Text(
          value,
          style: const TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.w700,
            color: Colors.white,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          label,
          style: const TextStyle(
            fontSize: 12,
            color: Colors.white70,
          ),
        ),
      ],
    );
  }

  Widget _buildWeeklyChart() {
    return BarChart(
      BarChartData(
        alignment: BarChartAlignment.spaceAround,
        maxY: 2000,
        barTouchData: BarTouchData(enabled: false),
        titlesData: FlTitlesData(
          show: true,
          bottomTitles: AxisTitles(
            sideTitles: SideTitles(
              showTitles: true,
              getTitlesWidget: (value, meta) {
                const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
                return Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(
                    days[value.toInt()],
                    style: const TextStyle(
                      fontSize: 11,
                      color: NavigateColors.textGray,
                    ),
                  ),
                );
              },
            ),
          ),
          leftTitles: const AxisTitles(
            sideTitles: SideTitles(showTitles: false),
          ),
          topTitles: const AxisTitles(
            sideTitles: SideTitles(showTitles: false),
          ),
          rightTitles: const AxisTitles(
            sideTitles: SideTitles(showTitles: false),
          ),
        ),
        gridData: const FlGridData(show: false),
        borderData: FlBorderData(show: false),
        barGroups: [
          _buildBarGroup(0, 1200),
          _buildBarGroup(1, 1500),
          _buildBarGroup(2, 1100),
          _buildBarGroup(3, 1800),
          _buildBarGroup(4, 1600),
          _buildBarGroup(5, 1400),
          _buildBarGroup(6, 1240),
        ],
      ),
    );
  }

  Widget _buildMonthlyChart() {
    return LineChart(
      LineChartData(
        gridData: const FlGridData(show: false),
        titlesData: FlTitlesData(
          show: true,
          bottomTitles: AxisTitles(
            sideTitles: SideTitles(
              showTitles: true,
              getTitlesWidget: (value, meta) {
                const weeks = ['Week 1', 'Week 2', 'Week 3', 'Week 4'];
                if (value.toInt() >= 0 && value.toInt() < weeks.length) {
                  return Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      weeks[value.toInt()],
                      style: const TextStyle(
                        fontSize: 11,
                        color: NavigateColors.textGray,
                      ),
                    ),
                  );
                }
                return const Text('');
              },
            ),
          ),
          leftTitles: const AxisTitles(
            sideTitles: SideTitles(showTitles: false),
          ),
          topTitles: const AxisTitles(
            sideTitles: SideTitles(showTitles: false),
          ),
          rightTitles: const AxisTitles(
            sideTitles: SideTitles(showTitles: false),
          ),
        ),
        borderData: FlBorderData(show: false),
        lineBarsData: [
          LineChartBarData(
            spots: [
              const FlSpot(0, 8000),
              const FlSpot(1, 9500),
              const FlSpot(2, 8800),
              const FlSpot(3, 10200),
            ],
            isCurved: true,
            color: NavigateColors.primaryBlue,
            barWidth: 3,
            dotData: const FlDotData(show: true),
            belowBarData: BarAreaData(
              show: true,
              color: NavigateColors.primaryBlue.withOpacity(0.1),
            ),
          ),
        ],
      ),
    );
  }

  BarChartGroupData _buildBarGroup(int x, double value) {
    return BarChartGroupData(
      x: x,
      barRods: [
        BarChartRodData(
          toY: value,
          color: NavigateColors.primaryBlue,
          width: 16,
          borderRadius: const BorderRadius.only(
            topLeft: Radius.circular(4),
            topRight: Radius.circular(4),
          ),
        ),
      ],
    );
  }

  Widget _buildEarningItem({
    required String date,
    required int rides,
    required String amount,
    required IconData icon,
  }) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: NavigateColors.border),
      ),
      child: Row(
        children: [
          Container(
            width: 40,
            height: 40,
            decoration: BoxDecoration(
              color: NavigateColors.primaryBlueBg,
              borderRadius: BorderRadius.circular(8),
            ),
            child: Icon(
              icon,
              color: NavigateColors.primaryBlue,
              size: 20,
            ),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  date,
                  style: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: NavigateColors.textDark,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  '$rides rides completed',
                  style: const TextStyle(
                    fontSize: 12,
                    color: NavigateColors.textGray,
                  ),
                ),
              ],
            ),
          ),
          Text(
            amount,
            style: const TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w700,
              color: NavigateColors.success,
            ),
          ),
        ],
      ),
    );
  }
}
