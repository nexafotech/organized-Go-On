import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../../core/notifications/web_push_bridge.dart';
import '../../core/storage/app_preferences.dart';
import '../../core/theme/app_tokens.dart';

/// "Stay updated with Go-On" Cross-Platform Web Push Notification Card.
/// Rendered at the top of Notification screens when accessed via mobile/desktop web.
class WebPushNotificationCard extends StatefulWidget {
  final VoidCallback? onStatusChanged;

  const WebPushNotificationCard({Key? key, this.onStatusChanged}) : super(key: key);

  @override
  State<WebPushNotificationCard> createState() => _WebPushNotificationCardState();
}

class _WebPushNotificationCardState extends State<WebPushNotificationCard> {
  String _state = 'loading'; // loading, not_enabled, enabled, ios_pwa_required, denied, unsupported
  bool _isActionInProgress = false;
  bool _prefAttendance = true;
  bool _prefTimetable = true;
  bool _prefSubstitutions = true;
  bool _prefAnnouncements = true;

  @override
  void initState() {
    super.initState();
    if (kIsWeb) {
      _checkStatus();
      _loadCategoryPreferences();
    }
  }

  Future<void> _loadCategoryPreferences() async {
    try {
      final prefs = AppPreferencesService();
      final att = await prefs.getNotificationCategoryPref('attendance', defaultValue: true);
      final tt = await prefs.getNotificationCategoryPref('timetable', defaultValue: true);
      final sub = await prefs.getNotificationCategoryPref('substitutions', defaultValue: true);
      final ann = await prefs.getNotificationCategoryPref('announcements', defaultValue: true);
      if (mounted) {
        setState(() {
          _prefAttendance = att;
          _prefTimetable = tt;
          _prefSubstitutions = sub;
          _prefAnnouncements = ann;
        });
      }
    } catch (_) {}
  }

  Future<void> _toggleCategoryPref(String category, bool currentVal) async {
    final newVal = !currentVal;
    try {
      final prefs = AppPreferencesService();
      await prefs.saveNotificationCategoryPref(category, newVal);
      if (mounted) {
        setState(() {
          if (category == 'attendance') _prefAttendance = newVal;
          if (category == 'timetable') _prefTimetable = newVal;
          if (category == 'substitutions') _prefSubstitutions = newVal;
          if (category == 'announcements') _prefAnnouncements = newVal;
        });
      }
    } catch (_) {}
  }

