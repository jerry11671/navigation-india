import 'package:flutter/material.dart';

/// Navigate Platform Brand Colors
/// Consistent color palette across Customer, Driver, and Admin applications
/// Based on Figma designs - EXACT MATCH
class NavigateColors {
  NavigateColors._();

  // ==================== BRAND COLORS (Figma exact) ====================
  /// Primary brand color - Navigate Blue
  static const Color brandPrimary = Color(0xFF3B82F6);
  static const Color brandPrimaryLight = Color(0xFF60A5FA);
  static const Color brandPrimaryDark = Color(0xFF2563EB);
  
  /// Secondary brand colors
  static const Color brandSilver = Color(0xFFC0C0C0);
  static const Color brandChrome = Color(0xFFE8E8E8);
  static const Color brandDarkGray = Color(0xFF4A4A4A);
  static const Color brandMaroon = Color(0xFF8B1A1A);

  // ==================== UNIFIED PRIMARY BLUE (Figma exact) ====================
  /// Primary blue used across both driver and customer apps
  static const Color primaryBlue = Color(0xFF3B82F6);
  static const Color primaryBlueLight = Color(0xFF60A5FA);
  static const Color primaryBlueDark = Color(0xFF2563EB);
  static const Color primaryBlueBg = Color(0xFFEFF6FF);

  // ==================== CUSTOMER UI COLORS (Figma exact) ====================
  /// Customer primary - Navigate Blue
  static const Color customerPrimary = Color(0xFF3B82F6);
  static const Color customerPrimaryLight = Color(0xFF60A5FA);
  static const Color customerPrimaryDark = Color(0xFF2563EB);
  
  /// Customer secondary - Green for success states
  static const Color customerSecondary = Color(0xFF10B981);
  static const Color customerSecondaryLight = Color(0xFF34D399);
  static const Color customerSecondaryDark = Color(0xFF059669);
  
  /// Customer accent - Yellow/Amber for warnings
  static const Color customerAccent = Color(0xFFF59E0B);
  
  /// Customer backgrounds - Pure white from Figma
  static const Color customerBackground = Color(0xFFFFFFFF);
  static const Color customerSurface = Color(0xFFFFFFFF);
  static const Color customerCardBg = Color(0xFFFFFFFF);
  
  /// Customer text
  static const Color customerTextPrimary = Color(0xFF1F2937);
  static const Color customerTextSecondary = Color(0xFF6B7280);

  // ==================== DRIVER UI COLORS (Figma exact) ====================
  /// Driver primary - Navigate Blue (unified with customer)
  static const Color driverPrimary = Color(0xFF3B82F6);
  static const Color driverPrimaryLight = Color(0xFF60A5FA);
  static const Color driverPrimaryDark = Color(0xFF2563EB);
  
  /// Driver secondary - Green for earnings/success
  static const Color driverSecondary = Color(0xFF10B981);
  static const Color driverSecondaryLight = Color(0xFF34D399);
  static const Color driverSecondaryDark = Color(0xFF059669);
  
  /// Driver accent - Yellow/Amber for Under Review, warnings
  static const Color driverAccent = Color(0xFFF59E0B);
  static const Color driverAccentLight = Color(0xFFFBBF24);
  
  /// Driver backgrounds - Pure white from Figma
  static const Color driverBackground = Color(0xFFFFFFFF);
  static const Color driverSurface = Color(0xFFFFFFFF);
  static const Color driverCardBg = Color(0xFFFFFFFF);
  
  /// Driver text
  static const Color driverTextPrimary = Color(0xFF1F2937);
  static const Color driverTextSecondary = Color(0xFF6B7280);
  
  /// Driver Gold tier
  static const Color driverGold = Color(0xFFF59E0B);

  // ==================== ADMIN UI COLORS (Dark/Silver) ====================
  /// Admin primary - Professional dark
  static const Color adminPrimary = Color(0xFF1E293B);
  static const Color adminPrimaryLight = Color(0xFF334155);
  static const Color adminPrimaryDark = Color(0xFF0F172A);
  
