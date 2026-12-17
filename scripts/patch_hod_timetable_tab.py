with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    lines = f.readlines()

start_idx = -1
end_idx = -1
for i, l in enumerate(lines):
    if 'Widget _buildTimetableTab' in l:
        start_idx = i
    if 'Widget _buildSubstitutionsTab' in l:
        end_idx = i

assert start_idx != -1 and end_idx != -1
print(f"Replacing _buildTimetableTab between line {start_idx+1} and {end_idx+1}")

# We will wrap the department view in an if (!_isMyTeachingTimetable) or render _buildMyTeachingTimetableView
new_method = """  Widget _buildTimetableTab(AppColors colors, bool isDark, HodService hodService) {
    final classes = hodService.classes;
    final myTeaching = hodService.dashboardData?.myTeaching;
    final currentClassId = _selectedTimetableClassId ?? (classes.isNotEmpty ? classes.first.id : null);
    final selectedClassObj = classes.firstWhere(
      (c) => c.id == currentClassId,
      orElse: () => HodClassItem(id: 0, name: 'All Classes', advisorName: '', studentCount: 0),
    );

    return Column(
      children: [
        // Mode Selector: My Teaching vs Department Classes
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
            border: Border(bottom: BorderSide(color: isDark ? colors.border : const Color(0xFFDCCFBF))),
          ),
          child: Row(
            children: [
              ChoiceChip(
                avatar: Icon(
                  Icons.person_pin_rounded,
                  size: 16,
                  color: _isMyTeachingTimetable ? const Color(0xFFFFF8F0) : colors.textSecondary,
                ),
                label: Text('My Classes (${myTeaching?.allAssignments.length ?? 0})'),
                selected: _isMyTeachingTimetable,
                selectedColor: const Color(0xFF2B1A13),
                labelStyle: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.bold,
                  color: _isMyTeachingTimetable ? const Color(0xFFFFF8F0) : colors.textPrimary,
                ),
                onSelected: (val) {
                  if (val) setState(() => _isMyTeachingTimetable = true);
                },
              ),
              const SizedBox(width: 8),
              ChoiceChip(
                avatar: Icon(
                  Icons.domain_rounded,
                  size: 16,
                  color: !_isMyTeachingTimetable ? const Color(0xFFFFF8F0) : colors.textSecondary,
                ),
                label: Text('All Department (${classes.length})'),
                selected: !_isMyTeachingTimetable,
                selectedColor: const Color(0xFF2B1A13),
                labelStyle: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.bold,
                  color: !_isMyTeachingTimetable ? const Color(0xFFFFF8F0) : colors.textPrimary,
                ),
                onSelected: (val) {
                  if (val) setState(() => _isMyTeachingTimetable = false);
                },
              ),
            ],
          ),
        ),

        if (_isMyTeachingTimetable)
          Expanded(child: _buildMyTeachingTimetableView(colors, isDark, hodService))
        else ...[
"""

# Extract the existing lines from 1726 to 2010 (the Column children)
dept_children = lines[start_idx+10 : end_idx-4] # starting from Container(// 1. Prominent Class Selector) up to ListView.builder closing

