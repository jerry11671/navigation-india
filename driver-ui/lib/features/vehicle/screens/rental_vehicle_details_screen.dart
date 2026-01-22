import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class RentalVehicleDetailsScreen extends StatefulWidget {
  const RentalVehicleDetailsScreen({super.key});

  @override
  State<RentalVehicleDetailsScreen> createState() => _RentalVehicleDetailsScreenState();
}

class _RentalVehicleDetailsScreenState extends State<RentalVehicleDetailsScreen> {
  final _formKey = GlobalKey<FormState>();
  final _ownerNameController = TextEditingController();
  final _ownerPhoneController = TextEditingController();
  final _attorneyNumberController = TextEditingController();

  @override
  void dispose() {
    _ownerNameController.dispose();
    _ownerPhoneController.dispose();
    _attorneyNumberController.dispose();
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
          icon: const Icon(Icons.arrow_back, color: NavigateColors.textDark),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text(
          'Rental Vehicle Details',
          style: TextStyle(
            color: NavigateColors.textDark,
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Vehicle Owner Information',
                style: TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w600,
                  color: NavigateColors.textDark,
                ),
              ),
              const SizedBox(height: 8),
              const Text(
                'Since you\'re renting the vehicle, we need the owner\'s details to verify documents through their DigiLocker.',
                style: TextStyle(
                  fontSize: 14,
                  color: NavigateColors.textGray,
                  height: 1.4,
                ),
              ),
              const SizedBox(height: 24),
              _buildTextField(
                label: 'Owner\'s Full Name*',
                hint: 'Enter owner\'s full name',
                controller: _ownerNameController,
              ),
              const SizedBox(height: 16),
              _buildPhoneField(
                label: 'Owner\'s Mobile Number*',
                hint: 'Enter 10-digit mobile number',
                controller: _ownerPhoneController,
              ),
              const SizedBox(height: 24),
              const Divider(),
              const SizedBox(height: 24),
              const Text(
                'Authorization Details',
                style: TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w600,
                  color: NavigateColors.textDark,
                ),
              ),
              const SizedBox(height: 8),
              const Text(
                'Power of Attorney or authorization document number.',
                style: TextStyle(
                  fontSize: 14,
                  color: NavigateColors.textGray,
                  height: 1.4,
                ),
              ),
              const SizedBox(height: 16),
              _buildTextField(
                label: 'Attorney/Authorization Number*',
                hint: 'Enter document number',
                controller: _attorneyNumberController,
              ),
              const SizedBox(height: 24),
              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: NavigateColors.warningLight,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: NavigateColors.warning.withOpacity(0.3)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Icon(
                          Icons.warning_amber_rounded,
                          color: NavigateColors.warning,
                          size: 20,
                        ),
                        const SizedBox(width: 8),
                        Text(
                          'Document Verification Process',
                          style: TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w600,
                            color: NavigateColors.warning.withOpacity(0.9),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 12),
                    _buildVerificationStep(
                      '1',
                      'Owner will receive SMS to connect DigiLocker',
                    ),
                    const SizedBox(height: 8),
                    _buildVerificationStep(
                      '2',
                      'Owner verifies RC, DL, and PAN documents',
                    ),
                    const SizedBox(height: 8),
                    _buildVerificationStep(
                      '3',
                      'You upload your DL and PAN via DigiLocker',
                    ),
                    const SizedBox(height: 8),
                    _buildVerificationStep(
                      '4',
                      'Account activated after all verifications',
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 32),
              NavigateButton(
                text: 'Continue',
                onPressed: () {
                  if (_formKey.currentState!.validate()) {
                    Navigator.pushNamed(context, '/vehicle/rental-verification-flow');
                  }
                },
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildTextField({
    required String label,
    required String hint,
    required TextEditingController controller,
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
        TextFormField(
          controller: controller,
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
            errorBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(8),
              borderSide: const BorderSide(color: NavigateColors.danger),
            ),
          ),
          validator: (value) {
            if (value == null || value.isEmpty) {
              return 'This field is required';
            }
            return null;
          },
        ),
      ],
    );
  }

  Widget _buildPhoneField({
    required String label,
    required String hint,
    required TextEditingController controller,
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
        TextFormField(
          controller: controller,
          keyboardType: TextInputType.phone,
          maxLength: 10,
          decoration: InputDecoration(
            hintText: hint,
            hintStyle: const TextStyle(color: NavigateColors.textLightGray),
            filled: true,
            fillColor: Colors.white,
            contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
            prefixIcon: const Padding(
              padding: EdgeInsets.symmetric(horizontal: 12),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    '+91',
                    style: TextStyle(
                      fontSize: 14,
                      color: NavigateColors.textDark,
                    ),
                  ),
                  SizedBox(width: 8),
                  SizedBox(
                    height: 20,
                    child: VerticalDivider(color: NavigateColors.border),
                  ),
                ],
              ),
            ),
            counterText: '',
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
            errorBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(8),
              borderSide: const BorderSide(color: NavigateColors.danger),
            ),
          ),
          validator: (value) {
            if (value == null || value.isEmpty) {
              return 'Mobile number is required';
            }
            if (value.length != 10) {
              return 'Enter a valid 10-digit mobile number';
            }
            return null;
          },
        ),
      ],
    );
  }

  Widget _buildVerificationStep(String number, String text) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          width: 20,
          height: 20,
          decoration: BoxDecoration(
            color: NavigateColors.warning.withOpacity(0.2),
            shape: BoxShape.circle,
          ),
          child: Center(
            child: Text(
              number,
              style: TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.w600,
                color: NavigateColors.warning.withOpacity(0.9),
              ),
            ),
          ),
        ),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            text,
            style: TextStyle(
              fontSize: 12,
              color: NavigateColors.warning.withOpacity(0.8),
            ),
          ),
        ),
      ],
    );
  }
}
