with open("mobile/lib/services/student_service.dart", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Patch fetchSubjects
old_sub = """  Future<void> fetchSubjects() async {
    try {
      final response = await _apiClient.get(ApiConfig.studentSubjects);
      if (response is List) {
        _subjects = response
            .map((item) => SubjectAttendanceModel.fromJson(item))
            .toList();
        notifyListeners();
      }
    } catch (e, stack) {
      debugPrint('[StudentService] fetchAttendanceReport error: $e\\n$stack');
    }
  }"""

new_sub = """  Future<void> fetchSubjects() async {
    try {
      final response = await _apiClient.get(ApiConfig.studentSubjects);
      if (response is List) {
        _subjects = response
            .map((item) => SubjectAttendanceModel.fromJson(
                Map<String, dynamic>.from(item as Map)))
            .toList();
        debugPrint('[StudentService] fetchSubjects loaded ${_subjects.length} subjects');
        notifyListeners();
      }
    } catch (e, stack) {
      debugPrint('[StudentService] fetchSubjects error: $e\\n$stack');
    }
  }"""

assert old_sub in content, "old_sub not found"
content = content.replace(old_sub, new_sub)

# 2. Patch fetchAttendanceReport
old_rep = """  Future<void> fetchAttendanceReport() async {
    try {
      final response = await _apiClient.get(ApiConfig.studentAttendance);
      if (response is Map) {
        if (response.containsKey('date_wise') &&
            response['date_wise'] is List) {
          final List rawList = response['date_wise'];
          _dateWise = rawList
              .map((item) => DateWiseEntryModel.fromJson(
                  Map<String, dynamic>.from(item as Map)))
              .toList();
        }"""

new_rep = """  Future<void> fetchAttendanceReport() async {
    try {
      debugPrint('[StudentService] fetchAttendanceReport calling ${ApiConfig.studentAttendance}...');
      final response = await _apiClient.get(ApiConfig.studentAttendance);
      debugPrint('[StudentService] fetchAttendanceReport response received. Type: ${response.runtimeType}');
      if (response is Map) {
        if (response.containsKey('date_wise') &&
            response['date_wise'] is List) {
          final List rawList = response['date_wise'];
          _dateWise = rawList
              .map((item) => DateWiseEntryModel.fromJson(
                  Map<String, dynamic>.from(item as Map)))
              .toList();
          debugPrint('[StudentService] fetchAttendanceReport successfully parsed ${_dateWise.length} dateWise entries');
        }"""

assert old_rep in content, "old_rep not found"
content = content.replace(old_rep, new_rep)

# 3. Patch loadDashboardData
old_load = """  Future<void> loadDashboardData() async {
    await Future.wait([
      fetchStudentSummary(),
      fetchSubjects(),
      fetchTimetable(),
      fetchAttendanceReport(),
    ]);
  }"""

new_load = """  Future<void> loadDashboardData() async {
    debugPrint('[StudentService] loadDashboardData START');
    try {
      await fetchStudentSummary();
    } catch (e) {
      debugPrint('[StudentService] fetchStudentSummary error: $e');
    }
    try {
      await fetchSubjects();
    } catch (e) {
      debugPrint('[StudentService] fetchSubjects error: $e');
    }
    try {
      await fetchTimetable();
    } catch (e) {
      debugPrint('[StudentService] fetchTimetable error: $e');
    }
    try {
      await fetchAttendanceReport();
    } catch (e) {
      debugPrint('[StudentService] fetchAttendanceReport error: $e');
    }
    debugPrint('[StudentService] loadDashboardData COMPLETED. dateWise: ${_dateWise.length}');
  }"""

assert old_load in content, "old_load not found"
content = content.replace(old_load, new_load)

with open("mobile/lib/services/student_service.dart", "w", encoding="utf-8") as f:
    f.write(content)

print("Successfully updated student_service.dart with sequential loading and robust parsing!")
