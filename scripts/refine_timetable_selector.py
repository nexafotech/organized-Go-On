path = 'mobile/lib/hod/screens/hod_dashboard_screen.dart'
with open(path, 'r', encoding='utf-8') as f:
    c = f.read()

c_unix = c.replace('\r\n', '\n')

old_selector = """        Container(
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
        ),"""

new_selector = """        Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
            border: Border(bottom: BorderSide(color: isDark ? colors.border : const Color(0xFFDCCFBF))),
          ),
          child: Row(
            children: [
              Expanded(
                child: ChoiceChip(
                  visualDensity: VisualDensity.compact,
                  padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),
                  avatar: Icon(
                    Icons.domain_rounded,
                    size: 15,
                    color: (_isDepartmentTimetable && !_isMyTeachingTimetable)
                        ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0))
                        : colors.textSecondary,
                  ),
                  label: Center(
                    child: Text(
                      'Department (${classes.length})',
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  selected: _isDepartmentTimetable && !_isMyTeachingTimetable,
                  selectedColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                  labelStyle: TextStyle(
                    fontSize: 11,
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
              ),
              const SizedBox(width: 6),
              Expanded(
                child: ChoiceChip(
                  visualDensity: VisualDensity.compact,
                  padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),
                  avatar: Icon(
                    Icons.school_rounded,
                    size: 15,
                    color: (!_isDepartmentTimetable && !_isMyTeachingTimetable)
                        ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0))
                        : colors.textSecondary,
                  ),
                  label: const Center(
                    child: Text(
                      'Individual Class',
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  selected: !_isDepartmentTimetable && !_isMyTeachingTimetable,
                  selectedColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                  labelStyle: TextStyle(
                    fontSize: 11,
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
              ),
              if (myTeaching != null && myTeaching.allAssignments.isNotEmpty) ...[
                const SizedBox(width: 6),
                ChoiceChip(
                  visualDensity: VisualDensity.compact,
                  padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),
                  avatar: Icon(
                    Icons.person_pin_rounded,
                    size: 15,
                    color: _isMyTeachingTimetable
                        ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0))
                        : colors.textSecondary,
                  ),
                  label: Text('Mine (${myTeaching.allAssignments.length})'),
                  selected: _isMyTeachingTimetable,
                  selectedColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                  labelStyle: TextStyle(
                    fontSize: 11,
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
        ),"""

assert old_selector in c_unix, "old_selector not found"
c_unix = c_unix.replace(old_selector, new_selector)

with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(c_unix)

print("Updated timetable top selector to responsive Row")
