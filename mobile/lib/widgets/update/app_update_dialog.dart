import 'dart:io';
import 'package:flutter/material.dart';

import '../../core/network/api_client.dart';
import '../../core/theme/app_theme.dart';
import '../../models/app_update_model.dart';
import '../../services/app_update_service.dart';
import '../../services/app_version_service.dart';

enum UpdateDialogStage {
  available,
  downloading,
  readyToInstall,
  error,
}

class AppUpdateDialog extends StatefulWidget {
  final AppUpdateInfo updateInfo;
  final UpdateDialogStage initialStage;
  final double initialProgress;
  final int initialReceivedBytes;

  const AppUpdateDialog({
    super.key,
    required this.updateInfo,
    this.initialStage = UpdateDialogStage.available,
    this.initialProgress = 0.0,
    this.initialReceivedBytes = 0,
  });

  static bool _isShowing = false;

  /// Displays the interactive update dialog.
  /// Prevents multiple download dialogs from appearing simultaneously.
  static Future<void> show(
      BuildContext context, AppUpdateInfo updateInfo) async {
    if (_isShowing) return;

    // Strict defensive verification: candidate must be available and strictly newer
    if (!updateInfo.updateAvailable) return;

    if (!AppVersionService.isInitialized) {
      try {
        await AppVersionService.init();
      } catch (_) {}
    }

    final currentCode = AppUpdateService.currentVersionCode;
    final currentName = AppUpdateService.currentVersionName;

    final isNewer = AppVersionService.isReleaseNewer(
      installedVersionName: currentName,
      installedVersionCode: currentCode,
      candidateVersionName: updateInfo.versionName,
      candidateVersionCode: updateInfo.versionCode,
    );

    if (updateInfo.versionCode <= currentCode || !isNewer) {
      debugPrint(
          '[AppUpdateDialog] Aborting show: candidate v${updateInfo.versionName} (${updateInfo.versionCode}) is not newer than installed v$currentName ($currentCode)');
      return;
    }

    _isShowing = true;
    try {
      final colors =
          Theme.of(context).extension<AppColors>() ?? AppColors.light;
      await showDialog<void>(
        context: context,
        barrierDismissible: !updateInfo.isMandatory,
        barrierColor: colors.scrim,
        builder: (ctx) => AppUpdateDialog(updateInfo: updateInfo),
      );
    } finally {
      _isShowing = false;
    }
  }

  /// Displays an "App is Up to Date" confirmation dialog.
  static Future<void> showUpToDate(
    BuildContext context, {
    String? currentVersion,
  }) async {
    final version = currentVersion ?? AppUpdateService.currentVersionName;
    final colors =
        Theme.of(context).extension<AppColors>() ?? AppColors.light;
    final isDark = colors.isDark;

    await showDialog<void>(
      context: context,
      barrierColor: colors.scrim,
      builder: (ctx) => AlertDialog(
        backgroundColor:
            isDark ? colors.surfaceElevated : const Color(0xFFFBF8F3),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(22),
          side: BorderSide(
            color: isDark ? colors.border : const Color(0xFFE6DCD0),
            width: 1.2,
          ),
        ),
        contentPadding: const EdgeInsets.fromLTRB(24, 28, 24, 20),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 64,
              height: 64,
              decoration: BoxDecoration(
                color: colors.success.withValues(alpha: 0.15),
                shape: BoxShape.circle,
              ),
              child: Icon(
                Icons.verified_rounded,
                color: colors.success,
                size: 34,
              ),
            ),
            const SizedBox(height: 18),
            Text(
              "You're Up to Date!",
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w700,
                color: colors.textPrimary,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              "Go-On v$version is currently the latest version. No updates are required at this time.",
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 13,
                color: colors.textSecondary,
                height: 1.4,
              ),
            ),
            const SizedBox(height: 22),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: () => Navigator.of(ctx).pop(),
                style: ElevatedButton.styleFrom(
                  backgroundColor:
                      isDark ? colors.primary : const Color(0xFF2B1A13),
                  foregroundColor:
                      isDark ? colors.background : const Color(0xFFFFF8F0),
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                  elevation: 0,
                ),
                child: const Text(
                  'Great',
                  style: TextStyle(fontWeight: FontWeight.w600),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  State<AppUpdateDialog> createState() => _AppUpdateDialogState();
}

class _AppUpdateDialogState extends State<AppUpdateDialog> {
  late UpdateDialogStage _stage;
  late double _progress;
  late int _receivedBytes;
  late int _totalBytes;
  String _errorMessage = '';
  File? _downloadedFile;
  CancelToken? _cancelToken;

