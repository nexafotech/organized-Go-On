import re
import os

print("=== STARTING COMPREHENSIVE PRINCIPAL & HOD REFACTORING ===")

# ==============================================================================
# 1. REFACTOR PRINCIPAL DASHBOARD SCREEN
# ==============================================================================
prin_path = 'mobile/lib/principal/screens/principal_dashboard_screen.dart'
with open(prin_path, 'r', encoding='utf-8') as f:
    prin_code = f.read()

# 1.1 Modernize TabBar in Principal AppBar
old_tab_bar_pattern = re.compile(
    r'bottom:\s*PreferredSize\(\s*preferredSize:\s*const Size\.fromHeight\(48\),\s*child:\s*Center\(\s*child:\s*ConstrainedBox\(\s*constraints:\s*const BoxConstraints\(maxWidth:\s*1100\),\s*child:\s*TabBar\([^;]+?\),\s*\),\s*\),\s*\),',
    re.DOTALL
)

new_tab_bar = """bottom: PreferredSize(
          preferredSize: const Size.fromHeight(46),
          child: Container(
            height: 46,
            decoration: BoxDecoration(
              color: colors.background,
              border: Border(bottom: BorderSide(color: colors.border.withValues(alpha: 0.5), width: 1)),
            ),
            child: TabBar(
              controller: _tabController,
              isScrollable: true,
              tabAlignment: TabAlignment.start,
              padding: const EdgeInsets.symmetric(horizontal: 10),
              labelPadding: const EdgeInsets.symmetric(horizontal: 12),
              indicatorColor: colors.primary,
              indicatorWeight: 3,
              labelColor: colors.primary,
              unselectedLabelColor: colors.textSecondary,
              labelStyle: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13),
              unselectedLabelStyle: const TextStyle(fontWeight: FontWeight.normal, fontSize: 13),
              tabs: [
                const Tab(child: Row(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.dashboard_outlined, size: 16), SizedBox(width: 6), Text('Overview')])),
                const Tab(child: Row(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.corporate_fare_outlined, size: 16), SizedBox(width: 6), Text('Departments')])),
                const Tab(child: Row(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.how_to_reg_outlined, size: 16), SizedBox(width: 6), Text('Attendance')])),
                const Tab(child: Row(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.picture_as_pdf_outlined, size: 16), SizedBox(width: 6), Text('Reports')])),
                const Tab(child: Row(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.campaign_outlined, size: 16), SizedBox(width: 6), Text('Announcements')])),
                Tab(
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Badge(
                        isLabelVisible: principalService.openTicketsCount > 0,
                        label: Text('${principalService.openTicketsCount}', style: const TextStyle(fontSize: 10)),
                        child: const Icon(Icons.headset_mic_outlined, size: 16),
                      ),
                      const SizedBox(width: 6),
                      const Text('Support'),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),"""

if old_tab_bar_pattern.search(prin_code):
    prin_code = old_tab_bar_pattern.sub(new_tab_bar, prin_code, count=1)
    print("[Principal] TabBar successfully modernized!")
else:
    print("[Principal] TabBar pattern not matched, attempting alternative replacement...")
    # Manual replacement around bottom: PreferredSize
    idx = prin_code.find("bottom: PreferredSize(")
    if idx != -1:
        end_idx = prin_code.find("body: principalService.isLoading", idx)
        if end_idx != -1:
            prin_code = prin_code[:idx] + new_tab_bar + "\n      " + prin_code[end_idx:]
            print("[Principal] TabBar manually replaced!")

