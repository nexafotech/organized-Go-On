import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/network/api_client.dart';
import '../../core/theme/app_theme.dart';
import '../../core/theme/app_tokens.dart';
import '../../core/utils/file_saver.dart';
import '../../services/hod_service.dart';
import '../../utils/timezone_utils.dart';

enum HodReportCategory { faculty, student }

class HodDepartmentReportsScreen extends StatefulWidget {
  final String department;
  final HodReportCategory initialCategory;

  const HodDepartmentReportsScreen({
    super.key,
    required this.department,
    this.initialCategory = HodReportCategory.faculty,
  });

  @override
  State<HodDepartmentReportsScreen> createState() =>
      _HodDepartmentReportsScreenState();
}

class _HodDepartmentReportsScreenState
    extends State<HodDepartmentReportsScreen> {
  late HodReportCategory _category;

  Map<String, dynamic>? _filterOptions;
  bool _isLoadingOptions = false;

  // Faculty Details state
  String _facReportType = 'attendance'; // 'attendance' | 'substitutions'
  int? _facId; // null == All Faculty
  String? _facAcademicYear;
  int? _facSubjectId;
  String _facPeriodPreset = 'this_month'; // today | this_week | this_month | custom
  late DateTime _facFromDate;
  late DateTime _facToDate;
  String _facAttStatus = 'All';
  String _facSubStatus = 'All Statuses';
  bool _facSubAllDates = true;
  String? _facValidationError;
  bool _isLoadingFac = false;
  String? _facError;
  Map<String, dynamic>? _facPreview;

  // Student Details state
  String? _stuAcademicYear;
  String? _stuYear;
  int? _stuClassId;
  String? _stuSemester;
  String? _stuSection;
  int? _stuId; // null == All Department Students
  String _stuPeriod = 'today'; // today | this_week | this_month | custom | overall
  late DateTime _stuFromDate;
  late DateTime _stuToDate;
  String _stuStatus = 'All';
  bool _stuBelow75Only = false;
  bool _shortageExpanded = false;
  bool _isLoadingTodayAbs = false;
  String? _todayAbsError;
  Map<String, dynamic>? _todayAbsData;
  final TextEditingController _stuSearchCtrl = TextEditingController();
  String? _stuValidationError;
  bool _isLoadingStu = false;
  String? _stuError;
  Map<String, dynamic>? _stuPreview;

  bool _isExporting = false;

  @override
  void initState() {
    super.initState();
    _category = widget.initialCategory;
    final today = TimezoneUtils.todayIst();
    _facToDate = today;
    _facFromDate = DateTime(today.year, today.month, 1);
    _stuToDate = today;
    _stuFromDate = today;

    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadInitialData();
    });
  }

  @override
  void dispose() {
    _stuSearchCtrl.dispose();
    super.dispose();
  }

  String _isoDate(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

  Future<void> _loadInitialData() async {
    final hodService = Provider.of<HodService>(context, listen: false);
    setState(() => _isLoadingOptions = true);
    final opts = await hodService.fetchReportFilterOptions();
    if (!mounted) return;
    setState(() {
      _filterOptions = opts;
      _isLoadingOptions = false;
    });
    await Future.wait([
      _applyFacultyFilters(),
      _applyStudentFilters(),
    ]);
  }

  String? _validateDates(DateTime from, DateTime to, {bool allowFuture = false}) {
    final today = TimezoneUtils.todayIst();
    final f = DateTime(from.year, from.month, from.day);
    final t = DateTime(to.year, to.month, to.day);
    final td = DateTime(today.year, today.month, today.day);
    if (t.isBefore(f)) {
      return 'Start date cannot be later than End date.';
    }
    if (!allowFuture && (f.isAfter(td) || t.isAfter(td))) {
      return 'Future dates cannot be included in historical attendance reports.';
    }
    return null;
  }

  Future<void> _applyFacultyFilters() async {
    final bool useDates =
        _facReportType != 'substitutions' || !_facSubAllDates;
    if (useDates) {
      final err = _validateDates(
        _facFromDate,
        _facToDate,
        allowFuture: _facReportType == 'substitutions',
      );
      if (err != null) {
        setState(() => _facValidationError = err);
        return;
      }
    }
    setState(() {
      _facValidationError = null;
      _isLoadingFac = true;
      _facError = null;
    });
    try {
      final hodService = Provider.of<HodService>(context, listen: false);
      final data = await hodService.fetchFacultyReportPreview(
        reportType: _facReportType,
        fromDate: useDates ? _isoDate(_facFromDate) : null,
        toDate: useDates ? _isoDate(_facToDate) : null,
        period: _facReportType == 'attendance' ? _facPeriodPreset : null,
        facultyId: _facId,
        academicYear: _facAcademicYear,
        subjectId: _facSubjectId,
        status: _facReportType == 'substitutions' ? _facSubStatus : _facAttStatus,
      );
      if (!mounted) return;
      setState(() {
        _facPreview = data;
        _isLoadingFac = false;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _facError = e.message;
        _isLoadingFac = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _facError = 'Unable to load faculty report: $e';
        _isLoadingFac = false;
      });
    }
  }

  void _clearFacultyFilters() {
    final today = TimezoneUtils.todayIst();
    setState(() {
      _facId = null;
      _facAcademicYear = null;
      _facSubjectId = null;
      _facPeriodPreset = 'this_month';
      _facSubAllDates = true;
      _facToDate = today;
      _facFromDate = DateTime(today.year, today.month, 1);
      _facAttStatus = 'All';
      _facSubStatus = 'All Statuses';
      _facValidationError = null;
    });
    _applyFacultyFilters();
  }

  Future<void> _applyStudentFilters() async {
    if (_stuPeriod == 'custom') {
      final err = _validateDates(_stuFromDate, _stuToDate, allowFuture: false);
      if (err != null) {
        setState(() => _stuValidationError = err);
        return;
      }
    }
    setState(() {
      _stuValidationError = null;
      _isLoadingStu = true;
      _stuError = null;
    });
    try {
      final hodService = Provider.of<HodService>(context, listen: false);
      final effectivePeriod =
          (_stuBelow75Only && _stuPeriod == 'today') ? 'overall' : _stuPeriod;
      final data = await hodService.fetchStudentReportPreview(
        period: effectivePeriod,
        fromDate: _stuPeriod == 'custom' ? _isoDate(_stuFromDate) : null,
        toDate: _stuPeriod == 'custom' ? _isoDate(_stuToDate) : null,
        academicYear: _stuAcademicYear,
        year: _stuYear,
        classId: _stuClassId,
        semester: _stuSemester,
        section: _stuSection,
        studentId: _stuId,
        status: _stuStatus,
        below75Only: _stuBelow75Only,
        search: _stuSearchCtrl.text.trim(),
      );
      if (!mounted) return;
      setState(() {
        _stuPreview = data;
        _isLoadingStu = false;
      });
      if (_shortageExpanded) {
        _loadTodayAbsentees();
      }
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _stuError = e.message;
        _isLoadingStu = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _stuError = 'Unable to load student report: $e';
        _isLoadingStu = false;
      });
    }
  }

  Future<void> _loadTodayAbsentees() async {
    if (!mounted) return;
    setState(() {
      _isLoadingTodayAbs = true;
      _todayAbsError = null;
    });
    try {
      final hodService = Provider.of<HodService>(context, listen: false);
      final dynamic raw = await hodService.fetchTodayAbsenteesReport(
        academicYear: _stuAcademicYear,
        year: _stuYear,
        classId: _stuClassId,
        semester: _stuSemester,
        section: _stuSection,
        studentId: _stuId,
        search: _stuSearchCtrl.text.trim(),
      );
      if (!mounted) return;
      setState(() {
        _todayAbsData =
            raw is Map ? Map<String, dynamic>.from(raw) : <String, dynamic>{};
        _isLoadingTodayAbs = false;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _todayAbsError = e.message;
        _isLoadingTodayAbs = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _todayAbsError = 'Unable to verify today\'s absentees: $e';
        _isLoadingTodayAbs = false;
      });
    }
  }

  void _toggleShortageDropdown() {
    final next = !_shortageExpanded;
    setState(() => _shortageExpanded = next);
    if (next) {
      _loadTodayAbsentees();
    }
  }

  void _clearStudentFilters() {
    final today = TimezoneUtils.todayIst();
    setState(() {
      _stuAcademicYear = null;
      _stuYear = null;
      _stuClassId = null;
      _stuSemester = null;
      _stuSection = null;
      _stuId = null;
      _stuPeriod = 'today';
      _stuFromDate = today;
      _stuToDate = today;
      _stuStatus = 'All';
      _stuBelow75Only = false;
      _stuSearchCtrl.clear();
      _stuValidationError = null;
    });
    _applyStudentFilters();
  }

  Future<void> _pickDate({
    required DateTime initial,
    required bool allowFuture,
    required ValueChanged<DateTime> onPicked,
  }) async {
    final today = TimezoneUtils.todayIst();
    final picked = await showDatePicker(
      context: context,
      initialDate: !allowFuture && initial.isAfter(today) ? today : initial,
      firstDate: DateTime(2024, 1, 1),
      lastDate: allowFuture ? DateTime(2030, 12, 31) : today,
    );
    if (picked != null && mounted) {
      onPicked(picked);
    }
  }

  Future<void> _downloadReport(String format) async {
    if (_isExporting) return;
    final hodService = Provider.of<HodService>(context, listen: false);
    final ext = format == 'excel' ? 'xlsx' : 'pdf';
    final mime = format == 'excel'
        ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        : 'application/pdf';

    setState(() => _isExporting = true);
    try {
      List<int> bytes;
      String fileName;

      if (_category == HodReportCategory.faculty) {
        final bool useDates =
            _facReportType != 'substitutions' || !_facSubAllDates;
        if (useDates) {
          final err = _validateDates(
            _facFromDate,
            _facToDate,
            allowFuture: _facReportType == 'substitutions',
          );
          if (err != null) {
            setState(() => _facValidationError = err);
            return;
          }
        }
        bytes = await hodService.downloadFacultyReportBytes(
          format: format,
          reportType: _facReportType,
          fromDate: useDates ? _isoDate(_facFromDate) : null,
          toDate: useDates ? _isoDate(_facToDate) : null,
          period: _facReportType == 'attendance' ? _facPeriodPreset : null,
          facultyId: _facId,
          academicYear: _facAcademicYear,
          subjectId: _facSubjectId,
          status:
              _facReportType == 'substitutions' ? _facSubStatus : _facAttStatus,
        );
        final yr = _facToDate.year;
        fileName = _facReportType == 'substitutions'
            ? 'GOON_Faculty_Substitution_$yr.$ext'
            : 'GOON_Faculty_Attendance_$yr.$ext';
      } else {
        if (_stuPeriod == 'custom') {
          final err = _validateDates(_stuFromDate, _stuToDate);
          if (err != null) {
            setState(() => _stuValidationError = err);
            return;
          }
        }
        final effectivePeriod =
            (_stuBelow75Only && _stuPeriod == 'today') ? 'overall' : _stuPeriod;
        bytes = await hodService.downloadStudentReportBytes(
          format: format,
          period: effectivePeriod,
          fromDate: _stuPeriod == 'custom' ? _isoDate(_stuFromDate) : null,
          toDate: _stuPeriod == 'custom' ? _isoDate(_stuToDate) : null,
          academicYear: _stuAcademicYear,
          year: _stuYear,
          classId: _stuClassId,
          semester: _stuSemester,
          section: _stuSection,
          studentId: _stuId,
          status: _stuStatus,
          below75Only: _stuBelow75Only,
          search: _stuSearchCtrl.text.trim(),
        );
        if (_stuBelow75Only) {
          fileName = 'GOON_Students_Below_75_Percent.$ext';
        } else if (effectivePeriod == 'today') {
          fileName = 'GOON_Student_Attendance_Today.$ext';
        } else if (effectivePeriod == 'this_week') {
          fileName = 'GOON_Student_Attendance_This_Week.$ext';
        } else if (effectivePeriod == 'this_month') {
          fileName = 'GOON_Student_Attendance_This_Month.$ext';
        } else {
          fileName =
              'GOON_Student_Attendance_${_isoDate(_stuFromDate)}_${_isoDate(_stuToDate)}.$ext';
        }
      }

      if (!mounted) return;
      final res = await saveFile(bytes, fileName, mimeType: mime);
      if (!mounted) return;
      if (res.success) {
        ScaffoldMessenger.of(context).clearSnackBars();
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: const Color(0xFF16A34A),
            behavior: SnackBarBehavior.floating,
            margin: const EdgeInsets.fromLTRB(16, 0, 16, 78),
            duration: const Duration(seconds: 3),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${format.toUpperCase()} downloaded: ${res.fileName}',
                  style: const TextStyle(
                      fontWeight: FontWeight.bold, color: Colors.white),
                ),
                Text(
                  'Saved to: ${res.destinationDisplay}',
                  style: const TextStyle(fontSize: 11, color: Colors.white70),
                ),
              ],
            ),
            action: res.canOpen
                ? SnackBarAction(
                    label: 'OPEN',
                    textColor: Colors.yellowAccent,
                    onPressed: () => openFile(res, mimeType: mime),
                  )
                : null,
          ),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: Colors.red,
            content: Text(res.errorMessage ?? 'Unable to save $fileName'),
          ),
        );
      }
    } on ApiException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(backgroundColor: Colors.red, content: Text(e.message)),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
            backgroundColor: Colors.red,
            content: Text('Export failed: $e')),
      );
    } finally {
      if (mounted) setState(() => _isExporting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final isDark = colors.isDark;
    final isWide = MediaQuery.of(context).size.width >= 760;

    return Scaffold(
      backgroundColor: colors.background,
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Department Reports',
              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 18),
            ),
            Text(
              widget.department,
              style: TextStyle(fontSize: 11, color: colors.textSecondary),
            ),
          ],
        ),
        backgroundColor: colors.surfaceElevated,
        foregroundColor: colors.textPrimary,
        elevation: 0,
        actions: [
          IconButton(
            tooltip: 'Refresh Data',
            icon: const Icon(Icons.refresh_rounded),
            onPressed: _isLoadingOptions
                ? null
                : () {
                    if (_category == HodReportCategory.faculty) {
                      _applyFacultyFilters();
                    } else {
                      _applyStudentFilters();
                    }
                  },
          ),
        ],
      ),
      body: Column(
        children: [
          _buildCategoryHeader(colors, isDark),
          Expanded(
            child: _isLoadingOptions && _filterOptions == null
                ? const Center(child: CircularProgressIndicator())
                : RefreshIndicator(
                    color: colors.primary,
                    onRefresh: () => _category == HodReportCategory.faculty
                        ? _applyFacultyFilters()
                        : _applyStudentFilters(),
                    child: ListView(
                      key: ValueKey('reports_list_${_category.name}'),
                      padding: EdgeInsets.fromLTRB(
                        isWide ? AppSpacing.lg : AppSpacing.sm,
                        AppSpacing.sm,
                        isWide ? AppSpacing.lg : AppSpacing.sm,
                        AppSpacing.lg,
                      ),
                      children: [
                        if (_category == HodReportCategory.faculty) ...[
                          _buildFacultyFiltersCard(colors, isDark, isWide),
                          const SizedBox(height: 12),
                          _buildFacultyPreviewSection(colors, isDark, isWide),
                        ] else ...[
                          _buildStudentFiltersCard(colors, isDark, isWide),
                          const SizedBox(height: 12),
                          _buildStudentPreviewSection(colors, isDark, isWide),
                        ],
                        const SizedBox(height: 16),
                        _buildBottomExportBar(colors, isDark),
                      ],
                    ),
                  ),
          ),
        ],
      ),
    );
  }

  Widget _buildCategoryHeader(AppColors colors, bool isDark) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: colors.surfaceElevated,
        border: Border(bottom: BorderSide(color: colors.border)),
      ),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 640),
          child: Row(
            children: [
              Expanded(
                child: _CategoryTabButton(
                  key: const ValueKey('reports_tab_faculty'),
                  label: 'Faculty Details',
                  icon: Icons.badge_outlined,
                  selected: _category == HodReportCategory.faculty,
                  colors: colors,
                  isDark: isDark,
                  onTap: () => setState(() => _category = HodReportCategory.faculty),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: _CategoryTabButton(
                  key: const ValueKey('reports_tab_student'),
                  label: 'Student Details',
                  icon: Icons.groups_outlined,
                  selected: _category == HodReportCategory.student,
                  colors: colors,
                  isDark: isDark,
                  onTap: () => setState(() => _category = HodReportCategory.student),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  // ───────────────────────────────────────────────────────────────────────────
  // FACULTY DETAILS UI
  // ───────────────────────────────────────────────────────────────────────────

  Widget _buildFacultyFiltersCard(AppColors colors, bool isDark, bool isWide) {
    final facultyList =
        List<Map<String, dynamic>>.from(_filterOptions?['faculty'] ?? []);
    final academicYears =
        List<String>.from(_filterOptions?['academic_years'] ?? []);
    final subjectsList =
        List<Map<String, dynamic>>.from(_filterOptions?['subjects'] ?? []);
    final attStatuses = List<String>.from(
        _filterOptions?['attendance_statuses'] ??
            ['All', 'Present', 'Absent', 'On-Duty', 'Pending']);
    final subStatuses = List<String>.from(
        _filterOptions?['substitution_statuses'] ??
            ['All Statuses', 'CONFIRMED', 'CANCELLED']);

    final facValues = facultyList.map((f) => f['id'] as int?).toSet();
    final safeFacId = (_facId != null && facValues.contains(_facId)) ? _facId : null;
    final safeAcadYear =
        (_facAcademicYear != null && academicYears.contains(_facAcademicYear))
            ? _facAcademicYear
            : null;
    final subjIds = subjectsList.map((s) => s['id'] as int?).toSet();
    final safeSubjId =
        (_facSubjectId != null && subjIds.contains(_facSubjectId))
            ? _facSubjectId
            : null;

    return _SectionCard(
      colors: colors,
      isDark: isDark,
      title: 'Faculty Report Filters',
      subtitle: 'Filter faculty attendance sessions or substitution history across ${widget.department}',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              ChoiceChip(
                key: const ValueKey('fac_type_attendance'),
                label: const Text('Faculty Attendance Details'),
                selected: _facReportType == 'attendance',
                selectedColor: colors.primary,
                labelStyle: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                  color: _facReportType == 'attendance'
                      ? colors.onPrimary
                      : colors.textPrimary,
                ),
                onSelected: (_) {
                  setState(() => _facReportType = 'attendance');
                  _applyFacultyFilters();
                },
              ),
              ChoiceChip(
                key: const ValueKey('fac_type_substitutions'),
                label: const Text('Faculty Substitution Details'),
                selected: _facReportType == 'substitutions',
                selectedColor: colors.primary,
                labelStyle: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                  color: _facReportType == 'substitutions'
                      ? colors.onPrimary
                      : colors.textPrimary,
                ),
                onSelected: (_) {
                  setState(() => _facReportType = 'substitutions');
                  _applyFacultyFilters();
                },
              ),
            ],
          ),
          const SizedBox(height: 12),
          LayoutBuilder(
            builder: (ctx, c) {
              final cols = c.maxWidth >= 900 ? 4 : (c.maxWidth >= 560 ? 2 : 1);
              final itemW = (c.maxWidth - (cols - 1) * 10) / cols;
              return Wrap(
                spacing: 10,
                runSpacing: 10,
                children: [
                  SizedBox(
                    width: itemW,
                    child: _DropdownBox<int?>(
                      label: 'Faculty Scope',
                      value: safeFacId,
                      colors: colors,
                      items: [
                        const DropdownMenuItem<int?>(
                          value: null,
                          child: Text('All Faculty', overflow: TextOverflow.ellipsis),
                        ),
                        ...facultyList.map((f) => DropdownMenuItem<int?>(
                              value: f['id'] as int,
                              child: Text(
                                '${f['full_name']} (${f['employee_id'] ?? ''})',
                                overflow: TextOverflow.ellipsis,
                              ),
                            )),
                      ],
                      onChanged: (v) => setState(() => _facId = v),
                    ),
                  ),
                  SizedBox(
                    width: itemW,
                    child: _DropdownBox<String?>(
                      label: 'Academic Year',
                      value: safeAcadYear,
                      colors: colors,
                      items: [
                        const DropdownMenuItem<String?>(
                          value: null,
                          child: Text('All Academic Years'),
                        ),
                        ...academicYears.map((y) => DropdownMenuItem<String?>(
                              value: y,
                              child: Text(y, overflow: TextOverflow.ellipsis),
                            )),
                      ],
                      onChanged: (v) => setState(() => _facAcademicYear = v),
                    ),
                  ),
                  SizedBox(
                    width: itemW,
                    child: _DropdownBox<int?>(
                      label: 'Subject',
                      value: safeSubjId,
                      colors: colors,
                      items: [
                        const DropdownMenuItem<int?>(
                          value: null,
                          child: Text('All Subjects'),
                        ),
                        ...subjectsList.map((s) => DropdownMenuItem<int?>(
                              value: s['id'] as int,
                              child: Text(
                                '${(s['code'] ?? '').toString().isNotEmpty ? '[${s['code']}] ' : ''}${s['name']}',
                                overflow: TextOverflow.ellipsis,
                              ),
                            )),
                      ],
                      onChanged: (v) => setState(() => _facSubjectId = v),
                    ),
                  ),
                  SizedBox(
                    width: itemW,
                    child: _facReportType == 'substitutions'
                        ? _DropdownBox<String>(
                            label: 'Substitution Status',
                            value: subStatuses.contains(_facSubStatus)
                                ? _facSubStatus
                                : subStatuses.first,
                            colors: colors,
                            items: subStatuses
                                .map((s) => DropdownMenuItem<String>(
                                      value: s,
                                      child: Text(s == 'CONFIRMED'
                                          ? 'CONFIRMED (Completed)'
                                          : s),
                                    ))
                                .toList(),
                            onChanged: (v) =>
                                setState(() => _facSubStatus = v ?? 'All Statuses'),
                          )
                        : _DropdownBox<String>(
                            label: 'Attendance Status',
                            value: attStatuses.contains(_facAttStatus)
                                ? _facAttStatus
                                : attStatuses.first,
                            colors: colors,
                            items: attStatuses
                                .map((s) => DropdownMenuItem<String>(
                                      value: s,
                                      child: Text(s),
                                    ))
                                .toList(),
                            onChanged: (v) =>
                                setState(() => _facAttStatus = v ?? 'All'),
                          ),
                  ),
                ],
              );
            },
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              if (_facReportType == 'substitutions')
                ChoiceChip(
                  label: const Text('All Dates', style: TextStyle(fontSize: 11)),
                  selected: _facSubAllDates,
                  selectedColor: colors.primary,
                  labelStyle: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                    color: _facSubAllDates ? colors.onPrimary : colors.textPrimary,
                  ),
                  onSelected: (_) {
                    setState(() => _facSubAllDates = true);
                    _applyFacultyFilters();
                  },
                ),
              _DateChipButton(
                label: 'From: ${_isoDate(_facFromDate)}',
                colors: colors,
                onTap: () => _pickDate(
                  initial: _facFromDate,
                  allowFuture: _facReportType == 'substitutions',
                  onPicked: (d) => setState(() {
                    _facPeriodPreset = 'custom';
                    _facSubAllDates = false;
                    _facFromDate = d;
                  }),
                ),
              ),
              _DateChipButton(
                label: 'To: ${_isoDate(_facToDate)}',
                colors: colors,
                onTap: () => _pickDate(
                  initial: _facToDate,
                  allowFuture: _facReportType == 'substitutions',
                  onPicked: (d) => setState(() {
                    _facPeriodPreset = 'custom';
                    _facSubAllDates = false;
                    _facToDate = d;
                  }),
                ),
              ),
              ActionChip(
                label: const Text('Today', style: TextStyle(fontSize: 11)),
                onPressed: () {
                  final td = TimezoneUtils.todayIst();
                  setState(() {
                    _facPeriodPreset = 'today';
                    _facSubAllDates = false;
                    _facFromDate = td;
                    _facToDate = td;
                  });
                },
              ),
              ActionChip(
                label: const Text('This Week', style: TextStyle(fontSize: 11)),
                onPressed: () {
                  final td = TimezoneUtils.todayIst();
                  setState(() {
                    _facPeriodPreset = 'this_week';
                    _facSubAllDates = false;
                    _facFromDate = td.subtract(Duration(days: td.weekday - 1));
                    _facToDate = td;
                  });
                },
              ),
              ActionChip(
                label: const Text('This Month', style: TextStyle(fontSize: 11)),
                onPressed: () {
                  final td = TimezoneUtils.todayIst();
                  setState(() {
                    _facPeriodPreset = 'this_month';
                    _facSubAllDates = false;
                    _facFromDate = DateTime(td.year, td.month, 1);
                    _facToDate = td;
                  });
                },
              ),
            ],
          ),
          if (_facValidationError != null) ...[
            const SizedBox(height: 8),
            _ErrorBanner(message: _facValidationError!, colors: colors),
          ],
          const SizedBox(height: 12),
          Wrap(
            spacing: 10,
            runSpacing: 8,
            children: [
              ElevatedButton.icon(
                key: const ValueKey('fac_apply_btn'),
                onPressed: _isLoadingFac ? null : _applyFacultyFilters,
                icon: const Icon(Icons.filter_alt_rounded, size: 17),
                label: const Text('Apply Filters'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: colors.primary,
                  foregroundColor: colors.onPrimary,
                ),
              ),
              OutlinedButton.icon(
                key: const ValueKey('fac_clear_btn'),
                onPressed: _isLoadingFac ? null : _clearFacultyFilters,
                icon: const Icon(Icons.clear_all_rounded, size: 17),
                label: const Text('Clear Filters'),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildFacultyPreviewSection(
      AppColors colors, bool isDark, bool isWide) {
    if (_isLoadingFac) {
      return const Padding(
        padding: EdgeInsets.all(32),
        child: Center(child: CircularProgressIndicator()),
      );
    }
    if (_facError != null) {
      return _ErrorBanner(message: _facError!, colors: colors);
    }
    final data = _facPreview;
    if (data == null) {
      return const SizedBox.shrink();
    }

    if (_facReportType == 'substitutions') {
      final records = List<Map<String, dynamic>>.from(data['records'] ?? []);
      return Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _KpiRow(
            colors: colors,
            isDark: isDark,
            items: [
              _KpiItem('Total Substitutions', '${data['total_records'] ?? 0}',
                  colors.primary),
              _KpiItem('Confirmed', '${data['confirmed_count'] ?? 0}',
                  const Color(0xFF16A34A)),
              _KpiItem('Cancelled', '${data['cancelled_count'] ?? 0}',
                  const Color(0xFFDC2626)),
              if ((data['pending_count'] ?? 0) > 0)
                _KpiItem('Pending', '${data['pending_count']}',
                    const Color(0xFFD97706)),
            ],
          ),
          const SizedBox(height: 12),
          _SectionCard(
            colors: colors,
            isDark: isDark,
            title: 'Faculty Substitution Details',
            subtitle:
                '${data['from_date']} to ${data['to_date']} • ${records.length} record(s)',
            child: records.isEmpty
                ? _EmptyNotice(
                    message:
                        'No faculty substitution records matched the selected filters.',
                    colors: colors,
                  )
                : isWide
                    ? _ResponsiveTable(
                        colors: colors,
                        columns: const [
                          'Faculty / Original',
                          'Substitute Faculty',
                          'Subject',
                          'Class & Section',
                          'Date',
                          'Period & Time',
                          'Reason',
                          'Status',
                        ],
                        rows: records
                            .map((r) => [
                                  '${r['absent_faculty'] ?? '—'}',
                                  '${r['substitute_faculty'] ?? '—'}',
                                  '${r['subject_name'] ?? '—'}',
                                  '${r['class_name'] ?? '—'} (${r['section'] ?? '—'})',
                                  '${r['date'] ?? '—'}',
                                  '${r['period'] ?? '—'} (${r['start_time'] ?? '—'} - ${r['end_time'] ?? '—'})',
                                  '${r['reason'] ?? '—'}',
                                  '${r['status'] ?? '—'}',
                                ])
                            .toList(),
                      )
                    : Column(
                        children: records
                            .map((r) => _MobileRecordCard(
                                  colors: colors,
                                  title:
                                      '${r['absent_faculty'] ?? '—'} → ${r['substitute_faculty'] ?? '—'}',
                                  badge: '${r['status'] ?? '—'}',
                                  badgeColor: r['status'] == 'CONFIRMED'
                                      ? const Color(0xFF16A34A)
                                      : const Color(0xFFDC2626),
                                  lines: [
                                    'Subject: ${r['subject_name'] ?? '—'}',
                                    'Class: ${r['class_name'] ?? '—'} • Section: ${r['section'] ?? '—'}',
                                    'Date: ${r['date'] ?? '—'} • ${r['period'] ?? '—'} (${r['start_time'] ?? '—'} - ${r['end_time'] ?? '—'})',
                                    if ((r['reason'] ?? '').toString().isNotEmpty &&
                                        r['reason'] != '—')
                                      'Reason: ${r['reason']}',
                                  ],
                                ))
                            .toList(),
                      ),
          ),
        ],
      );
    }

    // Faculty Attendance Details
    final sum = Map<String, dynamic>.from(data['summary'] ?? {});
    final summaries =
        List<Map<String, dynamic>>.from(data['faculty_summaries'] ?? []);
    final records = List<Map<String, dynamic>>.from(data['records'] ?? []);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _KpiRow(
          colors: colors,
          isDark: isDark,
          items: [
            _KpiItem('Faculty', '${sum['total_faculty'] ?? 0}', colors.primary),
            _KpiItem('Present Sessions', '${sum['present_sessions'] ?? 0}',
                const Color(0xFF16A34A)),
            _KpiItem('On-Duty Cover', '${sum['on_duty_sessions'] ?? 0}',
                const Color(0xFF2563EB)),
            _KpiItem('Absent / Sub Out', '${sum['absent_sessions'] ?? 0}',
                const Color(0xFFDC2626)),
            _KpiItem('Unmarked', '${sum['pending_sessions'] ?? 0}',
                const Color(0xFFD97706)),
            _KpiItem(
              'Avg Attendance',
              '${(sum['average_attendance_percentage'] ?? 0.0).toStringAsFixed(1)}%',
              colors.primary,
            ),
          ],
        ),
        const SizedBox(height: 12),
        _SectionCard(
          colors: colors,
          isDark: isDark,
          title: 'Faculty Attendance Summary',
          subtitle: '${data['from_date']} to ${data['to_date']}',
          child: summaries.isEmpty
              ? _EmptyNotice(
                  message: 'No faculty matched the selected filters.',
                  colors: colors,
                )
              : isWide
                  ? _ResponsiveTable(
                      colors: colors,
                      columns: const [
                        'Faculty Name',
                        'Faculty ID',
                        'Department',
                        'Working Days',
                        'Present Days',
                        'Absent Days',
                        'On-Duty Days',
                        'Unmarked',
                        'Attendance %',
                        'Dates',
                      ],
                      rows: summaries
                          .map((f) => [
                                '${f['faculty_name'] ?? '—'}',
                                '${f['employee_id'] ?? '—'}',
                                '${f['department'] ?? '—'}',
                                '${f['total_working_days'] ?? 0}',
                                '${f['present_days'] ?? 0}',
                                '${f['absent_days'] ?? 0}',
                                '${f['on_duty_days'] ?? 0}',
                                '${f['pending_sessions'] ?? 0}',
                                '${(f['attendance_percentage'] ?? 0.0).toStringAsFixed(1)}%',
                                '${f['dates_summary'] ?? '—'}',
                              ])
                          .toList(),
                    )
                  : Column(
                      children: summaries
                          .map((f) => _MobileRecordCard(
                                colors: colors,
                                title:
                                    '${f['faculty_name'] ?? '—'} (${f['employee_id'] ?? '—'})',
                                badge:
                                    '${(f['attendance_percentage'] ?? 0.0).toStringAsFixed(1)}%',
                                badgeColor: (f['attendance_percentage'] ?? 0) >= 75
                                    ? const Color(0xFF16A34A)
                                    : const Color(0xFFDC2626),
                                lines: [
                                  'Working Days: ${f['total_working_days']} • Present: ${f['present_days']} • Absent: ${f['absent_days']} • OD: ${f['on_duty_days']}',
                                  'Sessions Conducted/OD: ${(f['present_sessions'] ?? 0) + (f['on_duty_sessions'] ?? 0)} / ${f['total_sessions']} (Unmarked: ${f['pending_sessions']})',
                                  'Recent Dates: ${f['dates_summary'] ?? '—'}',
                                ],
                              ))
                          .toList(),
                    ),
        ),
        const SizedBox(height: 12),
        _SectionCard(
          colors: colors,
          isDark: isDark,
          title: 'Detailed Faculty Session Log',
          subtitle: '${records.length} matching session record(s)',
          child: records.isEmpty
              ? _EmptyNotice(
                  message:
                      'No session attendance logs matched the selected filters.',
                  colors: colors,
                )
              : isWide
                  ? _ResponsiveTable(
                      colors: colors,
                      columns: const [
                        'Date',
                        'Faculty',
                        'ID',
                        'Period',
                        'Class & Section',
                        'Subject',
                        'Status',
                        'Remarks',
                      ],
                      rows: records
                          .map((r) => [
                                '${r['date'] ?? '—'}',
                                '${r['faculty_name'] ?? '—'}',
                                '${r['employee_id'] ?? '—'}',
                                '${r['period'] ?? '—'} (${r['time_slot'] ?? '—'})',
                                '${r['class_name'] ?? '—'} • ${r['section'] ?? '—'}',
                                '${r['subject_name'] ?? '—'}',
                                '${r['status'] ?? '—'}',
                                '${r['remarks'] ?? '—'}',
                              ])
                          .toList(),
                    )
                  : Column(
                      children: records
                          .take(50)
                          .map((r) => _MobileRecordCard(
                                colors: colors,
                                title:
                                    '${r['faculty_name'] ?? '—'} • ${r['date'] ?? '—'}',
                                badge: '${r['status'] ?? '—'}',
                                badgeColor: _statusColor(r['status']),
                                lines: [
                                  '${r['period'] ?? '—'} (${r['time_slot'] ?? '—'}) • ${r['subject_name'] ?? '—'}',
                                  'Class: ${r['class_name'] ?? '—'} (${r['section'] ?? '—'})',
                                  '${r['remarks'] ?? ''}',
                                ],
                              ))
                          .toList(),
                    ),
        ),
      ],
    );
  }

  // ───────────────────────────────────────────────────────────────────────────
  // STUDENT DETAILS UI
  // ───────────────────────────────────────────────────────────────────────────

  Widget _buildStudentFiltersCard(AppColors colors, bool isDark, bool isWide) {
    final academicYears =
        List<String>.from(_filterOptions?['academic_years'] ?? []);
    final yearsList = List<String>.from(_filterOptions?['years'] ?? []);
    final allClasses =
        List<Map<String, dynamic>>.from(_filterOptions?['classes'] ?? []);
    final semestersList = List<String>.from(_filterOptions?['semesters'] ?? []);
    final sectionsList = List<String>.from(_filterOptions?['sections'] ?? []);
    final allStudents =
        List<Map<String, dynamic>>.from(_filterOptions?['students'] ?? []);

    // Dynamically cascade classes & students smoothly without breaking selections
    final filteredClasses = allClasses.where((c) {
      if (_stuAcademicYear != null &&
          c['academic_year'] != _stuAcademicYear) {
        return false;
      }
      if (_stuYear != null && c['year_label'] != _stuYear) {
        return false;
      }
      return true;
    }).toList();

    final filteredStudents = allStudents.where((s) {
      if (_stuAcademicYear != null && s['academic_year'] != _stuAcademicYear) {
        return false;
      }
      if (_stuYear != null && s['year'] != _stuYear) return false;
      if (_stuClassId != null && s['class_id'] != _stuClassId) return false;
      if (_stuSemester != null && s['semester'] != _stuSemester) return false;
      if (_stuSection != null && s['section'] != _stuSection) return false;
      return true;
    }).toList();

    final safeAcadYear =
        (_stuAcademicYear != null && academicYears.contains(_stuAcademicYear))
            ? _stuAcademicYear
            : null;
    final safeYear =
        (_stuYear != null && yearsList.contains(_stuYear)) ? _stuYear : null;
    final safeClassId = (_stuClassId != null &&
            filteredClasses.any((c) => c['id'] == _stuClassId))
        ? _stuClassId
        : null;
    final safeSem =
        (_stuSemester != null && semestersList.contains(_stuSemester))
            ? _stuSemester
            : null;
    final safeSection =
        (_stuSection != null && sectionsList.contains(_stuSection))
            ? _stuSection
            : null;
    final safeStuId =
        (_stuId != null && filteredStudents.any((s) => s['id'] == _stuId))
            ? _stuId
            : null;

    return _SectionCard(
      colors: colors,
      isDark: isDark,
      title: 'Student Selection & Attendance Filters',
      subtitle: 'Combine scope hierarchy, attendance period, status, and Below 75% monitoring',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Clickable Shortage (<75%) Dropdown Option with Today's Absentees
          Material(
            color: _shortageExpanded
                ? colors.primary.withValues(alpha: isDark ? 0.14 : 0.08)
                : (isDark ? colors.surfaceElevated : const Color(0xFFF3ECE4)),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(24),
              side: BorderSide(
                color: _shortageExpanded ? colors.primary : colors.borderStrong,
                width: _shortageExpanded ? 1.4 : 1.0,
              ),
            ),
            clipBehavior: Clip.antiAlias,
            child: InkWell(
              key: const ValueKey('stu_shortage_dropdown_toggle'),
              onTap: _toggleShortageDropdown,
              child: Padding(
                padding:
                    const EdgeInsets.symmetric(horizontal: 16, vertical: 11),
                child: Row(
                  children: [
                    Icon(
                      Icons.assignment_late_outlined,
                      size: 18,
                      color: _shortageExpanded
                          ? colors.primary
                          : colors.textPrimary,
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Shortage (<75%)',
                        style: TextStyle(
                          fontSize: 13.5,
                          fontWeight: FontWeight.w700,
                          color: _shortageExpanded
                              ? colors.primary
                              : colors.textPrimary,
                        ),
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(
                          horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(
                        color: colors.surface.withValues(alpha: 0.75),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: colors.border),
                      ),
                      child: Text(
                        "Today's Absentees",
                        style: TextStyle(
                          fontSize: 10.5,
                          fontWeight: FontWeight.w600,
                          color: colors.textSecondary,
                        ),
                      ),
                    ),
                    const SizedBox(width: 6),
                    AnimatedRotation(
                      turns: _shortageExpanded ? 0.5 : 0.0,
                      duration: const Duration(milliseconds: 200),
                      child: Icon(
                        Icons.keyboard_arrow_down_rounded,
                        key: const ValueKey('stu_shortage_dropdown_arrow'),
                        size: 22,
                        color: _shortageExpanded
                            ? colors.primary
                            : colors.textPrimary,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
          if (_shortageExpanded) ...[
            const SizedBox(height: 10),
            _buildTodayAbsenteesDropdownPanel(colors, isDark, isWide),
          ],
          const SizedBox(height: 10),
          // Dedicated Below 75% Highlight Card (Overall Attendance Shortage Filter)
          Material(
            color: _stuBelow75Only
                ? const Color(0xFFDC2626).withValues(alpha: isDark ? 0.18 : 0.08)
                : (isDark ? colors.surfaceElevated : colors.surfaceMuted),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(12),
              side: BorderSide(
                color: _stuBelow75Only
                    ? const Color(0xFFDC2626)
                    : colors.border,
              ),
            ),
            clipBehavior: Clip.antiAlias,
            child: SwitchListTile(
              key: const ValueKey('stu_below_75_switch'),
              dense: true,
              value: _stuBelow75Only,
              activeThumbColor: const Color(0xFFDC2626),
              secondary: Icon(
                Icons.warning_amber_rounded,
                color: _stuBelow75Only
                    ? const Color(0xFFDC2626)
                    : colors.textSecondary,
              ),
              title: Text(
                'Students Below 75% Attendance (< 75.0%)',
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.bold,
                  color: _stuBelow75Only
                      ? const Color(0xFFDC2626)
                      : colors.textPrimary,
                ),
              ),
              subtitle: Text(
                'Uses AttendancePolicyEngine rules; exact 75.0% students are excluded.',
                style: TextStyle(fontSize: 11, color: colors.textSecondary),
              ),
              onChanged: (v) {
                setState(() {
                  _stuBelow75Only = v;
                  if (v) {
                    _stuPeriod = 'overall';
                  } else if (_stuPeriod == 'overall') {
                    _stuPeriod = 'today';
                  }
                });
                _applyStudentFilters();
              },
            ),
          ),
          const SizedBox(height: 12),
          LayoutBuilder(
            builder: (ctx, c) {
              final cols = c.maxWidth >= 920 ? 3 : (c.maxWidth >= 560 ? 2 : 1);
              final itemW = (c.maxWidth - (cols - 1) * 10) / cols;
              return Wrap(
                spacing: 10,
                runSpacing: 10,
                children: [
                  SizedBox(
                    width: itemW,
                    child: _DropdownBox<String?>(
                      label: 'Academic Year',
                      value: safeAcadYear,
                      colors: colors,
                      items: [
                        const DropdownMenuItem<String?>(
                            value: null, child: Text('All Academic Years')),
                        ...academicYears.map((y) => DropdownMenuItem<String?>(
                            value: y, child: Text(y))),
                      ],
                      onChanged: (v) => setState(() {
                        _stuAcademicYear = v;
                        _stuClassId = null;
                        _stuId = null;
                      }),
                    ),
                  ),
                  SizedBox(
                    width: itemW,
                    child: _DropdownBox<String?>(
                      label: 'Class / Year',
                      value: safeYear,
                      colors: colors,
                      items: [
                        const DropdownMenuItem<String?>(
                            value: null, child: Text('All Years')),
                        ...yearsList.map((y) => DropdownMenuItem<String?>(
                            value: y, child: Text(y))),
                      ],
                      onChanged: (v) => setState(() {
                        _stuYear = v;
                        _stuClassId = null;
                        _stuId = null;
                      }),
                    ),
                  ),
                  SizedBox(
                    width: itemW,
                    child: _DropdownBox<int?>(
                      label: 'Class Section',
                      value: safeClassId,
                      colors: colors,
                      items: [
                        const DropdownMenuItem<int?>(
                            value: null,
                            child: Text('All Department Classes')),
                        ...filteredClasses.map((cl) => DropdownMenuItem<int?>(
                              value: cl['id'] as int,
                              child: Text('${cl['name']}',
                                  overflow: TextOverflow.ellipsis),
                            )),
                      ],
                      onChanged: (v) => setState(() {
                        _stuClassId = v;
                        _stuId = null;
                      }),
                    ),
                  ),
                  SizedBox(
                    width: itemW,
                    child: _DropdownBox<String?>(
                      label: 'Semester',
                      value: safeSem,
                      colors: colors,
                      items: [
                        const DropdownMenuItem<String?>(
                            value: null, child: Text('All Semesters')),
                        ...semestersList.map((s) => DropdownMenuItem<String?>(
                            value: s, child: Text('Semester $s'))),
                      ],
                      onChanged: (v) => setState(() {
                        _stuSemester = v;
                        _stuId = null;
                      }),
                    ),
                  ),
                  SizedBox(
                    width: itemW,
                    child: _DropdownBox<String?>(
                      label: 'Section',
                      value: safeSection,
                      colors: colors,
                      items: [
                        const DropdownMenuItem<String?>(
                            value: null, child: Text('All Sections')),
                        ...sectionsList.map((s) => DropdownMenuItem<String?>(
                            value: s, child: Text(s))),
                      ],
                      onChanged: (v) => setState(() {
                        _stuSection = v;
                        _stuId = null;
                      }),
                    ),
                  ),
                  SizedBox(
                    width: itemW,
                    child: _DropdownBox<int?>(
                      label: 'Student Scope',
                      value: safeStuId,
                      colors: colors,
                      items: [
                        const DropdownMenuItem<int?>(
                            value: null,
                            child: Text('All Department Students')),
                        ...filteredStudents.map((s) => DropdownMenuItem<int?>(
                              value: s['id'] as int,
                              child: Text(
                                '${s['roll_number']} • ${s['full_name']}',
                                overflow: TextOverflow.ellipsis,
                              ),
                            )),
                      ],
                      onChanged: (v) => setState(() => _stuId = v),
                    ),
                  ),
                ],
              );
            },
          ),
          const SizedBox(height: 12),
          Text('Attendance Period',
              style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                  color: colors.textSecondary)),
          const SizedBox(height: 6),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              if (_stuBelow75Only)
                _periodChip('overall', 'Overall (Term)', colors),
              _periodChip('today', 'Today', colors),
              _periodChip('this_week', 'This Week', colors),
              _periodChip('this_month', 'This Month', colors),
              _periodChip('custom', 'Custom Date Range', colors),
            ],
          ),
          if (_stuPeriod == 'custom') ...[
            const SizedBox(height: 10),
            Wrap(
              spacing: 10,
              runSpacing: 8,
              children: [
                _DateChipButton(
                  label: 'Start: ${_isoDate(_stuFromDate)}',
                  colors: colors,
                  onTap: () => _pickDate(
                    initial: _stuFromDate,
                    allowFuture: false,
                    onPicked: (d) => setState(() => _stuFromDate = d),
                  ),
                ),
                _DateChipButton(
                  label: 'End: ${_isoDate(_stuToDate)}',
                  colors: colors,
                  onTap: () => _pickDate(
                    initial: _stuToDate,
                    allowFuture: false,
                    onPicked: (d) => setState(() => _stuToDate = d),
                  ),
                ),
              ],
            ),
          ],
          const SizedBox(height: 12),
          Text('Attendance Status & Search',
              style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                  color: colors.textSecondary)),
          const SizedBox(height: 6),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: ['All', 'Present', 'Absent', 'On-Duty', 'Pending']
                .map((st) => ChoiceChip(
                      key: ValueKey('stu_status_$st'),
                      label: Text(st, style: const TextStyle(fontSize: 12)),
                      selected: _stuStatus == st,
                      selectedColor: colors.primary,
                      labelStyle: TextStyle(
                        fontWeight: FontWeight.w600,
                        color: _stuStatus == st
                            ? colors.onPrimary
                            : colors.textPrimary,
                      ),
                      onSelected: (_) {
                        setState(() => _stuStatus = st);
                        _applyStudentFilters();
                      },
                    ))
                .toList(),
          ),
          const SizedBox(height: 10),
          TextField(
            controller: _stuSearchCtrl,
            decoration: InputDecoration(
              isDense: true,
              prefixIcon: const Icon(Icons.search_rounded, size: 18),
              hintText: 'Filter by student name or register number...',
              filled: true,
              fillColor: colors.surface,
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(10),
                borderSide: BorderSide(color: colors.border),
              ),
            ),
            onSubmitted: (_) => _applyStudentFilters(),
          ),
          if (_stuValidationError != null) ...[
            const SizedBox(height: 8),
            _ErrorBanner(message: _stuValidationError!, colors: colors),
          ],
          const SizedBox(height: 12),
          Wrap(
            spacing: 10,
            runSpacing: 8,
            children: [
              ElevatedButton.icon(
                key: const ValueKey('stu_apply_btn'),
                onPressed: _isLoadingStu ? null : _applyStudentFilters,
                icon: const Icon(Icons.filter_alt_rounded, size: 17),
                label: const Text('Apply Filters'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: colors.primary,
                  foregroundColor: colors.onPrimary,
                ),
              ),
              OutlinedButton.icon(
                key: const ValueKey('stu_clear_btn'),
                onPressed: _isLoadingStu ? null : _clearStudentFilters,
                icon: const Icon(Icons.clear_all_rounded, size: 17),
                label: const Text('Clear Filters'),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildTodayAbsenteesDropdownPanel(
      AppColors colors, bool isDark, bool isWide) {
    final data = _todayAbsData;
    final dateStr = data?['date']?.toString() ?? '';
    final weekday = data?['weekday']?.toString() ?? '';
    final statusCase = data?['status_case']?.toString() ?? '';
    final summary = data?['summary'] is Map
        ? Map<String, dynamic>.from(data!['summary'] as Map)
        : <String, dynamic>{};
    final absentees = (data?['absentees'] as List?)
            ?.map((e) => Map<String, dynamic>.from(e as Map))
            .toList() ??
        [];
    final completedSessions = (data?['completed_sessions'] as List?)
            ?.map((e) => Map<String, dynamic>.from(e as Map))
            .toList() ??
        [];
    final pendingSessions = (data?['pending_sessions'] as List?)
            ?.map((e) => Map<String, dynamic>.from(e as Map))
            .toList() ??
        [];
    final compCount = (summary['completed_sessions_count'] as num?)?.toInt() ??
        completedSessions.length;
    final pendCount = (summary['pending_sessions_count'] as num?)?.toInt() ??
        pendingSessions.length;

    return Container(
      key: const ValueKey('today_absentees_dropdown_section'),
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: colors.primary.withValues(alpha: 0.35)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.person_off_outlined, size: 19, color: colors.primary),
              const SizedBox(width: 8),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      "Today's Absentees",
                      style: TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.bold,
                        color: colors.textPrimary,
                      ),
                    ),
                    if (dateStr.isNotEmpty)
                      Text(
                        '${widget.department} • $dateStr${weekday.isNotEmpty ? ' ($weekday)' : ''}',
                        style: TextStyle(
                          fontSize: 11.5,
                          color: colors.textSecondary,
                        ),
                      ),
                  ],
                ),
              ),
              IconButton(
                tooltip: "Refresh Today's Absentees",
                icon: const Icon(Icons.refresh_rounded, size: 19),
                onPressed: _isLoadingTodayAbs ? null : _loadTodayAbsentees,
              ),
            ],
          ),
          const SizedBox(height: 10),
          if (_isLoadingTodayAbs)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 20),
              child: Center(
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    ),
                    SizedBox(width: 10),
                    Text("Verifying today's faculty attendance submissions..."),
                  ],
                ),
              ),
            )
          else if (_todayAbsError != null)
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _ErrorBanner(message: _todayAbsError!, colors: colors),
                const SizedBox(height: 8),
                OutlinedButton.icon(
                  onPressed: _loadTodayAbsentees,
                  icon: const Icon(Icons.refresh_rounded, size: 16),
                  label: const Text('Retry'),
                ),
              ],
            )
          else if (data != null) ...[
            _KpiRow(
              colors: colors,
              isDark: isDark,
              items: [
                _KpiItem(
                  'Completed',
                  '$compCount',
                  const Color(0xFF16A34A),
                ),
                _KpiItem(
                  'Pending',
                  '$pendCount',
                  const Color(0xFFD97706),
                ),
                _KpiItem(
                  'Absent Students',
                  '${summary['unique_absent_students_count'] ?? absentees.length}',
                  const Color(0xFFDC2626),
                ),
              ],
            ),
            const SizedBox(height: 10),

            // Case B: No completed sessions yet, pending sessions await faculty update
            if (compCount == 0 && pendCount > 0)
              Container(
                key: const ValueKey('today_abs_pending_banner'),
                width: double.infinity,
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: const Color(0xFFD97706)
                      .withValues(alpha: isDark ? 0.16 : 0.09),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(
                      color: const Color(0xFFD97706).withValues(alpha: 0.4)),
                ),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Icon(Icons.pending_actions_rounded,
                        color: Color(0xFFD97706), size: 20),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            "Faculty needs to update today's attendance.",
                            style: TextStyle(
                              fontSize: 13.5,
                              fontWeight: FontWeight.w700,
                              color: colors.textPrimary,
                            ),
                          ),
                          const SizedBox(height: 3),
                          Text(
                            '$pendCount scheduled session(s) have not been submitted yet. Unsubmitted classes are never counted as absent.',
                            style: TextStyle(
                              fontSize: 11.5,
                              color: colors.textSecondary,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              )
            // Case C: Attendance completed and zero absentees recorded
            else if (compCount > 0 && absentees.isEmpty)
              Container(
                key: const ValueKey('today_abs_none_banner'),
                width: double.infinity,
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: const Color(0xFF16A34A)
                      .withValues(alpha: isDark ? 0.16 : 0.08),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(
                      color: const Color(0xFF16A34A).withValues(alpha: 0.4)),
                ),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Icon(Icons.check_circle_outline_rounded,
                        color: Color(0xFF16A34A), size: 20),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'No absentees recorded today.',
                            style: TextStyle(
                              fontSize: 13.5,
                              fontWeight: FontWeight.w700,
                              color: colors.textPrimary,
                            ),
                          ),
                          const SizedBox(height: 3),
                          Text(
                            '$compCount completed session(s) verified with 0 absent students.${pendCount > 0 ? ' ($pendCount session(s) still awaiting faculty submission.)' : ''}',
                            style: TextStyle(
                              fontSize: 11.5,
                              color: colors.textSecondary,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              )
            else if (statusCase == 'NO_CLASSES_TODAY')
              _EmptyNotice(
                message: 'No classes scheduled for today.',
                colors: colors,
              ),

            // Case A: Completed Session Absentees (preserving separate period records)
            if (absentees.isNotEmpty) ...[
              const SizedBox(height: 10),
              Text(
                'Completed Attendance — Absent Students (${absentees.length} record(s))',
                style: TextStyle(
                  fontSize: 12.5,
                  fontWeight: FontWeight.bold,
                  color: colors.textPrimary,
                ),
              ),
              const SizedBox(height: 6),
              isWide
                  ? _ResponsiveTable(
                      colors: colors,
                      columns: const [
                        'Register No',
                        'Student Name',
                        'Class & Year',
                        'Section',
                        'Subject',
                        'Period',
                        'Date',
                        'Faculty',
                        'Status',
                      ],
                      rows: absentees
                          .map((a) => [
                                '${a['roll_number'] ?? '—'}',
                                '${a['student_name'] ?? '—'}',
                                '${a['class_name'] ?? '—'} (${a['year'] ?? '—'})',
                                '${a['section'] ?? '—'}',
                                '${a['subject_name'] ?? '—'}',
                                '${a['period_name'] ?? '—'} (${a['period_time'] ?? '—'})',
                                '${a['attendance_date'] ?? dateStr}',
                                '${a['faculty_name'] ?? '—'}',
                                'Completed',
                              ])
                          .toList(),
                    )
                  : Column(
                      children: absentees
                          .map((a) => _MobileRecordCard(
                                colors: colors,
                                title:
                                    '${a['student_name'] ?? '—'} (${a['roll_number'] ?? '—'})',
                                badge: 'Absent • Completed',
                                badgeColor: const Color(0xFFDC2626),
                                lines: [
                                  'Class: ${a['class_name'] ?? '—'} (${a['year'] ?? '—'} • Sec: ${a['section'] ?? '—'})',
                                  'Subject: ${a['subject_name'] ?? '—'} • ${a['period_name'] ?? '—'} (${a['period_time'] ?? '—'})',
                                  'Date: ${a['attendance_date'] ?? dateStr} • Updated by: ${a['faculty_name'] ?? '—'}',
                                ],
                              ))
                          .toList(),
                    ),
            ],

            // Pending Faculty Updates Breakdown (shown separately whenever any session is pending)
            if (pendCount > 0) ...[
              const SizedBox(height: 10),
              Text(
                'Pending Faculty Updates ($pendCount)',
                style: const TextStyle(
                  fontSize: 12.5,
                  fontWeight: FontWeight.bold,
                  color: Color(0xFFD97706),
                ),
              ),
              const SizedBox(height: 6),
              ...pendingSessions.map(
                (p) => _MobileRecordCard(
                  colors: colors,
                  title:
                      '${p['class_name'] ?? '—'} (${p['year'] ?? '—'} • ${p['section'] ?? '—'})',
                  badge: 'Pending',
                  badgeColor: const Color(0xFFD97706),
                  lines: [
                    '${p['subject_name'] ?? '—'} • ${p['period_name'] ?? '—'} (${p['period_time'] ?? '—'})',
                    'Date: ${p['attendance_date'] ?? dateStr} • Faculty: ${p['assigned_faculty_name'] ?? '—'}',
                    p['message']?.toString() ??
                        "Faculty needs to update today's attendance.",
                  ],
                ),
              ),
            ],
          ],
        ],
      ),
    );
  }

  Widget _periodChip(String keyVal, String label, AppColors colors) {
    final sel = _stuPeriod == keyVal;
    return ChoiceChip(
      key: ValueKey('stu_period_$keyVal'),
      label: Text(label, style: const TextStyle(fontSize: 12)),
      selected: sel,
      selectedColor: colors.primary,
      labelStyle: TextStyle(
        fontWeight: FontWeight.w600,
        color: sel ? colors.onPrimary : colors.textPrimary,
      ),
      onSelected: (_) {
        setState(() => _stuPeriod = keyVal);
        if (keyVal != 'custom') {
          _applyStudentFilters();
        }
      },
    );
  }

  Widget _buildStudentPreviewSection(
      AppColors colors, bool isDark, bool isWide) {
    if (_isLoadingStu) {
      return const Padding(
        padding: EdgeInsets.all(32),
        child: Center(child: CircularProgressIndicator()),
      );
    }
    if (_stuError != null) {
      return _ErrorBanner(message: _stuError!, colors: colors);
    }
    final data = _stuPreview;
    if (data == null) return const SizedBox.shrink();

    final sm = Map<String, dynamic>.from(data['summary'] ?? {});
    final summaries =
        List<Map<String, dynamic>>.from(data['student_summaries'] ?? []);
    final daily =
        List<Map<String, dynamic>>.from(data['daily_summaries'] ?? []);
    final logs = List<Map<String, dynamic>>.from(data['records'] ?? []);
    final period = (data['period'] ?? 'today').toString();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _KpiRow(
          colors: colors,
          isDark: isDark,
          items: [
            _KpiItem('Students', '${sm['total_students_in_scope'] ?? 0}',
                colors.primary),
            _KpiItem('Present', '${sm['present_records'] ?? 0}',
                const Color(0xFF16A34A)),
            _KpiItem('Absent', '${sm['absent_records'] ?? 0}',
                const Color(0xFFDC2626)),
            _KpiItem('On-Duty', '${sm['od_records'] ?? 0}',
                const Color(0xFF2563EB)),
            _KpiItem('Pending', '${sm['pending_records'] ?? 0}',
                const Color(0xFFD97706)),
            _KpiItem('Below 75%', '${sm['below_75_count'] ?? 0}',
                const Color(0xFFDC2626)),
            _KpiItem(
              'Attendance %',
              '${(sm['overall_attendance_percentage'] ?? 0.0).toStringAsFixed(1)}%',
              colors.primary,
            ),
          ],
        ),
        const SizedBox(height: 6),
        Text(
          'Date Window: ${data['from_date']} to ${data['to_date']} • Pending sessions are never counted as Absent.',
          style: TextStyle(fontSize: 11, color: colors.textSecondary),
        ),
        const SizedBox(height: 12),

        // Daily Pattern Table for Multi-Day periods
        if (daily.isNotEmpty && !_stuBelow75Only && period != 'today') ...[
          _SectionCard(
            colors: colors,
            isDark: isDark,
            title: 'Daily Attendance Breakdown',
            subtitle: '${daily.length} day(s) in selected window',
            child: isWide
                ? _ResponsiveTable(
                    colors: colors,
                    columns: const [
                      'Date',
                      'Day',
                      'Present',
                      'Absent',
                      'On-Duty',
                      'Pending',
                      'Completed',
                      'Attendance %',
                    ],
                    rows: daily
                        .map((d) => [
                              '${d['date']}',
                              '${d['day_name']}',
                              '${d['present_count']}',
                              '${d['absent_count']}',
                              '${d['od_count']}',
                              '${d['pending_count']}',
                              '${d['completed_count']}',
                              '${(d['attendance_percentage'] ?? 0.0).toStringAsFixed(1)}%',
                            ])
                        .toList(),
                  )
                : Column(
                    children: daily
                        .map((d) => _MobileRecordCard(
                              colors: colors,
                              title: '${d['date']} (${d['day_name']})',
                              badge:
                                  '${(d['attendance_percentage'] ?? 0.0).toStringAsFixed(1)}%',
                              badgeColor:
                                  (d['attendance_percentage'] ?? 0) >= 75
                                      ? const Color(0xFF16A34A)
                                      : const Color(0xFFDC2626),
                              lines: [
                                'Present: ${d['present_count']} • Absent: ${d['absent_count']} • On-Duty: ${d['od_count']} • Pending: ${d['pending_count']}',
                              ],
                            ))
                        .toList(),
                  ),
          ),
          const SizedBox(height: 12),
        ],

        // Student Summary (always shown for Below-75% and Week/Month/Custom; collapsible/clear for Today)
        if (_stuBelow75Only || period != 'today') ...[
          _SectionCard(
            colors: colors,
            isDark: isDark,
            title: _stuBelow75Only
                ? 'Students Below 75% Attendance (< 75.0%)'
                : 'Student Attendance Summary',
            subtitle: '${summaries.length} student(s) matched',
            child: summaries.isEmpty
                ? _EmptyNotice(
                    message: _stuBelow75Only
                        ? 'Great news: no students are below 75% for the selected filters.'
                        : 'No student summaries matched the selected filters.',
                    colors: colors,
                  )
                : isWide
                    ? _ResponsiveTable(
                        colors: colors,
                        columns: const [
                          '#',
                          'Register No',
                          'Student Name',
                          'Class',
                          'Section',
                          'Sem',
                          'Eligible',
                          'Attended',
                          'Missed',
                          'Pending',
                          'Attendance %',
                          'Status',
                        ],
                        rows: summaries
                            .map((s) => [
                                  '${s['idx']}',
                                  '${s['roll_number']}',
                                  '${s['student_name']}',
                                  '${s['class_name']}',
                                  '${s['section']}',
                                  '${s['semester']}',
                                  '${s['total_eligible_sessions']}',
                                  '${s['attended_sessions']}',
                                  '${s['missed_sessions']}',
                                  '${s['pending_sessions']}',
                                  '${(s['attendance_percentage'] ?? 0.0).toStringAsFixed(1)}%',
                                  '${s['status_label']}',
                                ])
                            .toList(),
                      )
                    : Column(
                        children: summaries
                            .map((s) => _MobileRecordCard(
                                  colors: colors,
                                  title:
                                      '${s['student_name']} (${s['roll_number']})',
                                  badge:
                                      '${(s['attendance_percentage'] ?? 0.0).toStringAsFixed(1)}%',
                                  badgeColor: s['is_below_75'] == true
                                      ? const Color(0xFFDC2626)
                                      : const Color(0xFF16A34A),
                                  lines: [
                                    'Class: ${s['class_name']} • Sec: ${s['section']} • Sem: ${s['semester']}',
                                    'Attended: ${s['attended_sessions']} / Eligible: ${s['total_eligible_sessions']} • Missed: ${s['missed_sessions']} • Pending: ${s['pending_sessions']}',
                                    'Status: ${s['status_label']}',
                                  ],
                                ))
                            .toList(),
                      ),
          ),
          const SizedBox(height: 12),
        ],

        // Detailed Session Attendance Log (Today & Session Details)
        if (!_stuBelow75Only)
          _SectionCard(
            colors: colors,
            isDark: isDark,
            title: period == 'today'
                ? "Today's Detailed Attendance Log"
                : 'Detailed Student Attendance Log',
            subtitle:
                '${logs.length} session record(s) (${data['applied_filters']?['status'] ?? 'All'})',
            child: logs.isEmpty
                ? _EmptyNotice(
                    message:
                        'No student attendance log records matched the selected period and status filters.',
                    colors: colors,
                  )
                : isWide
                    ? _ResponsiveTable(
                        colors: colors,
                        columns: const [
                          'Register No',
                          'Student Name',
                          'Class & Section',
                          'Subject',
                          'Session / Period',
                          'Date',
                          'Time',
                          'Status',
                          'Marked By',
                        ],
                        rows: logs
                            .take(250)
                            .map((r) => [
                                  '${r['roll_number']}',
                                  '${r['student_name']}',
                                  '${r['class_name']} • ${r['section']}',
                                  '${r['subject_name']}',
                                  '${r['session_label']}',
                                  '${r['attendance_date']}',
                                  '${r['attendance_time']}',
                                  '${r['status']}',
                                  '${r['marked_by']}',
                                ])
                            .toList(),
                      )
                    : Column(
                        children: logs
                            .take(80)
                            .map((r) => _MobileRecordCard(
                                  colors: colors,
                                  title:
                                      '${r['student_name']} (${r['roll_number']})',
                                  badge: '${r['status']}',
                                  badgeColor: _statusColor(r['status']),
                                  lines: [
                                    '${r['subject_name']} • ${r['session_label']}',
                                    '${r['class_name']} (${r['section']})',
                                    'Date: ${r['attendance_date']} • Time: ${r['attendance_time']} • By: ${r['marked_by']}',
                                  ],
                                ))
                            .toList(),
                      ),
          ),
      ],
    );
  }

  Widget _buildBottomExportBar(AppColors colors, bool isDark) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: colors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Export Currently Filtered Report',
            style: TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.bold,
                color: colors.textPrimary),
          ),
          const SizedBox(height: 4),
          Text(
            'Downloads match the exact filters shown above and enforce department authorization.',
            style: TextStyle(fontSize: 12, color: colors.textSecondary),
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: ElevatedButton.icon(
                  key: const ValueKey('export_excel_btn'),
                  onPressed:
                      _isExporting ? null : () => _downloadReport('excel'),
                  icon: _isExporting
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(
                              strokeWidth: 2, color: Colors.white),
                        )
                      : const Icon(Icons.table_chart_outlined, size: 18),
                  label: const Text('Download Excel (.xlsx)'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF16A34A),
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 12),
                  ),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: ElevatedButton.icon(
                  key: const ValueKey('export_pdf_btn'),
                  onPressed: _isExporting ? null : () => _downloadReport('pdf'),
                  icon: const Icon(Icons.picture_as_pdf_outlined, size: 18),
                  label: const Text('Download PDF (.pdf)'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: colors.primary,
                    foregroundColor: colors.onPrimary,
                    padding: const EdgeInsets.symmetric(vertical: 12),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Color _statusColor(dynamic status) {
    final s = (status ?? '').toString().toUpperCase();
    if (s == 'PRESENT') return const Color(0xFF16A34A);
    if (s == 'ABSENT') return const Color(0xFFDC2626);
    if (s == 'OD' || s == 'ON_DUTY') return const Color(0xFF2563EB);
    return const Color(0xFFD97706);
  }
}

class _CategoryTabButton extends StatelessWidget {
  final String label;
  final IconData icon;
  final bool selected;
  final AppColors colors;
  final bool isDark;
  final VoidCallback onTap;

  const _CategoryTabButton({
    super.key,
    required this.label,
    required this.icon,
    required this.selected,
    required this.colors,
    required this.isDark,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(12),
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 12),
        decoration: BoxDecoration(
          color: selected
              ? colors.primary
              : (isDark ? colors.surface : colors.surfaceMuted),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: selected ? colors.primary : colors.border),
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(
              icon,
              size: 18,
              color: selected ? colors.onPrimary : colors.textPrimary,
            ),
            const SizedBox(width: 8),
            Flexible(
              child: Text(
                label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.bold,
                  color: selected ? colors.onPrimary : colors.textPrimary,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _SectionCard extends StatelessWidget {
  final AppColors colors;
  final bool isDark;
  final String title;
  final String subtitle;
  final Widget child;

  const _SectionCard({
    required this.colors,
    required this.isDark,
    required this.title,
    required this.subtitle,
    required this.child,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: colors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title,
              style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.bold,
                  color: colors.textPrimary)),
          const SizedBox(height: 2),
          Text(subtitle,
              style: TextStyle(fontSize: 12, color: colors.textSecondary)),
          const SizedBox(height: 12),
          child,
        ],
      ),
    );
  }
}

class _DropdownBox<T> extends StatelessWidget {
  final String label;
  final T value;
  final AppColors colors;
  final List<DropdownMenuItem<T>> items;
  final ValueChanged<T?> onChanged;

  const _DropdownBox({
    required this.label,
    required this.value,
    required this.colors,
    required this.items,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label,
            style: TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.w600,
                color: colors.textSecondary)),
        const SizedBox(height: 4),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 10),
          decoration: BoxDecoration(
            border: Border.all(color: colors.border),
            borderRadius: BorderRadius.circular(8),
            color: colors.surface,
          ),
          child: DropdownButtonHideUnderline(
            child: DropdownButton<T>(
              isExpanded: true,
              value: value,
              items: items,
              onChanged: onChanged,
              style: TextStyle(fontSize: 13, color: colors.textPrimary),
              dropdownColor: colors.surfaceElevated,
            ),
          ),
        ),
      ],
    );
  }
}

