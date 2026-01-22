import 'package:flutter/material.dart';
import 'package:navigate_ui/navigate_ui.dart';

import '../models/vehicle_model.dart';

/// Vehicle selection card widget
class VehicleCard extends StatelessWidget {
  final VehicleModel vehicle;
  final bool isSelected;
  final VoidCallback onTap;

  const VehicleCard({
    super.key,
    required this.vehicle,
    required this.isSelected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: isSelected
              ? NavigateColors.customerPrimary.withOpacity(0.05)
              : Colors.white,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: isSelected
                ? NavigateColors.customerPrimary
                : Colors.grey.shade200,
            width: isSelected ? 2 : 1,
          ),
          boxShadow: isSelected
              ? [
                  BoxShadow(
                    color: NavigateColors.customerPrimary.withOpacity(0.1),
                    blurRadius: 8,
                    offset: const Offset(0, 2),
                  ),
                ]
              : null,
        ),
        child: Row(
          children: [
            // Vehicle icon
            Container(
              width: 56,
              height: 56,
              decoration: BoxDecoration(
                color: _getPhaseColor(vehicle.phase).withOpacity(0.1),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Center(
                child: Text(
                  vehicle.icon,
                  style: const TextStyle(fontSize: 28),
                ),
              ),
            ),
            const SizedBox(width: 12),
            
            // Vehicle info
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          vehicle.name,
                          style: const TextStyle(
                            fontWeight: FontWeight.w600,
                            fontSize: 16,
                          ),
                        ),
                      ),
                      if (vehicle.auctionEnabled)
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 6,
                            vertical: 2,
                          ),
                          decoration: BoxDecoration(
                            color: NavigateColors.info.withOpacity(0.1),
                            borderRadius: BorderRadius.circular(4),
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Icon(
                                Icons.gavel,
                                size: 12,
                                color: NavigateColors.info,
                              ),
                              const SizedBox(width: 2),
                              Text(
                                '±${(vehicle.auctionFlexibility * 100).toInt()}%',
                                style: TextStyle(
                                  fontSize: 10,
                                  color: NavigateColors.info,
                                  fontWeight: FontWeight.w500,
                                ),
                              ),
                            ],
                          ),
                        ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Row(
                    children: [
                      Text(
                        '₹${vehicle.baseFare.toStringAsFixed(0)}',
                        style: TextStyle(
                          fontWeight: FontWeight.bold,
                          color: NavigateColors.customerPrimary,
                        ),
                      ),
                      Text(
                        ' base',
                        style: TextStyle(
                          color: NavigateColors.customerTextSecondary,
                          fontSize: 12,
                        ),
                      ),
                      if (vehicle.perKm > 0) ...[
                        Text(
                          ' + ₹${vehicle.perKm.toStringAsFixed(0)}/km',
                          style: TextStyle(
                            color: NavigateColors.customerTextSecondary,
                            fontSize: 12,
                          ),
                        ),
                      ],
                    ],
                  ),
                  const SizedBox(height: 4),
                  // KYC and verification badges
                  Wrap(
                    spacing: 4,
                    runSpacing: 4,
                    children: [
                      _buildBadge(
                        _getKycLabel(vehicle.kycLevel),
                        _getKycColor(vehicle.kycLevel),
                      ),
                      if (vehicle.driverDocsRequired)
                        _buildBadge('Doc Verify', NavigateColors.warning),
                      if (vehicle.driverPurposeRequired)
                        _buildBadge('Purpose', NavigateColors.segmentSpecialty),
                    ],
                  ),
                ],
              ),
            ),
            
            // Selection indicator
            if (isSelected)
              Container(
                width: 24,
                height: 24,
                decoration: BoxDecoration(
                  color: NavigateColors.customerPrimary,
                  shape: BoxShape.circle,
                ),
                child: const Icon(
                  Icons.check,
                  color: Colors.white,
                  size: 16,
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildBadge(String label, Color color) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
      decoration: BoxDecoration(
        color: color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(4),
        border: Border.all(color: color.withOpacity(0.3)),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 10,
          color: color,
          fontWeight: FontWeight.w500,
        ),
      ),
    );
  }

  Color _getPhaseColor(int phase) {
    switch (phase) {
      case 1:
        return NavigateColors.segmentStandard;
      case 2:
        return NavigateColors.segmentPremium;
      case 3:
        return NavigateColors.segmentLcv;
      case 4:
        return NavigateColors.segmentOutstation;
      case 5:
        return NavigateColors.segmentSpecialty;
      default:
        return NavigateColors.customerPrimary;
    }
  }

  String _getKycLabel(String kycLevel) {
    switch (kycLevel) {
      case 'phone_otp':
        return 'Phone';
      case 'aadhaar':
        return 'Aadhaar';
      case 'aadhaar_pan':
        return 'Aadhaar+PAN';
      case 'aadhaar_pan_eway':
        return 'E-way';
      case 'aadhaar_pan_permit':
        return 'Permit';
      case 'full_kyc':
        return 'Full KYC';
      case 'post_service':
        return 'Emergency';
      default:
        return 'Verify';
    }
  }

  Color _getKycColor(String kycLevel) {
    switch (kycLevel) {
      case 'phone_otp':
        return NavigateColors.success;
      case 'aadhaar':
        return NavigateColors.info;
      case 'aadhaar_pan':
        return NavigateColors.customerPrimary;
      case 'aadhaar_pan_eway':
        return NavigateColors.warning;
      case 'aadhaar_pan_permit':
        return NavigateColors.segmentHcv;
      case 'full_kyc':
        return NavigateColors.segmentPremium;
      case 'post_service':
        return NavigateColors.danger;
      default:
        return NavigateColors.customerTextSecondary;
    }
  }
}
