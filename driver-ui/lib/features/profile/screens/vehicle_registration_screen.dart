import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class VehicleRegistrationScreen extends StatefulWidget {
  const VehicleRegistrationScreen({super.key});

  @override
  State<VehicleRegistrationScreen> createState() => _VehicleRegistrationScreenState();
}

class _VehicleRegistrationScreenState extends State<VehicleRegistrationScreen> {
  int _currentStep = 0;
  String? _selectedCategory;
  String? _selectedManufacturer;
  String? _selectedSeatingCapacity;
  String? _selectedLuggageCapacity;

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
          'Vehicle Details & Registration',
          style: TextStyle(
            color: NavigateColors.textDark,
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: Column(
        children: [
          _buildProgressIndicator(),
          Expanded(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Upload a clear copy of your valid driver\'s license. Make sure the expiration date is visible—expired licenses will disable ride options!',
                    style: TextStyle(
                      fontSize: 13,
                      color: NavigateColors.textGray,
                      height: 1.4,
                    ),
                  ),
                  const SizedBox(height: 24),
                  _buildDropdownField(
                    label: 'Vehicle Category*',
                    hint: 'SUV',
                    value: _selectedCategory,
                    items: ['SUV', 'Sedan', 'Compact'],
                    onChanged: (value) => setState(() => _selectedCategory = value),
                  ),
                  const SizedBox(height: 16),
                  Row(
                    children: [
                      Expanded(
                        child: _buildDropdownField(
                          label: 'Manufacture Year*',
                          hint: 'e.g., 2014',
                          value: _selectedManufacturer,
                          items: ['2024', '2023', '2022', '2021', '2020'],
                          onChanged: (value) => setState(() => _selectedManufacturer = value),
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: _buildTextField(
                          label: 'Vehicle Plate Number*',
                          hint: 'Enter plate number',
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Row(
                    children: [
                      Expanded(
                        child: _buildDropdownField(
                          label: 'Seating Capacity*',
                          hint: '4',
                          value: _selectedSeatingCapacity,
                          items: ['2', '4', '5', '7', '8'],
                          onChanged: (value) => setState(() => _selectedSeatingCapacity = value),
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: _buildDropdownField(
                          label: 'Luggage Capacity*',
                          hint: 'Medium (3-4 bags)',
                          value: _selectedLuggageCapacity,
                          items: ['Small (1-2 bags)', 'Medium (3-4 bags)', 'Large (5+ bags)'],
                          onChanged: (value) => setState(() => _selectedLuggageCapacity = value),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 24),
                  _buildFileUpload(
                    title: 'Vehicle RC (Registration Certificate)*',
                    buttonText: 'Use Camera',
                    alternateText: 'OR',
                    alternateButtonText: 'Select document from device',
                  ),
                  const SizedBox(height: 24),
                  _buildFileUpload(
                    title: 'Insurance Copy*',
                    buttonText: 'Use Camera',
                    alternateText: 'OR',
                    alternateButtonText: 'Select document from device',
                  ),
                  const SizedBox(height: 24),
                  _buildFileUpload(
                    title: 'Vehicle Photos (Max photos: 5)*',
                    buttonText: 'Use Camera',
                    alternateText: 'OR',
                    alternateButtonText: 'Select document from device',
                  ),
                ],
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: NavigateButton(
              text: 'Continue',
              onPressed: () {
                Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (context) => const ThankYouScreen(
                      onTap: null,
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildProgressIndicator() {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: Row(
        children: [
          Expanded(
            child: Container(
              height: 4,
              decoration: BoxDecoration(
                color: NavigateColors.primaryBlue,
                borderRadius: BorderRadius.circular(2),
              ),
            ),
          ),
          const SizedBox(width: 4),
          Expanded(
            child: Container(
              height: 4,
              decoration: BoxDecoration(
                color: NavigateColors.primaryBlue,
                borderRadius: BorderRadius.circular(2),
              ),
            ),
          ),
          const SizedBox(width: 4),
          Expanded(
            child: Container(
              height: 4,
              decoration: BoxDecoration(
                color: NavigateColors.primaryBlue,
                borderRadius: BorderRadius.circular(2),
              ),
            ),
          ),
          const SizedBox(width: 4),
          Expanded(
            child: Container(
              height: 4,
              decoration: BoxDecoration(
                color: NavigateColors.lightGray,
                borderRadius: BorderRadius.circular(2),
              ),
            ),
          ),
          const SizedBox(width: 8),
          const Text(
            '4/4',
            style: TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: NavigateColors.textDark,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildDropdownField({
    required String label,
    required String hint,
    required String? value,
    required List<String> items,
    required ValueChanged<String?> onChanged,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: const TextStyle(
            fontSize: 13,
            fontWeight: FontWeight.w500,
            color: NavigateColors.textDark,
          ),
        ),
        const SizedBox(height: 8),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: NavigateColors.border),
          ),
          child: DropdownButtonHideUnderline(
            child: DropdownButton<String>(
              value: value,
              hint: Text(hint, style: const TextStyle(color: NavigateColors.textLightGray)),
              isExpanded: true,
              items: items.map((String item) {
                return DropdownMenuItem<String>(
                  value: item,
                  child: Text(item),
                );
              }).toList(),
              onChanged: onChanged,
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildTextField({
    required String label,
    required String hint,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: const TextStyle(
            fontSize: 13,
            fontWeight: FontWeight.w500,
            color: NavigateColors.textDark,
          ),
        ),
        const SizedBox(height: 8),
        TextField(
          decoration: InputDecoration(
            hintText: hint,
            hintStyle: const TextStyle(color: NavigateColors.textLightGray),
            filled: true,
            fillColor: Colors.white,
            contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(8),
              borderSide: const BorderSide(color: NavigateColors.border),
            ),
            enabledBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(8),
              borderSide: const BorderSide(color: NavigateColors.border),
            ),
            focusedBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(8),
              borderSide: const BorderSide(color: NavigateColors.primaryBlue, width: 2),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildFileUpload({
    required String title,
    required String buttonText,
    required String alternateText,
    required String alternateButtonText,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: const TextStyle(
            fontSize: 13,
            fontWeight: FontWeight.w500,
            color: NavigateColors.textDark,
          ),
        ),
        const SizedBox(height: 12),
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: NavigateColors.border),
          ),
          child: Column(
            children: [
              ElevatedButton.icon(
                onPressed: () {},
                icon: const Icon(Icons.camera_alt, size: 20),
                label: Text(buttonText),
                style: ElevatedButton.styleFrom(
                  backgroundColor: NavigateColors.primaryBlue,
                  foregroundColor: Colors.white,
                  elevation: 0,
                  minimumSize: const Size(double.infinity, 40),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(8),
                  ),
                ),
              ),
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 12),
                child: Text(
                  'OR',
                  style: TextStyle(
                    fontSize: 12,
                    color: NavigateColors.textGray,
                  ),
                ),
              ),
              OutlinedButton.icon(
                onPressed: () {},
                icon: const Icon(Icons.upload_file, size: 20),
                label: Text(alternateButtonText),
                style: OutlinedButton.styleFrom(
                  foregroundColor: NavigateColors.primaryBlue,
                  side: const BorderSide(color: NavigateColors.primaryBlue),
                  minimumSize: const Size(double.infinity, 40),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(8),
                  ),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
