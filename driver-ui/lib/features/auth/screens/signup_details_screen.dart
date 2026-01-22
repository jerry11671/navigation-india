import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_ui/navigate_ui.dart';
import 'package:dio/dio.dart';
import 'package:navigate_core/navigate_core.dart';

import '../providers/auth_provider.dart';

/// All 45 vehicle types available on Navigate platform
class VehicleType {
  final String id;
  final String name;
  final String category;
  final String segment;
  final String description;
  final String icon;

  const VehicleType({
    required this.id,
    required this.name,
    required this.category,
    required this.segment,
    required this.description,
    required this.icon,
  });
}

class SignupDetailsScreen extends ConsumerStatefulWidget {
  final String phoneNumber;

  const SignupDetailsScreen({
    super.key,
    required this.phoneNumber,
  });

  @override
  ConsumerState<SignupDetailsScreen> createState() => _SignupDetailsScreenState();
}

class _SignupDetailsScreenState extends ConsumerState<SignupDetailsScreen> {
  final _formKey = GlobalKey<FormState>();
  final _firstNameController = TextEditingController();
  final _lastNameController = TextEditingController();
  final _emailController = TextEditingController();
  final _vehicleNumberController = TextEditingController();
  
  String _selectedCategory = 'passenger';
  String _selectedSegment = 'economy';
  String _selectedVehicleTypeId = 'VT001';
  
  List<dynamic> _vehicleTypes = [];
  Map<String, List<dynamic>> _segments = {};
  bool _isLoading = false;
  bool _isLoadingVehicles = true;

  @override
  void initState() {
    super.initState();
    _loadVehicleTypes();
  }

  Future<void> _loadVehicleTypes() async {
    try {
      final dio = Dio();
      final config = AppConfig.fromEnv();
      final apiBaseUrl = config.apiBaseUrl;
      
      // Load vehicle types from manage endpoint
      final vehiclesResponse = await dio.get('$apiBaseUrl/manage/vehicle-types/');
      
      // Filter by category
      final allVehicles = vehiclesResponse.data as List;
      final filteredVehicles = allVehicles.where((v) => 
        v['category']?.toString().toLowerCase() == _selectedCategory.toLowerCase()
      ).toList();
      
      setState(() {
        _vehicleTypes = filteredVehicles.isNotEmpty ? filteredVehicles : allVehicles;
        _isLoadingVehicles = false;
        
        // Set default selection
        if (_vehicleTypes.isNotEmpty) {
          _selectedVehicleTypeId = _vehicleTypes.first['id'];
          _selectedSegment = _vehicleTypes.first['segment'] ?? 'economy';
        }
      });
    } catch (e) {
      print('Failed to load vehicle types: $e');
      setState(() => _isLoadingVehicles = false);
    }
  }

  Future<void> _onCategoryChanged(String category) async {
    setState(() {
      _selectedCategory = category;
      _isLoadingVehicles = true;
    });
    await _loadVehicleTypes();
  }

  @override
  void dispose() {
    _firstNameController.dispose();
    _lastNameController.dispose();
    _emailController.dispose();
    _vehicleNumberController.dispose();
    super.dispose();
  }