  Future<void> _checkStatus() async {
    if (!kIsWeb) return;
    try {
      final status = await WebPushBridge.getStatus();
      if (mounted) {
        setState(() {
          _state = (status['state'] ?? 'not_enabled').toString();
                  });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _state = 'unsupported';
        });
      }
    }
  }

  Future<void> _handleEnable() async {
    setState(() => _isActionInProgress = true);
    try {
      final res = await WebPushBridge.subscribe();
      if (res['success'] == true) {
        try {
          await AppPreferencesService().saveNotificationCategoryPref('browser_enabled', true);
          final sp = await SharedPreferences.getInstance();
          await sp.setBool('pref_browser_notifications_enabled', true);
        } catch (_) {}
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Web push notifications enabled successfully!'),
              backgroundColor: Color(0xFF2E7D32),
            ),
          );
        }
      } else if (res['state'] == 'denied') {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Notification permission was blocked in browser settings.'),
              backgroundColor: Color(0xFFD32F2F),
            ),
          );
        }
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Failed to enable push: $e'),
            backgroundColor: const Color(0xFFD32F2F),
          ),
        );
      }
    } finally {
      if (mounted) {
        _isActionInProgress = false;
        await _checkStatus();
        widget.onStatusChanged?.call();
      }
    }
  }

  Future<void> _handleDisable() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Disable Web Push?'),
        content: const Text(
          'You will no longer receive real-time class and attendance alerts in this browser.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: ElevatedButton.styleFrom(
              backgroundColor: const Color(0xFFD32F2F),
              foregroundColor: Colors.white,
            ),
            child: const Text('Disable'),
          ),
        ],
      ),
    );

    if (confirmed != true) return;

    setState(() => _isActionInProgress = true);
    try {
      await WebPushBridge.unsubscribe();
      try {
        await AppPreferencesService().saveNotificationCategoryPref('browser_enabled', false);
        final sp = await SharedPreferences.getInstance();
        await sp.setBool('pref_browser_notifications_enabled', false);
      } catch (_) {}
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Notifications disabled.')),
        );
      }
    } finally {
      if (mounted) {
        _isActionInProgress = false;
        await _checkStatus();
        widget.onStatusChanged?.call();
      }
    }
  }

  Future<void> _handleSendTest() async {
    setState(() => _isActionInProgress = true);
    try {
      final res = await WebPushBridge.sendTest();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(res['message'] ?? 'Test notification sent!'),
            backgroundColor: const Color(0xFF2E7D32),
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Test failed: $e'),
            backgroundColor: const Color(0xFFD32F2F),
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() => _isActionInProgress = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    if (!kIsWeb) return const SizedBox.shrink();
    if (_state == 'loading') return const SizedBox.shrink();

    final colors = context.colors;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Container(
      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: isDark ? const Color(0xFF1E1612) : const Color(0xFFFFFDF9),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: isDark ? const Color(0xFF3E2C22) : const Color(0xFFEADBCE),
          width: 1.2,
        ),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: isDark ? 0.2 : 0.04),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: _buildStateContent(colors, isDark),
    );
  }

  Widget _buildStateContent(dynamic colors, bool isDark) {
    switch (_state) {
      case 'not_enabled':
        return _buildNotEnabledState(colors, isDark);
      case 'enabled':
        return _buildEnabledState(colors, isDark);
      case 'ios_pwa_required':
        return _buildIosPwaRequiredState(colors, isDark);
      case 'denied':
        return _buildDeniedState(colors, isDark);
      default:
        return _buildUnsupportedState(colors, isDark);
    }
  }

  Widget _buildNotEnabledState(dynamic colors, bool isDark) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              width: 44,
              height: 44,
              decoration: BoxDecoration(
                color: colors.accent.withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(
                Icons.notifications_active_outlined,
                color: colors.accent,
                size: 24,
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Stay updated with Go-On',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w700,
                      color: colors.textPrimary,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    'Get instant notifications on your phone for upcoming classes, timetable adjustments, substitutions, and attendance alerts.',
                    style: TextStyle(
                      fontSize: 13,
                      height: 1.4,
                      color: colors.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 8,
          runSpacing: 6,
          children: [
            _buildFeaturePill(Icons.alarm, 'Next Class Alerts', colors),
            _buildFeaturePill(Icons.swap_horiz_rounded, 'Substitution Updates', colors),
            _buildFeaturePill(Icons.fact_check_outlined, 'Attendance Notices', colors),
          ],
        ),
        const SizedBox(height: 14),
        SizedBox(
          width: double.infinity,
          child: ElevatedButton.icon(
            icon: _isActionInProgress
                ? SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2, color: colors.onAccent),
                  )
                : const Icon(Icons.notifications_rounded, size: 18),
            label: Text(
              _isActionInProgress ? 'Enabling...' : 'Enable Notifications',
              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14),
            ),
            style: ElevatedButton.styleFrom(
              backgroundColor: colors.accent,
              foregroundColor: colors.onAccent,
              padding: const EdgeInsets.symmetric(vertical: 12),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
            ),
            onPressed: _isActionInProgress ? null : _handleEnable,
          ),
        ),
      ],
    );
  }

  Widget _buildEnabledState(dynamic colors, bool isDark) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Container(
              width: 38,
              height: 38,
              decoration: BoxDecoration(
                color: const Color(0xFFE8F5E9),
                border: Border.all(color: const Color(0xFFA5D6A7)),
                borderRadius: BorderRadius.circular(10),
              ),
              child: const Icon(
                Icons.check_circle_rounded,
                color: Color(0xFF2E7D32),
                size: 22,
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Flexible(
                        child: Text(
                          'Web Push Active',
                          style: TextStyle(
                            fontSize: 15,
                            fontWeight: FontWeight.w700,
                            color: colors.textPrimary,
                          ),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: const Color(0xFFE8F5E9),
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(color: const Color(0xFFA5D6A7)),
                        ),
                        child: const Text(
                          'ACTIVE',
                          style: TextStyle(
                            color: Color(0xFF2E7D32),
                            fontSize: 10,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 2),
                  Text(
                    'Push alerts are active even when your browser is closed.',
                    style: TextStyle(
                      fontSize: 12.5,
                      color: colors.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: 14),
        const Divider(height: 1),
        const SizedBox(height: 12),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              'Notification Categories',
              style: TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w700,
                color: colors.textPrimary,
              ),
            ),
            Text(
              'Manage Preferences',
              style: TextStyle(
                fontSize: 11,
                color: colors.textSecondary,
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        _buildCategoryToggle('Attendance Updates', 'attendance', _prefAttendance, Icons.fact_check_outlined, colors),
        _buildCategoryToggle('Timetable & Next Class', 'timetable', _prefTimetable, Icons.alarm_rounded, colors),
        _buildCategoryToggle('Class Substitutions', 'substitutions', _prefSubstitutions, Icons.swap_horiz_rounded, colors),
        _buildCategoryToggle('College Announcements', 'announcements', _prefAnnouncements, Icons.campaign_outlined, colors),
        const SizedBox(height: 14),
        Row(
          children: [
            Expanded(
              child: OutlinedButton(
                onPressed: _isActionInProgress ? null : _handleSendTest,
                style: OutlinedButton.styleFrom(
                  side: BorderSide(color: colors.accent, width: 1.2),
                  foregroundColor: colors.accent,
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  padding: const EdgeInsets.symmetric(vertical: 9),
                ),
                child: const Text('Send Test Push', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
              ),
            ),
            const SizedBox(width: 10),
            OutlinedButton(
              onPressed: _isActionInProgress ? null : _handleDisable,
              style: OutlinedButton.styleFrom(
                side: BorderSide(color: colors.border),
                foregroundColor: colors.textSecondary,
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                padding: const EdgeInsets.symmetric(vertical: 9, horizontal: 14),
              ),
              child: const Text('Disable', style: TextStyle(fontWeight: FontWeight.w500, fontSize: 13)),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildCategoryToggle(
    String label,
    String categoryKey,
    bool isEnabled,
    IconData icon,
    dynamic colors,
  ) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 2),
      child: InkWell(
        onTap: () => _toggleCategoryPref(categoryKey, isEnabled),
        borderRadius: BorderRadius.circular(8),
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 4, horizontal: 4),
          child: Row(
            children: [
              Icon(icon, size: 18, color: colors.textSecondary),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  label,
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w500,
                    color: colors.textPrimary,
                  ),
                ),
              ),
              Switch(
                value: isEnabled,
                onChanged: (_) => _toggleCategoryPref(categoryKey, isEnabled),
                activeThumbColor: colors.accent,
                activeTrackColor: (colors.accent as Color).withValues(alpha: 0.5),
                materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildIosPwaRequiredState(dynamic colors, bool isDark) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Container(
              width: 38,
              height: 38,
              decoration: BoxDecoration(
                color: const Color(0xFFFFF3E0),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: const Color(0xFFFFB74D)),
              ),
              child: const Icon(Icons.ios_share_rounded, color: Color(0xFFE65100), size: 22),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                'Enable Push on iPhone (iOS 16.4+)',
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w700,
                  color: colors.textPrimary,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 10),
        Text(
          'Safari requires Go-On to be added to your Home Screen before notifications can be delivered:',
          style: TextStyle(fontSize: 13, height: 1.4, color: colors.textSecondary),
        ),
        const SizedBox(height: 8),
        _buildStepItem('1', 'Tap the Share icon at the bottom of Safari', colors),
        _buildStepItem('2', 'Scroll down and tap "Add to Home Screen"', colors),
        _buildStepItem('3', 'Open Go-On from your Home Screen to enable alerts', colors),
      ],
    );
  }

  Widget _buildStepItem(String number, String text, dynamic colors) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 18,
            height: 18,
            margin: const EdgeInsets.only(top: 1, right: 8),
            decoration: BoxDecoration(
              color: colors.accent.withValues(alpha: 0.15),
              shape: BoxShape.circle,
            ),
            alignment: Alignment.center,
            child: Text(
              number,
              style: TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.w700,
                color: colors.accent,
              ),
            ),
          ),
          Expanded(
            child: Text(
              text,
              style: TextStyle(
                fontSize: 12.5,
                color: colors.textSecondary,
                height: 1.35,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildDeniedState(dynamic colors, bool isDark) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          width: 38,
          height: 38,
          decoration: BoxDecoration(
            color: const Color(0xFFFFEBEE),
            borderRadius: BorderRadius.circular(10),
            border: Border.all(color: const Color(0xFFEF9A9A)),
          ),
          child: const Icon(Icons.notifications_off_rounded, color: Color(0xFFC62828), size: 22),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Notifications Blocked',
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w700,
                  color: colors.textPrimary,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                'Notifications are blocked for this site in your browser. Tap the lock/settings icon in your address bar and change Notifications to "Allow".',
                style: TextStyle(
                  fontSize: 12.5,
                  height: 1.4,
                  color: colors.textSecondary,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildUnsupportedState(dynamic colors, bool isDark) {
    return Row(
      children: [
        Icon(Icons.info_outline, color: colors.textSecondary, size: 20),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            'Web push notifications are not supported in this browser mode.',
            style: TextStyle(fontSize: 13, color: colors.textSecondary),
          ),
        ),
      ],
    );
  }

  Widget _buildFeaturePill(IconData icon, String label, dynamic colors) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: colors.accent.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 13, color: colors.accent),
          const SizedBox(width: 4),
          Text(
            label,
            style: TextStyle(
              fontSize: 11.5,
              fontWeight: FontWeight.w600,
              color: colors.accent,
            ),
          ),
        ],
      ),
    );
  }
}
