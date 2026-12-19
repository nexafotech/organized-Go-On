p = 'mobile/lib/widgets/common/web_push_notification_card.dart'
txt = open(p, 'r', encoding='utf-8').read()

import_target = "import '../../core/notifications/web_push_bridge.dart';"
import_replacement = """import '../../core/notifications/web_push_bridge.dart';
import '../../core/storage/app_preferences.dart';"""

assert import_target in txt
txt = txt.replace(import_target, import_replacement, 1)

state_target = """  String _state = 'loading'; // loading, not_enabled, enabled, ios_pwa_required, denied, unsupported
  bool _isActionInProgress = false;

  @override
  void initState() {
    super.initState();
    if (kIsWeb) {
      _checkStatus();
    }
  }"""

state_replacement = """  String _state = 'loading'; // loading, not_enabled, enabled, ios_pwa_required, denied, unsupported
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
  }"""

assert state_target in txt
txt = txt.replace(state_target, state_replacement, 1)

enabled_target = """        const SizedBox(height: 14),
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
  }"""

enabled_replacement = """        const SizedBox(height: 14),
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
                activeColor: colors.accent,
                materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
              ),
            ],
          ),
        ),
      ),
    );
  }"""

assert enabled_target in txt
txt = txt.replace(enabled_target, enabled_replacement, 1)

open(p, 'w', encoding='utf-8').write(txt)
print('Updated web_push_notification_card.dart successfully')