  /// Admin secondary - Chrome silver
  static const Color adminSecondary = Color(0xFF94A3B8);
  static const Color adminSecondaryLight = Color(0xFFCBD5E1);
  static const Color adminSecondaryDark = Color(0xFF64748B);
  
  /// Admin accent - Navigate maroon
  static const Color adminAccent = Color(0xFF8B1A1A);
  
  /// Admin backgrounds
  static const Color adminBackground = Color(0xFF0F172A);
  static const Color adminSurface = Color(0xFF1E293B);
  static const Color adminCardBg = Color(0xFF334155);
  
  /// Admin text
  static const Color adminTextPrimary = Color(0xFFE2E8F0);
  static const Color adminTextSecondary = Color(0xFF94A3B8);

  // ==================== COMMON SEMANTIC COLORS (Figma exact) ====================
  static const Color success = Color(0xFF10B981);
  static const Color successLight = Color(0xFFD1FAE5);
  
  static const Color warning = Color(0xFFF59E0B);
  static const Color warningLight = Color(0xFFFEF3C7);
  static const Color warningYellow = Color(0xFFFBBF24);
  
  static const Color danger = Color(0xFFEF4444);
  static const Color dangerLight = Color(0xFFFEE2E2);
  
  static const Color info = Color(0xFF3B82F6);
  static const Color infoLight = Color(0xFFDBEAFE);
  
  // ==================== FIGMA SPECIFIC COLORS ====================
  /// Yellow background for Thank You screen
  static const Color yellowBg = Color(0xFFF59E0B);
  /// Blue header for Refer & Earn
  static const Color blueHeaderBg = Color(0xFF3B82F6);
  /// Light gray for input fields and cards
  static const Color lightGray = Color(0xFFF3F4F6);
  /// Border color
  static const Color border = Color(0xFFE5E7EB);
  /// Dark text
  static const Color textDark = Color(0xFF1F2937);
  /// Gray text
  static const Color textGray = Color(0xFF6B7280);
  /// Light gray text
  static const Color textLightGray = Color(0xFF9CA3AF);

  // ==================== VEHICLE SEGMENT COLORS ====================
  static const Color segmentEconomy = Color(0xFF6C757D);
  static const Color segmentStandard = Color(0xFF0D6EFD);
  static const Color segmentPremium = Color(0xFF6F42C1);
  static const Color segmentSpecialty = Color(0xFFD63384);
  static const Color segmentOutstation = Color(0xFF20C997);
  
  static const Color segmentTwoWheeler = Color(0xFF198754);
  static const Color segmentThreeWheeler = Color(0xFFFD7E14);
  static const Color segmentLcv = Color(0xFF0DCAF0);
  static const Color segmentMcv = Color(0xFF0D6EFD);
  static const Color segmentHcv = Color(0xFF6610F2);
}

