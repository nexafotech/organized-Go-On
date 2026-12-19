path = 'mobile/lib/hod/screens/hod_dashboard_screen.dart'
with open(path, 'r', encoding='utf-8') as f:
    code = f.read()

code_unix = code.replace('\r\n', '\n')

# 1. Replace Ongoing + Upcoming Classes + Metric Grid in _buildOverviewTab
old_classes_and_metrics = """        // Ongoing & Live Classes Section
        Container(
          margin: const EdgeInsets.only(bottom: AppSpacing.md),
          padding: const EdgeInsets.all(AppSpacing.md),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceElevated : Colors.white,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(
              color: data.ongoingClasses.isNotEmpty ? Colors.green.shade400 : (isDark ? colors.border : const Color(0xFFDCCFBF)),
              width: data.ongoingClasses.isNotEmpty ? 1.5 : 1.0,
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(6),
                        decoration: BoxDecoration(
                          color: data.ongoingClasses.isNotEmpty ? Colors.green.shade100 : Colors.grey.shade200,
                          shape: BoxShape.circle,
                        ),
                        child: Icon(
                          Icons.sensors_rounded,
                          color: data.ongoingClasses.isNotEmpty ? Colors.green.shade800 : Colors.grey.shade600,
                          size: 18,
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        'Ongoing Classes (Live)',
                        style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
                      ),
                    ],
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: data.ongoingClasses.isNotEmpty ? Colors.green : (isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1)),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Text(
                      data.ongoingClasses.isNotEmpty ? '${data.ongoingClasses.length} LIVE NOW' : 'NONE ACTIVE',
                      style: TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.bold,
                        color: data.ongoingClasses.isNotEmpty ? Colors.white : colors.textSecondary,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              if (data.ongoingClasses.isEmpty)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 6),
                  child: Row(
                    children: [
                      Icon(Icons.schedule_rounded, size: 16, color: colors.textSecondary),
                      const SizedBox(width: 6),
                      Text(
                        'No department classes currently in progress (Server IST: ${data.currentIstTime.isNotEmpty ? data.currentIstTime : "Active"}).',
                        style: TextStyle(fontSize: 13, color: colors.textSecondary),
                      ),
                    ],
                  ),
                )
              else
                ...data.ongoingClasses.map((item) => _buildLiveClassItem(item, colors, isDark)),
            ],
          ),
        ),

        // Upcoming Classes Today Section (Streamlined Compact Preview)
        Container(
          margin: const EdgeInsets.only(bottom: AppSpacing.md),
          padding: const EdgeInsets.all(AppSpacing.md),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceElevated : Colors.white,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: isDark ? colors.border : const Color(0xFFDCCFBF)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(6),
                        decoration: BoxDecoration(
                          color: Colors.blue.shade100,
                          shape: BoxShape.circle,
                        ),
                        child: Icon(Icons.schedule_rounded, color: Colors.blue.shade800, size: 18),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        'Upcoming Classes Today',
                        style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
                      ),
                    ],
                  ),
                  TextButton.icon(
                    style: TextButton.styleFrom(
                      visualDensity: VisualDensity.compact,
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    ),
                    onPressed: () {
                      setState(() {
                        _selectedTimetableDay = _getTodayWeekday();
                        _currentNavIndex = 2;
                      });
                    },
                    icon: const Icon(Icons.arrow_forward_rounded, size: 14),
                    label: const Text('View Timetable', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12)),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              if (data.upcomingClasses.isEmpty)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 6),
                  child: Row(
                    children: [
                      Icon(Icons.event_available_rounded, size: 16, color: colors.textSecondary),
                      const SizedBox(width: 6),
                      Text('No further classes scheduled for today.', style: TextStyle(fontSize: 13, color: colors.textSecondary)),
                    ],
                  ),
                )
              else ...[
                // Render the next upcoming class session(s)
                ...data.upcomingClasses.take(2).map((item) => _buildUpcomingClassItem(item, colors, isDark)),
                if (data.upcomingClasses.length > 2) ...[
                  const SizedBox(height: 6),
                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton(
                      style: OutlinedButton.styleFrom(
                        visualDensity: VisualDensity.compact,
                        padding: const EdgeInsets.symmetric(vertical: 8),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                      ),
                      onPressed: () {
                        setState(() {
                          _selectedTimetableDay = _getTodayWeekday();
                          _currentNavIndex = 2;
                        });
                      },
                      child: Text(
                        'View All ${data.upcomingClasses.length} Scheduled Classes →',
                        style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: colors.primary),
                      ),
                    ),
                  ),
                ],
              ],
            ],
          ),
        ),


        // Metric Grid (2x2 or 4x1)
        Row(
          children: [
            Expanded(child: _buildMetricCard(colors, isDark, Icons.school_rounded, '${m.totalStudents}', 'Students', Colors.blue)),
            const SizedBox(width: 12),
            Expanded(child: _buildMetricCard(colors, isDark, Icons.person_rounded, '${m.totalFaculty}', 'Faculty', Colors.teal)),
          ],
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            Expanded(child: _buildMetricCard(colors, isDark, Icons.class_rounded, '${m.totalClasses}', 'Classes', Colors.purple)),
            const SizedBox(width: 12),
            Expanded(child: _buildMetricCard(colors, isDark, Icons.warning_rounded, '${m.attendanceShortageAlerts}', 'Shortages (<75%)', Colors.red)),
          ],
        ),"""

