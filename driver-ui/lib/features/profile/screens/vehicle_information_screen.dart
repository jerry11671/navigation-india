import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

class VehicleInformationScreen extends StatelessWidget {
  const VehicleInformationScreen({super.key});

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
          'Vehicle Information',
          style: TextStyle(
            color: NavigateColors.textDark,
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            _VehicleCard(
              vehicleName: 'Vehicle 1',
              vehicleModel: 'Wagon R, Dark Grey',
              status: VehicleStatus.active,
              onTap: () {},
            ),
            const SizedBox(height: 12),
            _VehicleCard(
              vehicleName: 'Vehicle 2',
              vehicleModel: 'Maruti Suzuki Dzire, White',
              status: VehicleStatus.pending,
              onTap: () {},
            ),
            const SizedBox(height: 24),
            SizedBox(
              height: 48,
              child: ElevatedButton(
                onPressed: () {
                  Navigator.pushNamed(context, '/profile/vehicle-registration');
                },
                style: ElevatedButton.styleFrom(
                  backgroundColor: NavigateColors.textDark,
                  foregroundColor: Colors.white,
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(24),
                  ),
                ),
                child: const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.add, size: 20),
                    SizedBox(width: 8),
                    Text('Add', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 32),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: NavigateColors.lightGray,
                borderRadius: BorderRadius.circular(8),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      VehicleStatusDot(status: VehicleStatus.active, size: 8),
                      const SizedBox(width: 8),
                      const Expanded(
                        child: Text(
                          'Vehicle is reviewed and ready to use.',
                          style: TextStyle(fontSize: 12, color: NavigateColors.textDark),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      VehicleStatusDot(status: VehicleStatus.pending, size: 8),
                      const SizedBox(width: 8),
                      const Expanded(
                        child: Text(
                          'The vehicle is currently undergoing the review process.',
                          style: TextStyle(fontSize: 12, color: NavigateColors.textDark),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      VehicleStatusDot(status: VehicleStatus.rejected, size: 8),
                      const SizedBox(width: 8),
                      const Expanded(
                        child: Text(
                          'Vehicle is reviewed and rejected.',
                          style: TextStyle(fontSize: 12, color: NavigateColors.textDark),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _VehicleCard extends StatelessWidget {
  final String vehicleName;
  final String vehicleModel;
  final VehicleStatus status;
  final VoidCallback? onTap;

  const _VehicleCard({
    required this.vehicleName,
    required this.vehicleModel,
    required this.status,
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: NavigateColors.border),
        ),
        child: Row(
          children: [
            Row(
              children: [
                VehicleStatusDot(status: status),
                const SizedBox(width: 8),
                Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      vehicleName,
                      style: const TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w600,
                        color: NavigateColors.textDark,
                      ),
                    ),
                    Text(
                      vehicleModel,
                      style: const TextStyle(
                        fontSize: 12,
                        color: NavigateColors.textGray,
                      ),
                    ),
                  ],
                ),
              ],
            ),
            const Spacer(),
            if (status == VehicleStatus.active)
              NavigateStatusBadge(
                text: 'Active',
                type: NavigateStatusType.active,
              ),
            const SizedBox(width: 8),
            const Icon(Icons.chevron_right, color: NavigateColors.textGray),
          ],
        ),
      ),
    );
  }
}
