import sys

def main():
    path = 'mobile/lib/principal/screens/principal_dashboard_screen.dart'
    with open(path, 'r', encoding='utf-8') as f:
        code = f.read()

    # 1. AppBar toolbarHeight
    old_appbar = """    return Scaffold(
      backgroundColor: colors.background,
      appBar: AppBar(
        titleSpacing: isSmall ? 8 : NavigationToolbar.kMiddleSpacing,"""

    new_appbar = """    return Scaffold(
      backgroundColor: colors.background,
      appBar: AppBar(
        toolbarHeight: 64,
        titleSpacing: isSmall ? 8 : NavigationToolbar.kMiddleSpacing,"""

    assert old_appbar in code, 'old_appbar not found'
    code = code.replace(old_appbar, new_appbar)

    # 2. Subtitle unclipped
    old_subtitle = """                  Text(
                    user?.fullName ?? user?.username ?? "Principal",
                    style: TextStyle(fontSize: 11, color: colors.textSecondary),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),"""

    new_subtitle = """                  const SizedBox(height: 1),
                  Text(
                    user?.fullName ?? user?.username ?? "Principal",
                    style: TextStyle(
                      fontSize: 11.5,
                      height: 1.15,
                      color: colors.textSecondary,
                    ),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),"""

    assert old_subtitle in code, 'old_subtitle not found'
    code = code.replace(old_subtitle, new_subtitle)

    # 3. Notification badge
    old_badge = """          // Notifications Action with unread badge (Module 8)
          Stack(
            children: [
              IconButton(
                visualDensity: VisualDensity.compact,
                icon: const Icon(Icons.notifications_outlined),
                tooltip: 'Institutional Notifications',
                onPressed: () => _openNotificationsSheet(context),
              ),
              if (principalService.unreadNotifications > 0)
                Positioned(
                  right: 4,
                  top: 4,
                  child: Container(
                    padding: const EdgeInsets.all(4),
                    decoration: const BoxDecoration(
                      color: Color(0xFFE65100),
                      shape: BoxShape.circle,
                    ),
                    constraints: const BoxConstraints(minWidth: 16, minHeight: 16),
                    child: Text(
                      '${principalService.unreadNotifications}',
                      style: const TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.bold),
                      textAlign: TextAlign.center,
                    ),
                  ),
                ),
            ],
          ),"""

    new_badge = """          // Notifications Action with unread badge (Module 8)
          IconButton(
            visualDensity: VisualDensity.compact,
            icon: Badge(
              isLabelVisible: principalService.unreadNotifications > 0,
              label: Text(
                principalService.unreadNotifications > 99
                    ? '99+'
                    : '${principalService.unreadNotifications}',
                style: const TextStyle(color: Colors.white, fontSize: 9.5, fontWeight: FontWeight.bold),
              ),
              backgroundColor: const Color(0xFFE65100),
              offset: const Offset(4, -4),
              child: const Icon(Icons.notifications_outlined, size: 24),
            ),
            tooltip: 'Institutional Notifications',
            onPressed: () => _openNotificationsSheet(context),
          ),"""

    assert old_badge in code, 'old_badge not found'
    code = code.replace(old_badge, new_badge)

    # 4. Avatar padding
    old_avatar = """          // User Avatar Menu (combines Profile and More Menu)
          PopupMenuButton<String>(
            tooltip: 'Profile & Settings',
            padding: EdgeInsets.zero,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 10.0),
              child: Container(
                width: 36,
                height: 36,"""

    new_avatar = """          // User Avatar Menu (combines Profile and More Menu)
          PopupMenuButton<String>(
            tooltip: 'Profile & Settings',
            padding: EdgeInsets.zero,
            child: Padding(
              padding: const EdgeInsets.only(left: 4.0, right: 12.0),
              child: Container(
                width: 36,
                height: 36,"""

    assert old_avatar in code, 'old_avatar not found'
    code = code.replace(old_avatar, new_avatar)

    # 5. Remove Activity Audit Trail popup item
    old_audit_item = """              const PopupMenuItem(
                value: 'audit',
                child: Row(children: [Icon(Icons.history, size: 18), SizedBox(width: 8), Text('Activity Audit Trail')]),
              ),\n"""

    assert old_audit_item in code, 'old_audit_item not found'
    code = code.replace(old_audit_item, '')

    # 6. Overview 4 KPI cards childAspectRatio
    old_ratio = "childAspectRatio: MediaQuery.of(context).size.width > 900 ? 1.85 : (MediaQuery.of(context).size.width > 600 ? 1.65 : 1.55),"
    new_ratio = "childAspectRatio: MediaQuery.of(context).size.width > 900 ? 1.85 : (MediaQuery.of(context).size.width > 600 ? 1.65 : 1.45),"
    assert old_ratio in code, 'old_ratio not found'
    code = code.replace(old_ratio, new_ratio)

    # 7. _buildMetricCard
    old_metric_card = """  Widget _buildMetricCard(BuildContext context, String label, String value, IconData icon, Color accent, String subtitle) {
    final colors = context.colors;
    final isDark = colors.isDark;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: colors.border.withValues(alpha: isDark ? 0.6 : 0.8)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: isDark ? 0.25 : 0.04),
            blurRadius: 10,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                child: Text(
                  label,
                  style: TextStyle(
                    color: colors.textSecondary,
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              Container(
                padding: const EdgeInsets.all(7),
                decoration: BoxDecoration(
                  color: accent.withValues(alpha: isDark ? 0.22 : 0.12),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Icon(icon, color: accent, size: 19),
              ),
            ],
          ),
          Text(
            value,
            style: TextStyle(
              color: colors.textPrimary,
              fontSize: 28,
              fontWeight: FontWeight.w800,
              letterSpacing: -0.6,
            ),
          ),
          Row(
            children: [
              Container(
                width: 6,
                height: 6,
                decoration: BoxDecoration(
                  color: accent,
                  shape: BoxShape.circle,
                ),
              ),
              const SizedBox(width: 6),
              Text(
                subtitle,
                style: TextStyle(
                  color: colors.textSecondary.withValues(alpha: 0.85),
                  fontSize: 11.5,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }"""

    new_metric_card = """  Widget _buildMetricCard(BuildContext context, String label, String value, IconData icon, Color accent, String subtitle) {
    final colors = context.colors;
    final isDark = colors.isDark;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: colors.border.withValues(alpha: isDark ? 0.6 : 0.8)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: isDark ? 0.25 : 0.04),
            blurRadius: 10,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              Expanded(
                child: Text(
                  label,
                  style: TextStyle(
                    color: colors.textSecondary,
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              const SizedBox(width: 6),
              Container(
                padding: const EdgeInsets.all(7),
                decoration: BoxDecoration(
                  color: accent.withValues(alpha: isDark ? 0.22 : 0.12),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Icon(icon, color: accent, size: 19),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            value,
            style: TextStyle(
              color: colors.textPrimary,
              fontSize: 28,
              fontWeight: FontWeight.w800,
              letterSpacing: -0.6,
              height: 1.1,
            ),
          ),
          const Spacer(),
          Row(
            children: [
              Container(
                width: 6,
                height: 6,
                decoration: BoxDecoration(
                  color: accent,
                  shape: BoxShape.circle,
                ),
              ),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  subtitle,
                  style: TextStyle(
                    color: colors.textSecondary.withValues(alpha: 0.85),
                    fontSize: 11.5,
                    fontWeight: FontWeight.w500,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }"""

    assert old_metric_card in code, 'old_metric_card not found'
    code = code.replace(old_metric_card, new_metric_card)

    # 8. Attendance Tab Present / Absent side-by-side single row (match GridView.count directly)
    old_att_grid = """          GridView.count(
            crossAxisCount: MediaQuery.of(context).size.width > 600 ? 3 : 1,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            crossAxisSpacing: 12,
            mainAxisSpacing: 12,
            childAspectRatio: MediaQuery.of(context).size.width > 600 ? 2.6 : 3.4,
            children: [
              _buildAttendanceMetric('Present Today', '${summary?.presentCount ?? 0}', const Color(0xFF16A34A), Icons.check_circle_outline, colors),
              _buildAttendanceMetric('Absent Today', '${summary?.absentCount ?? 0}', const Color(0xFFDC2626), Icons.cancel_outlined, colors),
              _buildAttendanceMetric(
                'Overall Rate',
                (summary != null && summary.totalMarkedRecords > 0)
                    ? '${summary.attendanceRate.toStringAsFixed(1)}%'
                    : (summary != null ? 'No Records' : '--'),
                colors.hero,
                Icons.analytics_outlined,
                colors,
              ),
            ],
          ),"""

    new_att_grid = """          LayoutBuilder(
            builder: (context, constraints) {
              if (constraints.maxWidth > 600) {
                return Row(
                  children: [
                    Expanded(child: _buildAttendanceMetric('Present Today', '${summary?.presentCount ?? 0}', const Color(0xFF16A34A), Icons.check_circle_outline, colors)),
                    const SizedBox(width: 12),
                    Expanded(child: _buildAttendanceMetric('Absent Today', '${summary?.absentCount ?? 0}', const Color(0xFFDC2626), Icons.cancel_outlined, colors)),
                    const SizedBox(width: 12),
                    Expanded(child: _buildAttendanceMetric(
                      'Overall Rate',
                      (summary != null && summary.totalMarkedRecords > 0)
                          ? '${summary.attendanceRate.toStringAsFixed(1)}%'
                          : (summary != null ? 'No Records' : '--'),
                      colors.hero,
                      Icons.analytics_outlined,
                      colors,
                    )),
                  ],
                );
              }
              return Column(
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: _buildAttendanceMetric('Present Today', '${summary?.presentCount ?? 0}', const Color(0xFF16A34A), Icons.check_circle_outline, colors),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: _buildAttendanceMetric('Absent Today', '${summary?.absentCount ?? 0}', const Color(0xFFDC2626), Icons.cancel_outlined, colors),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  _buildAttendanceMetric(
                    'Overall Rate',
                    (summary != null && summary.totalMarkedRecords > 0)
                        ? '${summary.attendanceRate.toStringAsFixed(1)}%'
                        : (summary != null ? 'No Records' : '--'),
                    colors.hero,
                    Icons.analytics_outlined,
                    colors,
                  ),
                ],
              );
            },
          ),"""

    assert old_att_grid in code, 'old_att_grid not found'
    code = code.replace(old_att_grid, new_att_grid)

    # 9. _buildAttendanceMetric padding & font
    old_att_metric = """  Widget _buildAttendanceMetric(String label, String value, Color accent, IconData icon, dynamic colors) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: colors.border),
      ),
      child: Row(
        children: [
          CircleAvatar(
            radius: 20,
            backgroundColor: accent.withValues(alpha: 0.12),
            child: Icon(icon, color: accent, size: 20),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Text(label, style: TextStyle(fontSize: 12, color: colors.textSecondary)),
                const SizedBox(height: 2),
                Text(value, style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold, color: colors.textPrimary)),
              ],
            ),
          ),
        ],
      ),
    );
  }"""

    new_att_metric = """  Widget _buildAttendanceMetric(String label, String value, Color accent, IconData icon, dynamic colors) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: colors.border),
      ),
      child: Row(
        children: [
          CircleAvatar(
            radius: 18,
            backgroundColor: accent.withValues(alpha: 0.12),
            child: Icon(icon, color: accent, size: 19),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Text(
                  label,
                  style: TextStyle(fontSize: 11.5, color: colors.textSecondary),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
                const SizedBox(height: 2),
                Text(
                  value,
                  style: TextStyle(fontSize: 19, fontWeight: FontWeight.bold, color: colors.textPrimary),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }"""

    assert old_att_metric in code, 'old_att_metric not found'
    code = code.replace(old_att_metric, new_att_metric)

    # 10. Reports buttons side-by-side single row
    old_report_wrap = """            Wrap(
              spacing: 10,
              runSpacing: 8,
              alignment: WrapAlignment.end,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                OutlinedButton.icon(
                  onPressed: onExcel,
                  icon: const Icon(Icons.table_chart, size: 16, color: Color(0xFF16A34A)),
                  label: const Text('Excel (.xlsx)'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: colors.textPrimary,
                    side: BorderSide(color: colors.border),
                    visualDensity: VisualDensity.compact,
                  ),
                ),
                ElevatedButton.icon(
                  onPressed: onPdf,
                  icon: const Icon(Icons.picture_as_pdf, size: 16),
                  label: const Text('Export PDF'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: colors.hero,
                    foregroundColor: colors.onHero,
                    visualDensity: VisualDensity.compact,
                  ),
                ),
              ],
            ),"""

    new_report_wrap = """            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: onExcel,
                    icon: const Icon(Icons.table_chart, size: 16, color: Color(0xFF16A34A)),
                    label: const FittedBox(
                      fit: BoxFit.scaleDown,
                      child: Text('Excel (.xlsx)'),
                    ),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: colors.textPrimary,
                      side: BorderSide(color: colors.border),
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 10),
                      visualDensity: VisualDensity.compact,
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: ElevatedButton.icon(
                    onPressed: onPdf,
                    icon: const Icon(Icons.picture_as_pdf, size: 16),
                    label: const FittedBox(
                      fit: BoxFit.scaleDown,
                      child: Text('Export PDF'),
                    ),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: colors.hero,
                      foregroundColor: colors.onHero,
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 10),
                      visualDensity: VisualDensity.compact,
                    ),
                  ),
                ),
              ],
            ),"""

    assert old_report_wrap in code, 'old_report_wrap not found'
    code = code.replace(old_report_wrap, new_report_wrap)

    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(code)

    print('Successfully applied all Principal dashboard UI fixes!')

if __name__ == '__main__':
    main()
