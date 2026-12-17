import 'dart:async';
import 'package:flutter/material.dart';

import '../../core/storage/app_preferences.dart';
import '../../core/theme/app_theme.dart';
import '../../models/app_update_model.dart';
import '../../services/app_update_service.dart';
import '../../services/app_version_service.dart';
import 'app_update_dialog.dart';

/// Interactive dashboard banner displaying up-to-date status or new update notification.
/// Aligns with the Go-On warm cream & dark espresso visual identity.
///
/// When the app confirms that it is up to date, it displays the success banner
/// and automatically dismisses it smoothly after [autoDismissDuration] (default 30 seconds),
/// reclaiming all layout space so the dashboard content returns to normal.
class AppUpdateBanner extends StatefulWidget {
  final EdgeInsetsGeometry? margin;
  final VoidCallback? onDismissed;
  final bool showWhenUpToDate;
  final bool autoDismiss;
  final Duration autoDismissDuration;
  final Duration animationDuration;

  const AppUpdateBanner({
    super.key,
    this.margin,
    this.onDismissed,
    this.showWhenUpToDate = true,
    this.autoDismiss = true,
    this.autoDismissDuration = const Duration(seconds: 30),
    this.animationDuration = const Duration(milliseconds: 250),
  });

  @override
  State<AppUpdateBanner> createState() => AppUpdateBannerState();

  /// Checks if an update was just completed (Step 8: Post-update confirmation)
  /// and shows a celebratory notification toast/banner.
  static Future<void> checkPostUpdateNotice(BuildContext context) async {
    try {
      final prefs = AppPreferencesService();
      final lastCode = await prefs.getLastInstalledVersionCode();
      final currentCode = AppUpdateService.currentVersionCode;
      final currentName = AppUpdateService.currentVersionName;

      if (lastCode != null && lastCode < currentCode) {
        // App was freshly updated! Show confirmation
        await prefs.saveLastInstalledVersionCode(currentCode);
        if (context.mounted) {
          final colors = context.colors;
          final isDark = colors.isDark;

          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              backgroundColor:
                  isDark ? colors.surfaceElevated : const Color(0xFF2B1A13),
              behavior: SnackBarBehavior.floating,
              margin: const EdgeInsets.all(16),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
                side: BorderSide(color: colors.success, width: 1.2),
              ),
              content: Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: colors.success.withValues(alpha: 0.2),
                      shape: BoxShape.circle,
                    ),
                    child: Icon(
                      Icons.celebration_rounded,
                      color: colors.success,
                      size: 20,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          'Update Successful!',
                          style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w700,
                            color: isDark
                                ? colors.textPrimary
                                : const Color(0xFFFFF8F0),
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          'Go-On is now running version $currentName.',
                          style: TextStyle(
                            fontSize: 12,
                            color: isDark
                                ? colors.textSecondary
                                : const Color(0xFFD9C7B8),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              duration: const Duration(seconds: 4),
            ),
          );
        }
      } else if (lastCode == null) {
        // First recorded session - save current version code
        await prefs.saveLastInstalledVersionCode(currentCode);
      }
    } catch (_) {}
  }
}

