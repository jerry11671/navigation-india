import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

/// Terms and Conditions Screen with scroll-to-agree enforcement
/// User must scroll to bottom and spend minimum time before accepting
class TermsConditionsScreen extends ConsumerStatefulWidget {
  final String documentType;
  final bool isFirstTime;
  final VoidCallback? onAccepted;

  const TermsConditionsScreen({
    super.key,
    this.documentType = 'terms_and_conditions',
    this.isFirstTime = false,
    this.onAccepted,
  });

  @override
  ConsumerState<TermsConditionsScreen> createState() =>
      _TermsConditionsScreenState();
}

class _TermsConditionsScreenState extends ConsumerState<TermsConditionsScreen> {
  final ScrollController _scrollController = ScrollController();
  
  bool _hasScrolledToBottom = false;
  bool _canAccept = false;
  bool _isAccepting = false;
  
  int _scrollPercentage = 0;
  int _timeSpentSeconds = 0;
  
  static const int _minReadTimeSeconds = 60;
  
  late DateTime _startTime;

  @override
  void initState() {
    super.initState();
    _startTime = DateTime.now();
    _scrollController.addListener(_onScroll);
    _startTimer();
  }

  void _startTimer() {
    Future.doWhile(() async {
      await Future.delayed(const Duration(seconds: 1));
      if (!mounted) return false;
      
      setState(() {
        _timeSpentSeconds = DateTime.now().difference(_startTime).inSeconds;
        _updateCanAccept();
      });
      
      return !_canAccept;
    });
  }

  void _onScroll() {
    if (!_scrollController.hasClients) return;
    
    final maxScroll = _scrollController.position.maxScrollExtent;
    final currentScroll = _scrollController.position.pixels;
    
    if (maxScroll > 0) {
      final percentage = ((currentScroll / maxScroll) * 100).round();
      setState(() {
        _scrollPercentage = percentage.clamp(0, 100);
        _hasScrolledToBottom = _scrollPercentage >= 95;
        _updateCanAccept();
      });
    }
  }

  void _updateCanAccept() {
    _canAccept = _hasScrolledToBottom && _timeSpentSeconds >= _minReadTimeSeconds;
  }

