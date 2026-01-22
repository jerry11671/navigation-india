import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'training_theme.dart';

/// Certificate types available
enum CertificateType {
  basic('NAV_CERT_BASIC', 'Navigate Certified Driver', Color(0xFF00FFD1), 2),
  professional('NAV_CERT_PRO', 'Navigate Professional Driver', Color(0xFFFFD700), 2),
  elite('NAV_CERT_ELITE', 'Navigate Elite Driver', Color(0xFFE5E4E2), 3);

  final String id;
  final String name;
  final Color badgeColor;
  final int validityYears;

  const CertificateType(this.id, this.name, this.badgeColor, this.validityYears);
}

/// Certificate data model
class CertificateData {
  final String certificateId;
  final CertificateType type;
  final String driverName;
  final String driverId;
  final DateTime issueDate;
  final DateTime expiryDate;
  final int totalHoursCompleted;
  final int modulesCompleted;
  final double averageScore;
  final String qrCodeData;

  CertificateData({
    required this.certificateId,
    required this.type,
    required this.driverName,
    required this.driverId,
    required this.issueDate,
    required this.expiryDate,
    required this.totalHoursCompleted,
    required this.modulesCompleted,
    required this.averageScore,
    required this.qrCodeData,
  });

  bool get isValid => DateTime.now().isBefore(expiryDate);
}

/// Professional certificate widget designed for printing
class CertificateWidget extends StatelessWidget {
  final CertificateData certificate;
  final bool forPrint;

  const CertificateWidget({
    super.key,
    required this.certificate,
    this.forPrint = false,
  });

