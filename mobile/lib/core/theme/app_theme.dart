import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'app_tokens.dart';

export 'app_tokens.dart';

class AppTheme {
  // ─────────────────────────────────────────────────────────────────────────
  // LEGACY DESIGN CONSTANTS (PRESERVED FOR BACKWARD COMPATIBILITY)
  // ─────────────────────────────────────────────────────────────────────────

  // Brand Core Colors (Apple Liquid Glass & Obsidian Chromatic Design System)
  static const Color primary =
      Color(0xFFE4DFEB); // Soft Pearl Lavender (#E4DFEB)
  static const Color primaryDark = Color(0xFFC5BDD3); // Muted Lilac (#C5BDD3)
  static const Color accent =
      Color(0xFF818CF8); // Electric Sapphire Crystal (#818CF8)
  static const Color primaryColor = Color(0xFFE4DFEB);
  static const Color primaryNavy = Color(0xFFC5BDD3);
  static const Color primaryLight = Color(0x24C5BDD3);
  static const Color primaryGlow = Color(0x40818CF8);
  static const Color accentColor = Color(0xFF818CF8);
  static const Color accentHover = Color(0xFF6366F1);

  // Liquid Glass Surfaces & Deep Obsidian Canvas
  static const Color background =
      Color(0xFF0D0C13); // Deep Obsidian Abyss (--bg: #0D0C13)
  static const Color bgMain = Color(0xFF0D0C13);
  static const Color surface =
      Color(0xFF1E1C27); // Frosted Obsidian Glass (--glass: #1E1C27)
  static const Color surfaceCard = Color(0xFF1E1C27);
  static const Color surfaceElevated =
      Color(0xFF262332); // Raised Smoked Glass (--glass-strong)
  static const Color glass = Color(0xBF22202A); // Translucent Obsidian Glass
  static const Color glassStrong = Color(0xEB282635);
  static const Color glassSurface = Color(0xBF22202A);
  static const Color glassSurfaceStrong = Color(0xEB282635);
  static const Color glassSurfaceSubtle = Color(0x801E1C27);
  static const Color glassBorder = Color(0x33FFFFFF); // Specular Rim Highlight
  static const Color glassBorderStrong = Color(0x59FFFFFF);
  static const Color glassHighlight = Color(0x66FFFFFF); // Specular Arc Glare
  static const Color border = Color(0x2EFFFFFF); // Specular Glass Border
  static const Color borderSubtle = Color(0x1FFFFFFF); // Divider
  static const Color borderMedium = Color(0x40FFFFFF);
  static const Color textMain = Color(0xFFF7F5EE); // Luminous Pearl Cream
  static const Color textMuted = Color(0xFF867D97); // Slate Violet
  static const Color textPrimary = Color(0xFFF7F5EE);
  static const Color textSecondary = Color(0xFFC5BDD3); // Soft Lavender Mist

  // Semantic Status & Attendance Colors (Liquid Glow Jewels)
  static const Color success = Color(0xFF10B981); // Emerald Green Glow
  static const Color warning = Color(0xFFF59E0B); // Amber Glow
  static const Color danger = Color(0xFFF43F5E); // Ruby Rose Glow
  static const Color info = Color(0xFF818CF8); // Sapphire Blue Glow
  static const Color statusPresent = Color(0xFF10B981);
  static const Color statusOk = Color(0xFF10B981);
  static const Color statusAbsent = Color(0xFFF43F5E);
  static const Color statusCritical = Color(0xFFF43F5E);
  static const Color statusOd = Color(0xFF818CF8); // Sapphire OD
  static const Color statusOdAlt = Color(0xFF6366F1);
  static const Color statusWarning = Color(0xFFF59E0B);
  static const Color statusUncertain = Color(0xFFEAB308);

  // Liquid Glass Radii
  static const double radiusCard = 24.0;
  static const double radiusInner = 18.0;
  static const double radiusPill = 100.0;

  // ─────────────────────────────────────────────────────────────────────────
  // THEME ACCESSORS
  // ─────────────────────────────────────────────────────────────────────────

  static AppColors colors(BuildContext context) => AppColors.of(context);
  static AppTypography typography(BuildContext context) =>
      AppTypography.of(context);

  // ─────────────────────────────────────────────────────────────────────────
  // AUTHORITATIVE LIGHT & DARK THEMES (UNIFIED SEMANTIC TOKEN SYSTEM)
  // ─────────────────────────────────────────────────────────────────────────

  static ThemeData get lightTheme => _buildThemeData(
        c: AppColors.light,
        brightness: Brightness.light,
      );

  static ThemeData get darkTheme => _buildThemeData(
        c: AppColors.dark,
        brightness: Brightness.dark,
      );