  Future<void> _acceptTerms() async {
    if (!_canAccept) return;
    
    setState(() => _isAccepting = true);
    
    try {
      // TODO: Call API to record consent
      // await ref.read(legalComplianceProvider).acceptDocument(
      //   documentId: widget.documentType,
      //   scrollPercentage: _scrollPercentage,
      //   timeSpentSeconds: _timeSpentSeconds,
      // );
      
      await Future.delayed(const Duration(milliseconds: 500));
      
      if (mounted) {
        widget.onAccepted?.call();
        if (widget.isFirstTime) {
          context.go('/home');
        } else {
          context.pop(true);
        }
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error: $e')),
        );
      }
    } finally {
      if (mounted) {
        setState(() => _isAccepting = false);
      }
    }
  }

  @override
  void dispose() {
    _scrollController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Terms and Conditions'),
        backgroundColor: const Color(0xFF1A1A2E),
        foregroundColor: Colors.white,
        automaticallyImplyLeading: !widget.isFirstTime,
      ),
      backgroundColor: const Color(0xFF0F0F1A),
      body: Column(
        children: [
          // Warning banner
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(12),
            color: const Color(0xFF2D1B4E),
            child: Row(
              children: [
                const Icon(Icons.info_outline, color: Color(0xFFB388FF), size: 20),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Terms may change at any time. Please review periodically.',
                    style: TextStyle(
                      color: Colors.white.withOpacity(0.9),
                      fontSize: 12,
                    ),
                  ),
                ),
              ],
            ),
          ),
          
          // Progress indicators
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            color: const Color(0xFF1A1A2E),
            child: Row(
              children: [
                _buildProgressIndicator(
                  icon: Icons.arrow_downward,
                  label: 'Scroll',
                  value: '$_scrollPercentage%',
                  isComplete: _hasScrolledToBottom,
                ),
                const SizedBox(width: 24),
                _buildProgressIndicator(
                  icon: Icons.timer,
                  label: 'Time',
                  value: '${_timeSpentSeconds}s / ${_minReadTimeSeconds}s',
                  isComplete: _timeSpentSeconds >= _minReadTimeSeconds,
                ),
              ],
            ),
          ),
          
          // Terms content
          Expanded(
            child: SingleChildScrollView(
              controller: _scrollController,
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _buildSection('NAVIGATE TECHNOLOGIES PVT LTD', isTitle: true),
                  _buildSection('TERMS AND CONDITIONS', isTitle: true),
                  _buildSection('Version 3.2.0 | Effective: January 1, 2026'),
                  const SizedBox(height: 24),
                  
                  _buildSection(
                    'IMPORTANT: PLEASE READ THESE TERMS CAREFULLY BEFORE USING THE NAVIGATE PLATFORM.',
                    isBold: true,
                  ),
                  const SizedBox(height: 16),
                  
                  _buildNumberedSection('1. ACCEPTANCE OF TERMS', 
                    'By accessing or using the Navigate platform ("Service"), you agree to be bound by these Terms and Conditions. If you do not agree, do not use the Service.'),
                  
                  _buildNumberedSection('2. TERMS MAY CHANGE',
                    'Navigate reserves the right to modify these terms at any time without prior notice. Continued use of the Service after changes constitutes acceptance of the modified terms. We recommend reviewing these terms periodically.'),
                  
                  _buildNumberedSection('3. SERVICE DESCRIPTION',
                    'Navigate provides a technology platform connecting riders with driver partners for transportation and logistics services across five vehicle phases.'),
                  
                  _buildNumberedSection('4. USER RESPONSIBILITIES', '''
• Provide accurate information during registration
• Maintain account security
• Comply with all applicable laws
• Not engage in illegal activities during rides
• Accept liability for cargo contents'''),
                  
                  _buildNumberedSection('5. PAYMENT TERMS', '''
• All payments are processed through approved payment gateways (UPI, Razorpay)
• Cash payments are NOT accepted
• Prices include applicable taxes (SGST, CGST, IGST)
• Platform fee of 5% applies to all bookings'''),
                  
                  _buildNumberedSection('6. CANCELLATION POLICY', '''
• 10% cancellation charge for valid reasons (driver delay, emergency)
• 100% charge for change of mind or no longer needed
• Driver receives compensation as per policy
• See Cancellation Policy for full details'''),
                  
                  _buildNumberedSection('7. REFUND POLICY', '''
• Refunds are rare and require Level 4 admin approval
• Processing time: 7-14 business days if approved
• Navigate reserves the right to reject refund requests'''),
                  
                  _buildNumberedSection('8. LIABILITY', '''
• Navigate is not liable for driver actions
• Users are responsible for cargo contents
• Maximum liability limited to booking amount'''),
                  
                  _buildNumberedSection('9. DISPUTE RESOLUTION', '''
• Disputes will be resolved through arbitration
• Jurisdiction: Bangalore, Karnataka, India'''),
                  
                  _buildNumberedSection('10. TERMINATION',
                    'Navigate may terminate accounts for policy violations without notice.'),
                  
                  const SizedBox(height: 32),
                  
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: const Color(0xFF2D1B4E),
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: const Color(0xFFB388FF)),
                    ),
                    child: const Text(
                      'By clicking "I Agree", you confirm that you have read, understood, and agree to these Terms and Conditions.',
                      style: TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.w500,
                      ),
                      textAlign: TextAlign.center,
                    ),
                  ),
                  
                  const SizedBox(height: 100), // Extra space for button
                ],
              ),
            ),
          ),
        ],
      ),
      bottomNavigationBar: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: const Color(0xFF1A1A2E),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withOpacity(0.3),
              blurRadius: 10,
              offset: const Offset(0, -2),
            ),
          ],
        ),
        child: SafeArea(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (!_canAccept)
                Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: Text(
                    _getRequirementMessage(),
                    style: TextStyle(
                      color: Colors.orange.shade300,
                      fontSize: 12,
                    ),
                    textAlign: TextAlign.center,
                  ),
                ),
              SizedBox(
                width: double.infinity,
                height: 50,
                child: ElevatedButton(
                  onPressed: _canAccept && !_isAccepting ? _acceptTerms : null,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: _canAccept 
                        ? const Color(0xFF00C853) 
                        : Colors.grey.shade700,
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                    ),
                  ),
                  child: _isAccepting
                      ? const SizedBox(
                          width: 24,
                          height: 24,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                      : const Text(
                          'I Agree',
                          style: TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  String _getRequirementMessage() {
    if (!_hasScrolledToBottom && _timeSpentSeconds < _minReadTimeSeconds) {
      return 'Scroll to bottom and read for ${_minReadTimeSeconds - _timeSpentSeconds} more seconds';
    } else if (!_hasScrolledToBottom) {
      return 'Please scroll to the bottom to continue';
    } else {
      return 'Please read for ${_minReadTimeSeconds - _timeSpentSeconds} more seconds';
    }
  }

  Widget _buildProgressIndicator({
    required IconData icon,
    required String label,
    required String value,
    required bool isComplete,
  }) {
    return Row(
      children: [
        Icon(
          isComplete ? Icons.check_circle : icon,
          color: isComplete ? const Color(0xFF00C853) : Colors.grey,
          size: 20,
        ),
        const SizedBox(width: 8),
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              label,
              style: TextStyle(
                color: Colors.white.withOpacity(0.6),
                fontSize: 10,
              ),
            ),
            Text(
              value,
              style: TextStyle(
                color: isComplete ? const Color(0xFF00C853) : Colors.white,
                fontSize: 12,
                fontWeight: FontWeight.w500,
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildSection(String text, {bool isTitle = false, bool isBold = false}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Text(
        text,
        style: TextStyle(
          color: Colors.white,
          fontSize: isTitle ? 18 : 14,
          fontWeight: isTitle || isBold ? FontWeight.bold : FontWeight.normal,
        ),
      ),
    );
  }

  Widget _buildNumberedSection(String title, String content) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: const TextStyle(
              color: Color(0xFFB388FF),
              fontSize: 14,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            content,
            style: TextStyle(
              color: Colors.white.withOpacity(0.85),
              fontSize: 13,
              height: 1.5,
            ),
          ),
        ],
      ),
    );
  }
}
