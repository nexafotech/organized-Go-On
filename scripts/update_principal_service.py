with open('mobile/lib/services/principal_service.dart', 'r', encoding='utf-8') as f:
    content = f.read()

target = """      final uri = Uri.parse('/api/v1/principal/reports/$type/$format').replace(
        queryParameters: queryParams.isNotEmpty ? queryParams : null,
      );
      return await _apiClient.getBytes(uri.toString());
    } catch (e) {
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }"""

methods = """

  Future<Map<String, dynamic>?> fetchReportOptions() async {
    try {
      final res = await _apiClient.get('/api/v1/principal/reports/options');
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<Map<String, dynamic>?> fetchCustomReportPreview({
    required String fromDate,
    required String toDate,
    String? department,
    String? year,
    int? classId,
    String? status,
    String? search,
  }) async {
    try {
      final queryParams = <String, String>{
        'from_date': fromDate,
        'to_date': toDate,
      };
      if (department != null && department.isNotEmpty && department != 'All Departments') {
        queryParams['department'] = department;
      }
      if (year != null && year.isNotEmpty && year != 'All Years') {
        queryParams['year'] = year;
      }
      if (classId != null && classId > 0) {
        queryParams['class_id'] = classId.toString();
      }
      if (status != null && status.isNotEmpty && status != 'All Statuses') {
        queryParams['status'] = status;
      }
      if (search != null && search.trim().isNotEmpty) {
        queryParams['search'] = search.trim();
      }

      final uri = Uri.parse('/api/v1/principal/reports/custom/preview').replace(
        queryParameters: queryParams,
      );
      final res = await _apiClient.get(uri.toString());
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<List<int>?> downloadCustomReportBytes({
    required String format,
    required String fromDate,
    required String toDate,
    String? department,
    String? year,
    int? classId,
    String? status,
    String? search,
  }) async {
    try {
      final queryParams = <String, String>{
        'from_date': fromDate,
        'to_date': toDate,
      };
      if (department != null && department.isNotEmpty && department != 'All Departments') {
        queryParams['department'] = department;
      }
      if (year != null && year.isNotEmpty && year != 'All Years') {
        queryParams['year'] = year;
      }
      if (classId != null && classId > 0) {
        queryParams['class_id'] = classId.toString();
      }
      if (status != null && status.isNotEmpty && status != 'All Statuses') {
        queryParams['status'] = status;
      }
      if (search != null && search.trim().isNotEmpty) {
        queryParams['search'] = search.trim();
      }

      final uri = Uri.parse('/api/v1/principal/reports/custom/' + format).replace(
        queryParameters: queryParams,
      );
      return await _apiClient.getBytes(uri.toString());
    } catch (e) {
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }"""

c_norm = content.replace('\r\n', '\n')
t_norm = target.replace('\r\n', '\n')
assert t_norm in c_norm, 'Target still not found'
c_norm = c_norm.replace(t_norm, t_norm + methods, 1)

with open('mobile/lib/services/principal_service.dart', 'w', encoding='utf-8') as f:
    f.write(c_norm)

print('Updated mobile/lib/services/principal_service.dart successfully!')
