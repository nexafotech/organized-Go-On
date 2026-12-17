import re

def patch_substitution_sheet():
    path = "mobile/lib/hod/screens/hod_substitution_sheet.dart"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add _periodAvailableSubstitutes to state
    old_state = "final Map<int, int> _assignedSubstitutes = {}; // periodIndex -> substituteFacultyId"
    new_state = """final Map<int, int> _assignedSubstitutes = {}; // periodIndex -> substituteFacultyId
  final Map<int, List<AvailableSubstituteModel>> _periodAvailableSubstitutes = {};"""
    assert old_state in content, "State variable marker not found"
    content = content.replace(old_state, new_state, 1)

    # 2. Update _loadPeriods to fetch available substitutes
    old_load = """  Future<void> _loadPeriods() async {
    if (_selectedAbsentFacultyId == null || _selectedDates.isEmpty) return;
    setState(() => _isLoading = true);

    final hodService = Provider.of<HodService>(context, listen: false);
    final periods = await hodService.fetchAffectedPeriods(
      facultyId: _selectedAbsentFacultyId!,
      dates: _selectedDates,
    );

    setState(() {
      _isLoading = false;
      _affectedPeriods = periods;
      _currentStep = 1;
    });
  }"""

    new_load = """  Future<void> _loadPeriods() async {
    if (_selectedAbsentFacultyId == null || _selectedDates.isEmpty) return;
    setState(() => _isLoading = true);

    final hodService = Provider.of<HodService>(context, listen: false);
    final periods = await hodService.fetchAffectedPeriods(
      facultyId: _selectedAbsentFacultyId!,
      dates: _selectedDates,
    );

    final Map<int, List<AvailableSubstituteModel>> subsMap = {};
    for (int i = 0; i < periods.length; i++) {
      final p = periods[i];
      final subs = await hodService.fetchAvailableSubstitutes(
        date: p.date,
        periodId: p.periodId,
        absentFacultyId: _selectedAbsentFacultyId!,
      );
      subsMap[i] = subs;
    }

    setState(() {
      _isLoading = false;
      _affectedPeriods = periods;
      _periodAvailableSubstitutes.clear();
      _periodAvailableSubstitutes.addAll(subsMap);
      _currentStep = 1;
    });
  }"""

    assert old_load in content, "_loadPeriods not found"
    content = content.replace(old_load, new_load, 1)

    # 3. Update _buildStep1Assignments to use dynamic available substitutes
    old_step1 = """  Widget _buildStep1Assignments(AppColors colors, bool isDark, List<HodFacultyItem> facultyList) {
    if (_affectedPeriods.isEmpty) {
      return Center(
        child: Text('No timetable periods found for this faculty on the selected date(s).', style: TextStyle(color: colors.textSecondary)),
      );
    }

    return ListView.separated(
      itemCount: _affectedPeriods.length,
      separatorBuilder: (_, __) => const SizedBox(height: 10),
      itemBuilder: (context, idx) {
        final p = _affectedPeriods[idx];
        final currentSub = _assignedSubstitutes[idx];

        return Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: currentSub != null ? Colors.green : (isDark ? colors.border : const Color(0xFFDCCFBF))),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text('${p.date} • ${p.periodName}', style: TextStyle(fontWeight: FontWeight.bold, color: colors.textPrimary)),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                    decoration: BoxDecoration(color: const Color(0xFF2B1A13), borderRadius: BorderRadius.circular(4)),
                    child: Text(p.className, style: const TextStyle(fontSize: 10, color: Colors.white, fontWeight: FontWeight.bold)),
                  ),
                ],
              ),
              Text(p.subjectName, style: TextStyle(fontSize: 13, color: colors.textPrimary)),
              const SizedBox(height: 8),
              DropdownButtonFormField<int>(
                initialValue: currentSub,
                decoration: InputDecoration(
                  labelText: 'Assign Substitute Faculty',
                  filled: true,
                  fillColor: isDark ? colors.surfaceElevated : Colors.white,
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
                  contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                ),
                items: facultyList
                    .where((f) => f.id != _selectedAbsentFacultyId)
                    .map((f) => DropdownMenuItem(value: f.id, child: Text(f.fullName)))
                    .toList(),
                onChanged: (val) {
                  setState(() {
                    if (val != null) _assignedSubstitutes[idx] = val;
                  });
                },
              ),
            ],
          ),
        );
      },
    );
  }"""

    new_step1 = """  Widget _buildStep1Assignments(AppColors colors, bool isDark, List<HodFacultyItem> facultyList) {
    if (_affectedPeriods.isEmpty) {
      return Center(
        child: Text('No timetable periods found for this faculty on the selected date(s).', style: TextStyle(color: colors.textSecondary)),
      );
    }

    return ListView.separated(
      itemCount: _affectedPeriods.length,
      separatorBuilder: (_, __) => const SizedBox(height: 10),
      itemBuilder: (context, idx) {
        final p = _affectedPeriods[idx];
        final currentSub = _assignedSubstitutes[idx];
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
                .toList();

        final selectedCandidate = dynamicSubs.firstWhere(
          (s) => s.facultyId == currentSub,
          orElse: () => AvailableSubstituteModel(
            facultyId: 0,
            employeeId: '',
            fullName: '',
            isAvailable: true,
            conflictReason: null,
            dailyWorkloadPeriods: 0,
            isRecommended: false,
          ),
        );

        return Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: currentSub != null ? Colors.green.shade600 : (isDark ? colors.border : const Color(0xFFDCCFBF)),
              width: currentSub != null ? 1.5 : 1.0,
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
                        decoration: BoxDecoration(color: const Color(0xFF2B1A13), borderRadius: BorderRadius.circular(6)),
                        child: Text(
                          p.periodName,
                          style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFFFFF8F0)),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(p.date, style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary)),
                    ],
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: isDark ? colors.surfaceElevated : const Color(0xFF4A3428),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      p.className,
                      style: const TextStyle(fontSize: 10, color: Color(0xFFFFF8F0), fontWeight: FontWeight.bold),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              Text(
                'Subject: ${p.subjectName}',
                style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: colors.textPrimary),
              ),
              const SizedBox(height: 8),
              DropdownButtonFormField<int>(
                initialValue: currentSub,
                isExpanded: true,
                decoration: InputDecoration(
                  labelText: 'Assign Verified Substitute Faculty',
                  hintText: 'Select an available faculty candidate...',
                  filled: true,
                  fillColor: isDark ? colors.surfaceElevated : Colors.white,
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
                  contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                ),
                items: candidates.map((s) {
                  return DropdownMenuItem<int>(
                    value: s.facultyId,
                    enabled: s.isAvailable,
                    child: Row(
                      children: [
                        Icon(
                          s.isAvailable
                              ? (s.isRecommended ? Icons.star_rounded : Icons.check_circle_rounded)
                              : Icons.block_rounded,
                          size: 16,
                          color: s.isAvailable
                              ? (s.isRecommended ? Colors.amber.shade800 : Colors.green)
                              : Colors.red.shade400,
                        ),
                        const SizedBox(width: 6),
                        Expanded(
                          child: Text(
                            s.isAvailable
                                ? '${s.fullName}${s.isRecommended ? " (Recommended - ${s.dailyWorkloadPeriods} cls)" : " (Available - ${s.dailyWorkloadPeriods} cls)"}'
                                : '${s.fullName} [CLASH: ${s.conflictReason ?? "Busy"}]',
                            style: TextStyle(
                              fontSize: 12,
                              color: s.isAvailable ? colors.textPrimary : colors.textSecondary.withValues(alpha: 0.6),
                              fontWeight: s.isRecommended ? FontWeight.bold : FontWeight.normal,
                            ),
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                      ],
                    ),
                  );
                }).toList(),
                onChanged: (val) {
                  setState(() {
                    if (val != null) _assignedSubstitutes[idx] = val;
                  });
                },
              ),
              if (selectedCandidate.facultyId > 0 && selectedCandidate.isAvailable) ...[
                const SizedBox(height: 6),
                Row(
                  children: [
                    const Icon(Icons.verified_rounded, size: 14, color: Colors.green),
                    const SizedBox(width: 4),
                    Text(
                      'Ready to substitute • ${selectedCandidate.dailyWorkloadPeriods} classes on this date',
                      style: const TextStyle(fontSize: 11, color: Colors.green, fontWeight: FontWeight.bold),
                    ),
                  ],
                ),
              ],
            ],
          ),
        );
      },
    );
  }"""

    assert old_step1 in content, "_buildStep1Assignments not found"
    content = content.replace(old_step1, new_step1, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Successfully patched hod_substitution_sheet.dart")

if __name__ == "__main__":
    patch_substitution_sheet()
