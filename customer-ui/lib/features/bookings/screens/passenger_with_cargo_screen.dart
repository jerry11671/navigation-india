import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Screen for booking a ride where passenger travels WITH their cargo
/// This is the purple-themed "Travel with Cargo" option
class PassengerWithCargoScreen extends ConsumerStatefulWidget {
  const PassengerWithCargoScreen({super.key});

  @override
  ConsumerState<PassengerWithCargoScreen> createState() =>
      _PassengerWithCargoScreenState();
}

class _PassengerWithCargoScreenState
    extends ConsumerState<PassengerWithCargoScreen> {
  final _formKey = GlobalKey<FormState>();

  // Passenger details
  final _passengerCountController = TextEditingController(text: '1');

  // Cargo details
  final _cargoDescriptionController = TextEditingController();
  final _cargoWeightController = TextEditingController();
  final _cargoValueController = TextEditingController();

  // Recipient details (if cargo is being delivered to someone else)
  final _recipientNameController = TextEditingController();
  final _recipientPhoneController = TextEditingController();
  bool _isSelfRecipient = true;

  // Cargo type selection
  String _selectedCargoType = 'documents';
  bool _requiresSpecialHandling = false;
  bool _isFragile = false;
  bool _isPerishable = false;

  // Theme colors for passenger+cargo
  static const _primaryColor = Color(0xFF9C27B0);
  static const _secondaryColor = Color(0xFFE1BEE7);
  static const _accentColor = Color(0xFF6A1B9A);
  static const _gradientStart = Color(0xFFAB47BC);
  static const _gradientEnd = Color(0xFF7B1FA2);

  final List<Map<String, dynamic>> _cargoTypes = [
    {'id': 'documents', 'label': 'Documents', 'icon': Icons.description},
    {'id': 'electronics', 'label': 'Electronics', 'icon': Icons.devices},
    {'id': 'clothing', 'label': 'Clothing', 'icon': Icons.checkroom},
    {'id': 'food', 'label': 'Food Items', 'icon': Icons.restaurant},
    {'id': 'furniture', 'label': 'Furniture', 'icon': Icons.chair},
    {'id': 'medical', 'label': 'Medical', 'icon': Icons.medical_services},
    {'id': 'other', 'label': 'Other', 'icon': Icons.inventory_2},
  ];

  @override
  void dispose() {
    _passengerCountController.dispose();
    _cargoDescriptionController.dispose();
    _cargoWeightController.dispose();
    _cargoValueController.dispose();
    _recipientNameController.dispose();
    _recipientPhoneController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0A0E21),
      body: CustomScrollView(
        slivers: [
          // App Bar with gradient
          SliverAppBar(
            expandedHeight: 180,
            pinned: true,
            backgroundColor: _accentColor,
            flexibleSpace: FlexibleSpaceBar(
              background: Container(
                decoration: const BoxDecoration(
                  gradient: LinearGradient(
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                    colors: [_gradientStart, _gradientEnd],
                  ),
                ),
                child: SafeArea(
                  child: Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisAlignment: MainAxisAlignment.end,
                      children: [
                        Row(
                          children: [
                            Container(
                              padding: const EdgeInsets.all(12),
                              decoration: BoxDecoration(
                                color: Colors.white.withOpacity(0.2),
                                borderRadius: BorderRadius.circular(12),
                              ),
                              child: const Icon(
                                Icons.airport_shuttle,
                                color: Colors.white,
                                size: 32,
                              ),
                            ),
                            const SizedBox(width: 16),
                            const Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    'Travel with Cargo',
                                    style: TextStyle(
                                      color: Colors.white,
                                      fontSize: 24,
                                      fontWeight: FontWeight.bold,
                                    ),
                                  ),
                                  SizedBox(height: 4),
                                  Text(
                                    'Accompany your cargo to destination',
                                    style: TextStyle(
                                      color: Colors.white70,
                                      fontSize: 14,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),

          // Form content
          SliverToBoxAdapter(
            child: Form(
              key: _formKey,
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Info banner
                    _buildInfoBanner(),
                    const SizedBox(height: 24),

                    // Passenger Section
                    _buildSectionHeader(
                      'Passenger Details',
                      Icons.person,
                      'You will travel with your cargo',
                    ),
                    const SizedBox(height: 16),
                    _buildPassengerSection(),
                    const SizedBox(height: 32),

                    // Cargo Section
                    _buildSectionHeader(
                      'Cargo Details',
                      Icons.inventory_2,
                      'Describe what you\'re carrying',
                    ),
                    const SizedBox(height: 16),
                    _buildCargoSection(),
                    const SizedBox(height: 32),

                    // Recipient Section
                    _buildSectionHeader(
                      'Recipient Details',
                      Icons.person_pin,
                      'Who will receive the cargo?',
                    ),
                    const SizedBox(height: 16),
                    _buildRecipientSection(),
                    const SizedBox(height: 32),

                    // Special Handling Section
                    _buildSectionHeader(
                      'Special Requirements',
                      Icons.warning_amber,
                      'Let the driver know about special needs',
                    ),
                    const SizedBox(height: 16),
                    _buildSpecialHandlingSection(),
                    const SizedBox(height: 32),

                    // Driver Note
                    _buildDriverNoteSection(),
                    const SizedBox(height: 100),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
      bottomSheet: _buildBottomSheet(),
    );
  }

  Widget _buildInfoBanner() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [
            _primaryColor.withOpacity(0.2),
            _accentColor.withOpacity(0.1),
          ],
        ),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: _primaryColor.withOpacity(0.3)),
      ),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: _primaryColor.withOpacity(0.2),
              borderRadius: BorderRadius.circular(10),
            ),
            child: const Icon(
              Icons.info_outline,
              color: _primaryColor,
              size: 24,
            ),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Combined Ride + Cargo',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 15,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  'You\'ll travel in the vehicle along with your cargo. Perfect for valuable items or when personal handover is required.',
                  style: TextStyle(
                    color: Colors.white.withOpacity(0.7),
                    fontSize: 13,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSectionHeader(String title, IconData icon, String subtitle) {
    return Row(
      children: [
        Container(
          padding: const EdgeInsets.all(8),
          decoration: BoxDecoration(
            color: _primaryColor.withOpacity(0.15),
            borderRadius: BorderRadius.circular(8),
          ),
          child: Icon(icon, color: _primaryColor, size: 20),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 16,
                  fontWeight: FontWeight.w600,
                ),
              ),
              Text(
                subtitle,
                style: TextStyle(
                  color: Colors.white.withOpacity(0.5),
                  fontSize: 12,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildPassengerSection() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white.withOpacity(0.05),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.white.withOpacity(0.1)),
      ),
      child: Column(
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  'Number of Passengers',
                  style: TextStyle(
                    color: Colors.white.withOpacity(0.8),
                    fontSize: 14,
                  ),
                ),
              ),
              Container(
                decoration: BoxDecoration(
                  color: _primaryColor.withOpacity(0.1),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Row(
                  children: [
                    IconButton(
                      onPressed: () {
                        int count =
                            int.tryParse(_passengerCountController.text) ?? 1;
                        if (count > 1) {
                          setState(() {
                            _passengerCountController.text =
                                (count - 1).toString();
                          });
                        }
                      },
                      icon: const Icon(Icons.remove, color: _primaryColor),
                      iconSize: 20,
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 16),
                      child: Text(
                        _passengerCountController.text,
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                    IconButton(
                      onPressed: () {
                        int count =
                            int.tryParse(_passengerCountController.text) ?? 1;
                        if (count < 6) {
                          setState(() {
                            _passengerCountController.text =
                                (count + 1).toString();
                          });
                        }
                      },
                      icon: const Icon(Icons.add, color: _primaryColor),
                      iconSize: 20,
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Icon(
                Icons.info_outline,
                color: Colors.white.withOpacity(0.4),
                size: 16,
              ),
              const SizedBox(width: 8),
              Text(
                'Including yourself',
                style: TextStyle(
                  color: Colors.white.withOpacity(0.4),
                  fontSize: 12,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildCargoSection() {
    return Column(
      children: [
        // Cargo type selection
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.white.withOpacity(0.05),
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: Colors.white.withOpacity(0.1)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Cargo Type',
                style: TextStyle(
                  color: Colors.white.withOpacity(0.8),
                  fontSize: 14,
                ),
              ),
              const SizedBox(height: 12),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: _cargoTypes.map((type) {
                  final isSelected = _selectedCargoType == type['id'];
                  return GestureDetector(
                    onTap: () {
                      setState(() {
                        _selectedCargoType = type['id'];
                      });
                    },
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 14,
                        vertical: 10,
                      ),
                      decoration: BoxDecoration(
                        color: isSelected
                            ? _primaryColor.withOpacity(0.2)
                            : Colors.white.withOpacity(0.05),
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(
                          color: isSelected
                              ? _primaryColor
                              : Colors.white.withOpacity(0.1),
                        ),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            type['icon'],
                            color: isSelected
                                ? _primaryColor
                                : Colors.white.withOpacity(0.6),
                            size: 18,
                          ),
                          const SizedBox(width: 8),
                          Text(
                            type['label'],
                            style: TextStyle(
                              color: isSelected
                                  ? _primaryColor
                                  : Colors.white.withOpacity(0.6),
                              fontSize: 13,
                              fontWeight: isSelected
                                  ? FontWeight.w600
                                  : FontWeight.normal,
                            ),
                          ),
                        ],
                      ),
                    ),
                  );
                }).toList(),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),

        // Cargo description
        _buildTextField(
          controller: _cargoDescriptionController,
          label: 'Cargo Description',
          hint: 'Describe your cargo (e.g., 2 boxes of books)',
          maxLines: 3,
          validator: (value) {
            if (value == null || value.isEmpty) {
              return 'Please describe your cargo';
            }
            return null;
          },
        ),
        const SizedBox(height: 16),

        // Weight and value row
        Row(
          children: [
            Expanded(
              child: _buildTextField(
                controller: _cargoWeightController,
                label: 'Weight (kg)',
                hint: 'e.g., 10',
                keyboardType: TextInputType.number,
                prefixIcon: Icons.scale,
              ),
            ),
            const SizedBox(width: 16),
            Expanded(
              child: _buildTextField(
                controller: _cargoValueController,
                label: 'Value (₹)',
                hint: 'e.g., 5000',
                keyboardType: TextInputType.number,
                prefixIcon: Icons.currency_rupee,
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildRecipientSection() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white.withOpacity(0.05),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.white.withOpacity(0.1)),
      ),
      child: Column(
        children: [
          // Self recipient toggle
          Row(
            children: [
              Expanded(
                child: Text(
                  'I am the recipient',
                  style: TextStyle(
                    color: Colors.white.withOpacity(0.8),
                    fontSize: 14,
                  ),
                ),
              ),
              Switch(
                value: _isSelfRecipient,
                onChanged: (value) {
                  setState(() {
                    _isSelfRecipient = value;
                  });
                },
                activeColor: _primaryColor,
              ),
            ],
          ),

          // Recipient details if not self
          if (!_isSelfRecipient) ...[
            const SizedBox(height: 16),
            _buildTextField(
              controller: _recipientNameController,
              label: 'Recipient Name',
              hint: 'Full name of the recipient',
              prefixIcon: Icons.person_outline,
              validator: (value) {
                if (!_isSelfRecipient && (value == null || value.isEmpty)) {
                  return 'Please enter recipient name';
                }
                return null;
              },
            ),
            const SizedBox(height: 16),
            _buildTextField(
              controller: _recipientPhoneController,
              label: 'Recipient Phone',
              hint: '10-digit mobile number',
              keyboardType: TextInputType.phone,
              prefixIcon: Icons.phone_outlined,
              validator: (value) {
                if (!_isSelfRecipient && (value == null || value.isEmpty)) {
                  return 'Please enter recipient phone';
                }
                return null;
              },
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildSpecialHandlingSection() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white.withOpacity(0.05),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.white.withOpacity(0.1)),
      ),
      child: Column(
        children: [
          _buildCheckboxTile(
            'Fragile Items',
            'Handle with extra care',
            Icons.warning_amber,
            _isFragile,
            (value) => setState(() => _isFragile = value ?? false),
          ),
          const Divider(color: Colors.white12),
          _buildCheckboxTile(
            'Perishable Goods',
            'Time-sensitive delivery',
            Icons.ac_unit,
            _isPerishable,
            (value) => setState(() => _isPerishable = value ?? false),
          ),
          const Divider(color: Colors.white12),
          _buildCheckboxTile(
            'Special Handling Required',
            'Driver will be notified',
            Icons.pan_tool,
            _requiresSpecialHandling,
            (value) => setState(() => _requiresSpecialHandling = value ?? false),
          ),
        ],
      ),
    );
  }

  Widget _buildCheckboxTile(
    String title,
    String subtitle,
    IconData icon,
    bool value,
    ValueChanged<bool?> onChanged,
  ) {
    return InkWell(
      onTap: () => onChanged(!value),
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 8),
        child: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                color: value
                    ? _primaryColor.withOpacity(0.2)
                    : Colors.white.withOpacity(0.05),
                borderRadius: BorderRadius.circular(8),
              ),
              child: Icon(
                icon,
                color: value ? _primaryColor : Colors.white.withOpacity(0.5),
                size: 20,
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: TextStyle(
                      color: Colors.white.withOpacity(0.9),
                      fontSize: 14,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                  Text(
                    subtitle,
                    style: TextStyle(
                      color: Colors.white.withOpacity(0.5),
                      fontSize: 12,
                    ),
                  ),
                ],
              ),
            ),
            Checkbox(
              value: value,
              onChanged: onChanged,
              activeColor: _primaryColor,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(4),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildDriverNoteSection() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [
            Colors.amber.withOpacity(0.15),
            Colors.orange.withOpacity(0.1),
          ],
        ),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.amber.withOpacity(0.3)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                Icons.visibility,
                color: Colors.amber.shade300,
                size: 20,
              ),
              const SizedBox(width: 8),
              Text(
                'Driver Will See',
                style: TextStyle(
                  color: Colors.amber.shade300,
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Text(
            'The driver will review your cargo details before accepting the bid. They may adjust their bid based on:',
            style: TextStyle(
              color: Colors.white.withOpacity(0.7),
              fontSize: 13,
            ),
          ),
          const SizedBox(height: 8),
          _buildDriverNoteItem('Cargo weight and dimensions'),
          _buildDriverNoteItem('Special handling requirements'),
          _buildDriverNoteItem('Number of passengers'),
          _buildDriverNoteItem('Cargo value (for insurance purposes)'),
        ],
      ),
    );
  }

  Widget _buildDriverNoteItem(String text) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          Icon(
            Icons.check_circle,
            color: Colors.amber.shade300,
            size: 16,
          ),
          const SizedBox(width: 8),
          Text(
            text,
            style: TextStyle(
              color: Colors.white.withOpacity(0.6),
              fontSize: 12,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildTextField({
    required TextEditingController controller,
    required String label,
    required String hint,
    int maxLines = 1,
    TextInputType? keyboardType,
    IconData? prefixIcon,
    String? Function(String?)? validator,
  }) {
    return TextFormField(
      controller: controller,
      maxLines: maxLines,
      keyboardType: keyboardType,
      validator: validator,
      style: const TextStyle(color: Colors.white),
      decoration: InputDecoration(
        labelText: label,
        hintText: hint,
        labelStyle: TextStyle(color: Colors.white.withOpacity(0.6)),
        hintStyle: TextStyle(color: Colors.white.withOpacity(0.3)),
        prefixIcon: prefixIcon != null
            ? Icon(prefixIcon, color: _primaryColor.withOpacity(0.7))
            : null,
        filled: true,
        fillColor: Colors.white.withOpacity(0.05),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide(color: Colors.white.withOpacity(0.1)),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide(color: Colors.white.withOpacity(0.1)),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: _primaryColor),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: Colors.red),
        ),
      ),
    );
  }

  Widget _buildBottomSheet() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF1A1F36),
        borderRadius: const BorderRadius.vertical(top: Radius.circular(20)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.3),
            blurRadius: 20,
            offset: const Offset(0, -5),
          ),
        ],
      ),
      child: SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            // Summary row
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    gradient: const LinearGradient(
                      colors: [_gradientStart, _gradientEnd],
                    ),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: const Icon(
                    Icons.airport_shuttle,
                    color: Colors.white,
                    size: 24,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Passenger + Cargo Ride',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 16,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      Text(
                        '${_passengerCountController.text} passenger(s) • ${_selectedCargoType}',
                        style: TextStyle(
                          color: Colors.white.withOpacity(0.6),
                          fontSize: 13,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),

            // Continue button
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _onContinue,
                style: ElevatedButton.styleFrom(
                  backgroundColor: _primaryColor,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(14),
                  ),
                  elevation: 0,
                ),
                child: const Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Text(
                      'Continue to Select Vehicle',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    SizedBox(width: 8),
                    Icon(Icons.arrow_forward, size: 20),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _onContinue() {
    if (_formKey.currentState?.validate() ?? false) {
      // Collect all data and navigate to vehicle selection
      final bookingData = {
        'booking_type': 'passenger_with_cargo',
        'passenger_count': int.tryParse(_passengerCountController.text) ?? 1,
        'cargo': {
          'type': _selectedCargoType,
          'description': _cargoDescriptionController.text,
          'weight_kg': double.tryParse(_cargoWeightController.text),
          'value': double.tryParse(_cargoValueController.text),
          'is_fragile': _isFragile,
          'is_perishable': _isPerishable,
          'requires_special_handling': _requiresSpecialHandling,
        },
        'recipient': _isSelfRecipient
            ? {'is_self': true}
            : {
                'is_self': false,
                'name': _recipientNameController.text,
                'phone': _recipientPhoneController.text,
              },
      };

      // Navigate to vehicle selection with booking data
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: const Text('Proceeding to vehicle selection...'),
          backgroundColor: _primaryColor,
        ),
      );

      // TODO: Navigate to vehicle selection screen
      // context.push('/booking/vehicle-select', extra: bookingData);
    }
  }
}
