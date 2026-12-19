def patch_hod_service():
    path = "mobile/lib/services/hod_service.dart"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    old_target = """  // 10. Reports & Exports
  Future<List<int>?> downloadReportBytes({
    required String type, // 'attendance' or 'substitutions'
    required String format, // 'excel' or 'pdf'
    String? date,
    int? classId,
  }) async {
    try {
      final queryParams = <String>[];
      if (date != null && date.isNotEmpty) queryParams.add('date=$date');
      if (classId != null) queryParams.add('class_id=$classId');
      final qStr = queryParams.isNotEmpty ? '?${queryParams.join('&')}' : '';
      final path = '/api/v1/hod/reports/$type/$format$qStr';
      return await _apiClient.getBytes(path);
    } catch (e) {
      debugPrint('[HodService] downloadReportBytes error: $e');
      return null;
    }
  }"""

    replacement = """  // 10. Reports & Exports
  Future<Map<String, dynamic>?> fetchReportFilterOptions({int? classId}) async {
    try {
      final q = classId != null ? '?class_id=$classId' : '';
      final res = await _apiClient.get('/api/v1/hod/reports/filter-options$q');
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      debugPrint('[HodService] fetchReportFilterOptions error: $e');
      return null;
    }
  }

  Future<Map<String, dynamic>?> fetchAttendanceReportPreview({
    String? fromDate,
    String? toDate,
    int? classId,
    String? year,
    int? subjectId,
    int? facultyId,
    String? status,
    String? search,
  }) async {
    try {
      final queryParams = <String>[];
      if (fromDate != null && fromDate.isNotEmpty) queryParams.add('from_date=$fromDate');
      if (toDate != null && toDate.isNotEmpty) queryParams.add('to_date=$toDate');
      if (classId != null) queryParams.add('class_id=$classId');
      if (year != null && year.isNotEmpty && year != 'All Years') queryParams.add('year=${Uri.encodeComponent(year)}');
      if (subjectId != null) queryParams.add('subject_id=$subjectId');
      if (facultyId != null) queryParams.add('faculty_id=$facultyId');
      if (status != null && status.isNotEmpty && status != 'All Statuses') queryParams.add('status=${Uri.encodeComponent(status)}');
      if (search != null && search.trim().isNotEmpty) queryParams.add('search=${Uri.encodeComponent(search.trim())}');

      final qStr = queryParams.isNotEmpty ? '?${queryParams.join('&')}' : '';
      final path = '/api/v1/hod/reports/attendance/preview$qStr';
      final res = await _apiClient.get(path);
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      debugPrint('[HodService] fetchAttendanceReportPreview error: $e');
      return null;
    }
  }

  Future<Map<String, dynamic>?> fetchSubstitutionsReportPreview({
    String? fromDate,
    String? toDate,
    int? classId,
    int? originalFacultyId,
    int? substituteFacultyId,
    int? subjectId,
    String? status,
  }) async {
    try {
      final queryParams = <String>[];
      if (fromDate != null && fromDate.isNotEmpty) queryParams.add('from_date=$fromDate');
      if (toDate != null && toDate.isNotEmpty) queryParams.add('to_date=$toDate');
      if (classId != null) queryParams.add('class_id=$classId');
      if (originalFacultyId != null) queryParams.add('original_faculty_id=$originalFacultyId');
      if (substituteFacultyId != null) queryParams.add('substitute_faculty_id=$substituteFacultyId');
      if (subjectId != null) queryParams.add('subject_id=$subjectId');
      if (status != null && status.isNotEmpty && status != 'All Statuses') queryParams.add('status=${Uri.encodeComponent(status)}');

      final qStr = queryParams.isNotEmpty ? '?${queryParams.join('&')}' : '';
      final path = '/api/v1/hod/reports/substitutions/preview$qStr';
      final res = await _apiClient.get(path);
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      debugPrint('[HodService] fetchSubstitutionsReportPreview error: $e');
      return null;
    }
  }

  Future<List<int>?> downloadReportBytes({
    required String type, // 'attendance' or 'substitutions'
    required String format, // 'excel' or 'pdf'
    String? date,
    String? fromDate,
    String? toDate,
    int? classId,
    String? year,
    int? subjectId,
    int? facultyId,
    String? status,
    String? search,
    int? originalFacultyId,
    int? substituteFacultyId,
  }) async {
    try {
      final queryParams = <String>[];
      if (date != null && date.isNotEmpty) queryParams.add('date=$date');
      if (fromDate != null && fromDate.isNotEmpty) queryParams.add('from_date=$fromDate');
      if (toDate != null && toDate.isNotEmpty) queryParams.add('to_date=$toDate');
      if (classId != null) queryParams.add('class_id=$classId');
      if (year != null && year.isNotEmpty && year != 'All Years') queryParams.add('year=${Uri.encodeComponent(year)}');
      if (subjectId != null) queryParams.add('subject_id=$subjectId');
      if (facultyId != null) queryParams.add('faculty_id=$facultyId');
      if (status != null && status.isNotEmpty && status != 'All Statuses') queryParams.add('status=${Uri.encodeComponent(status)}');
      if (search != null && search.trim().isNotEmpty) queryParams.add('search=${Uri.encodeComponent(search.trim())}');
      if (originalFacultyId != null) queryParams.add('original_faculty_id=$originalFacultyId');
      if (substituteFacultyId != null) queryParams.add('substitute_faculty_id=$substituteFacultyId');

      final qStr = queryParams.isNotEmpty ? '?${queryParams.join('&')}' : '';
      final path = '/api/v1/hod/reports/$type/$format$qStr';
      return await _apiClient.getBytes(path);
    } catch (e) {
      debugPrint('[HodService] downloadReportBytes error: $e');
      return null;
    }
  }"""

    normalized_content = content.replace("\r\n", "\n")
    if old_target in normalized_content:
        normalized_content = normalized_content.replace(old_target, replacement)
        # restore CRLF
        content = normalized_content.replace("\n", "\r\n")
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print("hod_service.dart patched successfully!")
        return True
    else:
        print("ERROR: old_target not found in hod_service.dart")
        return False

if __name__ == "__main__":
    patch_hod_service()
