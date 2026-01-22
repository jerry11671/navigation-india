import 'package:flutter/material.dart';
import '../theme/navigate_colors.dart';

class GenderSelectionDialog extends StatefulWidget {
  final String? initialValue;
  final Function(String) onSelected;

  const GenderSelectionDialog({
    super.key,
    this.initialValue,
    required this.onSelected,
  });

  @override
  State<GenderSelectionDialog> createState() => _GenderSelectionDialogState();
}

class _GenderSelectionDialogState extends State<GenderSelectionDialog> {
  String? _selectedGender;

  @override
  void initState() {
    super.initState();
    _selectedGender = widget.initialValue;
  }

  @override
  Widget build(BuildContext context) {
    return Dialog(
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
      ),
      child: Container(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Select Gender',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w600,
                color: NavigateColors.textDark,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Please select your gender',
              style: TextStyle(
                fontSize: 13,
                color: NavigateColors.textGray,
              ),
            ),
            const SizedBox(height: 24),
            _buildGenderOption(
              icon: Icons.male,
              label: 'Male',
              value: 'male',
            ),
            const SizedBox(height: 12),
            _buildGenderOption(
              icon: Icons.female,
              label: 'Female',
              value: 'female',
            ),
            const SizedBox(height: 12),
            _buildGenderOption(
              icon: Icons.transgender,
              label: 'Other',
              value: 'other',
            ),
            const SizedBox(height: 24),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                TextButton(
                  onPressed: () => Navigator.pop(context),
                  child: const Text(
                    'Cancel',
                    style: TextStyle(
                      color: NavigateColors.textGray,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                ElevatedButton(
                  onPressed: _selectedGender != null
                      ? () {
                          widget.onSelected(_selectedGender!);
                          Navigator.pop(context);
                        }
                      : null,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: NavigateColors.primaryBlue,
                    foregroundColor: Colors.white,
                    elevation: 0,
                    padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                    ),
                  ),
                  child: const Text(
                    'Confirm',
                    style: TextStyle(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildGenderOption({
    required IconData icon,
    required String label,
    required String value,
  }) {
    final isSelected = _selectedGender == value;

    return GestureDetector(
      onTap: () => setState(() => _selectedGender = value),
      child: Container(
        padding: const EdgeInsets.all(16),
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
            Icon(
              icon,
              color: isSelected ? NavigateColors.primaryBlue : NavigateColors.textGray,
              size: 24,
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Text(
                label,
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w600,
                  color: isSelected ? NavigateColors.primaryBlue : NavigateColors.textDark,
                ),
              ),
            ),
            Radio<String>(
              value: value,
              groupValue: _selectedGender,
              onChanged: (val) => setState(() => _selectedGender = val),
              activeColor: NavigateColors.primaryBlue,
            ),
          ],
        ),
      ),
    );
  }
}

void showGenderSelectionDialog({
  required BuildContext context,
  String? initialValue,
  required Function(String) onSelected,
}) {
  showDialog(
    context: context,
    builder: (context) => GenderSelectionDialog(
      initialValue: initialValue,
      onSelected: onSelected,
    ),
  );
}
