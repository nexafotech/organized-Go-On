with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Imports
target_import = "import '../../core/utils/file_saver.dart';"
replacement_import = """import '../../core/utils/file_saver.dart';
import '../../faculty/screens/faculty_attendance_entry_screen.dart';
import '../../utils/timezone_utils.dart';"""

assert target_import in text
text = text.replace(target_import, replacement_import)

# 2. State variable
target_state = "  String _substitutionFilterScope = 'all';"
replacement_state = """  String _substitutionFilterScope = 'all';
  bool _isMyTeachingTimetable = false;"""

assert target_state in text
text = text.replace(target_state, replacement_state)

# 3. Add _buildMyTeachingSection into _buildOverviewTab after Welcome Card
target_overview_anchor = """        ),
        const SizedBox(height: AppSpacing.md),

        // Unmarked Classes Warning Alert (if any)"""

replacement_overview_anchor = """        ),
        const SizedBox(height: AppSpacing.md),

        // My Teaching / My Classes Section
        _buildMyTeachingSection(data, colors, isDark),
        const SizedBox(height: AppSpacing.md),

        // Unmarked Classes Warning Alert (if any)"""

assert target_overview_anchor in text
text = text.replace(target_overview_anchor, replacement_overview_anchor)

# 4. Add _buildMyTeachingSection implementation
my_teaching_widget_code = '''
  // ───────────────────────────────────────────────────────────────────────────
  // MY TEACHING SECTION (HOD Personal Teaching Duty)
  // ───────────────────────────────────────────────────────────────────────────
  Widget _buildMyTeachingSection(HodDashboardData data, AppColors colors, bool isDark) {
    final teaching = data.myTeaching;
    final hasAssignments = teaching != null && teaching.hasAssignments;
    final todayClasses = teaching?.todayClasses ?? [];
    final currentClass = teaching?.currentClass;
    final upcomingClass = teaching?.upcomingClass;

    return Container(
      decoration: BoxDecoration(
        color: isDark ? colors.surfaceElevated : Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: currentClass != null ? Colors.green.shade400 : (isDark ? colors.border : const Color(0xFFDCCFBF)),
          width: currentClass != null ? 1.5 : 1.0,
        ),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.04),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Section Header
          Padding(
            padding: const EdgeInsets.all(AppSpacing.md),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13).withValues(alpha: 0.08),
                        shape: BoxShape.circle,
                      ),
                      child: Icon(
                        Icons.school_rounded,
                        color: isDark ? colors.textPrimary : const Color(0xFF2B1A13),
                        size: 20,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Text(
                              'My Teaching',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w800,
                                color: colors.textPrimary,
                              ),
                            ),
                            const SizedBox(width: 8),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                              decoration: BoxDecoration(
                                color: todayClasses.isNotEmpty ? Colors.blue.shade100 : (isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1)),
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Text(
                                todayClasses.isNotEmpty ? '${todayClasses.length} TODAY' : 'NO CLASSES TODAY',
                                style: TextStyle(
                                  fontSize: 10,
                                  fontWeight: FontWeight.bold,
                                  color: todayClasses.isNotEmpty ? Colors.blue.shade900 : colors.textSecondary,
                                ),
                              ),
                            ),
                          ],
                        ),
                        Text(
                          hasAssignments
                              ? '${teaching.allAssignments.length} assigned subject(s) in ${data.department}'
                              : 'Personal teaching assignments & attendance',
                          style: TextStyle(fontSize: 11, color: colors.textSecondary),
                        ),
                      ],
                    ),
                  ],
                ),
                TextButton.icon(
                  onPressed: () {
                    setState(() {
                      _isMyTeachingTimetable = true;
                      _currentNavIndex = 2; // Timetable tab
                    });
                  },
                  icon: const Icon(Icons.calendar_month_rounded, size: 15),
                  label: const Text('Timetable', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                  style: TextButton.styleFrom(
                    foregroundColor: const Color(0xFF2B1A13),
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                  ),
                ),
              ],
            ),
          ),
          const Divider(height: 1),

          // Body: Empty State or Class Cards
          if (!hasAssignments)
            Padding(
              padding: const EdgeInsets.all(20.0),
              child: Center(
                child: Column(
                  children: [
                    Icon(Icons.menu_book_rounded, size: 40, color: colors.textSecondary.withValues(alpha: 0.6)),
                    const SizedBox(height: 8),
                    Text(
                      'No Teaching Assignments',
                      style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: colors.textPrimary),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'You are not currently assigned to teach any classes or subjects in ${data.department}. Classes can be configured via Admin settings.',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 12, color: colors.textSecondary),
                    ),
                  ],
                ),
              ),
            )
          else if (todayClasses.isEmpty)
            Padding(
              padding: const EdgeInsets.all(16.0),
              child: Center(
                child: Column(
                  children: [
                    Icon(Icons.event_available_rounded, size: 36, color: colors.textSecondary.withValues(alpha: 0.6)),
                    const SizedBox(height: 8),
                    Text(
                      'No Classes Scheduled Today (${data.todayAttendance.weekday})',
                      style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: colors.textPrimary),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'You have ${teaching.allAssignments.length} teaching assignment(s), but none on today\\'s timetable.',
                      style: TextStyle(fontSize: 12, color: colors.textSecondary),
                    ),
                    const SizedBox(height: 10),
                    OutlinedButton.icon(
                      onPressed: () {
                        setState(() {
                          _isMyTeachingTimetable = true;
                          _currentNavIndex = 2;
                        });
                      },
                      icon: const Icon(Icons.view_week_rounded, size: 14),
                      label: const Text('View Full Week Schedule', style: TextStyle(fontSize: 12)),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: const Color(0xFF2B1A13),
                      ),
                    ),
                  ],
                ),
              ),
            )
          else ...[
            // 1. Current Ongoing Class Live Card (if any)
            if (currentClass != null) ...[
              Container(
                margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: isDark ? Colors.green.shade900.withValues(alpha: 0.25) : const Color(0xFFE8F5E9),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: Colors.green.shade400, width: 1.2),
                ),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        color: Colors.green.shade100,
                        shape: BoxShape.circle,
                      ),
                      child: const Icon(Icons.sensors_rounded, color: Colors.green, size: 20),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                decoration: BoxDecoration(
                                  color: Colors.green.shade700,
                                  borderRadius: BorderRadius.circular(4),
                                ),
                                child: const Text(
                                  'CURRENT CLASS IN PROGRESS',
                                  style: TextStyle(fontSize: 9, fontWeight: FontWeight.bold, color: Colors.white),
                                ),
                              ),
                              const SizedBox(width: 6),
                              Text(
                                '${currentClass.periodName} (${TimezoneUtils.format24hTo12h(currentClass.startTime)} - ${TimezoneUtils.format24hTo12h(currentClass.endTime)})',
                                style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: colors.textSecondary),
                              ),
                            ],
                          ),
                          const SizedBox(height: 4),
                          Text(
                            '${currentClass.subjectName} (${currentClass.subjectCode})',
                            style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: colors.textPrimary),
                          ),
                          Text(
                            currentClass.className,
                            style: TextStyle(fontSize: 12, color: colors.textSecondary),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 8),
                    ElevatedButton.icon(
                      onPressed: currentClass.canMarkAttendance
                          ? () => _openAttendanceEntry(currentClass, data.todayAttendance.date)
                          : null,
                      icon: const Icon(Icons.fact_check_rounded, size: 14),
                      label: Text(
                        currentClass.status == 'COMPLETED' ? 'View/Edit' : 'Mark Attendance',
                        style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold),
                      ),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: const Color(0xFF2B1A13),
                        foregroundColor: const Color(0xFFFFF8F0),
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                      ),
                    ),
                  ],
                ),
              ),
            ],

            // 2. Next Upcoming Class Preview (if upcoming exists and not ongoing)
            if (upcomingClass != null && currentClass == null) ...[
              Container(
                margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: isDark ? Colors.blue.shade900.withValues(alpha: 0.2) : const Color(0xFFE3F2FD),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: Colors.blue.shade300, width: 1.0),
                ),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        color: Colors.blue.shade100,
                        shape: BoxShape.circle,
                      ),
                      child: Icon(Icons.schedule_rounded, color: Colors.blue.shade800, size: 18),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                decoration: BoxDecoration(
                                  color: Colors.blue.shade700,
                                  borderRadius: BorderRadius.circular(4),
                                ),
                                child: const Text(
                                  'NEXT UPCOMING CLASS',
                                  style: TextStyle(fontSize: 9, fontWeight: FontWeight.bold, color: Colors.white),
                                ),
                              ),
                              const SizedBox(width: 6),
                              Text(
                                '${upcomingClass.periodName} (${TimezoneUtils.format24hTo12h(upcomingClass.startTime)})',
                                style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: colors.textSecondary),
                              ),
                            ],
                          ),
                          const SizedBox(height: 3),
                          Text(
                            '${upcomingClass.subjectName} (${upcomingClass.subjectCode}) — ${upcomingClass.className}',
                            style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: colors.textPrimary),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ],

            // 3. Today's Period Cards List
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Padding(
                    padding: const EdgeInsets.only(bottom: 6, top: 4),
                    child: Text(
                      'TODAY\\'S SCHEDULE (${data.todayAttendance.weekday})',
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.bold,
                        letterSpacing: 0.8,
                        color: colors.textSecondary,
                      ),
                    ),
                  ),
                  ...todayClasses.map((tc) => _buildTeachingClassCard(tc, data.todayAttendance.date, colors, isDark)),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildTeachingClassCard(
    HodTeachingClassItem tc,
    String dateStr,
    AppColors colors,
    bool isDark,
  ) {
    Color statusColor;
    String statusLabel;
    IconData statusIcon;

    if (tc.isSubstitutedOut) {
      statusColor = Colors.orange;
      statusLabel = 'Substituted: ${tc.substituteFacultyName ?? "Assigned"}';
      statusIcon = Icons.swap_horiz_rounded;
    } else if (tc.status == 'COMPLETED') {
      statusColor = Colors.green;
      statusLabel = 'Completed';
      statusIcon = Icons.check_circle_rounded;
    } else if (tc.status == 'IN_PROGRESS') {
      statusColor = Colors.amber.shade800;
      statusLabel = 'In Progress';
      statusIcon = Icons.timelapse_rounded;
    } else {
      statusColor = Colors.grey.shade600;
      statusLabel = 'Scheduled';
      statusIcon = Icons.schedule_rounded;
    }

    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: isDark ? colors.surfaceMuted : const Color(0xFFFAF7F3),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: isDark ? colors.border : const Color(0xFFE5DDD2)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          // Period & Time Badge
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
            decoration: BoxDecoration(
              color: isDark ? colors.surfaceElevated : const Color(0xFF2B1A13).withValues(alpha: 0.08),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Column(
              children: [
                Text(
                  tc.periodName,
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                    color: isDark ? colors.textPrimary : const Color(0xFF2B1A13),
                  ),
                ),
                Text(
                  TimezoneUtils.format24hTo12h(tc.startTime),
                  style: TextStyle(fontSize: 10, color: colors.textSecondary),
                ),
              ],
            ),
          ),
          const SizedBox(width: 12),

          // Subject & Class Details
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Flexible(
                      child: Text(
                        tc.subjectName,
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.bold,
                          color: colors.textPrimary,
                        ),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                    const SizedBox(width: 6),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),
                      decoration: BoxDecoration(
                        color: const Color(0xFF2B1A13).withValues(alpha: 0.1),
                        borderRadius: BorderRadius.circular(4),
                      ),
                      child: Text(
                        tc.subjectCode,
                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: colors.textPrimary),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  tc.className,
                  style: TextStyle(fontSize: 12, color: colors.textSecondary),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
                const SizedBox(height: 4),
                Row(
                  children: [
                    Icon(statusIcon, size: 13, color: statusColor),
                    const SizedBox(width: 4),
                    Text(
                      statusLabel,
                      style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: statusColor),
                    ),
                    if (tc.isSubstituteDuty) ...[
                      const SizedBox(width: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 1),
                        decoration: BoxDecoration(
                          color: Colors.purple.shade100,
                          borderRadius: BorderRadius.circular(3),
                        ),
                        child: Text(
                          'Covering for ${tc.originalFacultyName ?? "Faculty"}',
                          style: TextStyle(fontSize: 9, fontWeight: FontWeight.bold, color: Colors.purple.shade900),
                        ),
                      ),
                    ],
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(width: 8),

          // Action Button
          if (tc.canMarkAttendance)
            ElevatedButton.icon(
              onPressed: () => _openAttendanceEntry(tc, dateStr),
              icon: Icon(
                tc.status == 'COMPLETED' ? Icons.remove_red_eye_outlined : Icons.fact_check_rounded,
                size: 13,
              ),
              label: Text(
                tc.status == 'COMPLETED' ? 'View/Edit' : 'Mark',
                style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold),
              ),
              style: ElevatedButton.styleFrom(
                backgroundColor: tc.status == 'COMPLETED'
                    ? (isDark ? colors.surfaceElevated : Colors.white)
                    : const Color(0xFF2B1A13),
                foregroundColor: tc.status == 'COMPLETED'
                    ? colors.textPrimary
                    : const Color(0xFFFFF8F0),
                side: tc.status == 'COMPLETED' ? BorderSide(color: colors.border) : null,
                elevation: 0,
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
              ),
            )
          else
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              decoration: BoxDecoration(
                color: Colors.orange.shade50,
                borderRadius: BorderRadius.circular(6),
                border: Border.all(color: Colors.orange.shade300),
              ),
              child: Text(
                'Substituted Out',
                style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: Colors.orange.shade800),
              ),
            ),
        ],
      ),
    );
  }

  Future<void> _openAttendanceEntry(HodTeachingClassItem tc, String dateStr) async {
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => FacultyAttendanceEntryScreen(
          timetableEntryId: tc.timetableEntryId,
          date: dateStr,
          dayOfWeek: tc.dayOfWeek,
          periodName: tc.periodName,
          periodTime: '${TimezoneUtils.format24hTo12h(tc.startTime)} - ${TimezoneUtils.format24hTo12h(tc.endTime)}',
          subjectCode: tc.subjectCode,
          subjectName: tc.subjectName,
          className: tc.className,
        ),
      ),
    );
    if (mounted) {
      await _refreshData();
    }
  }
'''

# Insert my_teaching_widget_code above _buildStudentsTab
target_students_anchor = "  // TAB 1: STUDENTS"
if target_students_anchor not in text:
    target_students_anchor = "  // TAB 1:"

assert target_students_anchor in text
text = text.replace(target_students_anchor, my_teaching_widget_code.strip() + "\n\n" + target_students_anchor)

with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'w', encoding='utf-8') as f:
    f.write(text)

print('hod_dashboard_screen.dart updated with My Teaching UI!')
