import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';

enum AppThemeVariant {
  driver,
  customer,
}

@immutable
class AppColors {
  const AppColors({
    required this.accent,
    this.background = const Color(0xFF050505),
    this.surface = const Color(0xFF0B0B0B),
    this.border = const Color(0x1AFFFFFF),
    this.textHigh = const Color(0xFFEFEFEF),
    this.textMuted = const Color(0xFF9B9B9B),
  });

  final Color accent;
  final Color background;
  final Color surface;
  final Color border;
  final Color textHigh;
  final Color textMuted;

  static const driverAccent = Color(0xFF00FFD1);
  static const customerAccent = Color(0xFFB44CFF);

  static const driver = AppColors(accent: driverAccent);
  static const customer = AppColors(accent: customerAccent);
}

class AppTheme {
  AppTheme._(this.variant);

  final AppThemeVariant variant;

  static const Color driverAccent = AppColors.driverAccent;
  static const Color customerAccent = AppColors.customerAccent;

  static AppTheme driver() => AppTheme._(AppThemeVariant.driver);
  static AppTheme customer() => AppTheme._(AppThemeVariant.customer);

  AppColors get colors {
    switch (variant) {
      case AppThemeVariant.driver:
        return AppColors.driver;
      case AppThemeVariant.customer:
        return AppColors.customer;
    }
  }

  TextTheme get textTheme {
    final base = ThemeData(brightness: Brightness.dark).textTheme;
    return GoogleFonts.interTextTheme(base).apply(
      bodyColor: colors.textHigh,
      displayColor: colors.textHigh,
    );
  }

  TextStyle get mono {
    return GoogleFonts.jetBrainsMono(
      textStyle: const TextStyle(),
      color: colors.textHigh,
    );
  }

  ThemeData get darkTheme {
    final scheme = ColorScheme.dark(
      primary: colors.accent,
      secondary: colors.accent,
      surface: colors.surface,
      onPrimary: colors.background,
      onSecondary: colors.background,
      onSurface: colors.textHigh,
    );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      colorScheme: scheme,
      scaffoldBackgroundColor: colors.background,
      canvasColor: colors.background,
      dividerColor: colors.border,
      textTheme: textTheme,
      fontFamily: GoogleFonts.inter().fontFamily,
      appBarTheme: AppBarTheme(
        backgroundColor: colors.background,
        foregroundColor: colors.textHigh,
        elevation: 0,
      ),
    );
  }

  ThemeData get lightTheme {
    const background = Color(0xFFF7F7F7);
    final scheme = ColorScheme.light(
      primary: colors.accent,
      secondary: colors.accent,
      surface: Colors.white,
      onPrimary: const Color(0xFF050505),
      onSecondary: const Color(0xFF050505),
      onSurface: const Color(0xFF050505),
    );

    final base = ThemeData(brightness: Brightness.light).textTheme;
    final lightTextTheme = GoogleFonts.interTextTheme(base).apply(
      bodyColor: const Color(0xFF050505),
      displayColor: const Color(0xFF050505),
    );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.light,
      colorScheme: scheme,
      scaffoldBackgroundColor: background,
      canvasColor: background,
      dividerColor: const Color(0x1A000000),
      textTheme: lightTextTheme,
      fontFamily: GoogleFonts.inter().fontFamily,
      appBarTheme: const AppBarTheme(
        backgroundColor: Color(0xFFF7F7F7),
        foregroundColor: Color(0xFF050505),
        elevation: 0,
      ),
    );
  }
}

@immutable
class ThemeState {
  const ThemeState({
    required this.variant,
    required this.mode,
  });

  final AppThemeVariant variant;
  final ThemeMode mode;

  ThemeState copyWith({AppThemeVariant? variant, ThemeMode? mode}) {
    return ThemeState(
      variant: variant ?? this.variant,
      mode: mode ?? this.mode,
    );
  }

  AppTheme get appTheme {
    switch (variant) {
      case AppThemeVariant.driver:
        return AppTheme.driver();
      case AppThemeVariant.customer:
        return AppTheme.customer();
    }
  }
}

class ThemeController extends StateNotifier<ThemeState> {
  ThemeController()
      : super(
          const ThemeState(
            variant: AppThemeVariant.driver,
            mode: ThemeMode.dark,
          ),
        );

  void setThemeMode(ThemeMode mode) {
    state = state.copyWith(mode: mode);
  }

  void toggleThemeMode() {
    final next = switch (state.mode) {
      ThemeMode.dark => ThemeMode.light,
      ThemeMode.light => ThemeMode.system,
      ThemeMode.system => ThemeMode.dark,
    };

    state = state.copyWith(mode: next);
  }

  void setVariant(AppThemeVariant variant) {
    state = state.copyWith(variant: variant);
  }

  void toggleVariant() {
    final next = switch (state.variant) {
      AppThemeVariant.driver => AppThemeVariant.customer,
      AppThemeVariant.customer => AppThemeVariant.driver,
    };

    state = state.copyWith(variant: next);
  }
}

final themeProvider = StateNotifierProvider<ThemeController, ThemeState>((ref) {
  return ThemeController();
});
