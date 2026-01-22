import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';
import 'figma_buttons.dart';

class NavigateWarningDialog extends StatelessWidget {
  final String title;
  final String message;
  final String buttonText;
  final VoidCallback? onButtonPressed;

  const NavigateWarningDialog({
    super.key,
    required this.title,
    required this.message,
    this.buttonText = 'Upgrade to Premium',
    this.onButtonPressed,
  });

  @override
  Widget build(BuildContext context) {
    return Dialog(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 60,
              height: 60,
              decoration: const BoxDecoration(
                color: NavigateColors.warningLight,
                shape: BoxShape.circle,
              ),
              child: const Icon(Icons.warning_rounded, color: NavigateColors.warning, size: 36),
            ),
            const SizedBox(height: 16),
            Text(title, textAlign: TextAlign.center, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600, color: NavigateColors.textDark)),
            const SizedBox(height: 8),
            Text(message, textAlign: TextAlign.center, style: const TextStyle(fontSize: 14, color: NavigateColors.textGray)),
            const SizedBox(height: 24),
            NavigateButton(text: buttonText, onPressed: onButtonPressed ?? () => Navigator.of(context).pop()),
          ],
        ),
      ),
    );
  }
}

class NavigateErrorDialog extends StatelessWidget {
  final String title;
  final String message;
  final String buttonText;

  const NavigateErrorDialog({super.key, required this.title, required this.message, this.buttonText = 'Ok'});

  @override
  Widget build(BuildContext context) {
    return Dialog(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 60,
              height: 60,
              decoration: const BoxDecoration(color: NavigateColors.dangerLight, shape: BoxShape.circle),
              child: const Icon(Icons.cancel_outlined, color: NavigateColors.danger, size: 36),
            ),
            const SizedBox(height: 16),
            Text(title, textAlign: TextAlign.center, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600, color: NavigateColors.textDark)),
            const SizedBox(height: 8),
            Text(message, textAlign: TextAlign.center, style: const TextStyle(fontSize: 14, color: NavigateColors.textGray)),
            const SizedBox(height: 24),
            NavigateButton(text: buttonText, onPressed: () => Navigator.of(context).pop()),
          ],
        ),
      ),
    );
  }
}

class NavigateInfoDialog extends StatelessWidget {
  final String title;
  final String message;
  final String buttonText;
  final IconData icon;

  const NavigateInfoDialog({super.key, required this.title, required this.message, this.buttonText = 'OK', this.icon = Icons.access_time});

  @override
  Widget build(BuildContext context) {
    return Dialog(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      child: Container(
        decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(16), border: Border.all(color: NavigateColors.primaryBlue, width: 2)),
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 48, color: NavigateColors.textGray),
            const SizedBox(height: 16),
            Text(title, textAlign: TextAlign.center, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600, color: NavigateColors.textDark)),
            const SizedBox(height: 8),
            Text(message, textAlign: TextAlign.center, style: const TextStyle(fontSize: 14, color: NavigateColors.textGray)),
            const SizedBox(height: 24),
            NavigateButton(text: buttonText, onPressed: () => Navigator.of(context).pop()),
          ],
        ),
      ),
    );
  }
}

class NavigateConfirmDialog extends StatelessWidget {
  final String title;
  final String message;
  final String confirmText;
  final String rejectText;

  const NavigateConfirmDialog({super.key, required this.title, required this.message, this.confirmText = 'Confirm', this.rejectText = 'Reject'});

  @override
  Widget build(BuildContext context) {
    return Dialog(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(title, textAlign: TextAlign.center, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600, color: NavigateColors.textDark)),
            const SizedBox(height: 8),
            Text(message, textAlign: TextAlign.center, style: const TextStyle(fontSize: 14, color: NavigateColors.textGray)),
            const SizedBox(height: 24),
            Row(
              children: [
                Expanded(child: NavigateOutlinedButton(text: rejectText, onPressed: () => Navigator.of(context).pop(false))),
                const SizedBox(width: 12),
                Expanded(child: NavigateButton(text: confirmText, onPressed: () => Navigator.of(context).pop(true))),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class VehicleSelectorDialog extends StatefulWidget {
  final List<VehicleOption> vehicles;
  final String? selectedId;

  const VehicleSelectorDialog({super.key, required this.vehicles, this.selectedId});

  @override
  State<VehicleSelectorDialog> createState() => _VehicleSelectorDialogState();
}

class _VehicleSelectorDialogState extends State<VehicleSelectorDialog> {
  late String? _selectedId;

  @override
  void initState() {
    super.initState();
    _selectedId = widget.selectedId;
  }

  @override
  Widget build(BuildContext context) {
    return Dialog(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Row(mainAxisAlignment: MainAxisAlignment.end, children: [GestureDetector(onTap: () => Navigator.of(context).pop(), child: const Icon(Icons.close, color: NavigateColors.textGray))]),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceEvenly,
              children: widget.vehicles.map((vehicle) {
                final isSelected = _selectedId == vehicle.id;
                return GestureDetector(
                  onTap: () => setState(() => _selectedId = vehicle.id),
                  child: Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: isSelected ? NavigateColors.primaryBlueBg : Colors.white,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: isSelected ? NavigateColors.primaryBlue : NavigateColors.border, width: isSelected ? 2 : 1),
                    ),
                    child: Column(
                      children: [
                        Icon(Icons.directions_car_outlined, size: 40, color: isSelected ? NavigateColors.primaryBlue : NavigateColors.textGray),
                        const SizedBox(height: 8),
                        Text(vehicle.name, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: isSelected ? NavigateColors.primaryBlue : NavigateColors.textDark)),
                        Text(vehicle.plateNumber, style: const TextStyle(fontSize: 10, color: NavigateColors.textGray)),
                      ],
                    ),
                  ),
                );
              }).toList(),
            ),
            const SizedBox(height: 20),
            NavigateButton(text: 'Select Vehicle', onPressed: _selectedId != null ? () => Navigator.of(context).pop(_selectedId) : null),
          ],
        ),
      ),
    );
  }
}

class VehicleOption {
  final String id;
  final String name;
  final String plateNumber;
  const VehicleOption({required this.id, required this.name, required this.plateNumber});
}