/// Navigate Theme Data for Customer UI
/// Matches the unified design mockups with blue primary, white cards, gray background
ThemeData customerTheme() {
  return ThemeData(
    useMaterial3: true,
    brightness: Brightness.light,
    colorScheme: const ColorScheme.light(
      primary: NavigateColors.customerPrimary,
      primaryContainer: NavigateColors.customerPrimaryLight,
      secondary: NavigateColors.customerSecondary,
      secondaryContainer: NavigateColors.customerSecondaryLight,
      tertiary: NavigateColors.customerAccent,
      surface: NavigateColors.customerSurface,
      surfaceContainerHighest: NavigateColors.customerBackground,
      error: NavigateColors.danger,
      onPrimary: Colors.white,
      onSecondary: Colors.white,
      onSurface: NavigateColors.customerTextPrimary,
      onError: Colors.white,
    ),
    scaffoldBackgroundColor: NavigateColors.customerBackground,
    appBarTheme: const AppBarTheme(
      backgroundColor: Colors.white,
      foregroundColor: NavigateColors.customerTextPrimary,
      elevation: 0,
      surfaceTintColor: Colors.transparent,
      centerTitle: false,
    ),
    cardTheme: CardThemeData(
      color: NavigateColors.customerCardBg,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: const BorderSide(color: Color(0xFFE5E7EB), width: 1),
      ),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: NavigateColors.customerPrimary,
        foregroundColor: Colors.white,
        elevation: 0,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
        textStyle: const TextStyle(
          fontSize: 16,
          fontWeight: FontWeight.w600,
        ),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: NavigateColors.customerPrimary,
        side: const BorderSide(color: NavigateColors.customerPrimary),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
        textStyle: const TextStyle(
          fontSize: 16,
          fontWeight: FontWeight.w600,
        ),
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        foregroundColor: NavigateColors.customerPrimary,
        textStyle: const TextStyle(
          fontSize: 14,
          fontWeight: FontWeight.w600,
        ),
      ),
    ),
    floatingActionButtonTheme: const FloatingActionButtonThemeData(
      backgroundColor: NavigateColors.customerPrimary,
      foregroundColor: Colors.white,
      elevation: 4,
    ),
    chipTheme: ChipThemeData(
      backgroundColor: NavigateColors.primaryBlueBg,
      labelStyle: const TextStyle(
        color: NavigateColors.customerPrimary,
        fontWeight: FontWeight.w500,
      ),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
      side: BorderSide.none,
    ),
    tabBarTheme: const TabBarThemeData(
      labelColor: NavigateColors.customerPrimary,
      unselectedLabelColor: NavigateColors.customerTextSecondary,
      indicatorColor: NavigateColors.customerPrimary,
      indicatorSize: TabBarIndicatorSize.tab,
    ),
    bottomNavigationBarTheme: const BottomNavigationBarThemeData(
      backgroundColor: Colors.white,
      selectedItemColor: NavigateColors.customerPrimary,
      unselectedItemColor: NavigateColors.customerTextSecondary,
      type: BottomNavigationBarType.fixed,
      elevation: 8,
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: const BorderSide(color: Color(0xFFE5E7EB)),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: const BorderSide(color: Color(0xFFE5E7EB)),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: const BorderSide(color: NavigateColors.customerPrimary, width: 2),
      ),
      errorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: const BorderSide(color: NavigateColors.danger),
      ),
    ),
    dividerTheme: const DividerThemeData(
      color: Color(0xFFE5E7EB),
      thickness: 1,
      space: 1,
    ),
    dialogTheme: DialogThemeData(
      backgroundColor: Colors.white,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      elevation: 8,
    ),
    bottomSheetTheme: const BottomSheetThemeData(
      backgroundColor: Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
    ),
  );
}

