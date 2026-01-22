/// Navigate India - Official Contact Information
/// All company emails and support channels
class AppContacts {
  AppContacts._();

  // ========================================================================
  // OFFICIAL EMAILS (From Zoho Corporate)
  // ========================================================================
  
  /// Customer support email - For ride issues, bookings, refunds
  static const String supportEmail = 'support@navigate-india.com';
  
  /// Legal, audit, and compliance email - For legal matters, disputes, GST
  static const String legalEmail = 'legal@navigate-india.com';
  
  /// Business head and founder - For business inquiries, partnerships
  static const String founderEmail = 'vani.kunchapu@navigate-india.com';
  
  // ========================================================================
  // WEBSITE & SOCIAL
  // ========================================================================
  
  /// Official website (GoDaddy domain)
  static const String website = 'https://www.navigate-india.com';
  
  /// Terms and conditions
  static const String termsUrl = 'https://www.navigate-india.com/terms-and-conditions.html';
  
  /// Privacy policy
  static const String privacyUrl = 'https://www.navigate-india.com/privacy-policy.html';
  
  // ========================================================================
  // HELPER METHODS
  // ========================================================================
  
  /// Get mailto link for support
  static String get supportMailto => 'mailto:$supportEmail';
  
  /// Get mailto link for legal
  static String get legalMailto => 'mailto:$legalEmail';
  
  /// Get mailto link for founder
  static String get founderMailto => 'mailto:$founderEmail';
  
  /// Get support email with subject
  static String supportMailtoWithSubject(String subject) {
    return 'mailto:$supportEmail?subject=${Uri.encodeComponent(subject)}';
  }
  
  /// Get legal email with subject
  static String legalMailtoWithSubject(String subject) {
    return 'mailto:$legalEmail?subject=${Uri.encodeComponent(subject)}';
  }
  
  /// Get email with subject and body
  static String mailtoWithBody(String email, String subject, String body) {
    return 'mailto:$email?subject=${Uri.encodeComponent(subject)}&body=${Uri.encodeComponent(body)}';
  }
}