  @override
  Widget build(BuildContext context) {
    final bgColor = forPrint ? Colors.white : TrainingTheme.background;
    final textColor = forPrint ? Colors.black87 : TrainingTheme.textHigh;
    final mutedColor = forPrint ? Colors.black54 : TrainingTheme.textMuted;

    return Container(
      width: 800,
      height: 566, // A4 landscape ratio
      decoration: BoxDecoration(
        color: bgColor,
        border: Border.all(
          color: certificate.type.badgeColor,
          width: 4,
        ),
        boxShadow: forPrint
            ? null
            : [
                BoxShadow(
                  color: certificate.type.badgeColor.withOpacity(0.3),
                  blurRadius: 20,
                  spreadRadius: 5,
                ),
              ],
      ),
      child: Stack(
        children: [
          // Decorative corner elements
          _buildCornerDecoration(Alignment.topLeft),
          _buildCornerDecoration(Alignment.topRight),
          _buildCornerDecoration(Alignment.bottomLeft),
          _buildCornerDecoration(Alignment.bottomRight),

          // Inner border
          Positioned.fill(
            child: Container(
              margin: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                border: Border.all(
                  color: certificate.type.badgeColor.withOpacity(0.5),
                  width: 2,
                ),
              ),
            ),
          ),

          // Certificate content
          Padding(
            padding: const EdgeInsets.all(40),
            child: Column(
              children: [
                // Header with logo
                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    _buildLogo(forPrint),
                    const SizedBox(width: 16),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'NAVIGATE',
                          style: TextStyle(
                            fontSize: 28,
                            fontWeight: FontWeight.bold,
                            color: forPrint ? Colors.black : TrainingTheme.accent,
                            letterSpacing: 4,
                          ),
                        ),
                        Text(
                          'DRIVER ACADEMY',
                          style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w500,
                            color: mutedColor,
                            letterSpacing: 3,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),

                const SizedBox(height: 24),

                // Certificate title
                Text(
                  'CERTIFICATE OF COMPLETION',
                  style: TextStyle(
                    fontSize: 24,
                    fontWeight: FontWeight.w300,
                    color: textColor,
                    letterSpacing: 6,
                  ),
                ),

                const SizedBox(height: 8),

                // Decorative line
                Container(
                  width: 200,
                  height: 2,
                  decoration: BoxDecoration(
                    gradient: LinearGradient(
                      colors: [
                        Colors.transparent,
                        certificate.type.badgeColor,
                        Colors.transparent,
                      ],
                    ),
                  ),
                ),

                const SizedBox(height: 24),

                // "This is to certify that"
                Text(
                  'This is to certify that',
                  style: TextStyle(
                    fontSize: 14,
                    fontStyle: FontStyle.italic,
                    color: mutedColor,
                  ),
                ),

                const SizedBox(height: 12),

                // Driver name
                Text(
                  certificate.driverName.toUpperCase(),
                  style: TextStyle(
                    fontSize: 36,
                    fontWeight: FontWeight.bold,
                    color: textColor,
                    letterSpacing: 2,
                  ),
                ),

                const SizedBox(height: 12),

                // Achievement text
                Text(
                  'has successfully completed the',
                  style: TextStyle(
                    fontSize: 14,
                    fontStyle: FontStyle.italic,
                    color: mutedColor,
                  ),
                ),

                const SizedBox(height: 8),

                // Certificate type badge
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 8),
                  decoration: BoxDecoration(
                    color: certificate.type.badgeColor.withOpacity(forPrint ? 0.2 : 0.1),
                    borderRadius: BorderRadius.circular(24),
                    border: Border.all(
                      color: certificate.type.badgeColor,
                      width: 2,
                    ),
                  ),
                  child: Text(
                    certificate.type.name.toUpperCase(),
                    style: TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                      color: forPrint ? Colors.black87 : certificate.type.badgeColor,
                      letterSpacing: 2,
                    ),
                  ),
                ),

                const SizedBox(height: 16),

                // Training details
                Text(
                  '${certificate.totalHoursCompleted} Hours of Professional Training',
                  style: TextStyle(
                    fontSize: 14,
                    color: mutedColor,
                  ),
                ),

                Text(
                  '${certificate.modulesCompleted} Modules Completed • Average Score: ${certificate.averageScore.toStringAsFixed(1)}%',
                  style: TextStyle(
                    fontSize: 12,
                    color: mutedColor,
                  ),
                ),

                const Spacer(),

                // Bottom section with dates and signatures
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    // Issue date
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Issue Date',
                          style: TextStyle(fontSize: 10, color: mutedColor),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          _formatDate(certificate.issueDate),
                          style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w600,
                            color: textColor,
                          ),
                        ),
                      ],
                    ),

                    // Certificate ID and QR placeholder
                    Column(
                      children: [
                        Container(
                          width: 60,
                          height: 60,
                          decoration: BoxDecoration(
                            border: Border.all(color: mutedColor),
                            borderRadius: BorderRadius.circular(4),
                          ),
                          child: Center(
                            child: Icon(
                              Icons.qr_code_2,
                              size: 40,
                              color: mutedColor,
                            ),
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          certificate.certificateId,
                          style: TextStyle(
                            fontSize: 8,
                            fontFamily: 'monospace',
                            color: mutedColor,
                          ),
                        ),
                      ],
                    ),

                    // Expiry date
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        Text(
                          'Valid Until',
                          style: TextStyle(fontSize: 10, color: mutedColor),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          _formatDate(certificate.expiryDate),
                          style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w600,
                            color: textColor,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),

                const SizedBox(height: 16),

                // Signature line
                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    _buildSignatureLine('Program Director', textColor, mutedColor),
                    const SizedBox(width: 80),
                    _buildSignatureLine('Chief Training Officer', textColor, mutedColor),
                  ],
                ),

                const SizedBox(height: 8),

                // Verification text
                Text(
                  'Verify this certificate at navigate.app/verify/${certificate.certificateId}',
                  style: TextStyle(
                    fontSize: 10,
                    color: mutedColor,
                    fontStyle: FontStyle.italic,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildCornerDecoration(Alignment alignment) {
    return Positioned(
      top: alignment == Alignment.topLeft || alignment == Alignment.topRight ? 0 : null,
      bottom: alignment == Alignment.bottomLeft || alignment == Alignment.bottomRight ? 0 : null,
      left: alignment == Alignment.topLeft || alignment == Alignment.bottomLeft ? 0 : null,
      right: alignment == Alignment.topRight || alignment == Alignment.bottomRight ? 0 : null,
      child: Container(
        width: 60,
        height: 60,
        decoration: BoxDecoration(
          border: Border(
            top: alignment == Alignment.topLeft || alignment == Alignment.topRight
                ? BorderSide(color: certificate.type.badgeColor, width: 3)
                : BorderSide.none,
            bottom: alignment == Alignment.bottomLeft || alignment == Alignment.bottomRight
                ? BorderSide(color: certificate.type.badgeColor, width: 3)
                : BorderSide.none,
            left: alignment == Alignment.topLeft || alignment == Alignment.bottomLeft
                ? BorderSide(color: certificate.type.badgeColor, width: 3)
                : BorderSide.none,
            right: alignment == Alignment.topRight || alignment == Alignment.bottomRight
                ? BorderSide(color: certificate.type.badgeColor, width: 3)
                : BorderSide.none,
          ),
        ),
      ),
    );
  }

  Widget _buildLogo(bool forPrint) {
    return Container(
      width: 56,
      height: 56,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        gradient: forPrint
            ? null
            : LinearGradient(
                colors: [TrainingTheme.accent, TrainingTheme.accent.withOpacity(0.7)],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
        color: forPrint ? Colors.black : null,
        boxShadow: forPrint
            ? null
            : [
                BoxShadow(
                  color: TrainingTheme.accent.withOpacity(0.4),
                  blurRadius: 12,
                  spreadRadius: 2,
                ),
              ],
      ),
      child: Center(
        child: Text(
          'N',
          style: TextStyle(
            fontSize: 32,
            fontWeight: FontWeight.bold,
            color: forPrint ? Colors.white : TrainingTheme.background,
          ),
        ),
      ),
    );
  }

  Widget _buildSignatureLine(String title, Color textColor, Color mutedColor) {
    return Column(
      children: [
        Container(
          width: 120,
          height: 1,
          color: mutedColor,
        ),
        const SizedBox(height: 4),
        Text(
          title,
          style: TextStyle(
            fontSize: 10,
            color: mutedColor,
          ),
        ),
      ],
    );
  }

  String _formatDate(DateTime date) {
    const months = [
      'January', 'February', 'March', 'April', 'May', 'June',
      'July', 'August', 'September', 'October', 'November', 'December'
    ];
    return '${months[date.month - 1]} ${date.day}, ${date.year}';
  }
}

/// Certificate preview screen with print/download options
class CertificatePreviewScreen extends StatelessWidget {
  final CertificateData certificate;

  const CertificatePreviewScreen({
    super.key,
    required this.certificate,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: TrainingTheme.background,
      appBar: AppBar(
        backgroundColor: TrainingTheme.surface,
        title: const Text(
          'Your Certificate',
          style: TextStyle(color: TrainingTheme.textHigh),
        ),
        iconTheme: const IconThemeData(color: TrainingTheme.accent),
        actions: [
          IconButton(
            icon: const Icon(Icons.share),
            onPressed: () => _shareCertificate(context),
            tooltip: 'Share',
          ),
          IconButton(
            icon: const Icon(Icons.print),
            onPressed: () => _printCertificate(context),
            tooltip: 'Print',
          ),
          IconButton(
            icon: const Icon(Icons.download),
            onPressed: () => _downloadCertificate(context),
            tooltip: 'Download PDF',
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          children: [
            // Certificate preview
            Center(
              child: FittedBox(
                child: CertificateWidget(certificate: certificate),
              ),
            ),

            const SizedBox(height: 32),

            // Action buttons
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                _buildActionButton(
                  icon: Icons.print,
                  label: 'Print Certificate',
                  onPressed: () => _printCertificate(context),
                ),
                const SizedBox(width: 16),
                _buildActionButton(
                  icon: Icons.download,
                  label: 'Download PDF',
                  onPressed: () => _downloadCertificate(context),
                  isPrimary: true,
                ),
                const SizedBox(width: 16),
                _buildActionButton(
                  icon: Icons.share,
                  label: 'Share',
                  onPressed: () => _shareCertificate(context),
                ),
              ],
            ),

            const SizedBox(height: 24),

            // Certificate details card
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: TrainingTheme.surface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: TrainingTheme.border),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Certificate Details',
                    style: TrainingTheme.headingSmall,
                  ),
                  const SizedBox(height: 16),
                  _buildDetailRow('Certificate ID', certificate.certificateId),
                  _buildDetailRow('Type', certificate.type.name),
                  _buildDetailRow('Driver ID', certificate.driverId),
                  _buildDetailRow('Issue Date', _formatDate(certificate.issueDate)),
                  _buildDetailRow('Valid Until', _formatDate(certificate.expiryDate)),
                  _buildDetailRow('Hours Completed', '${certificate.totalHoursCompleted} hours'),
                  _buildDetailRow('Modules', '${certificate.modulesCompleted} completed'),
                  _buildDetailRow('Average Score', '${certificate.averageScore.toStringAsFixed(1)}%'),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Icon(
                        certificate.isValid ? Icons.verified : Icons.warning,
                        color: certificate.isValid ? TrainingTheme.success : TrainingTheme.warning,
                        size: 20,
                      ),
                      const SizedBox(width: 8),
                      Text(
                        certificate.isValid ? 'Certificate is valid' : 'Certificate has expired',
                        style: TextStyle(
                          color: certificate.isValid ? TrainingTheme.success : TrainingTheme.warning,
                          fontWeight: FontWeight.w600,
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

  Widget _buildActionButton({
    required IconData icon,
    required String label,
    required VoidCallback onPressed,
    bool isPrimary = false,
  }) {
    return ElevatedButton.icon(
      onPressed: onPressed,
      icon: Icon(icon, size: 20),
      label: Text(label),
      style: ElevatedButton.styleFrom(
        backgroundColor: isPrimary ? TrainingTheme.accent : TrainingTheme.surface,
        foregroundColor: isPrimary ? TrainingTheme.background : TrainingTheme.textHigh,
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(12),
          side: isPrimary ? BorderSide.none : const BorderSide(color: TrainingTheme.border),
        ),
      ),
    );
  }

  Widget _buildDetailRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            label,
            style: const TextStyle(color: TrainingTheme.textMuted),
          ),
          Text(
            value,
            style: const TextStyle(
              color: TrainingTheme.textHigh,
              fontWeight: FontWeight.w500,
            ),
          ),
        ],
      ),
    );
  }

  String _formatDate(DateTime date) {
    return '${date.day}/${date.month}/${date.year}';
  }

  void _printCertificate(BuildContext context) {
    // In real implementation, use printing package
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Preparing certificate for printing...'),
        backgroundColor: TrainingTheme.accent,
      ),
    );
  }

  void _downloadCertificate(BuildContext context) {
    // In real implementation, generate PDF and save
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Downloading certificate as PDF...'),
        backgroundColor: TrainingTheme.accent,
      ),
    );
  }

  void _shareCertificate(BuildContext context) {
    // In real implementation, use share_plus package
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Opening share options...'),
        backgroundColor: TrainingTheme.accent,
      ),
    );
  }
}
