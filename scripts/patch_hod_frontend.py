import os
import re

def patch_dashboard():
    path = "mobile/lib/hod/screens/hod_dashboard_screen.dart"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add model import if missing
    if "import '../../models/hod_models.dart';" not in content:
        content = "import '../../models/hod_models.dart';\n" + content
        print("Added models import to hod_dashboard_screen.dart")

    # 2. Add _selectedTimetableClassId to state
    state_marker = "String _selectedTimetableDay = 'MONDAY';"
    new_state_vars = "String _selectedTimetableDay = 'MONDAY';\n  int? _selectedTimetableClassId;"
    if state_marker in content and "_selectedTimetableClassId" not in content:
        content = content.replace(state_marker, new_state_vars, 1)
        print("Added _selectedTimetableClassId to state")

    # 3. Update initState to initialize _selectedTimetableClassId
    init_marker = "hodService.fetchClasses();"
    new_init = """hodService.fetchClasses().then((classes) {
        if (classes.isNotEmpty && mounted && _selectedTimetableClassId == null) {
          setState(() => _selectedTimetableClassId = classes.first.id);
        }
      });"""
    if init_marker in content:
        content = content.replace(init_marker, new_init, 1)
        print("Updated fetchClasses in initState")

    # 4. Patch _buildTimetableTab
    tt_tab_start = content.find("Widget _buildTimetableTab(AppColors colors, bool isDark, HodService hodService) {")
    tt_tab_end = content.find("Widget _buildSubstitutionsTab(AppColors colors, bool isDark, HodService hodService) {")
    assert tt_tab_start != -1, "_buildTimetableTab not found"
    assert tt_tab_end != -1, "_buildSubstitutionsTab not found"

    new_tt_tab = """Widget _buildTimetableTab(AppColors colors, bool isDark, HodService hodService) {
    final classes = hodService.classes;
    final currentClassId = _selectedTimetableClassId ?? (classes.isNotEmpty ? classes.first.id : null);
    final selectedClassObj = classes.firstWhere(
      (c) => c.id == currentClassId,
      orElse: () => HodClassItem(id: 0, name: 'All Classes', semester: '', department: ''),
    );

    return Column(
      children: [
        // 1. Prominent Class Selector (Separate views for each authorized class)
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
            border: Border(bottom: BorderSide(color: isDark ? colors.border : const Color(0xFFDCCFBF))),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(Icons.class_rounded, size: 16, color: colors.primary),
                  const SizedBox(width: 6),
                  Text(
                    'SELECT CLASS VIEW',
                    style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, letterSpacing: 0.8, color: colors.primary),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: Row(
                  children: classes.map((c) {
                    final isClassSelected = c.id == currentClassId;
                    return Padding(
                      padding: const EdgeInsets.only(right: 8),
                      child: ChoiceChip(
                        avatar: Icon(
                          Icons.school_rounded,
                          size: 16,
                          color: isClassSelected ? const Color(0xFFFFF8F0) : colors.textSecondary,
                        ),
                        label: Text(c.name),
                        selected: isClassSelected,
                        selectedColor: const Color(0xFF2B1A13),
                        labelStyle: TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.bold,
                          color: isClassSelected ? const Color(0xFFFFF8F0) : colors.textPrimary,
                        ),
                        onSelected: (val) {
                          if (val) {
                            setState(() => _selectedTimetableClassId = c.id);
                          }
                        },
                      ),
                    );
                  }).toList(),
                ),
              ),
            ],
          ),
        ),

        // 2. Active Class Banner
        Container(
          margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceMuted : Colors.white,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(color: isDark ? colors.border : const Color(0xFFE8E0D5)),
          ),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                child: Row(
                  children: [
                    Icon(Icons.menu_book_rounded, size: 18, color: colors.primary),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        selectedClassObj.name.isNotEmpty ? selectedClassObj.name : 'Authorized Class Schedule',
                        style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                  ],
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: const Color(0xFF2B1A13),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  _selectedTimetableDay,
                  style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFFFFF8F0)),
                ),
              ),
            ],
          ),
        ),

        // 3. Weekday selector
        Container(
          height: 46,
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
          child: ListView.builder(
            scrollDirection: Axis.horizontal,
            itemCount: _weekdays.length,
            itemBuilder: (context, i) {
              final day = _weekdays[i];
              final isSelected = day == _selectedTimetableDay;
              return Padding(
                padding: const EdgeInsets.only(right: 6),
                child: ChoiceChip(
                  label: Text(day.substring(0, 3)),
                  selected: isSelected,
                  selectedColor: const Color(0xFF2B1A13),
                  labelStyle: TextStyle(
                    color: isSelected ? const Color(0xFFFFF8F0) : colors.textPrimary,
                    fontWeight: FontWeight.bold,
                  ),
                  onSelected: (val) {
                    if (val) setState(() => _selectedTimetableDay = day);
                  },
                ),
              );
            },
          ),
        ),

        // 4. Timetable entries for that weekday & class
        Expanded(
          child: FutureBuilder<List<Map<String, dynamic>>>(
            future: hodService.fetchTimetable(
              dayOfWeek: _selectedTimetableDay,
              classId: currentClassId,
            ),
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const Center(child: CircularProgressIndicator());
              }
              if (snapshot.hasError) {
                return Center(
                  child: Text('Error loading timetable: ${snapshot.error}', style: TextStyle(color: colors.error)),
                );
              }
              final entries = snapshot.data ?? [];
              if (entries.isEmpty) {
                return Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24.0),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.event_busy_rounded, size: 48, color: colors.textSecondary),
                        const SizedBox(height: 12),
                        Text(
                          'No timetable sessions scheduled for ${selectedClassObj.name} on $_selectedTimetableDay.',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: colors.textSecondary, fontSize: 14),
                        ),
                      ],
                    ),
                  ),
                );
              }

              return ListView.separated(
                padding: const EdgeInsets.all(AppSpacing.sm),
                itemCount: entries.length,
                separatorBuilder: (_, __) => const SizedBox(height: 8),
                itemBuilder: (context, i) {
                  final e = entries[i];
                  final isSub = e['is_substituted'] == true;
                  final pNumber = e['period_number'] ?? (i + 1);
                  final subInfo = e['substitution'] as Map<String, dynamic>?;

                  return Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: isSub ? Colors.orange.shade600 : (isDark ? colors.border : const Color(0xFFDCCFBF)),
                        width: isSub ? 1.5 : 1.0,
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
                                  padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                  decoration: BoxDecoration(
                                    color: const Color(0xFF2B1A13),
                                    borderRadius: BorderRadius.circular(6),
                                  ),
                                  child: Text(
                                    'P$pNumber',
                                    style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFFFFF8F0)),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Text(
                                  '${e['period_name']} (${e['start_time']} - ${e['end_time']})',
                                  style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary),
                                ),
                              ],
                            ),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                              decoration: BoxDecoration(
                                color: isDark ? colors.surfaceMuted : const Color(0xFF4A3428),
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Text(
                                e['class_name'] ?? '—',
                                style: const TextStyle(fontSize: 10, color: Color(0xFFFFF8F0), fontWeight: FontWeight.bold),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 6),
                        Text(
                          e['subject_name'] ?? '—',
                          style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: colors.textPrimary),
                        ),
                        const SizedBox(height: 6),
                        Row(
                          children: [
                            Icon(
                              isSub ? Icons.swap_horiz_rounded : Icons.person_rounded,
                              size: 15,
                              color: isSub ? Colors.orange.shade800 : colors.textSecondary,
                            ),
                            const SizedBox(width: 4),
                            Expanded(
                              child: Text(
                                isSub ? 'Substitute: ${e['effective_faculty']}' : 'Faculty: ${e['effective_faculty']}',
                                style: TextStyle(
                                  fontSize: 12,
                                  fontWeight: isSub ? FontWeight.bold : FontWeight.normal,
                                  color: isSub ? Colors.orange.shade900 : colors.textSecondary,
                                ),
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                            if (isSub) ...[
                              const SizedBox(width: 6),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
                                decoration: BoxDecoration(
                                  color: Colors.orange.shade100,
                                  borderRadius: BorderRadius.circular(4),
                                ),
                                child: Text(
                                  'SUBSTITUTE',
                                  style: TextStyle(fontSize: 9, fontWeight: FontWeight.bold, color: Colors.orange.shade800),
                                ),
                              ),
                            ],
                            const SizedBox(width: 8),
                            if (e['room'] != null && e['room'].toString().isNotEmpty)
                              Text(
                                'Room ${e['room']}',
                                style: TextStyle(fontSize: 11, color: colors.textSecondary),
                              ),
                          ],
                        ),
                        if (isSub && subInfo != null) ...[
                          const SizedBox(height: 4),
                          Text(
                            'Regular: ${subInfo['absent_faculty_name']} • Reason: ${subInfo['reason'] ?? 'Absence'}',
                            style: TextStyle(fontSize: 11, fontStyle: FontStyle.italic, color: Colors.orange.shade800),
                          ),
                        ],
                      ],
                    ),
                  );
                },
              );
            },
          ),
        ),
      ],
    );
  }

  // ───────────────────────────────────────────────────────────────────────────
  """

    content = content[:tt_tab_start] + new_tt_tab + content[tt_tab_end:]
    print("Patched _buildTimetableTab")

    # 5. Patch _buildStudentsTab for clean filtering, loading state, and counter
    students_tab_start = content.find("Widget _buildStudentsTab(AppColors colors, bool isDark, HodService hodService) {")
    students_tab_end = content.find("Widget _buildTimetableTab(AppColors colors, bool isDark, HodService hodService) {")
    assert students_tab_start != -1, "_buildStudentsTab not found"
    assert students_tab_end != -1, "_buildTimetableTab not found"

    new_students_tab = """Widget _buildStudentsTab(AppColors colors, bool isDark, HodService hodService) {
    final students = hodService.students;
    final classes = hodService.classes;

    return Column(
      children: [
        // Filter bar
        Padding(
          padding: const EdgeInsets.all(AppSpacing.sm),
          child: Column(
            children: [
              TextField(
                decoration: InputDecoration(
                  hintText: 'Search student by name or roll number...',
                  prefixIcon: const Icon(Icons.search),
                  filled: true,
                  fillColor: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide.none),
                  contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                ),
                onChanged: (val) {
                  _studentSearchQuery = val;
                  hodService.fetchStudents(
                    search: _studentSearchQuery,
                    classId: _selectedClassFilter,
                    shortageOnly: _shortageOnly,
                  );
                },
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: DropdownButtonFormField<int?>(
                      initialValue: _selectedClassFilter,
                      decoration: InputDecoration(
                        labelText: 'Filter Class',
                        filled: true,
                        fillColor: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide.none),
                        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                      ),
                      items: [
                        const DropdownMenuItem(value: null, child: Text('All Department Classes')),
                        ...classes.map((c) => DropdownMenuItem(value: c.id, child: Text(c.name))),
                      ],
                      onChanged: (val) {
                        setState(() => _selectedClassFilter = val);
                        hodService.clearStudents();
                        hodService.fetchStudents(
                          classId: val,
                          search: _studentSearchQuery,
                          shortageOnly: _shortageOnly,
                          clearPrevious: true,
                        );
                      },
                    ),
                  ),
                  const SizedBox(width: 8),
                  FilterChip(
                    label: const Text('Shortage (<75%)'),
                    selected: _shortageOnly,
                    selectedColor: Colors.red.shade100,
                    checkmarkColor: Colors.red,
                    onSelected: (val) {
                      setState(() => _shortageOnly = val);
                      hodService.clearStudents();
                      hodService.fetchStudents(
                        classId: _selectedClassFilter,
                        search: _studentSearchQuery,
                        shortageOnly: val,
                        clearPrevious: true,
                      );
                    },
                  ),
                ],
              ),
            ],
          ),
        ),

        // Scope & Count Banner
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                _selectedClassFilter == null
                    ? 'All Classes (${hodService.totalStudents} total)'
                    : '${classes.firstWhere((c) => c.id == _selectedClassFilter, orElse: () => HodClassItem(id: 0, name: '', semester: '', department: '')).name} (${hodService.totalStudents} students)',
                style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: colors.textSecondary),
              ),
              if (_shortageOnly)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                  decoration: BoxDecoration(color: Colors.red.shade100, borderRadius: BorderRadius.circular(4)),
                  child: Text('Shortage Alert', style: TextStyle(fontSize: 10, color: Colors.red.shade800, fontWeight: FontWeight.bold)),
                ),
            ],
          ),
        ),

        // Students List
        Expanded(
          child: hodService.isLoading
              ? const Center(child: CircularProgressIndicator())
              : students.isEmpty
                  ? Center(
                      child: Text('No students found matching filters.', style: TextStyle(color: colors.textSecondary)),
                    )
                  : ListView.separated(
                      padding: const EdgeInsets.symmetric(horizontal: AppSpacing.sm, vertical: 4),
                      itemCount: students.length,
                      separatorBuilder: (_, __) => const SizedBox(height: 6),
                      itemBuilder: (context, index) {
                        final s = students[index];
                        return ListTile(
                          tileColor: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          leading: CircleAvatar(
                            backgroundColor: s.isShortage ? Colors.red.shade100 : Colors.green.shade100,
                            child: Text(
                              '${s.attendancePercentage.toInt()}%',
                              style: TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.bold,
                                color: s.isShortage ? Colors.red.shade800 : Colors.green.shade800,
                              ),
                            ),
                          ),
                          title: Text(s.fullName, style: TextStyle(fontWeight: FontWeight.bold, color: colors.textPrimary)),
                          subtitle: Text('${s.rollNumber} • ${s.className}', style: TextStyle(fontSize: 12, color: colors.textSecondary)),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () {
                            showModalBottomSheet(
                              context: context,
                              isScrollControlled: true,
                              builder: (_) => HodStudentDetailSheet(studentId: s.id),
                            );
                          },
                        );
                      },
                    ),
        ),
      ],
    );
  }

  // ───────────────────────────────────────────────────────────────────────────
  """

    content = content[:students_tab_start] + new_students_tab + content[students_tab_end:]
    print("Patched _buildStudentsTab")

    # 6. Add Ongoing and Upcoming Classes to _buildOverviewTab
    # Find insertion point: right after Unmarked Classes Warning Alert block
    unmarked_marker = "const SizedBox(height: AppSpacing.md),\n        ],"
    unmarked_idx = content.find(unmarked_marker)
    assert unmarked_idx != -1, "unmarked_marker not found in overview tab"

    cards_code = """

        // Ongoing & Live Classes Section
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

        // Upcoming Classes Today Section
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
                  Text(
                    '${data.upcomingClasses.length} Scheduled',
                    style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: colors.primary),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              if (data.upcomingClasses.isEmpty)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 6),
                  child: Text('No further classes scheduled for today.', style: TextStyle(fontSize: 13, color: colors.textSecondary)),
                )
              else
                ...data.upcomingClasses.map((item) => _buildUpcomingClassItem(item, colors, isDark)),
            ],
          ),
        ),
"""

    insert_pos = unmarked_idx + len(unmarked_marker)
    content = content[:insert_pos] + cards_code + content[insert_pos:]
    print("Added Ongoing and Upcoming Classes cards to _buildOverviewTab")

    # 7. Add helper methods _buildLiveClassItem and _buildUpcomingClassItem before end of _HodDashboardScreenState
    helper_code = """
  Widget _buildLiveClassItem(HodClassSessionItem item, AppColors colors, bool isDark) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: item.isSubstituted ? Colors.orange : (isDark ? colors.border : const Color(0xFFDCCFBF))),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                '${item.periodName} (${item.startTime} - ${item.endTime})',
                style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(
                  color: const Color(0xFF2B1A13),
                  borderRadius: BorderRadius.circular(4),
                ),
                child: Text(
                  item.className,
                  style: const TextStyle(fontSize: 10, color: Colors.white, fontWeight: FontWeight.bold),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(item.subjectName, style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13, color: colors.textPrimary)),
          const SizedBox(height: 4),
          Row(
            children: [
              Icon(Icons.person, size: 14, color: item.isSubstituted ? Colors.orange.shade800 : colors.textSecondary),
              const SizedBox(width: 4),
              Expanded(
                child: Text(
                  item.effectiveFacultyName,
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: item.isSubstituted ? FontWeight.bold : FontWeight.normal,
                    color: item.isSubstituted ? Colors.orange.shade900 : colors.textSecondary,
                  ),
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              if (item.isSubstituted) ...[
                const SizedBox(width: 6),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),
                  decoration: BoxDecoration(color: Colors.orange.shade100, borderRadius: BorderRadius.circular(4)),
                  child: Text('SUBSTITUTE', style: TextStyle(fontSize: 9, fontWeight: FontWeight.bold, color: Colors.orange.shade800)),
                ),
              ],
              const SizedBox(width: 8),
              if (item.room != null && item.room!.isNotEmpty)
                Text('Room ${item.room}', style: TextStyle(fontSize: 11, color: colors.textSecondary)),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildUpcomingClassItem(HodClassSessionItem item, AppColors colors, bool isDark) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: isDark ? colors.surfaceMuted : const Color(0xFFFAF7F2),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: isDark ? colors.border : const Color(0xFFE8E0D5)),
      ),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
            decoration: BoxDecoration(
              color: isDark ? colors.surfaceElevated : const Color(0xFFEFE8DE),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Column(
              children: [
                Text(item.periodName, style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11, color: colors.textPrimary)),
                Text(item.startTime, style: TextStyle(fontSize: 10, color: colors.textSecondary)),
              ],
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(item.subjectName, style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary)),
                Text(
                  '${item.className} • ${item.effectiveFacultyName}',
                  style: TextStyle(fontSize: 11, color: item.isSubstituted ? Colors.orange.shade800 : colors.textSecondary),
                ),
              ],
            ),
          ),
          if (item.isSubstituted)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),
              decoration: BoxDecoration(color: Colors.orange.shade100, borderRadius: BorderRadius.circular(4)),
              child: Text('SUB', style: TextStyle(fontSize: 9, fontWeight: FontWeight.bold, color: Colors.orange.shade800)),
            ),
        ],
      ),
    );
  }
"""

    last_brace = content.rfind("}")
    assert last_brace != -1, "Last closing brace not found"
    content = content[:last_brace] + helper_code + "\n}\n"
    print("Added helper methods for live and upcoming classes")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Successfully patched hod_dashboard_screen.dart")

if __name__ == "__main__":
    patch_dashboard()
