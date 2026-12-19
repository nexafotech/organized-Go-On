with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

c1_old = """              ChoiceChip(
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
                ),"""

c1_new = """              ChoiceChip(
                avatar: Icon(
                  Icons.person_pin_rounded,
                  size: 16,
                  color: _isMyTeachingTimetable ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textSecondary,
                ),
                label: Text('My Classes (${myTeaching?.allAssignments.length ?? 0})'),
                selected: _isMyTeachingTimetable,
                selectedColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                labelStyle: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.bold,
                  color: _isMyTeachingTimetable ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textPrimary,
                ),"""

assert c1_old in text, 'c1_old not found'
text = text.replace(c1_old, c1_new, 1)

c2_old = """              ChoiceChip(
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
                ),"""

c2_new = """              ChoiceChip(
                avatar: Icon(
                  Icons.domain_rounded,
                  size: 16,
                  color: !_isMyTeachingTimetable ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textSecondary,
                ),
                label: Text('All Department (${classes.length})'),
                selected: !_isMyTeachingTimetable,
                selectedColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                labelStyle: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.bold,
                  color: !_isMyTeachingTimetable ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textPrimary,
                ),"""

assert c2_old in text, 'c2_old not found'
text = text.replace(c2_old, c2_new, 1)

p_old = """                                  decoration: BoxDecoration(
                                    color: const Color(0xFF2B1A13),
                                    borderRadius: BorderRadius.circular(6),
                                  ),
                                  child: Text(
                                    'P$pNumber',
                                    style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFFFFF8F0)),
                                  ),"""

p_new = """                                  decoration: BoxDecoration(
                                    color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                                    borderRadius: BorderRadius.circular(6),
                                  ),
                                  child: Text(
                                    'P$pNumber',
                                    style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0)),
                                  ),"""

assert p_old in text, 'p_old not found'
text = text.replace(p_old, p_new, 1)

sub_old = "Text('Substitute: ${s.substituteFacultyName}', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: Color(0xFF2B1A13))),"
sub_new = "Text('Substitute: ${s.substituteFacultyName}', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: isDark ? colors.textPrimary : const Color(0xFF2B1A13))),"
assert sub_old in text, 'sub_old not found'
text = text.replace(sub_old, sub_new, 1)

live_old = """              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(
                  color: const Color(0xFF2B1A13),
                  borderRadius: BorderRadius.circular(4),
                ),
                child: Text(
                  item.className,"""

live_new = """              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(
                  color: isDark ? colors.surfaceElevated : const Color(0xFF2B1A13),
                  borderRadius: BorderRadius.circular(4),
                ),
                child: Text(
                  item.className,"""

assert live_old in text, 'live_old not found'
text = text.replace(live_old, live_new, 1)

with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'w', encoding='utf-8') as f:
    f.write(text)

print('Cleaned up remaining occurrences in hod_dashboard_screen.dart successfully!')
