import re

# ---------------------------------------------------------
# 1. mobile/lib/faculty/screens/faculty_dashboard_screen.dart
# ---------------------------------------------------------
with open('mobile/lib/faculty/screens/faculty_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

# Add substitute badge in Active Class Slot card
target_active = '''                if (activeSlot.subjectCode.isNotEmpty) ...[
                  const SizedBox(height: 2),
                  Text(
                    'Code: ${activeSlot.subjectCode}',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: colors.onHeroSecondary,
                    ),
                  ),
                ],'''

replacement_active = '''                if (activeSlot.subjectCode.isNotEmpty) ...[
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
                if (activeSlot.isSubstituteDuty) ...[
                  const SizedBox(height: 6),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                    decoration: BoxDecoration(
                      color: Colors.amber.withValues(alpha: 0.2),
                      borderRadius: AppRadius.pillBorder,
                      border: Border.all(color: Colors.amber, width: 1),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(Icons.swap_horiz_rounded, size: 14, color: Colors.amber),
                        const SizedBox(width: 6),
                        Text(
                          'SUBSTITUTE DUTY (Scheduled: ${activeSlot.originalFacultyName ?? "Regular Faculty"})',
                          style: const TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.bold,
                            color: Colors.amber,
                            letterSpacing: 0.5,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],'''

if target_active in text:
    text = text.replace(target_active, replacement_active, 1)
    print('Updated activeSlot card in faculty_dashboard_screen.dart!')
else:
    print('target_active not found!')

# Add substitute badge in UP NEXT card
target_upnext = '''                if (nextUpcomingClass.subjectCode.isNotEmpty) ...[
                  const SizedBox(height: 2),
                  Text(
                    'Code: ${nextUpcomingClass.subjectCode}',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: colors.textMuted,
                    ),
                  ),
                ],'''

replacement_upnext = '''                if (nextUpcomingClass.subjectCode.isNotEmpty) ...[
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
                if (nextUpcomingClass.isSubstituteDuty) ...[
                  const SizedBox(height: 6),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: Colors.amber.withValues(alpha: 0.15),
                      borderRadius: AppRadius.pillBorder,
                      border: Border.all(color: Colors.amber.withValues(alpha: 0.4)),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(Icons.swap_horiz_rounded, size: 12, color: Colors.amber),
                        const SizedBox(width: 4),
                        Text(
                          'SUBSTITUTE DUTY (Scheduled: ${nextUpcomingClass.originalFacultyName ?? "Regular Faculty"})',
                          style: const TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.bold,
                            color: Colors.amber,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],'''

if target_upnext in text:
    text = text.replace(target_upnext, replacement_upnext, 1)
    print('Updated nextUpcomingClass card in faculty_dashboard_screen.dart!')
else:
    print('target_upnext not found!')

with open('mobile/lib/faculty/screens/faculty_dashboard_screen.dart', 'w', encoding='utf-8') as f:
    f.write(text)


# ---------------------------------------------------------
# 2. mobile/lib/faculty/screens/faculty_attendance_screen.dart
# ---------------------------------------------------------
with open('mobile/lib/faculty/screens/faculty_attendance_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

target_period_card = '''          // Subject Name & Code
          Text(
            '${period.subjectName} (${period.subjectCode})',
            style: typography.titleMedium.copyWith(
              fontWeight: FontWeight.bold,
              color: colors.textPrimary,
            ),
            softWrap: true,
          ),'''

replacement_period_card = '''          // Subject Name & Code
          Text(
            '${period.subjectName} (${period.subjectCode})',
            style: typography.titleMedium.copyWith(
              fontWeight: FontWeight.bold,
              color: colors.textPrimary,
            ),
            softWrap: true,
          ),
          if (period.isSubstituteDuty) ...[
            const SizedBox(height: 6),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              decoration: BoxDecoration(
                color: Colors.amber.withValues(alpha: 0.15),
                borderRadius: AppRadius.smallBorder,
                border: Border.all(color: Colors.amber.withValues(alpha: 0.4)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.swap_horiz_rounded, size: 15, color: Colors.amber),
                  const SizedBox(width: 6),
                  Expanded(
                    child: Text(
                      'SUBSTITUTE DUTY: Assigned for ${period.originalFacultyName ?? "Scheduled Faculty"}',
                      style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.amber),
                    ),
                  ),
                ],
              ),
            ),
          ] else if (period.isSubstitutedOut) ...[
            const SizedBox(height: 6),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              decoration: BoxDecoration(
                color: colors.surfaceMuted,
                borderRadius: AppRadius.smallBorder,
                border: Border.all(color: colors.border),
              ),
              child: Row(
                children: [
                  Icon(Icons.person_off_rounded, size: 15, color: colors.textMuted),
                  const SizedBox(width: 6),
                  Expanded(
                    child: Text(
                      'SUBSTITUTED OUT: Assigned to ${period.substituteFacultyName ?? "Substitute"}',
                      style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: colors.textMuted),
                    ),
                  ),
                ],
              ),
            ),
          ],'''

if target_period_card in text:
    text = text.replace(target_period_card, replacement_period_card, 1)
    print('Updated _buildPeriodCard in faculty_attendance_screen.dart!')
else:
    print('target_period_card not found!')

with open('mobile/lib/faculty/screens/faculty_attendance_screen.dart', 'w', encoding='utf-8') as f:
    f.write(text)


# ---------------------------------------------------------
# 3. mobile/lib/hod/screens/hod_substitution_sheet.dart
# ---------------------------------------------------------
with open('mobile/lib/hod/screens/hod_substitution_sheet.dart', 'r', encoding='utf-8') as f:
    text = f.read()

# In _loadPeriods, initialize _assignedSubstitutes from alreadySubstituted
target_load_periods = '''    setState(() {
      _isLoading = false;
      _affectedPeriods = periods;
      _periodAvailableSubstitutes.clear();
      _periodAvailableSubstitutes.addAll(subsMap);
      _currentStep = 1;
    });'''

replacement_load_periods = '''    setState(() {
      _isLoading = false;
      _affectedPeriods = periods;
      _periodAvailableSubstitutes.clear();
      _periodAvailableSubstitutes.addAll(subsMap);
      _assignedSubstitutes.clear();
      for (int i = 0; i < periods.length; i++) {
        if (periods[i].alreadySubstituted && periods[i].existingSubstituteId != null) {
          _assignedSubstitutes[i] = periods[i].existingSubstituteId!;
        }
      }
      _currentStep = 1;
    });'''

if target_load_periods in text:
    text = text.replace(target_load_periods, replacement_load_periods, 1)
    print('Updated _loadPeriods in hod_substitution_sheet.dart!')
else:
    print('target_load_periods not found!')

# In Step 1 UI, remove the dummy fallback that marked all faculty as available
target_candidates = '''        final currentSub = _assignedSubstitutes[idx];
        final dynamicSubs = _periodAvailableSubstitutes[idx] ?? [];

        // Fallback to faculty list if dynamic subs empty
        final candidates = dynamicSubs.isNotEmpty
            ? dynamicSubs
            : facultyList
                .where((f) => f.id != _selectedAbsentFacultyId)
                .map((f) => AvailableSubstituteModel(
                      facultyId: f.id,
                      employeeId: f.employeeId,
                      fullName: f.fullName,
                      isAvailable: true,
                      conflictReason: null,
                      dailyWorkloadPeriods: 0,
                      isRecommended: false,
                    ))
                .toList();'''

replacement_candidates = '''        final currentSub = _assignedSubstitutes[idx];
        final candidates = _periodAvailableSubstitutes[idx] ?? [];'''

if target_candidates in text:
    text = text.replace(target_candidates, replacement_candidates, 1)
    print('Removed dummy fallback in hod_substitution_sheet.dart!')
else:
    print('target_candidates not found!')

# Add alreadySubstituted indicator before the dropdown in each period card
target_period_header = '''              Text(
                'Subject: ${p.subjectName}',
                style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: colors.textPrimary),
              ),
              const SizedBox(height: 8),'''

replacement_period_header = '''              Text(
                'Subject: ${p.subjectName}',
                style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: colors.textPrimary),
              ),
              if (p.alreadySubstituted && p.existingSubstituteName != null) ...[
                const SizedBox(height: 6),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  decoration: BoxDecoration(
                    color: Colors.amber.withValues(alpha: 0.15),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: Colors.amber.withValues(alpha: 0.4)),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.info_outline, size: 16, color: Colors.amber),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          'Currently Assigned Substitute: ${p.existingSubstituteName}',
                          style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: Colors.amber),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 8),'''

if target_period_header in text:
    text = text.replace(target_period_header, replacement_period_header, 1)
    print('Added alreadySubstituted indicator in hod_substitution_sheet.dart!')
else:
    print('target_period_header not found!')

with open('mobile/lib/hod/screens/hod_substitution_sheet.dart', 'w', encoding='utf-8') as f:
    f.write(text)


# ---------------------------------------------------------
# 4. mobile/lib/student/screens/student_timetable_screen.dart
# ---------------------------------------------------------
with open('mobile/lib/student/screens/student_timetable_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

target_student_card = '''              Text(
                item.facultyName != null
                    ? 'Faculty: ${item.facultyName}'
                    : 'Faculty: Faculty assignment pending',
                style: TextStyle(
                  fontSize: 11,
                  color: colors.onHeroSecondary,
                ),
              ),'''

replacement_student_card = '''              Text(
                item.facultyName != null
                    ? 'Faculty: ${item.facultyName}'
                    : 'Faculty: Faculty assignment pending',
                style: TextStyle(
                  fontSize: 11,
                  color: colors.onHeroSecondary,
                ),
              ),
              if (item.isSubstituted) ...[
                const SizedBox(height: 4),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                  decoration: BoxDecoration(
                    color: Colors.amber.withValues(alpha: 0.2),
                    borderRadius: BorderRadius.circular(4),
                    border: Border.all(color: Colors.amber.withValues(alpha: 0.5)),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(Icons.swap_horiz_rounded, size: 12, color: Colors.amber),
                      const SizedBox(width: 4),
                      Text(
                        'Substitute Class (Regular: ${item.originalFacultyName ?? "Scheduled"})',
                        style: const TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: Colors.amber),
                      ),
                    ],
                  ),
                ),
              ],'''

if target_student_card in text:
    text = text.replace(target_student_card, replacement_student_card, 1)
    print('Updated student_timetable_screen.dart!')
else:
    print('target_student_card not found!')

with open('mobile/lib/student/screens/student_timetable_screen.dart', 'w', encoding='utf-8') as f:
    f.write(text)

print('All mobile screens updated successfully!')
