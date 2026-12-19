import 'package:flutter/foundation.dart';
import '../core/network/api_client.dart';
import '../models/holiday_model.dart';

class HolidayService with ChangeNotifier {
  final ApiClient _apiClient = ApiClient();

  List<HolidayModel> _holidays = [];
  bool _isLoading = false;
  String? _errorMessage;

  List<HolidayModel> get holidays => _holidays;
  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;

  Future<List<HolidayModel>> fetchHolidays({
    String? scope,
    String? department,
    String? holidayType,
    String? statusFilter,
    String? startDate,
    String? endDate,
  }) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final queryParams = <String>[];
      if (scope != null && scope != 'ALL') queryParams.add('scope=$scope');
      if (department != null && department != 'ALL') queryParams.add('department=${Uri.encodeComponent(department)}');
      if (holidayType != null && holidayType != 'ALL') queryParams.add('holiday_type=$holidayType');
      if (statusFilter != null && statusFilter != 'ALL') queryParams.add('status_filter=$statusFilter');
      if (startDate != null) queryParams.add('start_date=$startDate');
      if (endDate != null) queryParams.add('end_date=$endDate');

      String path = '/api/v1/holidays';
      if (queryParams.isNotEmpty) {
        path += '?${queryParams.join('&')}';
      }

      final dynamic response = await _apiClient.get(path);
      List<dynamic> list = [];
      if (response is List) {
        list = response;
      } else if (response is Map<String, dynamic> && response['data'] is List) {
        list = response['data'] as List;
      }

      _holidays = list.map((item) => HolidayModel.fromJson(item as Map<String, dynamic>)).toList();
      _isLoading = false;
      notifyListeners();
      return _holidays;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return [];
    }
  }

  Future<Map<String, dynamic>> fetchStudentCalendarHolidays(int year, int month) async {
    try {
      final dynamic response = await _apiClient.get('/api/v1/holidays/student-calendar?year=$year&month=$month');
      if (response is Map<String, dynamic>) {
        return (response['holidays'] as Map<String, dynamic>?) ?? {};
      }
      return {};
    } catch (e) {
      debugPrint('[HolidayService] Error fetching student calendar holidays: $e');
      return {};
    }
  }

  Future<Map<String, dynamic>> checkConflict({
    required String startDate,
    required String endDate,
    required String scope,
    String? department,
    String holidayType = 'FULL_DAY',
    String? halfDayPeriod,
    int? excludeId,
  }) async {
    try {
      final queryParams = [
        'start_date=$startDate',
        'end_date=$endDate',
        'scope=$scope',
        'holiday_type=$holidayType',
      ];
      if (department != null && department.isNotEmpty) {
        queryParams.add('department=${Uri.encodeComponent(department)}');
      }
      if (halfDayPeriod != null && halfDayPeriod.isNotEmpty) {
        queryParams.add('half_day_period=$halfDayPeriod');
      }
      if (excludeId != null) {
        queryParams.add('exclude_id=$excludeId');
      }

      final path = '/api/v1/holidays/check-conflict?${queryParams.join('&')}';
      final dynamic response = await _apiClient.get(path);
      if (response is Map<String, dynamic>) {
        return response;
      }
      return {'has_conflict': false, 'message': 'No conflict'};
    } catch (e) {
      debugPrint('[HolidayService] Error checking conflict: $e');
      return {'has_conflict': false, 'message': 'Unable to check conflict'};
    }
  }

  Future<Map<String, dynamic>> createHoliday(Map<String, dynamic> payload) async {
    final dynamic response = await _apiClient.post('/api/v1/holidays', body: payload);
    if (response is Map<String, dynamic>) {
      return response;
    }
    return {'success': true};
  }

  Future<Map<String, dynamic>> updateHoliday(int holidayId, Map<String, dynamic> payload) async {
    final dynamic response = await _apiClient.put('/api/v1/holidays/$holidayId', body: payload);
    if (response is Map<String, dynamic>) {
      return response;
    }
    return {'success': true};
  }

  Future<Map<String, dynamic>> cancelHoliday(int holidayId, String reason) async {
    final dynamic response = await _apiClient.post('/api/v1/holidays/$holidayId/cancel', body: {
      'cancellation_reason': reason,
    });
    if (response is Map<String, dynamic>) {
      return response;
    }
    return {'success': true};
  }
}