class AppUpdateBannerState extends State<AppUpdateBanner>
    with SingleTickerProviderStateMixin {
  AppUpdateInfo? _updateInfo;
  bool _isLoading = false;
  bool _isDismissed = false;
  bool _isUpToDate = false;
  bool _hasError = false;

  Timer? _autoDismissTimer;
  late final AnimationController _animController;
  late final Animation<double> _curvedAnimation;

  @override
  void initState() {
    super.initState();
    _animController = AnimationController(
      vsync: this,
      duration: widget.animationDuration,
      value: 1.0,
    );
    _curvedAnimation = CurvedAnimation(
      parent: _animController,
      curve: Curves.easeInOut,
    );

    _checkStatus();
  }

  @override
  void dispose() {
    _autoDismissTimer?.cancel();
    _autoDismissTimer = null;
    _animController.dispose();
    super.dispose();
  }

  /// Triggers a version check. If [userInitiated] is true, shows feedback modal or snackbar.
  Future<void> checkStatus({bool userInitiated = false}) =>
      _checkStatus(userInitiated: userInitiated);

  Future<void> _checkStatus({bool userInitiated = false}) async {
    if (_isLoading) return;

    _autoDismissTimer?.cancel();
    _autoDismissTimer = null;

    setState(() {
      _isLoading = true;
      _hasError = false;
    });

    try {
      final info = await AppUpdateService.checkForUpdate(forceRefresh: userInitiated);
      if (!mounted) return;

      final rawHasUpdate = info != null && info.updateAvailable;
      final hasUpdate = rawHasUpdate &&
          AppVersionService.isReleaseNewer(
            installedVersionName: AppUpdateService.currentVersionName,
            installedVersionCode: AppUpdateService.currentVersionCode,
            candidateVersionName: info.versionName,
            candidateVersionCode: info.versionCode,
          );
      final isUpToDate = !hasUpdate;

      setState(() {
        _updateInfo = info;
        _isLoading = false;
        _hasError = false;
        _isUpToDate = isUpToDate;
      });

      if (hasUpdate) {
        // Case B: Update is available.
        // Keep visible, cancel dismissal timer (do not auto-dismiss).
        _autoDismissTimer?.cancel();
        _isDismissed = false;
        _animController.value = 1.0;
        if (userInitiated) {
          await AppUpdateDialog.show(context, info);
        }
      } else if (isUpToDate) {
        // Case A: Up to date confirmed.
        _isDismissed = false;
        if (_animController.value < 1.0) {
          _animController.forward();
        }
        _startAutoDismissTimer();
        if (userInitiated) {
          await AppUpdateDialog.showUpToDate(context);
        }
      } else {
        _autoDismissTimer?.cancel();
      }
    } catch (e) {
      if (!mounted) return;
      // Case C: Check failed with error.
      setState(() {
        _isLoading = false;
        _hasError = true;
        _isUpToDate = false;
      });
      _autoDismissTimer?.cancel();
      if (userInitiated) {
        final colors = context.colors;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: colors.surfaceElevated,
            content: Text(
              'Unable to check for updates. Please check your connection.',
              style: TextStyle(color: colors.textPrimary),
            ),
          ),
        );
      }
    }
  }

  void _startAutoDismissTimer() {
    _autoDismissTimer?.cancel();
    _autoDismissTimer = null;

    if (!widget.autoDismiss || !widget.showWhenUpToDate) return;

    _autoDismissTimer = Timer(widget.autoDismissDuration, () {
      if (!mounted) return;
      _dismissBanner();
    });
  }

  void _dismissBanner() {
    if (_isDismissed) return;

    _animController.reverse().then((_) {
      if (!mounted) return;
      setState(() {
        _isDismissed = true;
      });
      widget.onDismissed?.call();
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_isDismissed) return const SizedBox.shrink();

    final colors = context.colors;
    final isDark = colors.isDark;
    final info = _updateInfo;
    final hasUpdate = info != null &&
        info.updateAvailable &&
        AppVersionService.isReleaseNewer(
          installedVersionName: AppUpdateService.currentVersionName,
          installedVersionCode: AppUpdateService.currentVersionCode,
          candidateVersionName: info.versionName,
          candidateVersionCode: info.versionCode,
        );

    if (hasUpdate) {
      // Update available banner is NOT subject to auto-dismissal
      return _buildUpdateAvailableBanner(colors, isDark, info);
    }

    if (!widget.showWhenUpToDate || !_isUpToDate || _hasError) {
      return const SizedBox.shrink();
    }

    // Up-to-date state with subtle exit fade and vertical collapse animation
    return SizeTransition(
      sizeFactor: _curvedAnimation,
      axis: Axis.vertical,
            child: FadeTransition(
        opacity: _curvedAnimation,
        child: _buildUpToDateBanner(colors, isDark),
      ),
    );
  }

  Widget _buildUpdateAvailableBanner(
      AppColors colors, bool isDark, AppUpdateInfo info) {
    return Container(
      margin: widget.margin ??
          const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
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
              Icons.rocket_launch_rounded,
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
                Row(
                  children: [
                    Text(
                      'Update Available: v${info.versionName}',
                      style: TextStyle(
                        fontSize: 13.5,
                        fontWeight: FontWeight.w700,
                        color: colors.textPrimary,
                      ),
                    ),
                    if (info.isMandatory) ...[
                      const SizedBox(width: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(
                            horizontal: 6, vertical: 1.5),
                        decoration: BoxDecoration(
                          color: colors.error.withValues(alpha: 0.15),
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: Text(
                          'Required',
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w700,
                            color: colors.error,
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  info.releaseNotes.isNotEmpty
                      ? info.releaseNotes.replaceAll('\n', ' ')
                      : 'New performance improvements and security updates are ready.',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontSize: 11.5,
                    color: colors.textSecondary,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 8),
          ElevatedButton(
            onPressed: () => AppUpdateDialog.show(context, info),
            style: ElevatedButton.styleFrom(
              backgroundColor:
                  isDark ? colors.primary : const Color(0xFF2B1A13),
              foregroundColor:
                  isDark ? colors.background : const Color(0xFFFFF8F0),
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 9),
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

  Widget _buildUpToDateBanner(AppColors colors, bool isDark) {
    final versionName = AppUpdateService.currentVersionName;

    return Container(
      margin: widget.margin ??
          const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: colors.border,
          width: 1.0,
        ),
      ),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(5),
            decoration: BoxDecoration(
              color: colors.success.withValues(alpha: 0.15),
              shape: BoxShape.circle,
            ),
            child: Icon(
              Icons.verified_rounded,
              color: colors.success,
              size: 16,
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Flexible(
                  child: Text(
                    'Your app is up to date',
                    overflow: TextOverflow.ellipsis,
                    maxLines: 1,
                    style: TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w600,
                      color: colors.textPrimary,
                    ),
                  ),
                ),
                const SizedBox(width: 6),
                Container(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 6, vertical: 1.5),
                  decoration: BoxDecoration(
                    color: isDark ? colors.surfaceMuted : colors.surface,
                    borderRadius: BorderRadius.circular(4),
                    border: Border.all(
                      color: colors.border.withValues(alpha: 0.5),
                      width: 0.8,
                    ),
                  ),
                  child: Text(
                    'v$versionName',
                    style: TextStyle(
                      fontSize: 10.5,
                      fontWeight: FontWeight.w500,
                      color: colors.textSecondary,
                    ),
                  ),
                ),
              ],
            ),
          ),
          InkWell(
            onTap: _isLoading ? null : () => _checkStatus(userInitiated: true),
            borderRadius: BorderRadius.circular(6),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              child: _isLoading
                  ? SizedBox(
                      width: 14,
                      height: 14,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        valueColor: AlwaysStoppedAnimation<Color>(
                          isDark ? colors.primary : const Color(0xFF2B1A13),
                        ),
                      ),
                    )
                  : Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(
                          Icons.refresh_rounded,
                          size: 14,
                          color: isDark
                              ? colors.primary
                              : const Color(0xFF2B1A13),
                        ),
                        const SizedBox(width: 4),
                        Text(
                          'Check',
                          style: TextStyle(
                            fontSize: 11.5,
                            fontWeight: FontWeight.w600,
                            color: isDark
                                ? colors.primary
                                : const Color(0xFF2B1A13),
                          ),
                        ),
                      ],
                    ),
            ),
          ),
        ],
      ),
    );
  }
}
