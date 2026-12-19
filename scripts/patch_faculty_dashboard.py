with open('mobile/lib/faculty/screens/faculty_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update _getNextUpcomingClass signature and logic
target_next_class = """  FacultyScheduleItem? _getNextUpcomingClass(
      List<FacultyScheduleItem> todayClasses) {
    if (todayClasses.isEmpty) return null;
    final nowIst = TimezoneUtils.toIst(DateTime.now());
    final currentMinutes = nowIst.hour * 60 + nowIst.minute;

    FacultyScheduleItem? nextClass;
    int minStartDiff = 999999;

    for (final item in todayClasses) {
      final timeParts = item.startTime.split(':');
      if (timeParts.length >= 2) {
        final startMinutes = (int.tryParse(timeParts[0]) ?? 0) * 60 +
            (int.tryParse(timeParts[1]) ?? 0);
        final diff = startMinutes - currentMinutes;
        if (diff > 0 && diff < minStartDiff) {
          minStartDiff = diff;
          nextClass = item;
        }
      }
    }
    return nextClass;
  }"""

replacement_next_class = """  FacultyScheduleItem? _getNextUpcomingClass(
      List<FacultyScheduleItem> todayClasses, {ActiveClassSlot? activeSlot}) {
    if (todayClasses.isEmpty) return null;
    final nowIst = TimezoneUtils.toIst(DateTime.now());
    final currentMinutes = nowIst.hour * 60 + nowIst.minute;

    FacultyScheduleItem? nextClass;
    int minStartDiff = 999999;

    for (final item in todayClasses) {
      if (activeSlot != null && item.periodNumber <= activeSlot.periodNumber) {
        continue;
      }
      final timeParts = item.startTime.split(':');
      if (timeParts.length >= 2) {
        final startMinutes = (int.tryParse(timeParts[0]) ?? 0) * 60 +
            (int.tryParse(timeParts[1]) ?? 0);
        final diff = startMinutes - currentMinutes;
        if (diff > 0 && diff < minStartDiff) {
          minStartDiff = diff;
          nextClass = item;
        }
      }
    }
    return nextClass;
  }"""

# 2. Update call to _getNextUpcomingClass in _buildDashboardTab
target_call = """    final nextUpcomingClass = _getNextUpcomingClass(todayClasses);"""
replacement_call = """    final nextUpcomingClass = _getNextUpcomingClass(todayClasses, activeSlot: activeSlot);"""

# 3. Replace lines 782 - 1178 (from if (activeSlot != null) ... down to todayClasses list)
target_body = """                  if (activeSlot != null)
                    GlassCard(
                      variant: GlassCardVariant.hero,
                      padding:
                          const EdgeInsets.all(AppSpacing.cardInnerPadding),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Text(
                                  'Current Scheduled Slot',
                                  style: TextStyle(
                                    fontSize: 14,
                                    fontWeight: FontWeight.bold,
                                    color: colors.onHeroSecondary,
                                  ),
                                ),
                              ),
                              const SizedBox(width: AppSpacing.sm),
                              Container(
                                padding: const EdgeInsets.symmetric(
                                    horizontal: 10, vertical: 4),
                                decoration: BoxDecoration(
                                  color: colors.presentBg,
                                  borderRadius: AppRadius.pillBorder,
                                  border: Border.all(
                                      color: colors.present, width: 1),
                                ),
                                child: Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    Container(
                                      width: 6,
                                      height: 6,
                                      decoration: BoxDecoration(
                                        shape: BoxShape.circle,
                                        color: colors.present,
                                      ),
                                    ),
                                    const SizedBox(width: 5),
                                    Text(
                                      'ACTIVE NOW',
                                      style: TextStyle(
                                        fontSize: 11,
                                        fontWeight: FontWeight.bold,
                                        color: colors.present,
                                        letterSpacing: 0.5,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: AppSpacing.md),
                          Text(
                            '${activeSlot.subjectName} (${activeSlot.subjectCode})',
                            style: TextStyle(
                              fontSize: 18,
                              fontWeight: FontWeight.bold,
                              color: colors.onHero,
                            ),
                            softWrap: true,
                          ),
                          const SizedBox(height: AppSpacing.sm),
                          Container(
                            padding: const EdgeInsets.all(AppSpacing.md),
                            decoration: BoxDecoration(
                              color: colors.heroChip,
                              borderRadius: AppRadius.mediumBorder,
                              border: Border.all(
                                  color: colors.border.withValues(alpha: 0.2)),
                            ),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Icon(Icons.school_outlined,
                                        size: 16, color: colors.accentOnHero),
                                    const SizedBox(width: 8),
                                    Expanded(
                                      child: Text(
                                        activeSlot.className,
                                        style: TextStyle(
                                          fontSize: 13,
                                          color: colors.onHero,
                                          fontWeight: FontWeight.w600,
                                        ),
                                        softWrap: true,
                                      ),
                                    ),
                                  ],
                                ),
                                Padding(
                                  padding:
                                      const EdgeInsets.symmetric(vertical: 8.0),
                                  child: Divider(
                                      height: 1,
                                      color:
                                          colors.border.withValues(alpha: 0.2)),
                                ),
                                Row(
                                  children: [
                                    Expanded(
                                      flex: 4,
                                      child: Row(
                                        children: [
                                          Icon(Icons.tag_rounded,
                                              size: 16,
                                              color: colors.accentOnHero),
                                          const SizedBox(width: 6),
                                          Text(
                                            'P${activeSlot.periodNumber}',
                                            style: TextStyle(
                                              fontSize: 14,
                                              color: colors.onHero,
                                              fontWeight: FontWeight.bold,
                                            ),
                                          ),
                                        ],
                                      ),
                                    ),
                                    Expanded(
                                      flex: 6,
                                      child: Row(
                                        children: [
                                          Icon(Icons.access_time_rounded,
                                              size: 16,
                                              color: colors.accentOnHero),
                                          const SizedBox(width: 6),
                                          Expanded(
                                            child: Text(
                                              '${activeSlot.startTime} - ${activeSlot.endTime}',
                                              style: TextStyle(
                                                fontSize: 13,
                                                color: colors.onHero,
                                                fontWeight: FontWeight.w600,
                                              ),
                                              softWrap: true,
                                            ),
                                          ),
                                        ],
                                      ),
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(height: AppSpacing.lg),
                          SizedBox(
                            width: double.infinity,
                            child: ElevatedButton.icon(
                              style: ElevatedButton.styleFrom(
                                backgroundColor: colors.present,
                                foregroundColor: Colors.white,
                                elevation: 0,
                                shape: RoundedRectangleBorder(
                                    borderRadius: AppRadius.pillBorder),
                                padding:
                                    const EdgeInsets.symmetric(vertical: 14),
                              ),
                              icon:
                                  const Icon(Icons.add_task_rounded, size: 20),
                              label: const Text(
                                'START ATTENDANCE SESSION',
                                style: TextStyle(
                                    fontWeight: FontWeight.bold,
                                    letterSpacing: 0.5),
                              ),
                              onPressed: facultyService.isLoading
                                  ? null
                                  : _startSession,
                            ),
                          ),
                        ],
                      ),
                    )
                  else
                    GlassCard(
                      variant: GlassCardVariant.standard,
                      padding:
                          const EdgeInsets.all(AppSpacing.cardInnerPadding),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Text(
                                  'Current Scheduled Slot',
                                  style: typography.titleMedium.copyWith(
                                    fontWeight: FontWeight.bold,
                                    color: colors.textPrimary,
                                  ),
                                ),
                              ),
                              const SizedBox(width: AppSpacing.sm),
                              Container(
                                padding: const EdgeInsets.symmetric(
                                    horizontal: 8, vertical: 3),
                                decoration: BoxDecoration(
                                  color: colors.surfaceMuted,
                                  borderRadius: AppRadius.pillBorder,
                                  border: Border.all(color: colors.border),
                                ),
                                child: Text(
                                  'NO ACTIVE CLASS',
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontWeight: FontWeight.bold,
                                    color: colors.textMuted,
                                  ),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: AppSpacing.sm),
                          Row(
                            children: [
                              Icon(Icons.event_available_rounded,
                                  size: 24, color: colors.textMuted),
                              const SizedBox(width: 10),
                              Expanded(
                                child: Text(
                                  'No class scheduled for your account at the current time.',
                                  style: TextStyle(
                                      color: colors.textSecondary,
                                      fontSize: 13),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  const SizedBox(height: AppSpacing.md),

                  // 2. Next Upcoming Class (when applicable)
                  if (nextUpcomingClass != null) ...[
                    GlassCard(
                      variant: GlassCardVariant.standard,
                      padding:
                          const EdgeInsets.all(AppSpacing.cardInnerPadding),
                      borderColor: colors.accent.withValues(alpha: 0.35),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Row(
                                children: [
                                  Icon(Icons.upcoming_rounded,
                                      size: 18, color: colors.accent),
                                  const SizedBox(width: 6),
                                  Text(
                                    'Next Upcoming Class',
                                    style: typography.titleMedium.copyWith(
                                      fontWeight: FontWeight.bold,
                                      color: colors.textPrimary,
                                      fontSize: 14,
                                    ),
                                  ),
                                ],
                              ),
                              Container(
                                padding: const EdgeInsets.symmetric(
                                    horizontal: 8, vertical: 3),
                                decoration: BoxDecoration(
                                  color: colors.accent.withValues(alpha: 0.12),
                                  borderRadius: AppRadius.pillBorder,
                                  border: Border.all(
                                      color:
                                          colors.accent.withValues(alpha: 0.3)),
                                ),
                                child: Text(
                                  'UPCOMING',
                                  style: TextStyle(
                                    fontSize: 10,
                                    fontWeight: FontWeight.bold,
                                    color: colors.accentStrong,
                                    letterSpacing: 0.5,
                                  ),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: AppSpacing.sm),
                          Text(
                            '${nextUpcomingClass.subjectName} (${nextUpcomingClass.subjectCode})',
                            style: TextStyle(
                              fontSize: 16,
                              fontWeight: FontWeight.bold,
                              color: colors.textPrimary,
                            ),
                            softWrap: true,
                          ),
                          const SizedBox(height: 6),
                          Row(
                            children: [
                              Icon(Icons.school_outlined,
                                  size: 14, color: colors.textMuted),
                              const SizedBox(width: 4),
                              Expanded(
                                child: Text(
                                  nextUpcomingClass.className,
                                  style: TextStyle(
                                      fontSize: 12,
                                      color: colors.textSecondary),
                                  overflow: TextOverflow.ellipsis,
                                ),
                              ),
                              Container(
                                padding: const EdgeInsets.symmetric(
                                    horizontal: 6, vertical: 2),
                                decoration: BoxDecoration(
                                  color: colors.surfaceMuted,
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: Text(
                                  'P${nextUpcomingClass.periodNumber}',
                                  style: TextStyle(
                                      fontSize: 11,
                                      fontWeight: FontWeight.bold,
                                      color: colors.primary),
                                ),
                              ),
                              const SizedBox(width: 8),
                              Icon(Icons.schedule_rounded,
                                  size: 14, color: colors.textMuted),
                              const SizedBox(width: 4),
                              Text(
                                '${TimezoneUtils.format24hTo12h(nextUpcomingClass.startTime)} - ${TimezoneUtils.format24hTo12h(nextUpcomingClass.endTime)}',
                                style: TextStyle(
                                    fontSize: 12,
                                    fontWeight: FontWeight.w600,
                                    color: colors.textPrimary),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: AppSpacing.md),
                  ],

                  // 3. Today's Teaching Schedule Overview
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Text(
                          "Today's Schedule ($todayName)",
                          style: typography.titleMedium.copyWith(
                            fontWeight: FontWeight.bold,
                            color: colors.textPrimary,
                          ),
                        ),
                      ),
                      TextButton(
                        onPressed: () =>
                            setState(() => _currentIndex = isAdvisor ? 3 : 2),
                        child: Text(
                          'View Full Week',
                          style: TextStyle(
                              color: colors.primary,
                              fontWeight: FontWeight.w600),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: AppSpacing.xs),

                  if (todayClasses.isEmpty)
                    GlassCard(
                      variant: GlassCardVariant.muted,
                      padding: const EdgeInsets.all(AppSpacing.xl),
                      child: Center(
                        child: Text(
                          'No teaching sessions scheduled for today.',
                          style:
                              TextStyle(color: colors.textMuted, fontSize: 13),
                        ),
                      ),
                    )
                  else
                    ...todayClasses.asMap().entries.map(
                          (entry) => _buildScheduleCard(entry.value,
                              isToday: true, index: entry.key),
                        ),
                  const SizedBox(height: AppSpacing.md),"""

replacement_body = """                  // Unified Compact Dashboard Schedule (Current Period + Up Next + View Timetable)
                  _buildCompactDashboardSchedule(
                    context: context,
                    colors: colors,
                    typography: typography,
                    user: user,
                    facultyService: facultyService,
                    activeSlot: activeSlot,
                    nextUpcomingClass: nextUpcomingClass,
                    todayClasses: todayClasses,
                    todayName: todayName,
                    isAdvisor: isAdvisor,
                  ),"""

norm = content.replace('\r\n', '\n')
assert target_next_class in norm, "target_next_class not found"
assert target_call in norm, "target_call not found"
assert target_body in norm, "target_body not found"

# Now let's also add _buildCompactDashboardSchedule method into the state class
method_to_add = '''
  Widget _buildCompactDashboardSchedule({
    required BuildContext context,
    required AppColors colors,
    required AppTypography typography,
    required UserModel? user,
    required FacultyService facultyService,
    required ActiveClassSlot? activeSlot,
    required FacultyScheduleItem? nextUpcomingClass,
    required List<FacultyScheduleItem> todayClasses,
    required String todayName,
    required bool isAdvisor,
  }) {
    final nowIst = TimezoneUtils.toIst(DateTime.now());
    final currentTimeStr =
        '${nowIst.hour.toString().padLeft(2, '0')}:${nowIst.minute.toString().padLeft(2, '0')}';
    final currentFormattedTime = TimezoneUtils.format24hTo12h(currentTimeStr);

    final facultyName = user?.fullName.isNotEmpty == true
        ? user!.fullName
        : (facultyService.activeSlot?.facultyName ?? 'Faculty');

    void navigateToTimetable() {
      setState(() {
        _selectedScheduleDay = _getCurrentWeekdayName().toUpperCase();
        _currentIndex = isAdvisor ? 3 : 2;
      });
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        // Section Header: Today's Schedule + View Timetable Action
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Row(
              children: [
                Icon(Icons.calendar_today_rounded,
                    size: 18, color: colors.primary),
                const SizedBox(width: 8),
                Text(
                  "Today's Schedule ($todayName)",
                  style: typography.titleMedium.copyWith(
                    fontWeight: FontWeight.bold,
                    color: colors.textPrimary,
                    fontSize: 16,
                  ),
                ),
              ],
            ),
            TextButton(
              onPressed: navigateToTimetable,
              style: TextButton.styleFrom(
                visualDensity: VisualDensity.compact,
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    'View Timetable',
                    style: TextStyle(
                      color: colors.primary,
                      fontWeight: FontWeight.bold,
                      fontSize: 13,
                    ),
                  ),
                  const SizedBox(width: 4),
                  Icon(Icons.arrow_forward_rounded,
                      size: 14, color: colors.primary),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: AppSpacing.sm),

        // Case 1: Active class currently in progress
        if (activeSlot != null) ...[
          GlassCard(
            variant: GlassCardVariant.hero,
            padding: const EdgeInsets.all(AppSpacing.cardInnerPadding),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Row(
                      children: [
                        Icon(Icons.radio_button_checked_rounded,
                            size: 16, color: colors.present),
                        const SizedBox(width: 6),
                        Text(
                          'CURRENT PERIOD',
                          style: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.bold,
                            letterSpacing: 0.5,
                            color: colors.onHeroSecondary,
                          ),
                        ),
                      ],
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(
                          horizontal: 10, vertical: 4),
                      decoration: BoxDecoration(
                        color: colors.presentBg,
                        borderRadius: AppRadius.pillBorder,
                        border:
                            Border.all(color: colors.present, width: 1),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Container(
                            width: 6,
                            height: 6,
                            decoration: BoxDecoration(
                              shape: BoxShape.circle,
                              color: colors.present,
                            ),
                          ),
                          const SizedBox(width: 5),
                          Text(
                            facultyService.activeSessionId != null
                                ? 'IN PROGRESS'
                                : 'ACTIVE NOW',
                            style: TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.bold,
                              color: colors.present,
                              letterSpacing: 0.5,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: AppSpacing.sm),
                Text(
                  activeSlot.subjectName,
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: colors.onHero,
                  ),
                  softWrap: true,
                ),
                if (activeSlot.subjectCode.isNotEmpty) ...[
                  const SizedBox(height: 2),
                  Text(
                    'Code: ${activeSlot.subjectCode}',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: colors.onHeroSecondary,
                    ),
                  ),
                ],
                const SizedBox(height: AppSpacing.md),
                Container(
                  padding: const EdgeInsets.all(AppSpacing.md),
                  decoration: BoxDecoration(
                    color: colors.heroChip,
                    borderRadius: AppRadius.mediumBorder,
                    border: Border.all(
                        color: colors.border.withValues(alpha: 0.2)),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(Icons.school_outlined,
                              size: 16, color: colors.accentOnHero),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              activeSlot.className,
                              style: TextStyle(
                                fontSize: 13,
                                color: colors.onHero,
                                fontWeight: FontWeight.w600,
                              ),
                              softWrap: true,
                            ),
                          ),
                        ],
                      ),
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 8.0),
                        child: Divider(
                            height: 1,
                            color:
                                colors.border.withValues(alpha: 0.2)),
                      ),
                      Row(
                        children: [
                          Expanded(
                            flex: 4,
                            child: Row(
                              children: [
                                Icon(Icons.tag_rounded,
                                    size: 16,
                                    color: colors.accentOnHero),
                                const SizedBox(width: 6),
                                Text(
                                  'Period ${activeSlot.periodNumber}',
                                  style: TextStyle(
                                    fontSize: 13,
                                    color: colors.onHero,
                                    fontWeight: FontWeight.bold,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          Expanded(
                            flex: 6,
                            child: Row(
                              children: [
                                Icon(Icons.access_time_rounded,
                                    size: 16,
                                    color: colors.accentOnHero),
                                const SizedBox(width: 6),
                                Expanded(
                                  child: Text(
                                    '${TimezoneUtils.format24hTo12h(activeSlot.startTime)} - ${TimezoneUtils.format24hTo12h(activeSlot.endTime)}',
                                    style: TextStyle(
                                      fontSize: 12,
                                      color: colors.onHero,
                                      fontWeight: FontWeight.w600,
                                    ),
                                    softWrap: true,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 8.0),
                        child: Divider(
                            height: 1,
                            color:
                                colors.border.withValues(alpha: 0.2)),
                      ),
                      Row(
                        children: [
                          Icon(Icons.person_outline_rounded,
                              size: 16, color: colors.accentOnHero),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              'Faculty: ${activeSlot.facultyName?.isNotEmpty == true ? activeSlot.facultyName! : facultyName}',
                              style: TextStyle(
                                fontSize: 12,
                                color: colors.onHero,
                                fontWeight: FontWeight.w500,
                              ),
                              softWrap: true,
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: AppSpacing.md),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: facultyService.activeSessionId != null
                          ? colors.info
                          : colors.present,
                      foregroundColor: Colors.white,
                      elevation: 0,
                      shape: RoundedRectangleBorder(
                          borderRadius: AppRadius.pillBorder),
                      padding:
                          const EdgeInsets.symmetric(vertical: 13),
                    ),
                    icon: Icon(
                      facultyService.activeSessionId != null
                          ? Icons.edit_note_rounded
                          : Icons.add_task_rounded,
                      size: 20,
                    ),
                    label: Text(
                      facultyService.activeSessionId != null
                          ? 'RESUME ATTENDANCE SESSION'
                          : 'START ATTENDANCE SESSION',
                      style: const TextStyle(
                          fontWeight: FontWeight.bold,
                          letterSpacing: 0.5),
                    ),
                    onPressed: facultyService.isLoading
                        ? null
                        : (facultyService.activeSessionId != null
                            ? () {
                                Navigator.of(context).push(
                                  MaterialPageRoute(
                                      builder: (_) =>
                                          const FacultySessionScreen()),
                                );
                              }
                            : _startSession),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.md),
        ]
        // Case 2: No active class, but there is an upcoming class today
        else if (nextUpcomingClass != null) ...[
          GlassCard(
            variant: GlassCardVariant.standard,
            padding: const EdgeInsets.all(AppSpacing.cardInnerPadding),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Row(
                      children: [
                        Icon(Icons.hourglass_empty_rounded,
                            size: 16, color: colors.textMuted),
                        const SizedBox(width: 6),
                        Text(
                          'CURRENT PERIOD',
                          style: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.bold,
                            letterSpacing: 0.5,
                            color: colors.textMuted,
                          ),
                        ),
                      ],
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(
                          horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(
                        color: colors.surfaceMuted,
                        borderRadius: AppRadius.pillBorder,
                        border: Border.all(color: colors.border),
                      ),
                      child: Text(
                        'NO CLASS IN PROGRESS',
                        style: TextStyle(
                          fontSize: 10,
                          fontWeight: FontWeight.bold,
                          color: colors.textMuted,
                          letterSpacing: 0.5,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: AppSpacing.sm),
                Row(
                  children: [
                    Icon(Icons.schedule_rounded,
                        size: 20, color: colors.textMuted),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'No class in progress. Next scheduled class starts at ${TimezoneUtils.format24hTo12h(nextUpcomingClass.startTime)}.',
                        style: TextStyle(
                          color: colors.textSecondary,
                          fontSize: 13,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                Text(
                  'Current Time: $currentFormattedTime',
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                    color: colors.textMuted,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.md),
        ]
        // Case 3: No active class and no upcoming classes (Day concluded or empty)
        else ...[
          GlassCard(
            variant: GlassCardVariant.standard,
            padding: const EdgeInsets.all(AppSpacing.cardInnerPadding),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Row(
                      children: [
                        Icon(
                          todayClasses.isEmpty
                              ? Icons.weekend_rounded
                              : Icons.task_alt_rounded,
                          size: 18,
                          color: colors.primary,
                        ),
                        const SizedBox(width: 6),
                        Text(
                          'CURRENT PERIOD',
                          style: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.bold,
                            letterSpacing: 0.5,
                            color: colors.primary,
                          ),
                        ),
                      ],
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(
                          horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(
                        color: colors.surfaceMuted,
                        borderRadius: AppRadius.pillBorder,
                        border: Border.all(color: colors.border),
                      ),
                      child: Text(
                        todayClasses.isEmpty ? 'FREE DAY' : 'COMPLETED',
                        style: TextStyle(
                          fontSize: 10,
                          fontWeight: FontWeight.bold,
                          color: colors.textMuted,
                          letterSpacing: 0.5,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: AppSpacing.sm),
                Text(
                  todayClasses.isEmpty
                      ? 'No classes scheduled today'
                      : 'No more classes scheduled today',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: colors.textPrimary,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  todayClasses.isEmpty
                      ? 'Enjoy your day off or review the weekly timetable.'
                      : 'All scheduled teaching sessions for today have concluded.',
                  style: TextStyle(
                    color: colors.textSecondary,
                    fontSize: 13,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  'Current Time: $currentFormattedTime',
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                    color: colors.textMuted,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.md),
        ],

        // UP NEXT Card (when an upcoming class exists)
        if (nextUpcomingClass != null) ...[
          GlassCard(
            variant: GlassCardVariant.standard,
            padding: const EdgeInsets.all(AppSpacing.cardInnerPadding),
            borderColor: colors.accent.withValues(alpha: 0.35),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Row(
                      children: [
                        Icon(Icons.upcoming_rounded,
                            size: 16, color: colors.accent),
                        const SizedBox(width: 6),
                        Text(
                          'UP NEXT',
                          style: typography.titleMedium.copyWith(
                            fontWeight: FontWeight.bold,
                            color: colors.accentStrong,
                            fontSize: 13,
                            letterSpacing: 0.5,
                          ),
                        ),
                      ],
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(
                          horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(
                        color: colors.accent.withValues(alpha: 0.12),
                        borderRadius: AppRadius.pillBorder,
                        border: Border.all(
                            color: colors.accent.withValues(alpha: 0.3)),
                      ),
                      child: Text(
                        'UPCOMING',
                        style: TextStyle(
                          fontSize: 10,
                          fontWeight: FontWeight.bold,
                          color: colors.accentStrong,
                          letterSpacing: 0.5,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: AppSpacing.sm),
                Text(
                  nextUpcomingClass.subjectName,
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: colors.textPrimary,
                  ),
                  softWrap: true,
                ),
                if (nextUpcomingClass.subjectCode.isNotEmpty) ...[
                  const SizedBox(height: 2),
                  Text(
                    'Code: ${nextUpcomingClass.subjectCode}',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: colors.textMuted,
                    ),
                  ),
                ],
                const SizedBox(height: 8),
                Wrap(
                  spacing: 12,
                  runSpacing: 6,
                  children: [
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.school_outlined,
                            size: 14, color: colors.textMuted),
                        const SizedBox(width: 4),
                        Text(
                          nextUpcomingClass.className,
                          style: TextStyle(
                              fontSize: 12,
                              color: colors.textSecondary,
                              fontWeight: FontWeight.w500),
                        ),
                      ],
                    ),
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.tag_rounded,
                            size: 14, color: colors.textMuted),
                        const SizedBox(width: 4),
                        Text(
                          'Period ${nextUpcomingClass.periodNumber}',
                          style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.bold,
                              color: colors.primary),
                        ),
                      ],
                    ),
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.schedule_rounded,
                            size: 14, color: colors.textMuted),
                        const SizedBox(width: 4),
                        Text(
                          '${TimezoneUtils.format24hTo12h(nextUpcomingClass.startTime)} - ${TimezoneUtils.format24hTo12h(nextUpcomingClass.endTime)}',
                          style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w600,
                              color: colors.textPrimary),
                        ),
                      ],
                    ),
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.person_outline_rounded,
                            size: 14, color: colors.textMuted),
                        const SizedBox(width: 4),
                        Text(
                          'Faculty: ${nextUpcomingClass.facultyName?.isNotEmpty == true ? nextUpcomingClass.facultyName! : facultyName}',
                          style: TextStyle(
                              fontSize: 12,
                              color: colors.textSecondary,
                              fontWeight: FontWeight.w500),
                        ),
                      ],
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.md),
        ],

        // Compact "View Timetable →" Action Button
        SizedBox(
          width: double.infinity,
          child: OutlinedButton.icon(
            style: OutlinedButton.styleFrom(
              foregroundColor: colors.primary,
              side: BorderSide(
                  color: colors.primary.withValues(alpha: 0.35), width: 1.2),
              padding: const EdgeInsets.symmetric(vertical: 12),
              shape: RoundedRectangleBorder(
                  borderRadius: AppRadius.pillBorder),
            ),
            icon: const Icon(Icons.calendar_today_rounded, size: 16),
            label: const Text(
              'View Timetable →',
              style: TextStyle(
                fontWeight: FontWeight.bold,
                fontSize: 13,
                letterSpacing: 0.3,
              ),
            ),
            onPressed: navigateToTimetable,
          ),
        ),
        const SizedBox(height: AppSpacing.md),
      ],
    );
  }
'''

patched = (
    norm.replace(target_next_class, replacement_next_class)
        .replace(target_call, replacement_call)
        .replace(target_body, replacement_body)
)

# Insert method_to_add before _buildScheduleCard
schedule_card_marker = "  Widget _buildScheduleCard("
assert schedule_card_marker in patched, "schedule_card_marker not found"
patched = patched.replace(schedule_card_marker, method_to_add + "\n" + schedule_card_marker)

with open('mobile/lib/faculty/screens/faculty_dashboard_screen.dart', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(patched)
print("Updated mobile/lib/faculty/screens/faculty_dashboard_screen.dart successfully!")
