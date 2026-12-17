import 'dart:async';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import '../../core/notifications/web_push_bridge.dart';
import '../../core/storage/app_preferences.dart';
import '../../core/theme/app_tokens.dart';

/// Professional, WhatsApp-style Web Push Notification Permission Prompt Dialog.
/// Explains the benefits of real-time alerts before triggering the native browser dialog.
class WebPushPermissionDialog extends StatefulWidget {
  const WebPushPermissionDialog({Key? key}) : super(key: key);

  /// Checks if the web client needs to prompt for notifications, and displays if appropriate.
  static Future<void> showIfNeeded(BuildContext context) async {
    if (!kIsWeb) return;

    try {
      final status = await WebPushBridge.getStatus();
      final state = (status['state'] ?? 'not_enabled').toString();

      // If browser permission is already granted, silently ensure the current signed-in user
      // owns an active Web Push subscription in the backend (handles account switches / fresh sessions).
      if (state == 'enabled') {
        unawaited(WebPushBridge.subscribe());
        return;
      }

      final prefs = AppPreferencesService();
      final isDismissed = await prefs.isWebPushPromptDismissed();
      if (isDismissed) return;

      // Only prompt if notifications are not yet enabled and not explicitly blocked
      if (state != 'not_enabled') return;

      if (!context.mounted) return;

      await showDialog(
        context: context,
        barrierDismissible: false,
        builder: (_) => const WebPushPermissionDialog(),
      );
    } catch (_) {}
  }

  @override
  State<WebPushPermissionDialog> createState() => _WebPushPermissionDialogState();
}

class _WebPushPermissionDialogState extends State<WebPushPermissionDialog> {
  bool _isSubscribing = false;

  Future<void> _handleNotNow() async {
    final prefs = AppPreferencesService();
    await prefs.setWebPushPromptDismissed(true);
    if (mounted) {
      Navigator.of(context, rootNavigator: true).pop();
    }
  }

  Future<void> _handleEnable() async {
    setState(() => _isSubscribing = true);
    try {
      await AppPreferencesService().setWebPushPromptDismissed(true);
      final res = await WebPushBridge.subscribe();
      if (!mounted) return;

      Navigator.of(context, rootNavigator: true).pop();

      if (res['success'] == true) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Row(
              children: [
                Icon(Icons.check_circle_rounded, color: Colors.white, size: 20),
                SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Notifications enabled! You will now receive real-time updates.',
                    style: TextStyle(fontWeight: FontWeight.w600),
                  ),
                ),
              ],
            ),
            backgroundColor: Color(0xFF2E7D32),
            behavior: SnackBarBehavior.floating,
            duration: Duration(seconds: 4),
          ),
        );
      } else if (res['state'] == 'denied') {
        _showDeniedInstructions();
      }
    } catch (e) {
      if (mounted) {
        Navigator.of(context, rootNavigator: true).pop();
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Could not enable notifications: $e'),
            backgroundColor: const Color(0xFFD32F2F),
            behavior: SnackBarBehavior.floating,
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() => _isSubscribing = false);
      }
    }
  }

  void _showDeniedInstructions() {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: const Row(
          children: [
            Icon(Icons.notifications_off_rounded, color: Color(0xFFC62828), size: 24),
            SizedBox(width: 10),
            Text('Notifications Blocked', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
          ],
        ),
        content: const Text(
          'Notifications are blocked for this site in your browser settings.\n\n'
          'To receive updates:\n'
          '1. Click the site settings or tune/lock icon in your browser address bar.\n'
          '2. Change "Notifications" to "Allow".\n'
          '3. Refresh the page.',
          style: TextStyle(fontSize: 14, height: 1.45),
        ),
        actions: [
          ElevatedButton(
            onPressed: () => Navigator.of(ctx).pop(),
            style: ElevatedButton.styleFrom(
              backgroundColor: const Color(0xFF351E13),
              foregroundColor: Colors.white,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
            ),
            child: const Text('Got It'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Dialog(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
      backgroundColor: isDark ? const Color(0xFF1E1612) : const Color(0xFFFFFDF9),
      elevation: 12,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 460),
        child: Padding(
          padding: const EdgeInsets.all(24.0),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              // Icon Header
              Container(
                width: 64,
                height: 64,
                decoration: BoxDecoration(
                  color: isDark
                      ? const Color(0xFF3A291E)
                      : const Color(0xFFF2E6D8),
                  shape: BoxShape.circle,
                  border: Border.all(
                    color: isDark ? const Color(0xFF5A4032) : const Color(0xFFDEC4A4),
                    width: 1.5,
                  ),
                ),
                child: const Icon(
                  Icons.notifications_active_rounded,
                  color: Color(0xFF8A5A36),
                  size: 32,
                ),
              ),
              const SizedBox(height: 18),

              // Title
              Text(
                'Stay Updated with Go-On',
                style: TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.w800,
                  color: colors.textPrimary,
                  letterSpacing: -0.3,
                ),
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 10),

              // Subtitle / Description
              Text(
                'Enable notifications to receive important attendance updates, timetable reminders, substitution alerts and college announcements.',
                style: TextStyle(
                  fontSize: 14,
                  height: 1.45,
                  color: colors.textSecondary,
                ),
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 18),

              // Feature Highlights Grid
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                decoration: BoxDecoration(
                  color: isDark
                      ? Colors.black.withValues(alpha: 0.25)
                      : const Color(0xFFF7F3EC),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: isDark
                        ? Colors.white.withValues(alpha: 0.08)
                        : const Color(0xFFEADBCE),
                  ),
                ),
                child: Column(
                  children: [
                    _buildFeatureRow(Icons.access_time_filled_rounded, 'Class & Timetable Reminders', colors),
                    const SizedBox(height: 8),
                    _buildFeatureRow(Icons.swap_horiz_rounded, 'Faculty Substitution Updates', colors),
                    const SizedBox(height: 8),
                    _buildFeatureRow(Icons.fact_check_rounded, 'Attendance Marking & Status Alerts', colors),
                    const SizedBox(height: 8),
                    _buildFeatureRow(Icons.campaign_rounded, 'Urgent College Announcements', colors),
                  ],
                ),
              ),
              const SizedBox(height: 22),

              // Action Buttons
              Row(
                children: [
                  Expanded(
                    flex: 4,
                    child: TextButton(
                      onPressed: _isSubscribing ? null : _handleNotNow,
                      style: TextButton.styleFrom(
                        foregroundColor: colors.textSecondary,
                        padding: const EdgeInsets.symmetric(vertical: 14),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                      ),
                      child: const Text(
                        'Not Now',
                        style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    flex: 6,
                    child: ElevatedButton(
                      onPressed: _isSubscribing ? null : _handleEnable,
                      style: ElevatedButton.styleFrom(
                        backgroundColor: const Color(0xFF351E13),
                        foregroundColor: Colors.white,
                        elevation: 0,
                        padding: const EdgeInsets.symmetric(vertical: 14),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                      ),
                      child: _isSubscribing
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                            )
                          : const Text(
                              'Enable Notifications',
                              style: TextStyle(fontSize: 14, fontWeight: FontWeight.w700),
                            ),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildFeatureRow(IconData icon, String text, dynamic colors) {
    return Row(
      children: [
        Icon(icon, size: 16, color: const Color(0xFF8A5A36)),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            text,
            style: TextStyle(
              fontSize: 12.5,
              fontWeight: FontWeight.w600,
              color: colors.textPrimary,
            ),
          ),
        ),
      ],
    );
  }
}