  static ThemeData _buildThemeData({
    required AppColors c,
    required Brightness brightness,
  }) {
    final bool isDark = brightness == Brightness.dark;
    const t = AppTypography.standard;
    final double cardRadius = isDark ? radiusCard : AppRadius.card;
    final double inputRadius = isDark ? radiusInner : AppRadius.medium;
    final Color inputFill = isDark ? c.surfaceElevated : c.surfaceMuted;

    final colorScheme = ColorScheme(
      brightness: brightness,
      primary: c.primary,
      onPrimary: c.onPrimary,
      secondary: c.accent,
      onSecondary: c.onAccent,
      error: c.error,
      onError: c.onError,
      surface: c.surface,
      onSurface: c.textPrimary,
      onSurfaceVariant: c.textSecondary,
      surfaceTint: Colors.transparent,
      surfaceContainerLowest: c.background,
      surfaceContainerLow: c.surfaceMuted,
      surfaceContainer: c.surface,
      surfaceContainerHigh: c.surfaceElevated,
      surfaceContainerHighest: c.surfaceTint,
      outline: c.borderStrong,
      outlineVariant: c.border,
      scrim: c.scrim,
    );

    return ThemeData(
      useMaterial3: true,
      brightness: brightness,
      fontFamily: AppTypography.fontBody,
      scaffoldBackgroundColor: c.background,
      canvasColor: c.background,
      primaryColor: c.primary,
      disabledColor: c.disabledText,
      hoverColor: c.hoverBg,
      focusColor: c.focusRing.withValues(alpha: 0.16),
      highlightColor: c.selectedBg,
      splashColor: c.primary.withValues(alpha: 0.08),
      colorScheme: colorScheme,
      cardTheme: CardThemeData(
        color: c.surface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(cardRadius),
          side: BorderSide(color: c.border, width: isDark ? 1.2 : 1.0),
        ),
        margin: const EdgeInsets.symmetric(vertical: 6, horizontal: 16),
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: isDark ? c.background : c.background,
        foregroundColor: c.textPrimary,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        centerTitle: true,
        titleTextStyle: t.titleLarge.copyWith(
          color: c.textPrimary,
          fontWeight: FontWeight.w700,
        ),
        iconTheme: IconThemeData(color: c.textPrimary),
        systemOverlayStyle: SystemUiOverlayStyle(
          statusBarColor: Colors.transparent,
          statusBarIconBrightness: isDark ? Brightness.light : Brightness.dark,
          statusBarBrightness: brightness,
          systemNavigationBarColor:
              isDark ? const Color(0xFF0D0C13) : const Color(0xFFF6F1EA),
          systemNavigationBarIconBrightness:
              isDark ? Brightness.light : Brightness.dark,
          systemNavigationBarDividerColor: Colors.transparent,
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: inputFill,
        contentPadding:
            const EdgeInsets.symmetric(horizontal: 18, vertical: 16),
        hintStyle: t.bodyMedium.copyWith(color: c.textMuted),
        labelStyle: t.bodyMedium.copyWith(
          color: c.textSecondary,
          fontWeight: FontWeight.w500,
        ),
        floatingLabelStyle: t.bodySmall.copyWith(
          color: isDark ? c.primary : c.accentStrong,
          fontWeight: FontWeight.w600,
        ),
        prefixIconColor: c.textSecondary,
        suffixIconColor: c.textSecondary,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(inputRadius),
          borderSide: BorderSide(color: c.borderStrong),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(inputRadius),
          borderSide: BorderSide(color: isDark ? c.borderStrong : c.border),
        ),
        disabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(inputRadius),
          borderSide: BorderSide(color: c.border.withValues(alpha: 0.7)),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.all(Radius.circular(inputRadius)),
          borderSide: BorderSide(color: c.focusRing, width: isDark ? 1.8 : 2.0),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.all(Radius.circular(inputRadius)),
          borderSide: BorderSide(color: c.error, width: 1.5),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.all(Radius.circular(inputRadius)),
          borderSide: BorderSide(color: c.error, width: 2.0),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: c.primary,
          foregroundColor: c.onPrimary,
          disabledBackgroundColor:
              isDark ? c.surfaceTint : c.primary.withValues(alpha: 0.14),
          disabledForegroundColor: c.disabledText,
          minimumSize: const Size(0, AppSize.primaryButton),
          elevation: 0,
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(inputRadius),
          ),
          textStyle: t.labelLarge.copyWith(
            fontWeight: FontWeight.w700,
            letterSpacing: 0.15,
          ),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: c.primary,
          foregroundColor: c.onPrimary,
          disabledBackgroundColor: c.surfaceMuted,
          disabledForegroundColor: c.disabledText,
          minimumSize: const Size(0, AppSize.primaryButton),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(inputRadius),
          ),
          textStyle: t.labelLarge.copyWith(fontWeight: FontWeight.w700),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: isDark ? c.textPrimary : c.primary,
          disabledForegroundColor: c.disabledText,
          minimumSize: const Size(0, AppSize.secondaryButton),
          side: BorderSide(color: c.borderStrong),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(inputRadius),
          ),
          textStyle: t.labelLarge.copyWith(fontWeight: FontWeight.w600),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          foregroundColor: c.link,
          disabledForegroundColor: c.disabledText,
          textStyle: t.labelLarge.copyWith(fontWeight: FontWeight.w600),
        ),
      ),
      floatingActionButtonTheme: FloatingActionButtonThemeData(
        backgroundColor: c.primary,
        foregroundColor: c.onPrimary,
        elevation: isDark ? 6 : 3,
      ),
      dialogTheme: DialogThemeData(
        backgroundColor: isDark ? c.surfaceElevated : c.surface,
        surfaceTintColor: Colors.transparent,
        titleTextStyle: t.titleLarge.copyWith(
          color: c.textPrimary,
          fontWeight: FontWeight.w700,
        ),
        contentTextStyle: t.bodyMedium.copyWith(color: c.textSecondary),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(isDark ? 26 : AppRadius.dialog),
          side: BorderSide(
            color: isDark ? c.borderStrong : c.border,
            width: 1.1,
          ),
        ),
        elevation: isDark ? 12 : 2,
      ),
      bottomSheetTheme: BottomSheetThemeData(
        backgroundColor: c.surface,
        modalBackgroundColor: c.surface,
        surfaceTintColor: Colors.transparent,
        shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
        ),
      ),
      popupMenuTheme: PopupMenuThemeData(
        color: c.surfaceElevated,
        surfaceTintColor: Colors.transparent,
        elevation: 8,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(14),
          side: BorderSide(color: c.borderStrong, width: 1),
        ),
        textStyle: t.bodyMedium.copyWith(color: c.textPrimary),
        labelTextStyle: WidgetStatePropertyAll(
          t.bodyMedium.copyWith(color: c.textPrimary),
        ),
      ),
      menuTheme: MenuThemeData(
        style: MenuStyle(
          backgroundColor: WidgetStatePropertyAll(c.surfaceElevated),
          surfaceTintColor: const WidgetStatePropertyAll(Colors.transparent),
          side: WidgetStatePropertyAll(BorderSide(color: c.borderStrong)),
          shape: WidgetStatePropertyAll(
            RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          ),
        ),
      ),
      dropdownMenuTheme: DropdownMenuThemeData(
        textStyle: t.bodyMedium.copyWith(color: c.textPrimary),
        menuStyle: MenuStyle(
          backgroundColor: WidgetStatePropertyAll(c.surfaceElevated),
          surfaceTintColor: const WidgetStatePropertyAll(Colors.transparent),
          side: WidgetStatePropertyAll(BorderSide(color: c.borderStrong)),
        ),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: c.surfaceMuted,
        selectedColor: c.primary,
        secondarySelectedColor: c.primary,
        disabledColor: c.surfaceMuted.withValues(alpha: 0.5),
        checkmarkColor: c.onPrimary,
        labelStyle: t.labelMedium.copyWith(color: c.textPrimary),
        secondaryLabelStyle: t.labelMedium.copyWith(
          color: c.onPrimary,
          fontWeight: FontWeight.w700,
        ),
        side: BorderSide(color: c.borderStrong),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.medium),
        ),
      ),
      datePickerTheme: DatePickerThemeData(
        backgroundColor: c.surfaceElevated,
        surfaceTintColor: Colors.transparent,
        headerBackgroundColor: c.hero,
        headerForegroundColor: c.onHero,
        dividerColor: c.divider,
        dayForegroundColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.selected)) return c.onPrimary;
          if (states.contains(WidgetState.disabled)) return c.disabledText;
          return c.textPrimary;
        }),
        dayBackgroundColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.selected)) return c.primary;
          return null;
        }),
        todayForegroundColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.selected)) return c.onPrimary;
          return isDark ? c.accent : c.primary;
        }),
        todayBorder: BorderSide(color: isDark ? c.accent : c.primary, width: 1.5),
        yearForegroundColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.selected)) return c.onPrimary;
          return c.textPrimary;
        }),
        yearBackgroundColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.selected)) return c.primary;
          return null;
        }),
        weekdayStyle: t.labelMedium.copyWith(color: c.textSecondary),
        dayStyle: t.bodyMedium,
        cancelButtonStyle: TextButton.styleFrom(foregroundColor: c.textSecondary),
        confirmButtonStyle: TextButton.styleFrom(
          foregroundColor: isDark ? c.primary : c.primary,
          textStyle: t.labelLarge.copyWith(fontWeight: FontWeight.bold),
        ),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(24),
          side: BorderSide(color: c.borderStrong),
        ),
      ),
      timePickerTheme: TimePickerThemeData(
        backgroundColor: c.surfaceElevated,
        dialBackgroundColor: c.surfaceMuted,
        dialHandColor: c.primary,
        dialTextColor: c.textPrimary,
        hourMinuteColor: c.surfaceMuted,
        hourMinuteTextColor: c.textPrimary,
        dayPeriodColor: c.selectedBg,
        dayPeriodTextColor: c.textPrimary,
        entryModeIconColor: c.textSecondary,
        helpTextStyle: t.labelMedium.copyWith(color: c.textSecondary),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(24),
          side: BorderSide(color: c.borderStrong),
        ),
      ),
      switchTheme: SwitchThemeData(
        thumbColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.selected)) return c.onPrimary;
          return c.textSecondary;
        }),
        trackColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.selected)) return c.primary;
          return c.surfaceMuted;
        }),
        trackOutlineColor: WidgetStatePropertyAll(c.borderStrong),
      ),
      checkboxTheme: CheckboxThemeData(
        fillColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.selected)) return c.primary;
          return Colors.transparent;
        }),
        checkColor: WidgetStatePropertyAll(c.onPrimary),
        side: BorderSide(color: c.borderStrong, width: 1.6),
      ),
      radioTheme: RadioThemeData(
        fillColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.selected)) return c.primary;
          return c.textSecondary;
        }),
      ),
      listTileTheme: ListTileThemeData(
        textColor: c.textPrimary,
        iconColor: c.textSecondary,
        subtitleTextStyle: t.bodySmall.copyWith(color: c.textSecondary),
        selectedColor: c.primary,
      ),
      tabBarTheme: TabBarThemeData(
        labelColor: c.primary,
        unselectedLabelColor: c.textMuted,
        indicatorColor: c.primary,
        dividerColor: c.divider,
      ),
      dataTableTheme: DataTableThemeData(
        headingRowColor: WidgetStatePropertyAll(
          isDark ? c.surfaceElevated : const Color(0xFFF3ECE6),
        ),
        headingTextStyle: t.labelMedium.copyWith(
          color: c.textPrimary,
          fontWeight: FontWeight.w700,
        ),
        dataTextStyle: t.bodySmall.copyWith(color: c.textPrimary),
        dividerThickness: 1,
      ),
      bottomNavigationBarTheme: BottomNavigationBarThemeData(
        backgroundColor: isDark ? Colors.transparent : c.surface,
        selectedItemColor: c.primary,
        unselectedItemColor: c.textMuted,
        selectedLabelStyle: t.labelMedium.copyWith(fontWeight: FontWeight.w700),
        unselectedLabelStyle: t.labelMedium.copyWith(fontWeight: FontWeight.w500),
        type: BottomNavigationBarType.fixed,
        elevation: isDark ? 0 : 8,
      ),
      dividerTheme: DividerThemeData(
        color: c.divider,
        thickness: 1,
        space: 1,
      ),
      snackBarTheme: SnackBarThemeData(
        backgroundColor: isDark ? c.surfaceElevated : c.hero,
        contentTextStyle:
            t.bodyMedium.copyWith(color: isDark ? c.textPrimary : c.onHero),
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(AppRadius.pill)),
      ),
      textTheme: TextTheme(
        displayLarge: t.display.copyWith(color: c.textPrimary),
        headlineLarge: t.headlineLarge.copyWith(color: c.textPrimary),
        headlineMedium: t.headlineMedium.copyWith(color: c.textPrimary),
        headlineSmall: t.headlineSmall.copyWith(color: c.textPrimary),
        titleLarge: t.titleLarge.copyWith(color: c.textPrimary),
        titleMedium: t.titleMedium.copyWith(color: c.textPrimary),
        bodyLarge: t.bodyLarge.copyWith(color: c.textPrimary),
        bodyMedium: t.bodyMedium.copyWith(color: c.textPrimary),
        bodySmall: t.bodySmall.copyWith(color: c.textSecondary),
        labelLarge: t.labelLarge.copyWith(color: c.textPrimary),
        labelMedium: t.labelMedium.copyWith(color: c.textSecondary),
        labelSmall: t.caption.copyWith(color: c.textMuted),
      ),
      extensions: [
        c,
        AppTypography.standard,
      ],
    );
  }
}
