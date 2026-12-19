import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';
import '../../services/app_version_service.dart';

enum AppVersionFormat {
  /// Standard label: "Go-On v2.1.8"
  standard,

  /// Short badge format: "v2.1.8"
  short,

  /// Detailed settings format: "Go-On Attendance v2.1.8 (Build 18)"
  detailed,

  /// Raw version number: "2.1.8"
  raw,
}

/// Reusable theme-aware widget that displays the dynamically installed app version.
/// Automatically updates if a new version is installed and the app resumes.
class AppVersionText extends StatelessWidget {
  final AppVersionFormat format;
  final TextStyle? style;
  final Color? color;
  final double? fontSize;
  final FontWeight? fontWeight;
  final TextAlign? textAlign;

  const AppVersionText({
    super.key,
    this.format = AppVersionFormat.standard,
    this.style,
    this.color,
    this.fontSize,
    this.fontWeight,
    this.textAlign,
  });

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;

    return ValueListenableBuilder<String>(
      valueListenable: AppVersionService.versionNotifier,
      builder: (context, _, __) {
        String displayText;
        switch (format) {
          case AppVersionFormat.short:
            displayText = 'v${AppVersionService.versionName}';
            break;
          case AppVersionFormat.detailed:
            displayText = AppVersionService.fullVersionDisplay;
            break;
          case AppVersionFormat.raw:
            displayText = AppVersionService.versionName;
            break;
          case AppVersionFormat.standard:
            displayText = AppVersionService.versionDisplay;
            break;
        }

        final effectiveStyle = style ??
            TextStyle(
              color: color ?? colors.textMuted,
              fontSize: fontSize ?? 11,
              fontWeight: fontWeight ?? FontWeight.w500,
            );

        return Text(
          displayText,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          textAlign: textAlign,
          style: effectiveStyle,
        );
      },
    );
  }
}