  @override
  void initState() {
    super.initState();
    _stage = widget.initialStage;
    _progress = widget.initialProgress;
    _receivedBytes = widget.initialReceivedBytes;
    _totalBytes = widget.updateInfo.fileSizeBytes;
  }

  @override
  void dispose() {
    _cancelToken?.cancel();
    super.dispose();
  }

  Future<void> _sendTelemetry(String event) async {
    try {
      final client = ApiClient();
      await client.post('/api/v1/app-updates/telemetry', body: {
        'event': event,
        'version_code': widget.updateInfo.versionCode,
        'client_version_code': AppUpdateService.currentVersionCode,
      });
    } catch (_) {}
  }

  String _cleanErrorMessage(Object error) {
    var raw = error.toString();
    if (raw.startsWith('HttpException: ')) {
      raw = raw.substring('HttpException: '.length);
    } else if (raw.startsWith('Exception: ')) {
      raw = raw.substring('Exception: '.length);
    } else if (raw.startsWith('SocketException: ')) {
      return 'Network connection lost. Please check your internet connection and retry.';
    } else if (raw.startsWith('TimeoutException')) {
      return 'Connection timed out while downloading update. Please try again.';
    }
    if (raw.contains('404')) {
      return 'The update package is temporarily unavailable on the server (HTTP 404). You can continue using your installed version or try again later.';
    }
    return raw.trim();
  }

  Future<void> _startDownload() async {
    _sendTelemetry('download_started');
    setState(() {
      _stage = UpdateDialogStage.downloading;
      _progress = 0.0;
      _receivedBytes = 0;
      _totalBytes = widget.updateInfo.fileSizeBytes;
      _errorMessage = '';
      _cancelToken = CancelToken();
    });

    try {
      final file = await AppUpdateService.downloadApk(
        downloadUrl: widget.updateInfo.downloadUrl,
        sha256Expected: widget.updateInfo.sha256Checksum,
        cancelToken: _cancelToken,
        onProgress: (received, total, progress) {
          if (mounted) {
            setState(() {
              _receivedBytes = received;
              _totalBytes = total > 0 ? total : widget.updateInfo.fileSizeBytes;
              _progress = _totalBytes > 0
                  ? (received / _totalBytes).clamp(0.0, 1.0)
                  : progress;
            });
          }
        },
      );

      if (mounted) {
        _sendTelemetry('download_completed');
        setState(() {
          _downloadedFile = file;
          _stage = UpdateDialogStage.readyToInstall;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _stage = UpdateDialogStage.error;
          _errorMessage = _cleanErrorMessage(e);
        });
      }
    }
  }

  void _cancelDownload() {
    _cancelToken?.cancel();
    if (widget.updateInfo.isMandatory) {
      setState(() {
        _stage = UpdateDialogStage.available;
      });
    } else {
      AppUpdateService.dismissForSession();
      Navigator.of(context).pop();
    }
  }

