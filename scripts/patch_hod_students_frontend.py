import re
import sys

def patch_hod_service():
    path = "mobile/lib/services/hod_service.dart"
    with open(path, "rb") as f:
        raw = f.read()

    text = raw.decode("utf-8").replace("\r", "")

    old_fn = """  Future<List<HodStudentItem>> fetchStudents({
    int? classId,
    String? search,
    String? semester,
    bool shortageOnly = false,
    int page = 1,
    int pageSize = 50,
  }) async {
    _isStudentsLoading = true;
    notifyListeners();

    try {
      final queryParams = <String, String>{
        'page': page.toString(),
        'page_size': pageSize.toString(),
        if (shortageOnly) 'shortage_only': 'true',
        if (classId != null) 'class_id': classId.toString(),
        if (search != null && search.isNotEmpty) 'search': search,
        if (semester != null && semester.isNotEmpty) 'semester': semester,
      };

      final uri = Uri.parse('/api/v1/hod/students').replace(queryParameters: queryParams);
      final res = await _apiClient.get(uri.toString());
      if (res != null && res['items'] != null) {
        final list = (res['items'] as List<dynamic>)
            .map((e) => HodStudentItem.fromJson(e as Map<String, dynamic>))
            .toList();
        _students = list;
        _totalStudents = (res['total'] as int?) ?? list.length;
      }
      _isStudentsLoading = false;
      notifyListeners();
      return _students;
    } catch (e) {
      _isStudentsLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return [];
    }
  }"""

    new_fn = """  int _studentsRequestId = 0;

  Future<List<HodStudentItem>> fetchStudents({
    int? classId,
    String? search,
    String? semester,
    bool shortageOnly = false,
    int page = 1,
    int pageSize = 500,
  }) async {
    final requestId = ++_studentsRequestId;
    _isStudentsLoading = true;
    notifyListeners();

    try {
      final queryParams = <String, String>{
        'page': page.toString(),
        'page_size': pageSize.toString(),
        if (shortageOnly) 'shortage_only': 'true',
        if (classId != null) 'class_id': classId.toString(),
        if (search != null && search.trim().isNotEmpty) 'search': search.trim(),
        if (semester != null && semester.isNotEmpty) 'semester': semester,
      };

      final uri = Uri.parse('/api/v1/hod/students').replace(queryParameters: queryParams);
      final res = await _apiClient.get(uri.toString());
      if (requestId != _studentsRequestId) {
        return _students;
      }

      if (res != null && res['items'] != null) {
        final list = (res['items'] as List<dynamic>)
            .map((e) => HodStudentItem.fromJson(Map<String, dynamic>.from(e as Map)))
            .toList();
        _students = list;
        _totalStudents = (res['total'] as int?) ?? list.length;
      }
      _isStudentsLoading = false;
      notifyListeners();
      return _students;
    } catch (e) {
      if (requestId != _studentsRequestId) {
        return _students;
      }
      _isStudentsLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return [];
    }
  }

  Future<List<int>?> downloadStudentsListBytes({
    required String format, // 'excel' or 'pdf'
    int? classId,
    String? search,
    bool shortageOnly = false,
    String? semester,
  }) async {
    try {
      final queryParams = <String>[];
      if (classId != null) queryParams.add('class_id=$classId');
      if (search != null && search.trim().isNotEmpty) queryParams.add('search=${Uri.encodeComponent(search.trim())}');
      if (shortageOnly) queryParams.add('shortage_only=true');
      if (semester != null && semester.isNotEmpty) queryParams.add('semester=${Uri.encodeComponent(semester)}');

      final qStr = queryParams.isNotEmpty ? '?${queryParams.join('&')}' : '';
      final path = '/api/v1/hod/students/export/$format$qStr';
      return await _apiClient.getBytes(path);
    } catch (e) {
      debugPrint('[HodService] downloadStudentsListBytes error: $e');
      return null;
    }
  }"""

    if old_fn not in text:
        print("ERROR: old_fn not found in hod_service.dart")
        return False

    text = text.replace(old_fn, new_fn, 1)

    with open(path, "wb") as f:
        f.write(text.encode("utf-8"))
    print("hod_service.dart patched successfully!")
    return True


