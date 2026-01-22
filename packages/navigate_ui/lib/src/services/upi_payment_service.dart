import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

final upiPaymentServiceProvider = Provider<UPIPaymentService>((ref) {
  return UPIPaymentService();
});

enum UPIApp {
  googlePay('Google Pay', 'com.google.android.apps.nbu.paisa.user', 'gpay'),
  phonePe('PhonePe', 'com.phonepe.app', 'phonepe'),
  paytm('Paytm', 'net.one97.paytm', 'paytmmp'),
  bhim('BHIM', 'in.org.npci.upiapp', 'upi'),
  amazonPay('Amazon Pay', 'in.amazon.mShop.android.shopping', 'amazonpay'),
  any('Any UPI App', '', 'upi');

  final String displayName;
  final String packageName;
  final String scheme;

  const UPIApp(this.displayName, this.packageName, this.scheme);
}

class UPIPaymentService {
  static const MethodChannel _channel = MethodChannel('navigate/upi');

  Future<List<UPIApp>> getAvailableUPIApps() async {
    try {
      final List<dynamic>? installedApps = await _channel.invokeMethod('getInstalledApps');
      
      if (installedApps == null) {
        return [UPIApp.any];
      }

      final available = <UPIApp>[];
      for (var app in UPIApp.values) {
        if (app == UPIApp.any || installedApps.contains(app.packageName)) {
          available.add(app);
        }
      }

      return available.isEmpty ? [UPIApp.any] : available;
    } catch (e) {
      print('Error getting UPI apps: $e');
      return [UPIApp.any];
    }
  }

  Future<UPIPaymentResult> initiatePayment({
    required String upiId,
    required String name,
    required double amount,
    required String transactionId,
    String? transactionNote,
    UPIApp app = UPIApp.any,
  }) async {
    try {
      final upiUrl = _buildUPIUrl(
        upiId: upiId,
        name: name,
        amount: amount,
        transactionId: transactionId,
        transactionNote: transactionNote,
      );

      final uri = Uri.parse(upiUrl);
      
      if (await canLaunchUrl(uri)) {
        await launchUrl(uri, mode: LaunchMode.externalApplication);
        
        return UPIPaymentResult(
          status: UPIPaymentStatus.pending,
          transactionId: transactionId,
        );
      } else {
        return UPIPaymentResult(
          status: UPIPaymentStatus.failed,
          transactionId: transactionId,
          errorMessage: 'No UPI app found',
        );
      }
    } catch (e) {
      return UPIPaymentResult(
        status: UPIPaymentStatus.failed,
        transactionId: transactionId,
        errorMessage: e.toString(),
      );
    }
  }

  String _buildUPIUrl({
    required String upiId,
    required String name,
    required double amount,
    required String transactionId,
    String? transactionNote,
  }) {
    final params = {
      'pa': upiId,
      'pn': name,
      'am': amount.toStringAsFixed(2),
      'cu': 'INR',
      'tn': transactionNote ?? 'Navigate Platform Fee',
      'tr': transactionId,
    };

    final queryString = params.entries
        .map((e) => '${e.key}=${Uri.encodeComponent(e.value)}')
        .join('&');

    return 'upi://pay?$queryString';
  }

  Future<void> payPlatformFee({
    required String rideId,
    required double amount,
    required UPIApp app,
  }) async {
    final result = await initiatePayment(
      upiId: 'navigate@icici',
      name: 'Navigate India',
      amount: amount,
      transactionId: 'RIDE_$rideId',
      transactionNote: 'Platform & Safety Fee',
      app: app,
    );

    if (result.status == UPIPaymentStatus.failed) {
      throw Exception(result.errorMessage ?? 'Payment failed');
    }
  }

  Future<bool> verifyPayment(String transactionId) async {
    return true;
  }
}

enum UPIPaymentStatus {
  pending,
  success,
  failed,
  cancelled,
}

class UPIPaymentResult {
  final UPIPaymentStatus status;
  final String transactionId;
  final String? upiTransactionId;
  final String? errorMessage;

  UPIPaymentResult({
    required this.status,
    required this.transactionId,
    this.upiTransactionId,
    this.errorMessage,
  });
}
