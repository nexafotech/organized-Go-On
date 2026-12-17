import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/theme/app_tokens.dart';
import '../../models/hod_models.dart';
import '../../services/hod_service.dart';

class HodSubstitutionSheet extends StatefulWidget {
  const HodSubstitutionSheet({Key? key}) : super(key: key);

  @override
  State<HodSubstitutionSheet> createState() => _HodSubstitutionSheetState();
}

class _HodSubstitutionSheetState extends State<HodSubstitutionSheet> {
  int _currentStep = 0;
  int? _selectedAbsentFacultyId;
  String _dateMode = 'single'; // 'single', 'range', 'multiple'
  final List<String> _selectedDates = [];
  String _reason = 'Faculty personal/medical absence';
  late final TextEditingController _reasonController;

  List<AffectedPeriodModel> _affectedPeriods = [];
  final Map<int, int> _assignedSubstitutes = {}; // periodIndex -> substituteFacultyId
  final Map<int, List<AvailableSubstituteModel>> _periodAvailableSubstitutes = {};
  bool _isLoading = false;

  @override
  void initState() {
    super.initState();
    _reasonController = TextEditingController(text: _reason);
    final todayStr = DateTime.now().toIso8601String().split('T')[0];
    _selectedDates.add(todayStr);
  }

  @override
  void dispose() {
    _reasonController.dispose();
    super.dispose();
  }