closing_block = """        ],
      ],
    );
  }

  Widget _buildMyTeachingTimetableView(AppColors colors, bool isDark, HodService hodService) {
    final teaching = hodService.dashboardData?.myTeaching;
    final weekly = teaching?.weeklyTimetable ?? [];
    final selectedDaySlots = weekly.where((s) {
      final dayStr = (s['day_of_week'] as String? ?? '').toUpperCase();
      return dayStr == _selectedTimetableDay.toUpperCase();
    }).toList();

    return Column(
      children: [
        // Day Selector Bar
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceMuted : Colors.white,
            border: Border(bottom: BorderSide(color: isDark ? colors.border : const Color(0xFFDCCFBF))),
          ),
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: _weekdays.map((day) {
                final isSelected = day == _selectedTimetableDay;
                final isToday = day == _getTodayWeekday();
                final countForDay = weekly.where((s) => (s['day_of_week'] as String? ?? '').toUpperCase() == day).length;
                return Padding(
                  padding: const EdgeInsets.only(right: 8),
                  child: ChoiceChip(
                    avatar: isToday
                        ? const Icon(Icons.circle, size: 8, color: Colors.green)
                        : null,
                    label: Text('$day ($countForDay)'),
                    selected: isSelected,
                    selectedColor: const Color(0xFF2B1A13),
                    labelStyle: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.bold,
                      color: isSelected ? const Color(0xFFFFF8F0) : colors.textPrimary,
                    ),
                    onSelected: (val) {
                      if (val) setState(() => _selectedTimetableDay = day);
                    },
                  ),
                );
              }).toList(),
            ),
          ),
        ),

        // Classes for selected day
        Expanded(
          child: selectedDaySlots.isEmpty
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24.0),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.event_available_rounded, size: 48, color: colors.textSecondary.withValues(alpha: 0.6)),
                        const SizedBox(height: 12),
                        Text(
                          'No teaching classes scheduled for ${_selectedTimetableDay.toUpperCase()}.',
                          textAlign: TextAlign.center,
                          style: TextStyle(fontSize: 14, color: colors.textSecondary),
                        ),
                      ],
                    ),
                  ),
                )
              : ListView.builder(
                  padding: const EdgeInsets.all(12),
                  itemCount: selectedDaySlots.length,
                  itemBuilder: (context, index) {
                    final item = selectedDaySlots[index];
                    final pName = item['period_name'] as String? ?? 'Period ${item['period_number']}';
                    final sTime = item['start_time'] as String? ?? '';
                    final eTime = item['end_time'] as String? ?? '';
                    final subName = item['subject_name'] as String? ?? '';
                    final subCode = item['subject_code'] as String? ?? '';
                    final clsName = item['class_name'] as String? ?? '';
                    final isToday = _selectedTimetableDay.toUpperCase() == _getTodayWeekday();
                    final teId = item['id'] as int? ?? 0;

                    return Container(
                      margin: const EdgeInsets.only(bottom: 10),
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(
                        color: isDark ? colors.surfaceElevated : Colors.white,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: isDark ? colors.border : const Color(0xFFE5DDD2)),
                        boxShadow: [
                          BoxShadow(
                            color: Colors.black.withValues(alpha: 0.03),
                            blurRadius: 6,
                            offset: const Offset(0, 2),
                          ),
                        ],
                      ),
                      child: Row(
                        children: [
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                            decoration: BoxDecoration(
                              color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13).withValues(alpha: 0.08),
                              borderRadius: BorderRadius.circular(10),
                            ),
                            child: Column(
                              children: [
                                Text(
                                  pName,
                                  style: TextStyle(
                                    fontSize: 12,
                                    fontWeight: FontWeight.bold,
                                    color: isDark ? colors.textPrimary : const Color(0xFF2B1A13),
                                  ),
                                ),
                                Text(
                                  '${TimezoneUtils.format24hTo12h(sTime)} - ${TimezoneUtils.format24hTo12h(eTime)}',
                                  style: TextStyle(fontSize: 10, color: colors.textSecondary),
                                ),
                              ],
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
                                        subName,
                                        style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: colors.textPrimary),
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
                                        subCode,
                                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: colors.textPrimary),
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 3),
                                Text(
                                  clsName,
                                  style: TextStyle(fontSize: 12, color: colors.textSecondary),
                                ),
                                if (item['is_substituted_out'] == true) ...[
                                  const SizedBox(height: 4),
                                  Text(
                                    'Substituted: ${item['substitute_faculty_name'] ?? "Assigned"}',
                                    style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.orange),
                                  ),
                                ],
                              ],
                            ),
                          ),
                          if (isToday && item['is_substituted_out'] != true) ...[
                            ElevatedButton.icon(
                              onPressed: () async {
                                final todayDateStr = hodService.dashboardData?.todayAttendance.date ?? '';
                                await Navigator.of(context).push(
                                  MaterialPageRoute(
                                    builder: (_) => FacultyAttendanceEntryScreen(
                                      timetableEntryId: teId,
                                      date: todayDateStr,
                                      dayOfWeek: _selectedTimetableDay,
                                      periodName: pName,
                                      periodTime: '${TimezoneUtils.format24hTo12h(sTime)} - ${TimezoneUtils.format24hTo12h(eTime)}',
                                      subjectCode: subCode,
                                      subjectName: subName,
                                      className: clsName,
                                    ),
                                  ),
                                );
                                if (mounted) {
                                  _refreshData();
                                }
                              },
                              icon: const Icon(Icons.fact_check_rounded, size: 13),
                              label: const Text('Mark', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
                              style: ElevatedButton.styleFrom(
                                backgroundColor: const Color(0xFF2B1A13),
                                foregroundColor: const Color(0xFFFFF8F0),
                                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                              ),
                            ),
                          ],
                        ],
                      ),
                    );
                  },
                ),
        ),
      ],
    );
  }
"""

all_new_lines = [new_method] + dept_children + [closing_block]
# Replace lines from start_idx to end_idx-2
updated_lines = lines[:start_idx] + all_new_lines + lines[end_idx-2:]

with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'w', encoding='utf-8') as f:
    f.writelines(updated_lines)

print("Successfully replaced _buildTimetableTab!")