class _DateChipButton extends StatelessWidget {
  final String label;
  final AppColors colors;
  final VoidCallback onTap;

  const _DateChipButton({
    required this.label,
    required this.colors,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(8),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
        decoration: BoxDecoration(
          border: Border.all(color: colors.border),
          borderRadius: BorderRadius.circular(8),
          color: colors.surface,
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.date_range_outlined, size: 15, color: colors.textPrimary),
            const SizedBox(width: 6),
            Text(label,
                style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                    color: colors.textPrimary)),
          ],
        ),
      ),
    );
  }
}

class _KpiItem {
  final String label;
  final String value;
  final Color color;
  const _KpiItem(this.label, this.value, this.color);
}

class _KpiRow extends StatelessWidget {
  final AppColors colors;
  final bool isDark;
  final List<_KpiItem> items;

  const _KpiRow({
    required this.colors,
    required this.isDark,
    required this.items,
  });

  @override
  Widget build(BuildContext context) {
    return Wrap(
      spacing: 8,
      runSpacing: 8,
      children: items
          .map((item) => Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                decoration: BoxDecoration(
                  color: item.color.withValues(alpha: isDark ? 0.16 : 0.08),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(
                      color: item.color.withValues(alpha: 0.35)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(item.value,
                        style: TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.bold,
                            color: colors.textPrimary)),
                    Text(item.label,
                        style: TextStyle(
                            fontSize: 11, color: colors.textSecondary)),
                  ],
                ),
              ))
          .toList(),
    );
  }
}