  Future<void> _pickSingleDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: DateTime.now(),
      firstDate: DateTime.now().subtract(const Duration(days: 7)),
      lastDate: DateTime.now().add(const Duration(days: 90)),
    );
    if (picked != null) {
      setState(() {
        _selectedDates.clear();
        _selectedDates.add(picked.toIso8601String().split('T')[0]);
      });
    }
  }

  Future<void> _pickDateRange() async {
    final picked = await showDateRangePicker(
      context: context,
      firstDate: DateTime.now().subtract(const Duration(days: 7)),
      lastDate: DateTime.now().add(const Duration(days: 90)),
    );
    if (picked != null) {
      final list = <String>[];
      var curr = picked.start;
      while (!curr.isAfter(picked.end)) {
        list.add(curr.toIso8601String().split('T')[0]);
        curr = curr.add(const Duration(days: 1));
      }
      setState(() {
        _selectedDates.clear();
        _selectedDates.addAll(list);
      });
    }
  }

  Future<void> _addIndividualDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: DateTime.now(),
      firstDate: DateTime.now().subtract(const Duration(days: 7)),
      lastDate: DateTime.now().add(const Duration(days: 90)),
    );
    if (picked != null) {
      final dateStr = picked.toIso8601String().split('T')[0];
      if (!_selectedDates.contains(dateStr)) {
        setState(() {
          _selectedDates.add(dateStr);
          _selectedDates.sort();
        });
      }
    }
  }

  Future<void> _loadPeriods() async {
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
      _assignedSubstitutes.clear();
      for (int i = 0; i < periods.length; i++) {
        if (periods[i].alreadySubstituted && periods[i].existingSubstituteId != null) {
          _assignedSubstitutes[i] = periods[i].existingSubstituteId!;
        }
      }
      _currentStep = 1;
    });
  }

  Future<void> _submitSubstitutions() async {
    if (_selectedAbsentFacultyId == null || _assignedSubstitutes.isEmpty) return;
    setState(() => _isLoading = true);

    final assignments = <Map<String, dynamic>>[];
    for (int i = 0; i < _affectedPeriods.length; i++) {
      final subId = _assignedSubstitutes[i];
      if (subId != null) {
        final p = _affectedPeriods[i];
        assignments.add({
          'date': p.date,
          'period_id': p.periodId,
          'class_id': p.classId,
          'subject_id': p.subjectId,
          'timetable_entry_id': p.timetableEntryId,
          'substitute_faculty_id': subId,
          'reason': _reason,
        });
      }
    }

    if (assignments.isEmpty) {
      setState(() => _isLoading = false);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please select at least one substitute faculty assignment.')),
      );
      return;
    }

    final success = await Provider.of<HodService>(context, listen: false).createSubstitutions(
      absentFacultyId: _selectedAbsentFacultyId!,
      assignments: assignments,
    );

    setState(() => _isLoading = false);

    if (mounted) {
      if (success) {
        Navigator.pop(context);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Successfully assigned ${assignments.length} substitution(s)!')),
        );
      } else {
        final err = Provider.of<HodService>(context, listen: false).errorMessage;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(err ?? 'Failed to create substitutions.')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final isDark = colors.isDark;
    final hodService = Provider.of<HodService>(context);
    final facultyList = hodService.facultyList;

    final mediaQuery = MediaQuery.of(context);
    return SafeArea(
      top: false,
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxHeight: mediaQuery.size.height * 0.85,
        ),
        child: Container(
          padding: EdgeInsets.fromLTRB(
            AppSpacing.md,
            AppSpacing.md,
            AppSpacing.md,
            AppSpacing.md + mediaQuery.viewInsets.bottom,
          ),
          decoration: BoxDecoration(
            color: colors.surfaceElevated,
            borderRadius: const BorderRadius.vertical(top: Radius.circular(20)),
          ),
          child: _isLoading
              ? const SizedBox(
                  height: 220,
                  child: Center(child: CircularProgressIndicator()),
                )
              : Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          _currentStep == 0
                              ? 'Arrange Faculty Substitution'
                              : 'Assign Substitutes (${_affectedPeriods.length} Periods)',
                          style: TextStyle(
                            fontSize: 17,
                            fontWeight: FontWeight.bold,
                            color: colors.textPrimary,
                          ),
                        ),
                        IconButton(
                          icon: const Icon(Icons.close),
                          onPressed: () => Navigator.pop(context),
                        ),
                      ],
                    ),
                    const Divider(),
                    Flexible(
                      child: _currentStep == 0
                          ? _buildStep0Config(colors, isDark, facultyList)
                          : _buildStep1Assignments(colors, isDark, facultyList),
                    ),
                    const SizedBox(height: 16),
                    Row(
                      children: [
                        if (_currentStep > 0)
                          Expanded(
                            child: OutlinedButton(
                              onPressed: () => setState(() => _currentStep = 0),
                              child: const Text('Back'),
                            ),
                          ),
                        if (_currentStep > 0) const SizedBox(width: 10),
                        Expanded(
                          flex: 2,
                          child: ElevatedButton(
                            onPressed: _currentStep == 0
                                ? _loadPeriods
                                : _submitSubstitutions,
                            style: ElevatedButton.styleFrom(
                              backgroundColor: colors.primary,
                              foregroundColor: colors.onPrimary,
                              padding: const EdgeInsets.symmetric(vertical: 14),
                            ),
                            child: Text(_currentStep == 0
                                ? 'Find Affected Periods'
                                : 'Confirm & Notify Substitutes'),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
        ),
      ),
    );
  }

  Widget _buildStep0Config(AppColors colors, bool isDark, List<HodFacultyItem> facultyList) {
    return SingleChildScrollView(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // 1. Select absent faculty
          Text('1. Select Absent Faculty Member *', style: TextStyle(fontWeight: FontWeight.bold, color: colors.textPrimary)),
          const SizedBox(height: 6),
          DropdownButtonFormField<int>(
            initialValue: _selectedAbsentFacultyId,
            isExpanded: true,
            decoration: InputDecoration(
              hintText: 'Choose absent faculty member...',
              filled: true,
              fillColor: colors.surfaceMuted,
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide(color: colors.border)),
              enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide(color: colors.border)),
            ),
            items: facultyList
                .map((f) => DropdownMenuItem(
                      value: f.id,
                      child: Text('${f.fullName} (${f.employeeId})', overflow: TextOverflow.ellipsis),
                    ))
                .toList(),
            onChanged: (val) => setState(() => _selectedAbsentFacultyId = val),
          ),
          const SizedBox(height: 16),

          // 2. Select Date Mode (All 3 methods)
          Text('2. Date Selection Mode *', style: TextStyle(fontWeight: FontWeight.bold, color: colors.textPrimary)),
          const SizedBox(height: 6),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              ChoiceChip(
                label: const Text('Single Date'),
                selected: _dateMode == 'single',
                selectedColor: colors.primary,
                labelStyle: TextStyle(color: _dateMode == 'single' ? colors.onPrimary : colors.textPrimary),
                onSelected: (val) {
                  if (val) {
                    setState(() => _dateMode = 'single');
                    _pickSingleDate();
                  }
                },
              ),
              ChoiceChip(
                label: const Text('Date Range'),
                selected: _dateMode == 'range',
                selectedColor: colors.primary,
                labelStyle: TextStyle(color: _dateMode == 'range' ? colors.onPrimary : colors.textPrimary),
                onSelected: (val) {
                  if (val) {
                    setState(() => _dateMode = 'range');
                    _pickDateRange();
                  }
                },
              ),
              ChoiceChip(
                label: const Text('Multiple Individual Dates'),
                selected: _dateMode == 'multiple',
                selectedColor: colors.primary,
                labelStyle: TextStyle(color: _dateMode == 'multiple' ? colors.onPrimary : colors.textPrimary),
                onSelected: (val) {
                  if (val) setState(() => _dateMode = 'multiple');
                },
              ),
            ],
          ),
          const SizedBox(height: 10),

          // Display selected dates chips
          Text('Selected Dates (${_selectedDates.length}):', style: TextStyle(fontSize: 12, color: colors.textSecondary)),
          const SizedBox(height: 6),
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: [
              ..._selectedDates.map((d) => Chip(
                    label: Text(d, style: const TextStyle(fontSize: 12)),
                    deleteIcon: _selectedDates.length > 1 ? const Icon(Icons.close, size: 14) : null,
                    onDeleted: _selectedDates.length > 1 ? () => setState(() => _selectedDates.remove(d)) : null,
                  )),
              if (_dateMode == 'multiple')
                ActionChip(
                  avatar: const Icon(Icons.add, size: 16),
                  label: const Text('Add Date'),
                  onPressed: _addIndividualDate,
                ),
            ],
          ),
          const SizedBox(height: 16),

          // Reason
          Text('3. Reason for Absence', style: TextStyle(fontWeight: FontWeight.bold, color: colors.textPrimary)),
          const SizedBox(height: 6),
          TextField(
            controller: _reasonController,
            decoration: InputDecoration(
              filled: true,
              fillColor: colors.surfaceMuted,
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide(color: colors.border)),
              enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide(color: colors.border)),
            ),
            onChanged: (val) => _reason = val,
          ),
        ],
      ),
    );
  }

  Widget _buildStep1Assignments(AppColors colors, bool isDark, List<HodFacultyItem> facultyList) {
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
        final candidates = _periodAvailableSubstitutes[idx] ?? [];

        final selectedCandidate = candidates.firstWhere(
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
            color: isDark ? colors.surfaceElevated : colors.surfaceMuted,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: currentSub != null ? colors.present : (isDark ? colors.border : const Color(0xFFDCCFBF)),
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
                        decoration: BoxDecoration(color: isDark ? colors.surfaceTint : const Color(0xFF2B1A13), borderRadius: BorderRadius.circular(6)),
                        child: Text(
                          p.periodName,
                          style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: isDark ? colors.textPrimary : Colors.white),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(p.date, style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary)),
                    ],
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: isDark ? colors.surfaceTint : const Color(0xFF4A3428),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      p.className,
                      style: TextStyle(fontSize: 10, color: isDark ? colors.textPrimary : Colors.white, fontWeight: FontWeight.bold),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              Text(
                'Subject: ${p.subjectName}',
                style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: colors.textPrimary),
              ),
              if (p.alreadySubstituted && p.existingSubstituteName != null) ...[
                const SizedBox(height: 6),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  decoration: BoxDecoration(
                    color: colors.warningBg,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: colors.warning.withValues(alpha: 0.45)),
                  ),
                  child: Row(
                    children: [
                      Icon(Icons.info_outline, size: 16, color: colors.warning),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          'Currently Assigned Substitute: ${p.existingSubstituteName}',
                          style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: colors.warning),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 8),
              DropdownButtonFormField<int>(
                initialValue: currentSub,
                isExpanded: true,
                dropdownColor: isDark ? colors.surfaceElevated : colors.surface,
                style: TextStyle(fontSize: 12.5, color: colors.textPrimary),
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
                              ? (s.isRecommended ? colors.warning : colors.present)
                              : colors.error,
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
                      'Ready to substitute • ${selectedCandidate.department != null && selectedCandidate.department!.isNotEmpty ? "${selectedCandidate.department} • " : ""}${selectedCandidate.dailyWorkloadPeriods} classes on this date',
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
  }
}