/// Navigate Theme Data for Driver UI
/// Matches the unified design mockups with blue primary, white cards, gray background
ThemeData driverTheme() {
  return ThemeData(
    useMaterial3: true,
    brightness: Brightness.light,
    colorScheme: const ColorScheme.light(
      primary: NavigateColors.driverPrimary,
      primaryContainer: NavigateColors.driverPrimaryLight,
      secondary: NavigateColors.driverSecondary,
      secondaryContainer: NavigateColors.driverSecondaryLight,
      tertiary: NavigateColors.driverAccent,
      surface: NavigateColors.driverSurface,
      surfaceContainerHighest: NavigateColors.driverBackground,
      error: NavigateColors.danger,
      onPrimary: Colors.white,
      onSecondary: Colors.white,
      onSurface: NavigateColors.driverTextPrimary,
      onError: Colors.white,
    ),
    scaffoldBackgroundColor: NavigateColors.driverBackground,
    appBarTheme: const AppBarTheme(
      backgroundColor: Colors.white,
      foregroundColor: NavigateColors.driverTextPrimary,
      elevation: 0,
      surfaceTintColor: Colors.transparent,
      centerTitle: false,
    ),
    cardTheme: CardThemeData(
      color: NavigateColors.driverCardBg,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: const BorderSide(color: Color(0xFFE5E7EB), width: 1),
      ),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: NavigateColors.driverPrimary,
        foregroundColor: Colors.white,
        elevation: 0,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
        textStyle: const TextStyle(
          fontSize: 16,
          fontWeight: FontWeight.w600,
        ),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: NavigateColors.driverPrimary,
        side: const BorderSide(color: NavigateColors.driverPrimary),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
        textStyle: const TextStyle(
          fontSize: 16,
          fontWeight: FontWeight.w600,
        ),
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        foregroundColor: NavigateColors.driverPrimary,
        textStyle: const TextStyle(
          fontSize: 14,
          fontWeight: FontWeight.w600,
        ),
      ),
    ),
    floatingActionButtonTheme: const FloatingActionButtonThemeData(
      backgroundColor: NavigateColors.driverPrimary,
      foregroundColor: Colors.white,
      elevation: 4,
    ),
    chipTheme: ChipThemeData(
      backgroundColor: NavigateColors.primaryBlueBg,
      labelStyle: const TextStyle(
        color: NavigateColors.driverPrimary,
        fontWeight: FontWeight.w500,
      ),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
      side: BorderSide.none,
    ),
    tabBarTheme: const TabBarThemeData(
      labelColor: NavigateColors.driverPrimary,
      unselectedLabelColor: NavigateColors.driverTextSecondary,
      indicatorColor: NavigateColors.driverPrimary,
      indicatorSize: TabBarIndicatorSize.tab,
    ),
    bottomNavigationBarTheme: const BottomNavigationBarThemeData(
      backgroundColor: Colors.white,
      selectedItemColor: NavigateColors.driverPrimary,
      unselectedItemColor: NavigateColors.driverTextSecondary,
      type: BottomNavigationBarType.fixed,
      elevation: 8,
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: const BorderSide(color: Color(0xFFE5E7EB)),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: const BorderSide(color: Color(0xFFE5E7EB)),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: const BorderSide(color: NavigateColors.driverPrimary, width: 2),
      ),
      errorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: const BorderSide(color: NavigateColors.danger),
      ),
    ),
    dividerTheme: const DividerThemeData(
      color: Color(0xFFE5E7EB),
      thickness: 1,
      space: 1,
    ),
    dialogTheme: DialogThemeData(
      backgroundColor: Colors.white,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      elevation: 8,
    ),
    bottomSheetTheme: const BottomSheetThemeData(
      backgroundColor: Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
    ),
  );
}

/// Navigate Theme Data for Admin UI (Dark theme)
ThemeData adminTheme() {
  return ThemeData(
    useMaterial3: true,
    brightness: Brightness.dark,
    colorScheme: const ColorScheme.dark(
      primary: NavigateColors.adminSecondary,
      primaryContainer: NavigateColors.adminPrimaryLight,
      secondary: NavigateColors.brandMaroon,
      secondaryContainer: NavigateColors.adminAccent,
      tertiary: NavigateColors.brandChrome,
      surface: NavigateColors.adminSurface,
      error: NavigateColors.danger,
      onPrimary: NavigateColors.adminPrimaryDark,
      onSecondary: Colors.white,
      onSurface: NavigateColors.adminTextPrimary,
      onError: Colors.white,
    ),
    scaffoldBackgroundColor: NavigateColors.adminBackground,
    appBarTheme: const AppBarTheme(
      backgroundColor: NavigateColors.adminSurface,
      foregroundColor: NavigateColors.adminTextPrimary,
      elevation: 0,
    ),
    cardTheme: CardThemeData(
      color: NavigateColors.adminCardBg,
      elevation: 4,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: NavigateColors.adminSecondary,
        foregroundColor: NavigateColors.adminPrimaryDark,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: NavigateColors.adminCardBg,
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: const BorderSide(color: NavigateColors.adminSecondaryDark),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: const BorderSide(color: NavigateColors.adminSecondary, width: 2),
      ),
    ),
  );
}