class _ResponsiveTable extends StatelessWidget {
  final AppColors colors;
  final List<String> columns;
  final List<List<String>> rows;

  const _ResponsiveTable({
    required this.colors,
    required this.columns,
    required this.rows,
  });

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: DataTable(
        headingRowHeight: 38,
        dataRowMinHeight: 36,
        dataRowMaxHeight: 54,
        columnSpacing: 16,
        headingRowColor: WidgetStateProperty.all(
          colors.isDark ? colors.surfaceElevated : colors.surfaceMuted,
        ),
        columns: columns
            .map((c) => DataColumn(
                  label: Text(
                    c,
                    style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.bold,
                        color: colors.textPrimary),
                  ),
                ))
            .toList(),
        rows: rows
            .map((row) => DataRow(
                  cells: row
                      .map((cell) => DataCell(
                            Text(
                              cell,
                              style: TextStyle(
                                  fontSize: 12, color: colors.textPrimary),
                            ),
                          ))
                      .toList(),
                ))
            .toList(),
      ),
    );
  }
}

class _MobileRecordCard extends StatelessWidget {
  final AppColors colors;
  final String title;
  final String badge;
  final Color badgeColor;
  final List<String> lines;

  const _MobileRecordCard({
    required this.colors,
    required this.title,
    required this.badge,
    required this.badgeColor,
    required this.lines,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: colors.isDark ? colors.surfaceElevated : colors.surfaceMuted,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: colors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  title,
                  style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.bold,
                      color: colors.textPrimary),
                ),
              ),
              const SizedBox(width: 8),
              Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: badgeColor.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Text(
                  badge,
                  style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: badgeColor),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          ...lines.map((l) => Padding(
                padding: const EdgeInsets.only(bottom: 2),
                child: Text(
                  l,
                  style: TextStyle(fontSize: 12, color: colors.textSecondary),
                ),
              )),
        ],
      ),
    );
  }
}

class _EmptyNotice extends StatelessWidget {
  final String message;
  final AppColors colors;

  const _EmptyNotice({required this.message, required this.colors});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: colors.isDark ? colors.surfaceElevated : colors.surfaceMuted,
        borderRadius: BorderRadius.circular(10),
      ),
      child: Row(
        children: [
          Icon(Icons.info_outline_rounded, size: 18, color: colors.textSecondary),
          const SizedBox(width: 10),
          Expanded(
            child: Text(message,
                style: TextStyle(fontSize: 12, color: colors.textSecondary)),
          ),
        ],
      ),
    );
  }
}

class _ErrorBanner extends StatelessWidget {
  final String message;
  final AppColors colors;

  const _ErrorBanner({required this.message, required this.colors});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: colors.error.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: colors.error),
      ),
      child: Row(
        children: [
          Icon(Icons.error_outline_rounded, size: 18, color: colors.error),
          const SizedBox(width: 8),
          Expanded(
            child: Text(message,
                style: TextStyle(fontSize: 12, color: colors.error)),
          ),
        ],
      ),
    );
  }
}
