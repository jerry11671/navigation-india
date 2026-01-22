import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class BookingConfirmationScreen extends StatelessWidget {
  const BookingConfirmationScreen({super.key});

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
          'Booking Confirmation',
          style: TextStyle(
            color: NavigateColors.textDark,
            fontSize: 18,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: Column(
        children: [
          Expanded(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Container(
                    padding: const EdgeInsets.all(20),
                    decoration: BoxDecoration(
                      color: NavigateColors.primaryBlueBg,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: NavigateColors.primaryBlue.withOpacity(0.2),
                      ),
                    ),
                    child: Column(
                      children: [
                        Row(
                          children: [
                            Container(
                              width: 60,
                              height: 60,
                              decoration: BoxDecoration(
                                shape: BoxShape.circle,
                                color: Colors.white,
                              ),
                              child: const Icon(
                                Icons.directions_car,
                                size: 32,
                                color: NavigateColors.primaryBlue,
                              ),
                            ),
                            const SizedBox(width: 16),
                            const Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    'Sedan',
                                    style: TextStyle(
                                      fontSize: 18,
                                      fontWeight: FontWeight.w700,
                                      color: NavigateColors.textDark,
                                    ),
                                  ),
                                  SizedBox(height: 4),
                                  Text(
                                    'Comfortable 4-seater',
                                    style: TextStyle(
                                      fontSize: 13,
                                      color: NavigateColors.textGray,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                            const Text(
                              '₹250',
                              style: TextStyle(
                                fontSize: 24,
                                fontWeight: FontWeight.w700,
                                color: NavigateColors.primaryBlue,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 16),
                        const Divider(),
                        const SizedBox(height: 16),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceAround,
                          children: [
                            _buildFeature(Icons.person, '4 Seats'),
                            _buildFeature(Icons.luggage, '2 Bags'),
                            _buildFeature(Icons.ac_unit, 'AC'),
                          ],
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 24),
                  const Text(
                    'Trip Details',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: NavigateColors.textDark,
                    ),
                  ),
                  const SizedBox(height: 16),
                  _buildLocationRow(
                    icon: Icons.radio_button_checked,
                    iconColor: NavigateColors.success,
                    label: 'Pickup',
                    location: 'MG Road Metro Station',
                    sublocation: 'Bangalore, Karnataka',
                  ),
                  Container(
                    margin: const EdgeInsets.only(left: 11, top: 8, bottom: 8),
                    width: 2,
                    height: 40,
                    color: NavigateColors.border,
                  ),
                  _buildLocationRow(
                    icon: Icons.location_on,
                    iconColor: NavigateColors.danger,
                    label: 'Drop',
                    location: 'Indiranagar 100 Feet Road',
                    sublocation: 'Bangalore, Karnataka',
                  ),
                  const SizedBox(height: 24),
                  const Text(
                    'Fare Breakdown',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: NavigateColors.textDark,
                    ),
                  ),
                  const SizedBox(height: 16),
                  _buildFareRow('Base Fare', '₹150'),
                  _buildFareRow('Distance (12.5 km)', '₹80'),
                  _buildFareRow('Time (25 min)', '₹20'),
                  _buildFareRow('Discount', '-₹20', isDiscount: true),
                  const Divider(height: 32),
                  _buildFareRow('Total', '₹250', isTotal: true),
                  const SizedBox(height: 24),
                  const Text(
                    'Payment Method',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: NavigateColors.textDark,
                    ),
                  ),
                  const SizedBox(height: 16),
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: NavigateColors.lightGray,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: NavigateColors.border),
                    ),
                    child: Row(
                      children: [
                        const Icon(
                          Icons.account_balance_wallet,
                          color: NavigateColors.primaryBlue,
                        ),
                        const SizedBox(width: 12),
                        const Expanded(
                          child: Text(
                            'Cash',
                            style: TextStyle(
                              fontSize: 15,
                              fontWeight: FontWeight.w600,
                              color: NavigateColors.textDark,
                            ),
                          ),
                        ),
                        TextButton(
                          onPressed: () {},
                          child: const Text('Change'),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
          Container(
            padding: const EdgeInsets.all(16),
            decoration: const BoxDecoration(
              color: Colors.white,
              border: Border(
                top: BorderSide(color: NavigateColors.border),
              ),
            ),
            child: SafeArea(
              child: SizedBox(
                width: double.infinity,
                height: 48,
                child: ElevatedButton(
                  onPressed: () {
                    Navigator.pushNamed(context, '/booking/ride-search');
                  },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: NavigateColors.primaryBlue,
                    foregroundColor: Colors.white,
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                    ),
                  ),
                  child: const Text(
                    'Confirm Booking',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildFeature(IconData icon, String label) {
    return Row(
      children: [
        Icon(icon, size: 18, color: NavigateColors.primaryBlue),
        const SizedBox(width: 6),
        Text(
          label,
          style: const TextStyle(
            fontSize: 13,
            color: NavigateColors.textDark,
          ),
        ),
      ],
    );
  }

  Widget _buildLocationRow({
    required IconData icon,
    required Color iconColor,
    required String label,
    required String location,
    required String sublocation,
  }) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, color: iconColor, size: 24),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                style: const TextStyle(
                  fontSize: 12,
                  color: NavigateColors.textGray,
                ),
              ),
              const SizedBox(height: 2),
              Text(
                location,
                style: const TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w600,
                  color: NavigateColors.textDark,
                ),
              ),
              Text(
                sublocation,
                style: TextStyle(
                  fontSize: 13,
                  color: NavigateColors.textGray.withOpacity(0.8),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildFareRow(String label, String amount, {bool isTotal = false, bool isDiscount = false}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            label,
            style: TextStyle(
              fontSize: isTotal ? 16 : 14,
              fontWeight: isTotal ? FontWeight.w700 : FontWeight.w500,
              color: NavigateColors.textDark,
            ),
          ),
          Text(
            amount,
            style: TextStyle(
              fontSize: isTotal ? 18 : 14,
              fontWeight: isTotal ? FontWeight.w700 : FontWeight.w600,
              color: isDiscount ? NavigateColors.success : NavigateColors.textDark,
            ),
          ),
        ],
      ),
    );
  }
}