# 1.2 Fix Attendance Tab KPI row (consolidate 3 stacked full-width cards into 1 compact row)
old_att_kpi = """          // ?? 3-CARD STAT KPI GRID (No Late Today) ??
          GridView.count(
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

new_att_kpi = """          // 3-KPI Attendance Summary Row (Unified Horizontal Row for Mobile)
          Row(
            children: [
              Expanded(
                child: _buildAttendanceMetric(
                  'Present Today',
                  '${summary?.presentCount ?? 0}',
                  const Color(0xFF16A34A),
                  Icons.check_circle_outline,
                  colors,
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: _buildAttendanceMetric(
                  'Absent Today',
                  '${summary?.absentCount ?? 0}',
                  const Color(0xFFDC2626),
                  Icons.cancel_outlined,
                  colors,
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: _buildAttendanceMetric(
                  'Overall Rate',
                  (summary != null && summary.totalMarkedRecords > 0)
                      ? '${summary.attendanceRate.toStringAsFixed(1)}%'
                      : (summary != null ? 'No Records' : '--'),
                  colors.hero,
                  Icons.analytics_outlined,
                  colors,
                ),
              ),
            ],
          ),"""

prin_code = prin_code.replace(old_att_kpi, new_att_kpi)

# 1.3 Compact _buildAttendanceMetric implementation
old_att_metric_def = """  Widget _buildAttendanceMetric(String label, String value, Color accent, IconData icon, dynamic colors) {
    return Card(
      color: colors.surface,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12), side: BorderSide(color: colors.border)),
      child: Padding(
        padding: const EdgeInsets.all(14.0),
        child: Row(
          children: [
            CircleAvatar(
              backgroundColor: accent.withValues(alpha: 0.12),
              child: Icon(icon, color: accent),
            ),
            const SizedBox(width: 14),
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Text(label, style: TextStyle(fontSize: 12, color: colors.textSecondary)),
                const SizedBox(height: 2),
                Text(value, style: TextStyle(fontWeight: FontWeight.bold, fontSize: 18, color: colors.textPrimary)),
              ],
            ),
          ],
        ),
      ),
    );
  }"""

new_att_metric_def = """  Widget _buildAttendanceMetric(String label, String value, Color accent, IconData icon, dynamic colors) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 10),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: colors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                child: Text(
                  label,
                  style: TextStyle(color: colors.textSecondary, fontSize: 11, fontWeight: FontWeight.w600),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              Icon(icon, color: accent, size: 16),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            value,
            style: TextStyle(
              color: colors.textPrimary,
              fontSize: 19,
              fontWeight: FontWeight.w800,
              letterSpacing: -0.5,
            ),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
          ),
        ],
      ),
    );
  }"""

prin_code = prin_code.replace(old_att_metric_def, new_att_metric_def)

# 1.4 Compact 2x2 Attendance Dropdowns
old_dropdown_cols = """                          if (isMobile) ...[
                            deptDropdown,
                            const SizedBox(height: 10),
                            yearDropdown,
                            const SizedBox(height: 10),
                            classDropdown,
                            const SizedBox(height: 10),
                            threshDropdown,
                          ] else ...["""

new_dropdown_cols = """                          if (isMobile) ...[
                            Row(
                              children: [
                                Expanded(child: deptDropdown),
                                const SizedBox(width: 8),
                                Expanded(child: yearDropdown),
                              ],
                            ),
                            const SizedBox(height: 8),
                            Row(
                              children: [
                                Expanded(child: classDropdown),
                                const SizedBox(width: 8),
                                Expanded(child: threshDropdown),
                              ],
                            ),
                          ] else ...["""

prin_code = prin_code.replace(old_dropdown_cols, new_dropdown_cols)

# 1.5 Fix Report Cards Export Button alignment in Principal
old_report_btn = """            Wrap(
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
                  ),
                ),
              ],
            ),"""

new_report_btn = """            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                OutlinedButton.icon(
                  onPressed: onExcel,
                  icon: const Icon(Icons.table_chart, size: 15, color: Color(0xFF16A34A)),
                  label: const Text('Excel (.xlsx)', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: colors.textPrimary,
                    side: BorderSide(color: colors.border),
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                ),
                const SizedBox(width: 10),
                ElevatedButton.icon(
                  onPressed: onPdf,
                  icon: const Icon(Icons.picture_as_pdf, size: 15),
                  label: const Text('Export PDF', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: colors.hero,
                    foregroundColor: colors.onHero,
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                ),
              ],
            ),"""

prin_code = prin_code.replace(old_report_btn, new_report_btn)

# 1.6 Fix Department summary subtitle separators
prin_code = re.sub(
    r"subtitle:\s*Text\('HOD:\s*\$\{d\.hodName\}\s*[\u2022\?]\s*\$\{d\.facultyCount\} Faculty\s*[\u2022\?]\s*\$\{d\.studentCount\} Students'",
    "subtitle: Text('HOD: ${d.hodName} • ${d.facultyCount} Faculty • ${d.studentCount} Students'",
    prin_code
)
prin_code = re.sub(
    r"subtitle:\s*Text\('HOD:\s*\$\{d\.hodName\}\s*[\u2022\?]\s*Overall Attendance:\s*\$\{d\.attendanceRate\}%'",
    "subtitle: Text('HOD: ${d.hodName} • Overall Attendance: ${d.attendanceRate}%'",
    prin_code
)

with open(prin_path, 'w', encoding='utf-8') as f:
    f.write(prin_code)
print("[Principal] principal_dashboard_screen.dart updated successfully!")


# ==============================================================================
# 2. REFACTOR HOD DASHBOARD SCREEN
# ==============================================================================
hod_path = 'mobile/lib/hod/screens/hod_dashboard_screen.dart'
with open(hod_path, 'r', encoding='utf-8') as f:
    hod_code = f.read()

# 2.1 Replace all hardcoded coffee colors
# 0xFF2B1A13 -> colors.surfaceElevated or colors.primary
# 0xFFF1EAE1 -> colors.surface or colors.surfaceMuted
# 0xFFDCCFBF -> colors.border
# 0xFF5D4037 -> colors.textSecondary
# 0xFF4A3428 -> colors.surfaceMuted
# 0xFFFFF8F0 -> colors.textPrimary or colors.onHero
# 0xFFD9C7B8 -> colors.textSecondary

hod_code = hod_code.replace("const Color(0xFF2B1A13)", "colors.primary")
hod_code = hod_code.replace("Color(0xFF2B1A13)", "colors.primary")
hod_code = hod_code.replace("const Color(0xFFF1EAE1)", "colors.surface")
hod_code = hod_code.replace("Color(0xFFF1EAE1)", "colors.surface")
hod_code = hod_code.replace("const Color(0xFFDCCFBF)", "colors.border")
hod_code = hod_code.replace("Color(0xFFDCCFBF)", "colors.border")
hod_code = hod_code.replace("const Color(0xFF5D4037)", "colors.textSecondary")
hod_code = hod_code.replace("const Color(0xFF4A3428)", "colors.surfaceMuted")
hod_code = hod_code.replace("const Color(0xFFFFF8F0)", "colors.onHero")
hod_code = hod_code.replace("const Color(0xFFD9C7B8)", "colors.textSecondary")

# 2.2 BottomNavigationBar wrapped in SafeArea with dynamic colors
old_nav_bar = """      bottomNavigationBar: NavigationBar(

        selectedIndex: _currentNavIndex,

        onDestinationSelected: (index) {

          setState(() {

            _currentNavIndex = index;

          });

          _refreshSelectedTab(index);

        },

        backgroundColor: isDark ? colors.surfaceElevated : colors.surface,

        indicatorColor: isDark ? colors.primary.withValues(alpha: 0.25) : colors.primary.withValues(alpha: 0.12),

        labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,"""

new_nav_bar = """      bottomNavigationBar: SafeArea(
        top: false,
        child: NavigationBar(
          selectedIndex: _currentNavIndex,
          onDestinationSelected: (index) {
            setState(() {
              _currentNavIndex = index;
            });
            _refreshSelectedTab(index);
          },
          height: 64,
          backgroundColor: isDark ? colors.surfaceElevated : colors.surface,
          indicatorColor: colors.primary.withValues(alpha: isDark ? 0.25 : 0.15),
          labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,"""

hod_code = hod_code.replace(old_nav_bar, new_nav_bar)

# 2.3 Refactor Welcome Header in HOD overview (lines ~1530-1650)
old_hod_welcome = """        // Welcome Header Card

        Container(

          padding: const EdgeInsets.all(18),

          decoration: BoxDecoration(

            color: isDark ? colors.surfaceElevated : colors.primary,"""

new_hod_welcome = """        // Welcome Header Card
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: colors.surface,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: colors.border),
            boxShadow: [
              BoxShadow(
                color: Colors.black.withValues(alpha: isDark ? 0.2 : 0.04),
                blurRadius: 10,
                offset: const Offset(0, 3),
              ),
            ],
          ),"""

hod_code = hod_code.replace(old_hod_welcome, new_hod_welcome)

# 2.4 Refactor "My Teaching" section when empty to be compact (height ~70dp instead of ~690dp)
old_my_teaching_empty = """          // Body: Empty State or Class Cards

          if (!hasAssignments)

            Padding(

              padding: const EdgeInsets.all(20.0),

              child: Center(

                child: Column(

                  children: [

                    Icon(

                      Icons.assignment_turned_in_outlined,

                      size: 44,

                      color: colors.textSecondary.withValues(alpha: 0.5),

                    ),

                    const SizedBox(height: 10),

                    Text(

                      'No Teaching Assignments',

                      style: TextStyle(

                        fontSize: 15,

                        fontWeight: FontWeight.bold,

                        color: colors.textPrimary,

                      ),

                    ),

                    const SizedBox(height: 6),

                    Text(

                      'You are not currently assigned to teach any classes or subjects in ${data.department}. Classes can be configured via Admin settings.',

                      textAlign: TextAlign.center,

                      style: TextStyle(

                        fontSize: 12,

                        color: colors.textSecondary,

                      ),

                    ),

                  ],

                ),

              ),

            ),"""

new_my_teaching_empty = """          // Body: Compact Notice or Class Cards
          if (!hasAssignments)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md, vertical: 12),
              child: Row(
                children: [
                  Icon(
                    Icons.info_outline_rounded,
                    size: 18,
                    color: colors.textSecondary,
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      'No classes assigned today in ${data.department}. Super Admin configures course teaching assignments.',
                      style: TextStyle(fontSize: 11, color: colors.textSecondary),
                    ),
                  ),
                ],
              ),
            ),"""

hod_code = hod_code.replace(old_my_teaching_empty, new_my_teaching_empty)

# 2.5 Refactor Student List Export buttons in HOD
old_student_exports = """                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton.icon(
                            onPressed: (_isExportingStudents || students.isEmpty)
                                ? null
                                : () => _downloadStudentsList('excel'),
                            icon: const Icon(Icons.table_chart, size: 14, color: Color(0xFF16A34A)),
                            label: const Text('Export Excel (.xlsx)', style: TextStyle(fontSize: 11)),
                            style: OutlinedButton.styleFrom(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                              side: BorderSide(color: isDark ? colors.borderStrong : const Color(0xFF16A34A)),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: ElevatedButton.icon(
                            onPressed: (_isExportingStudents || students.isEmpty)
                                ? null
                                : () => _downloadStudentsList('pdf'),
                            icon: const Icon(Icons.picture_as_pdf, size: 14),
                            label: const Text('Export PDF', style: TextStyle(fontSize: 11)),
                            style: ElevatedButton.styleFrom(
                              backgroundColor: isDark ? colors.surfaceMuted : colors.primary,
                              foregroundColor: isDark ? colors.textPrimary : colors.onHero,
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                          ),
                        ),
                      ],
                    ),"""

new_student_exports = """                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton.icon(
                            onPressed: (_isExportingStudents || students.isEmpty)
                                ? null
                                : () => _downloadStudentsList('excel'),
                            icon: const Icon(Icons.table_chart, size: 14, color: Color(0xFF16A34A)),
                            label: const Text('Export Excel (.xlsx)', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
                            style: OutlinedButton.styleFrom(
                              foregroundColor: colors.textPrimary,
                              side: BorderSide(color: isDark ? colors.borderStrong : const Color(0xFF16A34A)),
                              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 9),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: ElevatedButton.icon(
                            onPressed: (_isExportingStudents || students.isEmpty)
                                ? null
                                : () => _downloadStudentsList('pdf'),
                            icon: const Icon(Icons.picture_as_pdf, size: 14),
                            label: const Text('Export PDF', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
                            style: ElevatedButton.styleFrom(
                              backgroundColor: colors.hero,
                              foregroundColor: colors.onHero,
                              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 9),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                          ),
                        ),
                      ],
                    ),"""

hod_code = hod_code.replace(old_student_exports, new_student_exports)

# 2.6 Make Substitution Scope Chips scroll horizontally without overflow
old_sub_chips = """        Padding(

          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.sm),

          child: Row(

            children: [

              _buildScopeChip('all', 'All', colors),

              const SizedBox(width: 6),

              _buildScopeChip('today', 'Today', colors),

              const SizedBox(width: 6),

              _buildScopeChip('upcoming', 'Upcoming', colors),

              const SizedBox(width: 6),

              _buildScopeChip('past', 'Past', colors),

              const SizedBox(width: 6),

              _buildScopeChip('cancelled', 'Cancelled', colors),

            ],

          ),

        ),"""

new_sub_chips = """        Padding(
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.sm),
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [
                _buildScopeChip('all', 'All', colors),
                const SizedBox(width: 6),
                _buildScopeChip('today', 'Today', colors),
                const SizedBox(width: 6),
                _buildScopeChip('upcoming', 'Upcoming', colors),
                const SizedBox(width: 6),
                _buildScopeChip('past', 'Past', colors),
                const SizedBox(width: 6),
                _buildScopeChip('cancelled', 'Cancelled', colors),
              ],
            ),
          ),
        ),"""

hod_code = hod_code.replace(old_sub_chips, new_sub_chips)

with open(hod_path, 'w', encoding='utf-8') as f:
    f.write(hod_code)
print("[HOD] hod_dashboard_screen.dart updated successfully!")


# ==============================================================================
# 3. REFACTOR HOD SUBSTITUTION SHEET
# ==============================================================================
sub_sheet_path = 'mobile/lib/hod/screens/hod_substitution_sheet.dart'
with open(sub_sheet_path, 'r', encoding='utf-8') as f:
    sub_code = f.read()

sub_code = sub_code.replace("const Color(0xFF2B1A13)", "colors.hero")
sub_code = sub_code.replace("const Color(0xFFF1EAE1)", "colors.surfaceElevated")
sub_code = sub_code.replace("const Color(0xFFFFF8F0)", "colors.onHero")

with open(sub_sheet_path, 'w', encoding='utf-8') as f:
    f.write(sub_code)
print("[Substitution Sheet] hod_substitution_sheet.dart updated successfully!")

print("=== ALL REFACTORINGS APPLIED ===")
