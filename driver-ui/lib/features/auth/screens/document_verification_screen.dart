import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_ui/navigate_ui.dart';
import 'package:go_router/go_router.dart';

class DocumentVerificationScreen extends ConsumerStatefulWidget {
  const DocumentVerificationScreen({super.key});

  @override
  ConsumerState<DocumentVerificationScreen> createState() =>
      _DocumentVerificationScreenState();
}

class _DocumentVerificationScreenState
    extends ConsumerState<DocumentVerificationScreen> {
  final _formKey = GlobalKey<FormState>();
  
  final _dlNumberController = TextEditingController();
  final _regNumberController = TextEditingController();
  final _chasisNumberController = TextEditingController();
  final _aadhaarController = TextEditingController();
  final _fullNameController = TextEditingController();
  final _dobController = TextEditingController();
  final _swdNameController = TextEditingController();
  
  bool _isVerifying = false;
  bool _agreedToTerms = false;

  @override
  void dispose() {
    _dlNumberController.dispose();
    _regNumberController.dispose();
    _chasisNumberController.dispose();
    _aadhaarController.dispose();
    _fullNameController.dispose();
    _dobController.dispose();
    _swdNameController.dispose();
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
          'Document Verification',
          style: TextStyle(
            color: NavigateColors.textDark,
            fontSize: 18,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: NavigateColors.primaryBlueBg,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: NavigateColors.primaryBlue.withValues(alpha: 0.3),
                  ),
                ),
                child: Row(
                  children: [
                    Container(
                      width: 48,
                      height: 48,
                      decoration: const BoxDecoration(
                        color: NavigateColors.primaryBlue,
                        shape: BoxShape.circle,
                      ),
                      child: const Icon(
                        Icons.verified_user,
                        color: Colors.white,
                        size: 24,
                      ),
                    ),
                    const SizedBox(width: 16),
                    const Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Government Verification',
                            style: TextStyle(
                              fontSize: 16,
                              fontWeight: FontWeight.w700,
                              color: NavigateColors.primaryBlue,
                            ),
                          ),
                          SizedBox(height: 4),
                          Text(
                            'We\'ll fetch your documents from MoRTH via API Setu',
                            style: TextStyle(
                              fontSize: 13,
                              color: NavigateColors.textGray,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 24),
              const Text(
                'Personal Information',
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w700,
                  color: NavigateColors.textDark,
                ),
              ),
              const SizedBox(height: 16),
              _buildTextField(
                controller: _fullNameController,
                label: 'Full Name',
                hint: 'As per Aadhaar',
                icon: Icons.person_outline,
                validator: (value) {
                  if (value?.isEmpty ?? true) return 'Required';
                  return null;
                },
              ),
              const SizedBox(height: 16),
              _buildTextField(
                controller: _aadhaarController,
                label: 'Aadhaar Number',
                hint: '12-digit Aadhaar number',
                icon: Icons.credit_card,
                keyboardType: TextInputType.number,
                maxLength: 12,
                validator: (value) {
                  if (value?.isEmpty ?? true) return 'Required';
                  if (value!.length != 12) return 'Must be 12 digits';
                  return null;
                },
              ),
              const SizedBox(height: 16),
              _buildTextField(
                controller: _dobController,
                label: 'Date of Birth',
                hint: 'DD-MM-YYYY',
                icon: Icons.calendar_today,
                keyboardType: TextInputType.datetime,
                validator: (value) {
                  if (value?.isEmpty ?? true) return 'Required';
                  return null;
                },
              ),
              const SizedBox(height: 16),
              _buildTextField(
                controller: _swdNameController,
                label: 'Father\'s/Husband\'s Name',
                hint: 'For verification',
                icon: Icons.family_restroom,
                validator: (value) {
                  if (value?.isEmpty ?? true) return 'Required';
                  return null;
                },
              ),
              const SizedBox(height: 24),
              const Text(
                'Driving License',
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w700,
                  color: NavigateColors.textDark,
                ),
              ),
              const SizedBox(height: 16),
              _buildTextField(
                controller: _dlNumberController,
                label: 'DL Number',
                hint: 'e.g., TN0119920009646',
                icon: Icons.badge_outlined,
                textCapitalization: TextCapitalization.characters,
                validator: (value) {
                  if (value?.isEmpty ?? true) return 'Required';
                  return null;
                },
              ),
              const SizedBox(height: 24),
              const Text(
                'Vehicle Details',
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w700,
                  color: NavigateColors.textDark,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                'Only owner-driven vehicles (no rented/leased)',
                style: TextStyle(
                  fontSize: 12,
                  color: NavigateColors.textGray.withValues(alpha: 0.8),
                  fontStyle: FontStyle.italic,
                ),
              ),
              const SizedBox(height: 16),
              _buildTextField(
                controller: _regNumberController,
                label: 'Vehicle Registration Number',
                hint: 'e.g., DL01AA0101',
                icon: Icons.directions_car_outlined,
                textCapitalization: TextCapitalization.characters,
                validator: (value) {
                  if (value?.isEmpty ?? true) return 'Required';
                  return null;
                },
              ),
              const SizedBox(height: 16),
              _buildTextField(
                controller: _chasisNumberController,
                label: 'Chassis Number',
                hint: 'As per RC',
                icon: Icons.numbers,
                textCapitalization: TextCapitalization.characters,
                validator: (value) {
                  if (value?.isEmpty ?? true) return 'Required';
                  return null;
                },
              ),
              const SizedBox(height: 24),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: NavigateColors.warningLight,
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(
                    color: NavigateColors.warning.withValues(alpha: 0.3),
                  ),
                ),
                child: Row(
                  children: [
                    const Icon(
                      Icons.info_outline,
                      color: NavigateColors.warning,
                      size: 20,
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Text(
                        'Verification takes ~3-5 seconds. We\'ll fetch DL, RC, Insurance, and Fitness certificates.',
                        style: TextStyle(
                          fontSize: 12,
                          color: NavigateColors.textDark.withValues(alpha: 0.9),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 24),
              CheckboxListTile(
                value: _agreedToTerms,
                onChanged: (value) => setState(() => _agreedToTerms = value ?? false),
                controlAffinity: ListTileControlAffinity.leading,
                contentPadding: EdgeInsets.zero,
                title: const Text(
                  'I consent to Navigate fetching my documents from Government databases for verification purposes only',
                  style: TextStyle(fontSize: 13),
                ),
                activeColor: NavigateColors.primaryBlue,
              ),
              const SizedBox(height: 24),
              SizedBox(
                width: double.infinity,
                height: 52,
                child: ElevatedButton(
                  onPressed: _agreedToTerms && !_isVerifying
                      ? _initiateVerification
                      : null,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: NavigateColors.primaryBlue,
                    foregroundColor: Colors.white,
                    disabledBackgroundColor: NavigateColors.lightGray,
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                  child: _isVerifying
                      ? const SizedBox(
                          width: 24,
                          height: 24,
                          child: CircularProgressIndicator(
                            valueColor: AlwaysStoppedAnimation<Color>(Colors.white),
                            strokeWidth: 2,
                          ),
                        )
                      : const Text(
                          'Verify Documents',
                          style: TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                ),
              ),
              const SizedBox(height: 16),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildTextField({
    required TextEditingController controller,
    required String label,
    required String hint,
    required IconData icon,
    TextInputType? keyboardType,
    int? maxLength,
    TextCapitalization textCapitalization = TextCapitalization.none,
    String? Function(String?)? validator,
  }) {
    return TextFormField(
      controller: controller,
      keyboardType: keyboardType,
      maxLength: maxLength,
      textCapitalization: textCapitalization,
      validator: validator,
      decoration: InputDecoration(
        labelText: label,
        hintText: hint,
        prefixIcon: Icon(icon, color: NavigateColors.primaryBlue),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(8),
          borderSide: const BorderSide(color: NavigateColors.lightGray),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(8),
          borderSide: const BorderSide(color: NavigateColors.lightGray),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(8),
          borderSide: const BorderSide(color: NavigateColors.primaryBlue, width: 2),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(8),
          borderSide: const BorderSide(color: NavigateColors.danger),
        ),
        counterText: '',
      ),
    );
  }

  Future<void> _initiateVerification() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() => _isVerifying = true);

    try {
      // TODO: Call backend API to verify documents
      await Future.delayed(const Duration(seconds: 3));

      if (!mounted) return;
      
      context.push('/driver/verification/results', extra: {
        'dlNumber': _dlNumberController.text,
        'regNumber': _regNumberController.text,
        'success': true,
      });
    } catch (e) {
      if (!mounted) return;
      
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Verification failed: ${e.toString()}'),
          backgroundColor: NavigateColors.danger,
        ),
      );
    } finally {
      if (mounted) setState(() => _isVerifying = false);
    }
  }
}