  Future<void> _installApk() async {
    if (_downloadedFile == null) return;
    try {
      _sendTelemetry('install_launched');
      await AppUpdateService.installApk(_downloadedFile!.path);
    } catch (e) {
      if (mounted) {
        setState(() {
          _stage = UpdateDialogStage.error;
          _errorMessage = e.toString().replaceFirst('Exception: ', '');
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final isDark = colors.isDark;
    final info = widget.updateInfo;

    return PopScope(
      canPop: !info.isMandatory && _stage != UpdateDialogStage.downloading,
      child: Dialog(
        backgroundColor:
            isDark ? colors.surfaceElevated : const Color(0xFFFBF8F3),
        elevation: 10,
        shadowColor: (isDark ? Colors.black : const Color(0xFF2B1A13))
            .withValues(alpha: 0.25),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(24),
          side: BorderSide(
            color: isDark ? colors.border : const Color(0xFFE6DCD0),
            width: 1.2,
          ),
        ),
        insetPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 24),
        child: Container(
          constraints: const BoxConstraints(maxWidth: 420),
          padding: const EdgeInsets.fromLTRB(22, 26, 22, 22),
          child: AnimatedSwitcher(
            duration: const Duration(milliseconds: 250),
            child: _buildStageContent(colors, isDark, info),
          ),
        ),
      ),
    );
  }

  Widget _buildStageContent(
      AppColors colors, bool isDark, AppUpdateInfo info) {
    switch (_stage) {
      case UpdateDialogStage.available:
        return _buildAvailableStage(colors, isDark, info);
      case UpdateDialogStage.downloading:
        return _buildDownloadingStage(colors, isDark, info);
      case UpdateDialogStage.readyToInstall:
        return _buildReadyToInstallStage(colors, isDark, info);
      case UpdateDialogStage.error:
        return _buildErrorStage(colors, isDark, info);
    }
  }

  Widget _buildAvailableStage(
      AppColors colors, bool isDark, AppUpdateInfo info) {
    return Column(
      key: const ValueKey('stage_available'),
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        // Rocket Icon in Dark Chocolate Container
        Container(
          width: 68,
          height: 68,
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
            borderRadius: BorderRadius.circular(18),
            border: isDark
                ? Border.all(color: colors.border, width: 1.0)
                : null,
            boxShadow: [
              BoxShadow(
                color: (isDark ? Colors.black : const Color(0xFF2B1A13))
                    .withValues(alpha: isDark ? 0.3 : 0.15),
                blurRadius: 14,
                offset: const Offset(0, 4),
              ),
            ],
          ),
          child: Icon(
            Icons.rocket_launch_rounded,
            color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),
            size: 34,
          ),
        ),
        const SizedBox(height: 18),

        // Title
        Text(
          'New Update Available!',
          style: TextStyle(
            fontSize: 19,
            fontWeight: FontWeight.w700,
            color: colors.textPrimary,
          ),
        ),
        const SizedBox(height: 10),

        // Version Comparison Pill Row
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            _buildBadge(
              label: 'v${AppUpdateService.currentVersionName}',
              color: colors.surfaceMuted,
              textColor: colors.textSecondary,
            ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 8),
              child: Icon(
                Icons.arrow_forward_rounded,
                size: 16,
                color: colors.textMuted,
              ),
            ),
            _buildBadge(
              label: 'v${info.versionName}',
              color: isDark ? colors.surfaceMuted : const Color(0xFFEFE6D9),
              textColor: colors.textPrimary,
              isBold: true,
            ),
            if (info.isMandatory) ...[
              const SizedBox(width: 8),
              _buildBadge(
                label: 'Required',
                color: colors.error.withValues(alpha: 0.15),
                textColor: colors.error,
                isBold: true,
              ),
            ],
          ],
        ),
        const SizedBox(height: 16),

