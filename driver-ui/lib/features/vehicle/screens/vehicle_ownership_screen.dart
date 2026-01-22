import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class VehicleOwnershipScreen extends StatefulWidget {
  const VehicleOwnershipScreen({super.key});

  @override
  State<VehicleOwnershipScreen> createState() => _VehicleOwnershipScreenState();
}

class _VehicleOwnershipScreenState extends State<VehicleOwnershipScreen> {
  String? _selectedOwnership;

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
          'Vehicle Ownership',
          style: TextStyle(
            color: NavigateColors.textDark,
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Do you own the vehicle or are you renting it?',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w600,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Select the option that applies to your situation. This helps us verify the necessary documents.',
              style: TextStyle(
                fontSize: 14,
                color: NavigateColors.textGray,
                height: 1.4,
              ),
            ),
            const SizedBox(height: 32),
            _buildOwnershipOption(
              icon: Icons.directions_car,
              title: 'I Own the Vehicle',
              description: 'You are the registered owner of the vehicle',
              value: 'own',
              isSelected: _selectedOwnership == 'own',
              onTap: () => setState(() => _selectedOwnership = 'own'),
            ),
            const SizedBox(height: 16),
            _buildOwnershipOption(
              icon: Icons.key,
              title: 'I am Renting the Vehicle',
              description: 'You have permission from the owner to use the vehicle',
              value: 'rent',
              isSelected: _selectedOwnership == 'rent',
              onTap: () => setState(() => _selectedOwnership = 'rent'),
            ),
            const Spacer(),
            NavigateButton(
              text: 'Continue',
              onPressed: _selectedOwnership != null
                  ? () {
                      if (_selectedOwnership == 'own') {
                        Navigator.pushNamed(context, '/vehicle/digilocker-connect');
                      } else {
                        Navigator.pushNamed(context, '/vehicle/rental-details');
                      }
                    }
                  : null,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildOwnershipOption({
    required IconData icon,
    required String title,
    required String description,
    required String value,
    required bool isSelected,
    required VoidCallback onTap,
  }) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(
          color: isSelected ? NavigateColors.primaryBlueBg : Colors.white,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: isSelected ? NavigateColors.primaryBlue : NavigateColors.border,
            width: isSelected ? 2 : 1,
          ),
        ),
        child: Row(
          children: [
            Container(
              width: 48,
              height: 48,
              decoration: BoxDecoration(
                color: isSelected
                    ? NavigateColors.primaryBlue.withOpacity(0.1)
                    : NavigateColors.lightGray,
                borderRadius: BorderRadius.circular(8),
              ),
              child: Icon(
                icon,
                color: isSelected ? NavigateColors.primaryBlue : NavigateColors.textGray,
                size: 24,
              ),
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: isSelected ? NavigateColors.primaryBlue : NavigateColors.textDark,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    description,
                    style: const TextStyle(
                      fontSize: 13,
                      color: NavigateColors.textGray,
                    ),
                  ),
                ],
              ),
            ),
            Radio<String>(
              value: value,
              groupValue: _selectedOwnership,
              onChanged: (val) => onTap(),
              activeColor: NavigateColors.primaryBlue,
            ),
          ],
        ),
      ),
    );
  }
}