def patch_dashboard():
    path = "mobile/lib/hod/screens/hod_dashboard_screen.dart"
    with open(path, "rb") as f:
        raw = f.read()

    text = raw.decode("utf-8").replace("\r", "")

    # 1. Add state variables
    target_state = "  int? _selectedTimetableClassId;\n\n  String _studentSearchQuery = '';"
    new_state = (
        "  int? _selectedTimetableClassId;\n\n"
        "  final TextEditingController _studentSearchController = TextEditingController();\n\n"
        "  bool _isExportingStudents = false;\n\n"
        "  String _studentSearchQuery = '';"
    )

    if target_state not in text:
        print("ERROR: target_state not found in hod_dashboard_screen.dart")
        return False

    text = text.replace(target_state, new_state, 1)

    # 2. Replace _buildStudentsTab
    start = text.find("Widget _buildStudentsTab")
    next_method = text.find("Widget _buildTimetableTab", start)
    divider_idx = text.rfind("//", start, next_method)
    if start == -1 or next_method == -1 or divider_idx == -1:
        print("ERROR: could not locate _buildStudentsTab boundaries")
        return False

    new_tab_code = """Widget _buildStudentsTab(AppColors colors, bool isDark, HodService hodService) {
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
                controller: _studentSearchController,
                decoration: InputDecoration(
                  hintText: 'Search student by name or roll number...',
                  prefixIcon: const Icon(Icons.search),
                  suffixIcon: _studentSearchController.text.isNotEmpty
                      ? IconButton(
                          icon: const Icon(Icons.clear, size: 18),
                          onPressed: () {
                            _studentSearchController.clear();
                            setState(() => _studentSearchQuery = '');
                            hodService.fetchStudents(
                              search: '',
                              classId: _selectedClassFilter,
                              shortageOnly: _shortageOnly,
                            );
                          },
                        )
                      : null,
                  filled: true,
                  fillColor: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide.none),
                  contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                ),
                onChanged: (val) {
                  _studentSearchQuery = val;
                  setState(() {});
                  hodService.fetchStudents(
                    search: val,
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
                      value: _selectedClassFilter,
                      decoration: InputDecoration(
                        labelText: 'Filter Class',
                        filled: true,
                        fillColor: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide.none),
                        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                      ),
                      items: [
                        const DropdownMenuItem<int?>(value: null, child: Text('All Department Classes')),
                        ...classes.map((c) => DropdownMenuItem<int?>(value: c.id, child: Text(c.name))),
                      ],
                      onChanged: (val) {
                        setState(() => _selectedClassFilter = val);
                        hodService.fetchStudents(
                          classId: val,
                          search: _studentSearchController.text,
                          shortageOnly: _shortageOnly,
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
                      hodService.fetchStudents(
                        classId: _selectedClassFilter,
                        search: _studentSearchController.text,
                        shortageOnly: val,
                      );
                    },
                  ),
                ],
              ),
            ],
          ),
        ),

        // Scope, Count & Export Controls Banner
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
          child: LayoutBuilder(
            builder: (ctx, constraints) {
              final activeClassName = _selectedClassFilter == null
                  ? 'All Classes'
                  : classes.firstWhere(
                      (c) => c.id == _selectedClassFilter,
                      orElse: () => HodClassItem(id: 0, name: 'Class', advisorName: '', studentCount: 0),
                    ).name;

              final countText = _selectedClassFilter == null
                  ? 'All Classes (${hodService.totalStudents} total)'
                  : '$activeClassName (${hodService.totalStudents} students)';

              final isNarrow = constraints.maxWidth < 600;

              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Wrap(
                          crossAxisAlignment: WrapCrossAlignment.center,
                          spacing: 8,
                          children: [
                            Text(
                              countText,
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
                      if (!isNarrow)
                        Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            OutlinedButton.icon(
                              onPressed: (_isExportingStudents || students.isEmpty)
                                  ? null
                                  : () => _downloadStudentsList('excel'),
                              icon: const Icon(Icons.table_chart, size: 14, color: Color(0xFF16A34A)),
                              label: const Text('Export Excel (.xlsx)', style: TextStyle(fontSize: 11)),
                              style: OutlinedButton.styleFrom(
                                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                                side: BorderSide(color: isDark ? colors.borderStrong : const Color(0xFF16A34A)),
                                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                              ),
                            ),
                            const SizedBox(width: 8),
                            ElevatedButton.icon(
                              onPressed: (_isExportingStudents || students.isEmpty)
                                  ? null
                                  : () => _downloadStudentsList('pdf'),
                              icon: const Icon(Icons.picture_as_pdf, size: 14),
                              label: const Text('Export PDF', style: TextStyle(fontSize: 11)),
                              style: ElevatedButton.styleFrom(
                                backgroundColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                                foregroundColor: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),
                                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                              ),
                            ),
                          ],
                        ),
                    ],
                  ),
                  if (isNarrow) ...[
                    const SizedBox(height: 6),
                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton.icon(
                            onPressed: (_isExportingStudents || students.isEmpty)
                                ? null
                                : () => _downloadStudentsList('excel'),
                            icon: const Icon(Icons.table_chart, size: 14, color: Color(0xFF16A34A)),
                            label: const Text('Export Excel (.xlsx)', style: TextStyle(fontSize: 11)),
                            style: OutlinedButton.styleFrom(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                              side: BorderSide(color: isDark ? colors.borderStrong : const Color(0xFF16A34A)),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: ElevatedButton.icon(
                            onPressed: (_isExportingStudents || students.isEmpty)
                                ? null
                                : () => _downloadStudentsList('pdf'),
                            icon: const Icon(Icons.picture_as_pdf, size: 14),
                            label: const Text('Export PDF', style: TextStyle(fontSize: 11)),
                            style: ElevatedButton.styleFrom(
                              backgroundColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                              foregroundColor: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ],
                ],
              );
            },
          ),
        ),

        // Students List
        Expanded(
          child: hodService.isStudentsLoading
              ? const Center(child: CircularProgressIndicator())
              : students.isEmpty
                  ? Center(
                      child: Text('No students found matching filters.', style: TextStyle(color: colors.textSecondary)),
                    )
                  : ListView.separated(
                      padding: const EdgeInsets.fromLTRB(AppSpacing.sm, 4, AppSpacing.sm, 80),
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

  """

    text = text[:start] + new_tab_code + text[divider_idx:]

    # 3. Add _downloadStudentsList right above _downloadAttendanceReport
    target_dl = "  Future<void> _downloadAttendanceReport(String format) async {"
    if target_dl not in text:
        print("ERROR: target_dl not found in hod_dashboard_screen.dart")
        return False

    download_code = """  Future<void> _downloadStudentsList(String format) async {
    if (_isExportingStudents) return;
    final hodService = Provider.of<HodService>(context, listen: false);
    if (hodService.students.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('No student records found matching current filters to export.')),
      );
      return;
    }

    setState(() => _isExportingStudents = true);

    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Row(
        children: [
          const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)),
          const SizedBox(width: 12),
          Text('Generating $format student list report...'),
        ],
      ),
      duration: const Duration(seconds: 2),
    ));

    try {
      final bytes = await hodService.downloadStudentsListBytes(
        format: format,
        classId: _selectedClassFilter,
        search: _studentSearchController.text,
        shortageOnly: _shortageOnly,
      );

      if (!mounted) return;

      if (bytes != null && bytes.isNotEmpty) {
        final ext = format == 'excel' ? 'xlsx' : 'pdf';
        final mimeType = format == 'excel'
            ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            : 'application/pdf';
        final todayStr = DateTime.now().toIso8601String().substring(0, 10);
        final scopeLabel = _selectedClassFilter != null ? 'Class_${_selectedClassFilter}' : 'All_Classes';
        final fileName = 'go-On_Department_Students_${scopeLabel}_$todayStr.$ext';

        final saveResult = await saveFile(bytes, fileName, mimeType: mimeType);
        if (!mounted) return;

        if (saveResult.success) {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            backgroundColor: const Color(0xFF16A34A),
            duration: const Duration(seconds: 5),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${format.toUpperCase()} generated: ${saveResult.fileName}',
                  style: const TextStyle(fontWeight: FontWeight.bold, color: Colors.white),
                ),
                const SizedBox(height: 2),
                Text(
                  'Saved to: ${saveResult.destinationDisplay}',
                  style: const TextStyle(fontSize: 11, color: Colors.white70),
                ),
              ],
            ),
            action: saveResult.canOpen
                ? SnackBarAction(
                    label: 'OPEN',
                    textColor: Colors.yellowAccent,
                    onPressed: () => openFile(saveResult, mimeType: mimeType),
                  )
                : null,
          ));
        } else {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text('Failed to save file: ${saveResult.errorMessage ?? "Unknown error"}'),
            backgroundColor: const Color(0xFFDC2626),
          ));
        }
      } else {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
          content: Text('Failed to generate export or no matching student records found.'),
          backgroundColor: Color(0xFFDC2626),
        ));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
          content: Text('Export error: $e'),
          backgroundColor: const Color(0xFFDC2626),
        ));
      }
    } finally {
      if (mounted) setState(() => _isExportingStudents = false);
    }
  }

"""

    text = text.replace(target_dl, download_code + target_dl, 1)

    with open(path, "wb") as f:
        f.write(text.encode("utf-8"))
    print("hod_dashboard_screen.dart patched successfully!")
    return True

if __name__ == "__main__":
    if not patch_hod_service():
        sys.exit(1)
    if not patch_dashboard():
        sys.exit(1)