        // What's New Box
        Container(
          width: double.infinity,
          constraints: const BoxConstraints(maxHeight: 180),
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1),
            borderRadius: BorderRadius.circular(14),
            border: Border.all(
              color: colors.border,
              width: 1.0,
            ),
          ),
          child: SingleChildScrollView(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      "WHAT'S NEW",
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                        letterSpacing: 0.8,
                        color: colors.textMuted,
                      ),
                    ),
                    Text(
                      info.fileSizeFormatted,
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w600,
                        color: isDark
                            ? colors.primary
                            : const Color(0xFF2B1A13),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  info.releaseNotes.isNotEmpty
                      ? info.releaseNotes
                      : '• Performance improvements and bug fixes.\n• Optimized biometric face attendance.\n• Enhanced offline data synchronization.',
                  style: TextStyle(
                    fontSize: 12.5,
                    height: 1.45,
                    color: colors.textSecondary,
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 22),

        // Actions: Later & Download & Install
        Row(
          children: [
            if (!info.isMandatory) ...[
              Expanded(
                child: TextButton(
                  onPressed: () {
                    AppUpdateService.dismissForSession();
                    Navigator.of(context).pop();
                  },
                  style: TextButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 12),
                    foregroundColor: colors.textSecondary,
                  ),
                  child: const Text(
                    'Later',
                    style: TextStyle(fontWeight: FontWeight.w600),
                  ),
                ),
              ),
              const SizedBox(width: 12),
            ],
            Expanded(
              child: ElevatedButton(
                onPressed: _startDownload,
                style: ElevatedButton.styleFrom(
                  backgroundColor:
                      isDark ? colors.primary : const Color(0xFF2B1A13),
                  foregroundColor:
                      isDark ? colors.background : const Color(0xFFFFF8F0),
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                child: const FittedBox(
                  fit: BoxFit.scaleDown,
                  child: Text(
                    'Download & Install',
                    maxLines: 1,
                    style: TextStyle(fontWeight: FontWeight.w600),
                  ),
                ),
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildDownloadingStage(
      AppColors colors, bool isDark, AppUpdateInfo info) {
    final double receivedMb = _receivedBytes / (1024 * 1024);
    final double totalMb = _totalBytes > 0
        ? _totalBytes / (1024 * 1024)
        : (info.fileSizeBytes / (1024 * 1024));
    final int pct = (_progress * 100).toInt();

    return Column(
      key: const ValueKey('stage_downloading'),
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        // Soft Beige Circular Background with Dark Chocolate Download Icon
        Container(
          width: 72,
          height: 72,
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceMuted : const Color(0xFFEFE6D9),
            shape: BoxShape.circle,
          ),
          child: Icon(
            Icons.cloud_download_rounded,
            color: isDark ? colors.textPrimary : const Color(0xFF2B1A13),
            size: 38,
          ),
        ),
        const SizedBox(height: 18),
        Text(
          'Downloading Update...',
          style: TextStyle(
            fontSize: 19,
            fontWeight: FontWeight.w800,
            color: colors.textPrimary,
          ),
        ),
        const SizedBox(height: 8),
        Text(
          'Please wait while the update is securely transferred.',
          textAlign: TextAlign.center,
          style: TextStyle(
            fontSize: 13,
            color: colors.textSecondary,
            height: 1.35,
          ),
        ),
        const SizedBox(height: 22),

        // Progress Bar
        ClipRRect(
          borderRadius: BorderRadius.circular(6),
          child: LinearProgressIndicator(
            value: _totalBytes > 0 ? _progress : null,
            minHeight: 10,
            backgroundColor:
                isDark ? colors.surfaceMuted : const Color(0xFFEFE6D9),
            valueColor: AlwaysStoppedAnimation<Color>(
              isDark ? colors.primary : const Color(0xFF2B1A13),
            ),
          ),
        ),
        const SizedBox(height: 10),

        // Progress Stats
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              '${receivedMb.toStringAsFixed(1)} MB / ${totalMb.toStringAsFixed(1)} MB',
              style: TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w500,
                color: colors.textSecondary,
              ),
            ),
            Text(
              '$pct%',
              style: TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w800,
                color: colors.textPrimary,
              ),
            ),
          ],
        ),
        const SizedBox(height: 24),

        // Cancel Button
        SizedBox(
          width: double.infinity,
          child: OutlinedButton(
            onPressed: _cancelDownload,
            style: OutlinedButton.styleFrom(
              backgroundColor:
                  isDark ? colors.surfaceElevated : const Color(0xFFFBF8F3),
              padding: const EdgeInsets.symmetric(vertical: 14),
              side: BorderSide(
                color: isDark ? colors.border : const Color(0xFFDCCFBF),
                width: 1.2,
              ),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
              ),
            ),
            child: Text(
              'Cancel',
              style: TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.w700,
                color: colors.textPrimary,
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildReadyToInstallStage(
      AppColors colors, bool isDark, AppUpdateInfo info) {
    return Column(
      key: const ValueKey('stage_ready'),
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        Container(
          width: 68,
          height: 68,
          decoration: BoxDecoration(
            color: colors.success.withValues(alpha: 0.15),
            shape: BoxShape.circle,
          ),
          child: Icon(
            Icons.check_circle_rounded,
            color: colors.success,
            size: 38,
          ),
        ),
        const SizedBox(height: 18),
        Text(
          'Download Complete!',
          style: TextStyle(
            fontSize: 19,
            fontWeight: FontWeight.w700,
            color: colors.textPrimary,
          ),
        ),
        const SizedBox(height: 8),
        Text(
          'Go-On v${info.versionName} has been downloaded and verified. Tap below to launch the system installer.',
          textAlign: TextAlign.center,
          style: TextStyle(
            fontSize: 13,
            color: colors.textSecondary,
            height: 1.4,
          ),
        ),
        const SizedBox(height: 24),

        Row(
          children: [
            if (!info.isMandatory) ...[
              Expanded(
                child: TextButton(
                  onPressed: () => Navigator.of(context).pop(),
                  style: TextButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 12),
                    foregroundColor: colors.textSecondary,
                  ),
                  child: const Text(
                    'Not Now',
                    style: TextStyle(fontWeight: FontWeight.w600),
                  ),
                ),
              ),
              const SizedBox(width: 12),
            ],
            Expanded(
              child: ElevatedButton.icon(
                onPressed: _installApk,
                icon: const Icon(Icons.system_update_rounded, size: 18),
                label: const Text('Install Now'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: colors.success,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildErrorStage(
      AppColors colors, bool isDark, AppUpdateInfo info) {
    return Column(
      key: const ValueKey('stage_error'),
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        Container(
          width: 68,
          height: 68,
          decoration: BoxDecoration(
            color: colors.error.withValues(alpha: 0.15),
            shape: BoxShape.circle,
          ),
          child: Icon(
            Icons.warning_amber_rounded,
            color: colors.error,
            size: 38,
          ),
        ),
        const SizedBox(height: 18),
        Text(
          'Update Failed',
          style: TextStyle(
            fontSize: 19,
            fontWeight: FontWeight.w700,
            color: colors.textPrimary,
          ),
        ),
        const SizedBox(height: 8),
        Text(
          _errorMessage.isNotEmpty
              ? _errorMessage
              : 'Could not complete downloading the update. Please check your connection and try again.',
          textAlign: TextAlign.center,
          style: TextStyle(
            fontSize: 12.5,
            color: colors.textSecondary,
            height: 1.4,
          ),
        ),
        const SizedBox(height: 24),

        Row(
          children: [
            Expanded(
              child: OutlinedButton(
                onPressed: () {
                  if (info.isMandatory) {
                    if (_errorMessage.contains('404') || _errorMessage.contains('unavailable')) {
                      AppUpdateService.dismissForSession();
                      Navigator.of(context).pop();
                    } else {
                      setState(() {
                        _stage = UpdateDialogStage.available;
                      });
                    }
                  } else {
                    AppUpdateService.dismissForSession();
                    Navigator.of(context).pop();
                  }
                },
                style: OutlinedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  side: BorderSide(color: colors.border),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                child: Text(
                  (info.isMandatory && (_errorMessage.contains('404') || _errorMessage.contains('unavailable')))
                      ? 'Continue to App'
                      : 'Dismiss',
                  style: TextStyle(
                    fontWeight: FontWeight.w600,
                    color: colors.textPrimary,
                  ),
                ),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: ElevatedButton(
                onPressed: _startDownload,
                style: ElevatedButton.styleFrom(
                  backgroundColor:
                      isDark ? colors.primary : const Color(0xFF2B1A13),
                  foregroundColor:
                      isDark ? colors.background : const Color(0xFFFFF8F0),
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                child: const Text(
                  'Retry',
                  style: TextStyle(fontWeight: FontWeight.w600),
                ),
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildBadge({
    required String label,
    required Color color,
    required Color textColor,
    bool isBold = false,
  }) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color,
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 11.5,
          fontWeight: isBold ? FontWeight.w700 : FontWeight.w500,
          color: textColor,
        ),
      ),
    );
  }
}
