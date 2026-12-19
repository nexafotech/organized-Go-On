path = 'mobile/lib/hod/screens/hod_dashboard_screen.dart'
with open(path, 'r', encoding='utf-8') as f:
    code = f.read()

code_unix = code.replace('\r\n', '\n')

start_marker = '  Widget _buildTimetableTab(AppColors colors, bool isDark, HodService hodService) {'
end_marker = '  Widget _buildMyTeachingTimetableView(AppColors colors, bool isDark, HodService hodService) {'

idx_start = code_unix.find(start_marker)
idx_end = code_unix.find(end_marker)

assert idx_start != -1 and idx_end != -1, "Markers not found"

new_timetable_code = """  Widget _buildTimetableTab(AppColors colors, bool isDark, HodService hodService) {
    final classes = hodService.classes;
    final myTeaching = hodService.dashboardData?.myTeaching;
    final currentClassId = _selectedTimetableClassId ?? (classes.isNotEmpty ? classes.first.id : null);
    final selectedClassObj = classes.firstWhere(
      (c) => c.id == currentClassId,
      orElse: () => HodClassItem(id: 0, name: 'All Classes', advisorName: '', studentCount: 0),
    );

    return Column(
      children: [
        // ─────────────────────────────────────────────────────────────────────
        // 1. Prominent Timetable View Mode Selector
        // ─────────────────────────────────────────────────────────────────────
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
            border: Border(bottom: BorderSide(color: isDark ? colors.border : const Color(0xFFDCCFBF))),
          ),
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [
                ChoiceChip(
                  avatar: Icon(
                    Icons.domain_rounded,
                    size: 16,
                    color: (_isDepartmentTimetable && !_isMyTeachingTimetable)
                        ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0))
                        : colors.textSecondary,
                  ),
                  label: Text('Department Timetable (${classes.length})'),
                  selected: _isDepartmentTimetable && !_isMyTeachingTimetable,
                  selectedColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                  labelStyle: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                    color: (_isDepartmentTimetable && !_isMyTeachingTimetable)
                        ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0))
                        : colors.textPrimary,
                  ),
                  onSelected: (val) {
                    if (val) {
                      setState(() {
                        _isDepartmentTimetable = true;
                        _isMyTeachingTimetable = false;
                      });
                    }
                  },
                ),
                const SizedBox(width: 8),
                ChoiceChip(
                  avatar: Icon(
                    Icons.school_rounded,
                    size: 16,
                    color: (!_isDepartmentTimetable && !_isMyTeachingTimetable)
                        ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0))
                        : colors.textSecondary,
                  ),
                  label: const Text('Individual Class Timetable'),
                  selected: !_isDepartmentTimetable && !_isMyTeachingTimetable,
                  selectedColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                  labelStyle: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                    color: (!_isDepartmentTimetable && !_isMyTeachingTimetable)
                        ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0))
                        : colors.textPrimary,
                  ),
                  onSelected: (val) {
                    if (val) {
                      setState(() {
                        _isDepartmentTimetable = false;
                        _isMyTeachingTimetable = false;
                      });
                    }
                  },
                ),
                if (myTeaching != null && myTeaching.allAssignments.isNotEmpty) ...[
                  const SizedBox(width: 8),
                  ChoiceChip(
                    avatar: Icon(
                      Icons.person_pin_rounded,
                      size: 16,
                      color: _isMyTeachingTimetable
                          ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0))
                          : colors.textSecondary,
                    ),
                    label: Text('My Teaching (${myTeaching.allAssignments.length})'),
                    selected: _isMyTeachingTimetable,
                    selectedColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                    labelStyle: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.bold,
                      color: _isMyTeachingTimetable
                          ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0))
                          : colors.textPrimary,
                    ),
                    onSelected: (val) {
                      if (val) {
                        setState(() {
                          _isMyTeachingTimetable = true;
                        });
                      }
                    },
                  ),
                ],
              ],
            ),
          ),
        ),

        // Route to respective sub-view
        if (_isMyTeachingTimetable)
          Expanded(child: _buildMyTeachingTimetableView(colors, isDark, hodService))
        else if (_isDepartmentTimetable)
          Expanded(child: _buildDepartmentTimetableView(colors, isDark, hodService, classes))
        else
          Expanded(child: _buildIndividualClassTimetableView(colors, isDark, hodService, classes, currentClassId, selectedClassObj)),
      ],
    );
  }

  // ───────────────────────────────────────────────────────────────────────────
  // VIEW A: Department Timetable (Combined Grid Across All Department Classes)
  // ───────────────────────────────────────────────────────────────────────────
  Widget _buildDepartmentTimetableView(
    AppColors colors,
    bool isDark,
    HodService hodService,
    List<HodClassItem> classes,
  ) {
    final todayWeekday = _getTodayWeekday();

    return Column(
      children: [
        // Weekday Selector Bar
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceMuted : Colors.white,
            border: Border(bottom: BorderSide(color: isDark ? colors.border : const Color(0xFFE5DDD2))),
          ),
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: _weekdays.map((day) {
                final isSelected = day == _selectedTimetableDay;
                final isToday = day == todayWeekday;
                return Padding(
                  padding: const EdgeInsets.only(right: 6),
                  child: ChoiceChip(
                    avatar: isToday
                        ? const Icon(Icons.circle, size: 8, color: Colors.green)
                        : null,
                    label: Text(day.substring(0, 3)),
                    selected: isSelected,
                    selectedColor: isDark ? colors.surfaceElevated : const Color(0xFF2B1A13),
                    labelStyle: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.bold,
                      color: isSelected ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textPrimary,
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

        // Info Banner
        Container(
          margin: const EdgeInsets.fromLTRB(12, 8, 12, 4),
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
            borderRadius: BorderRadius.circular(10),
            border: Border.all(color: isDark ? colors.border : const Color(0xFFDCCFBF)),
          ),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Row(
                children: [
                  Icon(Icons.calendar_today_rounded, size: 16, color: colors.primary),
                  const SizedBox(width: 8),
                  Text(
                    '$_selectedTimetableDay • All Classes Combined',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary),
                  ),
                ],
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  '${classes.length} Classes',
                  style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0)),
                ),
              ),
            ],
          ),
        ),

        // Timetable Content
        Expanded(
          child: _selectedTimetableDay == 'SUNDAY'
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24.0),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.wb_sunny_rounded, size: 54, color: Colors.orange.withValues(alpha: 0.6)),
                        const SizedBox(height: 12),
                        Text(
                          'Sunday — Weekend',
                          style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'No academic periods scheduled for Sunday.\\nSelect Monday through Saturday to view department schedules.',
                          textAlign: TextAlign.center,
                          style: TextStyle(fontSize: 13, color: colors.textSecondary),
                        ),
                        const SizedBox(height: 14),
                        ElevatedButton.icon(
                          onPressed: () => setState(() => _selectedTimetableDay = 'MONDAY'),
                          icon: const Icon(Icons.arrow_forward_rounded, size: 16),
                          label: const Text('View Monday Timetable'),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                            foregroundColor: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),
                          ),
                        ),
                      ],
                    ),
                  ),
                )
              : FutureBuilder<List<Map<String, dynamic>>>(
                  future: hodService.fetchTimetable(dayOfWeek: _selectedTimetableDay),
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
                                'No department classes scheduled on $_selectedTimetableDay.',
                                textAlign: TextAlign.center,
                                style: TextStyle(color: colors.textSecondary, fontSize: 14),
                              ),
                            ],
                          ),
                        ),
                      );
                    }

                    // Group entries by period (number or time)
                    final Map<String, List<Map<String, dynamic>>> periodGroups = {};
                    for (final e in entries) {
                      final pKey = '${e['period_number'] ?? 0}_${e['start_time']}';
                      periodGroups.putIfAbsent(pKey, () => []).add(e);
                    }

                    final sortedKeys = periodGroups.keys.toList()
                      ..sort((a, b) {
                        final aP = int.tryParse(a.split('_').first) ?? 0;
                        final bP = int.tryParse(b.split('_').first) ?? 0;
                        return aP.compareTo(bP);
                      });

                    return ListView.builder(
                      padding: const EdgeInsets.fromLTRB(12, 8, 12, 100),
                      itemCount: sortedKeys.length,
                      itemBuilder: (context, pIdx) {
                        final key = sortedKeys[pIdx];
                        final classEntries = periodGroups[key]!;
                        final firstEntry = classEntries.first;
                        final pNum = firstEntry['period_number'] ?? (pIdx + 1);
                        final pName = firstEntry['period_name'] ?? 'Period $pNum';
                        final sTime = firstEntry['start_time'] ?? '';
                        final eTime = firstEntry['end_time'] ?? '';

                        final hasAnyConflict = classEntries.any((ce) => ce['has_conflict'] == true);

                        return Container(
                          margin: const EdgeInsets.only(bottom: 12),
                          decoration: BoxDecoration(
                            color: isDark ? colors.surfaceElevated : Colors.white,
                            borderRadius: BorderRadius.circular(14),
                            border: Border.all(
                              color: hasAnyConflict
                                  ? Colors.red.shade400
                                  : (isDark ? colors.border : const Color(0xFFE5DDD2)),
                              width: hasAnyConflict ? 1.5 : 1.0,
                            ),
                            boxShadow: [
                              BoxShadow(
                                color: Colors.black.withValues(alpha: 0.04),
                                blurRadius: 6,
                                offset: const Offset(0, 2),
                              ),
                            ],
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              // Period Header Bar
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                                decoration: BoxDecoration(
                                  color: isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1),
                                  borderRadius: const BorderRadius.vertical(top: Radius.circular(13)),
                                ),
                                child: Row(
                                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                  children: [
                                    Row(
                                      children: [
                                        Container(
                                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                          decoration: BoxDecoration(
                                            color: isDark ? colors.surfaceElevated : const Color(0xFF2B1A13),
                                            borderRadius: BorderRadius.circular(6),
                                          ),
                                          child: Text(
                                            'Period $pNum',
                                            style: TextStyle(
                                              fontSize: 11,
                                              fontWeight: FontWeight.bold,
                                              color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),
                                            ),
                                          ),
                                        ),
                                        const SizedBox(width: 8),
                                        Text(
                                          '$pName ($sTime - $eTime)',
                                          style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary),
                                        ),
                                      ],
                                    ),
                                    Container(
                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                      decoration: BoxDecoration(
                                        color: isDark ? colors.surfaceElevated : const Color(0xFFE8E0D5),
                                        borderRadius: BorderRadius.circular(6),
                                      ),
                                      child: Text(
                                        '${classEntries.length} Classes',
                                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: colors.textSecondary),
                                      ),
                                    ),
                                  ],
                                ),
                              ),

                              // Simultaneous Classes in this Period
                              Padding(
                                padding: const EdgeInsets.all(10),
                                child: Column(
                                  children: classEntries.map((ce) {
                                    final isSub = ce['is_substituted'] == true;
                                    final hasConflict = ce['has_conflict'] == true;
                                    final subInfo = ce['substitution'] as Map<String, dynamic>?;

                                    return Container(
                                      margin: const EdgeInsets.only(bottom: 8),
                                      decoration: BoxDecoration(
                                        color: isDark ? colors.surfaceMuted : const Color(0xFFFAF7F2),
                                        borderRadius: BorderRadius.circular(10),
                                        border: Border.all(
                                          color: hasConflict
                                              ? Colors.red.shade400
                                              : (isSub ? Colors.orange.shade400 : (isDark ? colors.border : const Color(0xFFE8E0D5))),
                                          width: hasConflict || isSub ? 1.5 : 1.0,
                                        ),
                                      ),
                                      child: InkWell(
                                        borderRadius: BorderRadius.circular(10),
                                        onTap: () {
                                          _showTimetableEntryDetailModal(
                                            context,
                                            periodName: pName,
                                            periodTime: '$sTime - $eTime',
                                            className: ce['class_name'] ?? '—',
                                            subjectName: ce['subject_name'] ?? '—',
                                            subjectCode: ce['subject_code'] ?? '—',
                                            regularFaculty: ce['regular_faculty'] ?? '—',
                                            effectiveFaculty: ce['effective_faculty'] ?? '—',
                                            room: ce['room'] ?? '—',
                                            academicYear: ce['academic_year'] ?? '—',
                                            dayOfWeek: _selectedTimetableDay,
                                            isSubstituted: isSub,
                                            substitution: subInfo,
                                            hasConflict: hasConflict,
                                            conflictDetail: ce['conflict_detail'] as String?,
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
                                                  Container(
                                                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                                    decoration: BoxDecoration(
                                                      color: isDark ? colors.surfaceElevated : const Color(0xFF4A3428),
                                                      borderRadius: BorderRadius.circular(6),
                                                    ),
                                                    child: Text(
                                                      ce['class_name'] ?? '—',
                                                      style: const TextStyle(fontSize: 11, color: Color(0xFFFFF8F0), fontWeight: FontWeight.bold),
                                                    ),
                                                  ),
                                                  if (ce['room'] != null && ce['room'].toString().isNotEmpty && ce['room'] != '—')
                                                    Container(
                                                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                                      decoration: BoxDecoration(
                                                        color: isDark ? colors.surfaceElevated : const Color(0xFFE8E0D5),
                                                        borderRadius: BorderRadius.circular(4),
                                                      ),
                                                      child: Text(
                                                        'Room ${ce['room']}',
                                                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.w600, color: colors.textSecondary),
                                                      ),
                                                    ),
                                                ],
                                              ),
                                              const SizedBox(height: 6),
                                              Text(
                                                ce['subject_code'] != null && ce['subject_code'].toString().isNotEmpty && ce['subject_code'] != '—'
                                                    ? '${ce['subject_code']} • ${ce['subject_name']}'
                                                    : '${ce['subject_name']}',
                                                style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: colors.textPrimary),
                                              ),
                                              const SizedBox(height: 6),
                                              Row(
                                                children: [
                                                  Icon(
                                                    isSub ? Icons.swap_horiz_rounded : Icons.person_rounded,
                                                    size: 14,
                                                    color: isSub ? Colors.orange.shade800 : colors.textSecondary,
                                                  ),
                                                  const SizedBox(width: 4),
                                                  Expanded(
                                                    child: Text(
                                                      isSub ? 'Substitute: ${ce['effective_faculty']}' : 'Faculty: ${ce['effective_faculty']}',
                                                      style: TextStyle(
                                                        fontSize: 12,
                                                        fontWeight: isSub ? FontWeight.bold : FontWeight.normal,
                                                        color: isSub ? Colors.orange.shade900 : colors.textSecondary,
                                                      ),
                                                      overflow: TextOverflow.ellipsis,
                                                    ),
                                                  ),
                                                  Icon(Icons.chevron_right_rounded, size: 16, color: colors.textSecondary),
                                                ],
                                              ),
                                              if (hasConflict) ...[
                                                const SizedBox(height: 6),
                                                Container(
                                                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                                  decoration: BoxDecoration(
                                                    color: Colors.red.withValues(alpha: 0.1),
                                                    borderRadius: BorderRadius.circular(6),
                                                    border: Border.all(color: Colors.red.shade400, width: 0.8),
                                                  ),
                                                  child: Row(
                                                    children: [
                                                      Icon(Icons.warning_amber_rounded, size: 14, color: Colors.red.shade700),
                                                      const SizedBox(width: 6),
                                                      Expanded(
                                                        child: Text(
                                                          ce['conflict_detail'] ?? 'Simultaneous assignment conflict.',
                                                          style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: Colors.red.shade800),
                                                        ),
                                                      ),
                                                    ],
                                                  ),
                                                ),
                                              ],
                                            ],
                                          ),
                                        ),
                                      ),
                                    );
                                  }).toList(),
                                ),
                              ),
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
  // VIEW B: Individual Class Timetable (Filterable by Class in HOD Department)
  // ───────────────────────────────────────────────────────────────────────────
  Widget _buildIndividualClassTimetableView(
    AppColors colors,
    bool isDark,
    HodService hodService,
    List<HodClassItem> classes,
    int? currentClassId,
    HodClassItem selectedClassObj,
  ) {
    final todayWeekday = _getTodayWeekday();

    return Column(
      children: [
        // 1. Class Picker Bar (Only department classes)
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
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Row(
                    children: [
                      Icon(Icons.class_rounded, size: 16, color: colors.primary),
                      const SizedBox(width: 6),
                      Text(
                        'SELECT CLASS:',
                        style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, letterSpacing: 0.8, color: colors.primary),
                      ),
                    ],
                  ),
                  TextButton.icon(
                    style: TextButton.styleFrom(visualDensity: VisualDensity.compact, padding: const EdgeInsets.symmetric(horizontal: 6)),
                    onPressed: () {
                      setState(() {
                        _isDepartmentTimetable = true;
                      });
                    },
                    icon: const Icon(Icons.arrow_back_rounded, size: 12),
                    label: const Text('Department View', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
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
                          color: isClassSelected ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textSecondary,
                        ),
                        label: Text(c.name),
                        selected: isClassSelected,
                        selectedColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                        labelStyle: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.bold,
                          color: isClassSelected ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textPrimary,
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
                  color: isDark ? colors.surfaceElevated : const Color(0xFF2B1A13),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  _selectedTimetableDay,
                  style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0)),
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
              final isToday = day == todayWeekday;
              return Padding(
                padding: const EdgeInsets.only(right: 6),
                child: ChoiceChip(
                  avatar: isToday ? const Icon(Icons.circle, size: 7, color: Colors.green) : null,
                  label: Text(day.substring(0, 3)),
                  selected: isSelected,
                  selectedColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                  labelStyle: TextStyle(
                    color: isSelected ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textPrimary,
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
          child: _selectedTimetableDay == 'SUNDAY'
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24.0),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.wb_sunny_rounded, size: 48, color: Colors.orange.withValues(alpha: 0.6)),
                        const SizedBox(height: 12),
                        Text('Sunday — No Classes Scheduled', style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: colors.textPrimary)),
                        const SizedBox(height: 6),
                        Text('Classes resume on Monday.', style: TextStyle(fontSize: 13, color: colors.textSecondary)),
                      ],
                    ),
                  ),
                )
              : FutureBuilder<List<Map<String, dynamic>>>(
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
                      padding: const EdgeInsets.fromLTRB(12, 8, 12, 100),
                      itemCount: entries.length,
                      separatorBuilder: (_, __) => const SizedBox(height: 8),
                      itemBuilder: (context, i) {
                        final e = entries[i];
                        final isSub = e['is_substituted'] == true;
                        final hasConflict = e['has_conflict'] == true;
                        final pNumber = e['period_number'] ?? (i + 1);
                        final pName = e['period_name'] ?? 'Period $pNumber';
                        final sTime = e['start_time'] ?? '';
                        final eTime = e['end_time'] ?? '';
                        final subInfo = e['substitution'] as Map<String, dynamic>?;

                        return Container(
                          decoration: BoxDecoration(
                            color: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
                            borderRadius: BorderRadius.circular(12),
                            border: Border.all(
                              color: hasConflict
                                  ? Colors.red.shade400
                                  : (isSub ? Colors.orange.shade600 : (isDark ? colors.border : const Color(0xFFDCCFBF))),
                              width: hasConflict || isSub ? 1.5 : 1.0,
                            ),
                          ),
                          child: InkWell(
                            borderRadius: BorderRadius.circular(12),
                            onTap: () {
                              _showTimetableEntryDetailModal(
                                context,
                                periodName: pName,
                                periodTime: '$sTime - $eTime',
                                className: e['class_name'] ?? selectedClassObj.name,
                                subjectName: e['subject_name'] ?? '—',
                                subjectCode: e['subject_code'] ?? '—',
                                regularFaculty: e['regular_faculty'] ?? '—',
                                effectiveFaculty: e['effective_faculty'] ?? '—',
                                room: e['room'] ?? '—',
                                academicYear: e['academic_year'] ?? '—',
                                dayOfWeek: _selectedTimetableDay,
                                isSubstituted: isSub,
                                substitution: subInfo,
                                hasConflict: hasConflict,
                                conflictDetail: e['conflict_detail'] as String?,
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
                                      Row(
                                        children: [
                                          Container(
                                            padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                            decoration: BoxDecoration(
                                              color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                                              borderRadius: BorderRadius.circular(6),
                                            ),
                                            child: Text(
                                              'P$pNumber',
                                              style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0)),
                                            ),
                                          ),
                                          const SizedBox(width: 8),
                                          Text(
                                            '$pName ($sTime - $eTime)',
                                            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary),
                                          ),
                                        ],
                                      ),
                                      if (e['room'] != null && e['room'].toString().isNotEmpty && e['room'] != '—')
                                        Container(
                                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                          decoration: BoxDecoration(
                                            color: isDark ? colors.surfaceMuted : const Color(0xFF4A3428),
                                            borderRadius: BorderRadius.circular(6),
                                          ),
                                          child: Text(
                                            'Room ${e['room']}',
                                            style: const TextStyle(fontSize: 10, color: Color(0xFFFFF8F0), fontWeight: FontWeight.bold),
                                          ),
                                        ),
                                    ],
                                  ),
                                  const SizedBox(height: 6),
                                  Text(
                                    e['subject_code'] != null && e['subject_code'].toString().isNotEmpty && e['subject_code'] != '—'
                                        ? '${e['subject_code']} • ${e['subject_name']}'
                                        : '${e['subject_name']}',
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
                                      Icon(Icons.chevron_right_rounded, size: 16, color: colors.textSecondary),
                                    ],
                                  ),
                                  if (hasConflict) ...[
                                    const SizedBox(height: 6),
                                    Container(
                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                      decoration: BoxDecoration(
                                        color: Colors.red.withValues(alpha: 0.1),
                                        borderRadius: BorderRadius.circular(6),
                                        border: Border.all(color: Colors.red.shade400, width: 0.8),
                                      ),
                                      child: Row(
                                        children: [
                                          Icon(Icons.warning_amber_rounded, size: 14, color: Colors.red.shade700),
                                          const SizedBox(width: 6),
                                          Expanded(
                                            child: Text(
                                              e['conflict_detail'] ?? 'Simultaneous assignment conflict.',
                                              style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: Colors.red.shade800),
                                            ),
                                          ),
                                        ],
                                      ),
                                    ),
                                  ],
                                ],
                              ),
                            ),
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
"""

code_unix = code_unix[:idx_start] + new_timetable_code + "\n  " + code_unix[idx_end:]

with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(code_unix)

print("Successfully replaced _buildTimetableTab with full redesign!")