  Future<void> _register() async {
    if (!_formKey.currentState!.validate()) {
      return;
    }

    setState(() => _isLoading = true);

    print('📝 Registering driver: ${_firstNameController.text} ${_lastNameController.text}');
    print('   Vehicle: ${_vehicleNumberController.text} ($_selectedVehicleTypeId)');

    try {
      await ref.read(authOTPProvider.notifier).register(
        phoneNumber: widget.phoneNumber,
        firstName: _firstNameController.text,
        lastName: _lastNameController.text,
        email: _emailController.text,
        dob: '',  // Optional for driver
        gender: '',  // Optional for driver
        vehicleNumber: _vehicleNumberController.text,
        vehicleType: _selectedVehicleTypeId,
      );

      print('✅ Driver registration successful');

      if (mounted) {
        context.go('/home');
      }
    } catch (e) {
      print('❌ Driver registration failed: $e');

      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Registration failed: $e')),
        );
      }
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 460),
              child: GlassCard(
                child: Form(
                  key: _formKey,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Text(
                        'Driver Registration',
                        style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                              fontWeight: FontWeight.w700,
                            ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        'Complete your profile to start earning.',
                        style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                              color: Colors.grey,
                            ),
                      ),
                      const SizedBox(height: 24),
                      NeonInput(
                        controller: _firstNameController,
                        hintText: 'First Name',
                        textInputAction: TextInputAction.next,
                      ),
                      const SizedBox(height: 16),
                      NeonInput(
                        controller: _lastNameController,
                        hintText: 'Last Name',
                        textInputAction: TextInputAction.next,
                      ),
                      const SizedBox(height: 16),
                      NeonInput(
                        controller: _emailController,
                        hintText: 'Email',
                        keyboardType: TextInputType.emailAddress,
                        textInputAction: TextInputAction.next,
                      ),
                      const SizedBox(height: 16),
                      NeonInput(
                        controller: _vehicleNumberController,
                        hintText: 'Vehicle Number (e.g., MH01AB1234)',
                        textInputAction: TextInputAction.done,
                      ),
                      const SizedBox(height: 24),
                      
                      // Category Selection
                      Text(
                        'Vehicle Category',
                        style: Theme.of(context).textTheme.titleSmall?.copyWith(
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Expanded(
                            child: _CategoryChip(
                              label: 'Passenger',
                              isSelected: _selectedCategory == 'passenger',
                              onTap: () => _onCategoryChanged('passenger'),
                              color: NavigateColors.driverPrimary,
                            ),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: _CategoryChip(
                              label: 'Logistics',
                              isSelected: _selectedCategory == 'logistics',
                              onTap: () => _onCategoryChanged('logistics'),
                              color: NavigateColors.driverAccent,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 16),
                      
                      // Vehicle Type Selection
                      Text(
                        'Select Your Vehicle Type (45 options)',
                        style: Theme.of(context).textTheme.titleSmall?.copyWith(
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 8),
                      
                      if (_isLoadingVehicles)
                        const Center(child: CircularProgressIndicator())
                      else
                        Container(
                          height: 200,
                          decoration: BoxDecoration(
                            border: Border.all(color: Theme.of(context).dividerColor),
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: ListView.builder(
                            itemCount: _vehicleTypes.length,
                            itemBuilder: (context, index) {
                              final vehicle = _vehicleTypes[index];
                              final isSelected = vehicle['id'] == _selectedVehicleTypeId;
                              return ListTile(
                                dense: true,
                                selected: isSelected,
                                selectedTileColor: NavigateColors.driverPrimary.withOpacity(0.1),
                                leading: Icon(
                                  _getVehicleIcon(vehicle['icon'] ?? ''),
                                  color: isSelected ? NavigateColors.driverPrimary : null,
                                ),
                                title: Text(
                                  vehicle['name'] ?? '',
                                  style: TextStyle(
                                    fontWeight: isSelected ? FontWeight.bold : FontWeight.normal,
                                  ),
                                ),
                                subtitle: Text(
                                  vehicle['description'] ?? '',
                                  style: const TextStyle(fontSize: 11),
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                ),
                                trailing: isSelected
                                    ? const Icon(Icons.check_circle, color: NavigateColors.driverPrimary)
                                    : null,
                                onTap: () {
                                  setState(() {
                                    _selectedVehicleTypeId = vehicle['id'];
                                    _selectedSegment = vehicle['segment'] ?? '';
                                  });
                                },
                              );
                            },
                          ),
                        ),
                      
                      const SizedBox(height: 8),
                      if (_selectedVehicleTypeId.isNotEmpty)
                        Container(
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: NavigateColors.driverPrimary.withOpacity(0.1),
                            borderRadius: BorderRadius.circular(8),
                            border: Border.all(color: NavigateColors.driverPrimary),
                          ),
                          child: Row(
                            children: [
                              const Icon(Icons.check_circle, color: NavigateColors.driverPrimary),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  'Selected: ${_vehicleTypes.firstWhere((v) => v['id'] == _selectedVehicleTypeId, orElse: () => {'name': 'Unknown'})['name']}',
                                  style: const TextStyle(fontWeight: FontWeight.w600),
                                ),
                              ),
                            ],
                          ),
                        ),
                      const SizedBox(height: 24),
                      PrimaryButton(
                        label: _isLoading ? 'Creating Account...' : 'Complete Signup',
                        onPressed: _isLoading ? null : _register,
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  IconData _getVehicleIcon(String iconName) {
    switch (iconName) {
      case 'auto_rickshaw':
        return Icons.electric_rickshaw;
      case 'e_rickshaw':
        return Icons.electric_rickshaw;
      case 'bike_taxi':
      case 'bike_courier':
        return Icons.two_wheeler;
      case 'mini':
      case 'hatchback':
        return Icons.directions_car;
      case 'sedan':
      case 'premium_sedan':
      case 'luxury_sedan':
        return Icons.directions_car_filled;
      case 'compact_suv':
      case 'suv':
      case 'premium_suv':
      case 'luxury_suv':
        return Icons.directions_car;
      case 'muv':
      case 'xl_6':
      case 'xl_7':
        return Icons.airport_shuttle;
      case 'electric_car':
        return Icons.electric_car;
      case 'executive':
        return Icons.local_taxi;
      case 'wheelchair_accessible':
        return Icons.accessible;
      case 'women_only':
        return Icons.woman;
      case 'pet_friendly':
        return Icons.pets;
      case 'outstation_sedan':
      case 'outstation_suv':
        return Icons.flight_takeoff;
      case 'tempo_12':
      case 'tempo_17':
      case 'mini_bus':
        return Icons.directions_bus;
      case 'scooter_delivery':
        return Icons.moped;
      case 'e_bike_delivery':
        return Icons.electric_bike;
      case 'auto_cargo':
      case 'e_cart':
        return Icons.local_shipping;
      case 'tata_ace':
      case 'pickup_1ton':
      case 'pickup_1.5ton':
        return Icons.local_shipping;
      case 'closed_van':
      case 'reefer_van':
        return Icons.local_shipping;
      case 'eicher_3ton':
      case 'truck_5ton':
      case 'truck_10ton':
      case 'truck_15ton':
        return Icons.local_shipping;
      case 'container_7ton':
      case 'container_40ft':
        return Icons.inventory_2;
      case 'trailer_20ton':
        return Icons.rv_hookup;
      case 'flatbed':
        return Icons.view_module;
      case 'tanker':
        return Icons.local_gas_station;
      case 'car_carrier':
        return Icons.directions_car;
      default:
        return Icons.directions_car;
    }
  }
}

class _CategoryChip extends StatelessWidget {
  final String label;
  final bool isSelected;
  final VoidCallback onTap;
  final Color color;

  const _CategoryChip({
    required this.label,
    required this.isSelected,
    required this.onTap,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 16),
        decoration: BoxDecoration(
          color: isSelected ? color : Colors.transparent,
          border: Border.all(color: color),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Center(
          child: Text(
            label,
            style: TextStyle(
              color: isSelected ? Colors.white : color,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
      ),
    );
  }
}