new_classes_and_metrics = """        // Department Authoritative Summary Metrics (6 Authoritative Indicators)
        Container(
          margin: const EdgeInsets.only(bottom: AppSpacing.md),
          padding: const EdgeInsets.all(AppSpacing.md),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceElevated : Colors.white,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: isDark ? colors.border : const Color(0xFFDCCFBF)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(Icons.analytics_rounded, size: 20, color: colors.primary),
                  const SizedBox(width: 8),
                  Text(
                    'Department Summary',
                    style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
                  ),
                  const Spacer(),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13).withValues(alpha: 0.08),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      'AUTHORITATIVE',
                      style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: colors.primary),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: _buildMetricCard(colors, isDark, Icons.school_rounded, '${m.totalStudents}', 'Registered Students', Colors.blue),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: _buildMetricCard(colors, isDark, Icons.person_rounded, '${m.totalFaculty}', 'Registered Faculty', Colors.teal),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(
                    child: _buildMetricCard(colors, isDark, Icons.class_rounded, '${m.totalClasses}', 'Distinct Classes', Colors.purple),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: _buildMetricCard(colors, isDark, Icons.event_note_rounded, '${data.todayClasses.length}', "Today's Classes", Colors.indigo),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(
                    child: _buildMetricCard(
                      colors,
                      isDark,
                      Icons.pending_actions_rounded,
                      '${data.unmarkedClassesCount}',
                      'Pending Attendance',
                      data.unmarkedClassesCount > 0 ? Colors.orange : Colors.green,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: _buildMetricCard(
                      colors,
                      isDark,
                      Icons.fact_check_rounded,
                      '${att.attendancePercentage}%',
                      'Calculated Attendance',
                      att.attendancePercentage >= 75 ? Colors.green : Colors.red,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),

        // ─────────────────────────────────────────────────────────────────────
        // Section: Today's Classes (Chronological Order, Real IST Local Schedule)
        // ─────────────────────────────────────────────────────────────────────
        Container(
          margin: const EdgeInsets.only(bottom: AppSpacing.md),
          padding: const EdgeInsets.all(AppSpacing.md),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceElevated : Colors.white,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: isDark ? colors.border : const Color(0xFFDCCFBF)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(6),
                        decoration: BoxDecoration(
                          color: colors.primary.withValues(alpha: 0.12),
                          shape: BoxShape.circle,
                        ),
                        child: Icon(Icons.schedule_rounded, color: colors.primary, size: 18),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        "Today's Classes",
                        style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
                      ),
                    ],
                  ),
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13).withValues(alpha: 0.08),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Text(
                          data.todayClasses.isNotEmpty ? '${data.todayClasses.length} Scheduled' : 'No Classes',
                          style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: colors.primary),
                        ),
                      ),
                      const SizedBox(width: 4),
                      TextButton(
                        style: TextButton.styleFrom(visualDensity: VisualDensity.compact, padding: const EdgeInsets.symmetric(horizontal: 6)),
                        onPressed: () {
                          setState(() {
                            _isDepartmentTimetable = true;
                            _isMyTeachingTimetable = false;
                            _selectedTimetableDay = _getTodayWeekday();
                            _currentNavIndex = 2;
                          });
                        },
                        child: const Text('Timetable →', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                      ),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 4),
              Text(
                'Chronological timetable for ${att.weekday} (Local College IST)',
                style: TextStyle(fontSize: 12, color: colors.textSecondary),
              ),
              const SizedBox(height: 12),

              if (data.todayClasses.isEmpty)
                Container(
                  padding: const EdgeInsets.symmetric(vertical: 24, horizontal: 16),
                  alignment: Alignment.center,
                  child: Column(
                    children: [
                      Icon(Icons.event_available_rounded, size: 48, color: colors.textSecondary.withValues(alpha: 0.5)),
                      const SizedBox(height: 10),
                      Text(
                        'No Classes Scheduled Today',
                        style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: colors.textPrimary),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'There are no classes scheduled for this department on ${att.weekday}. Academic periods run Monday through Saturday.',
                        textAlign: TextAlign.center,
                        style: TextStyle(fontSize: 13, color: colors.textSecondary),
                      ),
                      const SizedBox(height: 14),
                      OutlinedButton.icon(
                        onPressed: () {
                          setState(() {
                            _isDepartmentTimetable = true;
                            _isMyTeachingTimetable = false;
                            _selectedTimetableDay = 'MONDAY';
                            _currentNavIndex = 2;
                          });
                        },
                        icon: const Icon(Icons.calendar_month_rounded, size: 16),
                        label: const Text('View Full Department Timetable'),
                      ),
                    ],
                  ),
                )
              else ...[
                // Find in-progress class index and first upcoming class index
                Builder(
                  builder: (context) {
                    final inProgressIndex = data.todayClasses.indexWhere((c) => c.status == 'IN_PROGRESS');
                    final nextUpcomingIndex = data.todayClasses.indexWhere((c) => c.status == 'UPCOMING' || c.status == 'SCHEDULED');

                    return Column(
                      children: List.generate(data.todayClasses.length, (idx) {
                        final item = data.todayClasses[idx];
                        final isLive = idx == inProgressIndex;
                        final isNext = idx == nextUpcomingIndex && !isLive;

                        Color borderCol = isDark ? colors.border : const Color(0xFFDCCFBF);
                        if (isLive) borderCol = Colors.green.shade500;
                        else if (isNext) borderCol = Colors.blue.shade500;
                        else if (item.isSubstituted) borderCol = Colors.orange.shade400;

                        return Container(
                          margin: const EdgeInsets.only(bottom: 10),
                          decoration: BoxDecoration(
                            color: isDark ? colors.surfaceMuted : const Color(0xFFFAF7F2),
                            borderRadius: BorderRadius.circular(12),
                            border: Border.all(color: borderCol, width: isLive || isNext ? 1.5 : 1.0),
                          ),
                          child: InkWell(
                            borderRadius: BorderRadius.circular(12),
                            onTap: () {
                              _showTimetableEntryDetailModal(
                                context,
                                periodName: item.periodName,
                                periodTime: '${item.startTime} - ${item.endTime}',
                                className: item.className,
                                subjectName: item.subjectName,
                                subjectCode: item.subjectCode ?? '—',
                                regularFaculty: item.scheduledFacultyName,
                                effectiveFaculty: item.effectiveFacultyName,
                                room: item.room ?? '—',
                                academicYear: item.academicYear ?? '—',
                                dayOfWeek: att.weekday,
                                isSubstituted: item.isSubstituted,
                                substitution: item.substituteFacultyName != null
                                    ? {
                                        'substitute_faculty_name': item.substituteFacultyName,
                                        'absent_faculty_name': item.scheduledFacultyName,
                                        'reason': 'Official Substitution',
                                      }
                                    : null,
                                hasConflict: item.hasConflict,
                                conflictDetail: item.conflictDetail,
                              );
                            },
                            child: Padding(
                              padding: const EdgeInsets.all(12),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Row(
                                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                    children: [
                                      Flexible(
                                        child: Row(
                                          mainAxisSize: MainAxisSize.min,
                                          children: [
                                            Container(
                                              padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2.5),
                                              decoration: BoxDecoration(
                                                color: isDark ? colors.surfaceElevated : const Color(0xFF2B1A13),
                                                borderRadius: BorderRadius.circular(6),
                                              ),
                                              child: Text(
                                                'P${item.periodNumber}',
                                                style: TextStyle(
                                                  fontSize: 11,
                                                  fontWeight: FontWeight.bold,
                                                  color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),
                                                ),
                                              ),
                                            ),
                                            const SizedBox(width: 6),
                                            Flexible(
                                              child: Text(
                                                '${item.periodName} (${item.startTime} - ${item.endTime})',
                                                style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12, color: colors.textPrimary),
                                                overflow: TextOverflow.ellipsis,
                                              ),
                                            ),
                                          ],
                                        ),
                                      ),
                                      const SizedBox(width: 6),
                                      // Status badge
                                      if (isLive)
                                        Container(
                                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                          decoration: BoxDecoration(
                                            color: Colors.green,
                                            borderRadius: BorderRadius.circular(10),
                                          ),
                                          child: const Row(
                                            mainAxisSize: MainAxisSize.min,
                                            children: [
                                              Icon(Icons.circle, size: 6, color: Colors.white),
                                              SizedBox(width: 4),
                                              Text('LIVE NOW', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: Colors.white)),
                                            ],
                                          ),
                                        )
                                      else if (isNext)
                                        Container(
                                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                          decoration: BoxDecoration(
                                            color: Colors.blue.shade600,
                                            borderRadius: BorderRadius.circular(10),
                                          ),
                                          child: const Text('NEXT CLASS', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: Colors.white)),
                                        )
                                      else if (item.status == 'COMPLETED')
                                        Container(
                                          padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                          decoration: BoxDecoration(
                                            color: isDark ? Colors.white12 : Colors.grey.shade300,
                                            borderRadius: BorderRadius.circular(6),
                                          ),
                                          child: Text(
                                            'Completed',
                                            style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: colors.textSecondary),
                                          ),
                                        )
                                      else
                                        Container(
                                          padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                          decoration: BoxDecoration(
                                            color: Colors.blue.withValues(alpha: 0.12),
                                            borderRadius: BorderRadius.circular(6),
                                          ),
                                          child: Text(
                                            'Upcoming',
                                            style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: Colors.blue.shade700),
                                          ),
                                        ),
                                    ],
                                  ),
                                  const SizedBox(height: 6),
                                  Text(
                                    item.className,
                                    style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: colors.primary),
                                  ),
                                  const SizedBox(height: 2),
                                  Text(
                                    item.subjectCode != null && item.subjectCode!.isNotEmpty && item.subjectCode != '—'
                                        ? '${item.subjectCode} • ${item.subjectName}'
                                        : item.subjectName,
                                    style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: colors.textPrimary),
                                  ),
                                  const SizedBox(height: 6),
                                  Row(
                                    children: [
                                      Icon(
                                        item.isSubstituted ? Icons.swap_horiz_rounded : Icons.person_rounded,
                                        size: 14,
                                        color: item.isSubstituted ? Colors.orange.shade800 : colors.textSecondary,
                                      ),
                                      const SizedBox(width: 4),
                                      Expanded(
                                        child: Text(
                                          item.isSubstituted
                                              ? 'Substitute: ${item.effectiveFacultyName}'
                                              : 'Faculty: ${item.effectiveFacultyName}',
                                          style: TextStyle(
                                            fontSize: 12,
                                            fontWeight: item.isSubstituted ? FontWeight.bold : FontWeight.normal,
                                            color: item.isSubstituted ? Colors.orange.shade900 : colors.textSecondary,
                                          ),
                                          overflow: TextOverflow.ellipsis,
                                        ),
                                      ),
                                      if (item.room != null && item.room!.isNotEmpty && item.room != '—')
                                        Container(
                                          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1.5),
                                          decoration: BoxDecoration(
                                            color: isDark ? colors.surfaceElevated : const Color(0xFFE8E0D5),
                                            borderRadius: BorderRadius.circular(4),
                                          ),
                                          child: Text(
                                            'Room ${item.room}',
                                            style: TextStyle(fontSize: 10, fontWeight: FontWeight.w600, color: colors.textSecondary),
                                          ),
                                        ),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          ),
                        );
                      }),
                    );
                  },
                ),
              ],
            ],
          ),
        ),"""

assert old_classes_and_metrics in code_unix, "old_classes_and_metrics not found"
code_unix = code_unix.replace(old_classes_and_metrics, new_classes_and_metrics)

with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(code_unix)

print("Updated Overview Tab in hod_dashboard_screen.dart")
