import 'dart:async';
import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';
import '../../core/theme/app_tokens.dart';
import '../../models/app_update_model.dart';
import '../../services/app_update_service.dart';
import '../../services/app_version_service.dart';
import 'app_update_dialog.dart';

/// A conditional update card for Student and Faculty Profile screens.
/// 
/// Completely invisible (returns [SizedBox.shrink]) when the app is up to date,
/// when an update check is running, or when the server is unreachable.
/// Displays ONLY when a newer compatible release is confirmed by the update source.
class ProfileUpdateCard extends StatefulWidget {
  final AppUpdateInfo? initialInfo;
  final EdgeInsetsGeometry margin;

  const ProfileUpdateCard({
    super.key,
    this.initialInfo,
    this.margin = const EdgeInsets.only(bottom: AppSpacing.md),
  });

  @override
  State<ProfileUpdateCard> createState() => _ProfileUpdateCardState();
}

class _ProfileUpdateCardState extends State<ProfileUpdateCard> {
  AppUpdateInfo? _updateInfo;
  bool _isLoading = false;

  @override
  void initState() {
    super.initState();
    if (widget.initialInfo != null) {
      _updateInfo = widget.initialInfo;
    } else {
      _checkUpdate();
    }
  }

  @override
  void didUpdateWidget(ProfileUpdateCard oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.initialInfo != oldWidget.initialInfo) {
      setState(() {
        _updateInfo = widget.initialInfo;
      });
    }
  }

  Future<void> _checkUpdate() async {
    if (_isLoading) return;
    setState(() => _isLoading = true);

    try {
      final info = await AppUpdateService.checkForUpdate();
      if (!mounted) return;
      setState(() {
        _updateInfo = info;
        _isLoading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _updateInfo = null;
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final info = _updateInfo;

    // State B, C, D: When up to date, loading, error, or unconfirmed,
    // completely remove from widget tree with no reserved empty gap.
    if (info == null || !info.updateAvailable) {
      return const SizedBox.shrink();
    }

    // Safety checks against package mismatch or stale downgrades
    if (info.packageName.isNotEmpty &&
        info.packageName != AppUpdateService.packageName) {
      return const SizedBox.shrink();
    }

    final installedCode = AppUpdateService.currentVersionCode;
    final installedName = AppUpdateService.currentVersionName;
    if (!AppVersionService.isReleaseNewer(
      installedVersionName: installedName,
      installedVersionCode: installedCode,
      candidateVersionName: info.versionName,
      candidateVersionCode: info.versionCode,
    )) {
      return const SizedBox.shrink();
    }

    final colors = context.colors;
    final isDark = colors.isDark;

    // State A: A newer compatible version is available
    return Container(
      margin: widget.margin,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: isDark ? colors.border : const Color(0xFFDCCFBF),
          width: 1.2,
        ),
        boxShadow: [
          BoxShadow(
            color: (isDark ? Colors.black : const Color(0xFF2B1A13))
                .withValues(alpha: isDark ? 0.25 : 0.05),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(
              color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
              borderRadius: BorderRadius.circular(12),
              border: isDark
                  ? Border.all(color: colors.border, width: 1.0)
                  : null,
            ),
            child: Icon(
              Icons.system_update_rounded,
              color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),
              size: 22,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  'Update Available: v${info.versionName}',
                  style: TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w700,
                    color: colors.textPrimary,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  'A new version of Go-On is available with improvements and new features.',
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontSize: 11.5,
                    color: colors.textSecondary,
                    height: 1.2,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 10),
          ElevatedButton(
            onPressed: () => AppUpdateDialog.show(context, info),
            style: ElevatedButton.styleFrom(
              backgroundColor:
                  isDark ? colors.primary : const Color(0xFF2B1A13),
              foregroundColor:
                  isDark ? colors.background : const Color(0xFFFFF8F0),
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
              minimumSize: Size.zero,
              tapTargetSize: MaterialTapTargetSize.shrinkWrap,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(10),
              ),
              elevation: 0,
            ),
            child: const Text(
              'Update',
              style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700),
            ),
          ),
        ],
      ),
    );
  }
}
