import 'dart:io';
import 'package:flutter/foundation.dart';
import '../core/config/api_config.dart';
import '../core/network/api_client.dart';
import '../models/faculty_model.dart';
import '../models/recognition_model.dart';
import '../models/faculty_attendance_model.dart';
import '../models/faculty_report_model.dart';

class FacultyService extends ChangeNotifier {
  final ApiClient _apiClient;

  List<FacultyScheduleItem> _schedule = [];
  ActiveClassSlot? _activeSlot;
  bool _hasActiveSlot = false;
  ActiveClassSlot? _upcomingSlot;
  bool _hasUpcomingSlot = false;

  int? _activeSessionId;
  String? _activeSessionStatus;
  List<RosterStudentModel> _roster = [];
  bool _isLoading = false;
  String? _errorMessage;

  bool _isScheduleLoading = false;
  String? _scheduleErrorMessage;

  bool _isClassAdvisorScheduleLoading = false;
  String? _classAdvisorScheduleErrorMessage;

  bool _isClassAdvisor = false;
  AdvisedClassInfo? _advisedClass;
  List<FacultyScheduleItem> _classAdvisorSchedule = [];
  String? _classAdvisorClassName;

  FacultyService({ApiClient? apiClient})
      : _apiClient = apiClient ?? ApiClient();

  List<FacultyScheduleItem> get schedule => _schedule;
  List<FacultyScheduleItem> get classAdvisorSchedule => _classAdvisorSchedule;
  String? get classAdvisorClassName => _classAdvisorClassName;
  ActiveClassSlot? get activeSlot => _activeSlot;
  bool get hasActiveSlot => _hasActiveSlot;
  ActiveClassSlot? get upcomingSlot => _upcomingSlot;
  bool get hasUpcomingSlot => _hasUpcomingSlot;
  int? get activeSessionId => _activeSessionId;
  String? get activeSessionStatus => _activeSessionStatus;
  List<RosterStudentModel> get roster => _roster;
  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;

  bool get isScheduleLoading => _isScheduleLoading;
  String? get scheduleErrorMessage => _scheduleErrorMessage;

  bool get isClassAdvisorScheduleLoading => _isClassAdvisorScheduleLoading;
  String? get classAdvisorScheduleErrorMessage =>
      _classAdvisorScheduleErrorMessage;

  bool get isClassAdvisor => _isClassAdvisor;
  AdvisedClassInfo? get advisedClass => _advisedClass;

  void setMockData({
    List<FacultyScheduleItem>? schedule,
    List<FacultyScheduleItem>? classAdvisorSchedule,
    String? classAdvisorClassName,
    ActiveClassSlot? activeSlot,
    List<RosterStudentModel>? roster,
    bool? isClassAdvisor,
    AdvisedClassInfo? advisedClass,
    bool? isScheduleLoading,
    String? scheduleErrorMessage,
    bool? isClassAdvisorScheduleLoading,
    String? classAdvisorScheduleErrorMessage,
    bool? isLoading,
    String? errorMessage,
  }) {
    if (schedule != null) _schedule = schedule;
    if (classAdvisorSchedule != null)
      _classAdvisorSchedule = classAdvisorSchedule;
    if (classAdvisorClassName != null)
      _classAdvisorClassName = classAdvisorClassName;
    if (activeSlot != null) {
      _activeSlot = activeSlot;
      _hasActiveSlot = true;
    }
    if (roster != null) _roster = roster;
    if (isClassAdvisor != null) _isClassAdvisor = isClassAdvisor;
    if (advisedClass != null) _advisedClass = advisedClass;
    if (isScheduleLoading != null) _isScheduleLoading = isScheduleLoading;
    if (scheduleErrorMessage != null)
      _scheduleErrorMessage = scheduleErrorMessage;
    if (isClassAdvisorScheduleLoading != null)
      _isClassAdvisorScheduleLoading = isClassAdvisorScheduleLoading;
    if (classAdvisorScheduleErrorMessage != null)
      _classAdvisorScheduleErrorMessage = classAdvisorScheduleErrorMessage;
    if (isLoading != null) _isLoading = isLoading;
    if (errorMessage != null) _errorMessage = errorMessage;
    notifyListeners();
  }

  Future<void> fetchSchedule() async {
    _isScheduleLoading = true;
    _scheduleErrorMessage = null;
    notifyListeners();

    try {
      final response = await _apiClient.get(ApiConfig.facultyTimetable);
      if (response is Map &&
          response.containsKey('timetable') &&
          response['timetable'] is List) {
        final List rawList = response['timetable'];
        _schedule = rawList
            .map((item) => FacultyScheduleItem.fromJson(
                Map<String, dynamic>.from(item as Map)))
            .toList();
        _scheduleErrorMessage = null;
      } else {
        if (_schedule.isEmpty) {
          _scheduleErrorMessage = 'Invalid timetable data format from server';
        }
      }
      _isScheduleLoading = false;
      notifyListeners();
    } on ApiException catch (e) {
      _isScheduleLoading = false;
      if (_schedule.isEmpty) {
        _scheduleErrorMessage = e.message;
      }
      notifyListeners();
    } catch (_) {
      _isScheduleLoading = false;
      if (_schedule.isEmpty) {
        _scheduleErrorMessage = 'Failed to load faculty schedule';
      }
      notifyListeners();
    }
  }

  Future<void> fetchClassAdvisorTimetable() async {
    _isClassAdvisorScheduleLoading = true;
    _classAdvisorScheduleErrorMessage = null;
    notifyListeners();

    try {
      final response =
          await _apiClient.get(ApiConfig.facultyClassAdvisorTimetable);
      if (response is Map && response['timetable'] is List) {
        _classAdvisorClassName = response['class_name'] as String?;
        final List rawList = response['timetable'];
        _classAdvisorSchedule = rawList
            .map((item) => FacultyScheduleItem.fromJson(
                Map<String, dynamic>.from(item as Map)))
            .toList();
        _classAdvisorScheduleErrorMessage = null;
        _isClassAdvisorScheduleLoading = false;
        notifyListeners();
      } else {
        _isClassAdvisorScheduleLoading = false;
        if (_classAdvisorSchedule.isEmpty) {
          _classAdvisorScheduleErrorMessage =
              'Invalid timetable data format from server';
        }
        notifyListeners();
      }
    } on ApiException catch (e) {
      _isClassAdvisorScheduleLoading = false;
      if (_classAdvisorSchedule.isEmpty) {
        _classAdvisorScheduleErrorMessage = e.message;
      }
      notifyListeners();
    } catch (e) {
      _isClassAdvisorScheduleLoading = false;
      if (_classAdvisorSchedule.isEmpty) {
        _classAdvisorScheduleErrorMessage =
            kTemporarilyUnavailableMessage;
      }
      notifyListeners();
    }
  }

  Future<void> fetchClassTimetable(int classId) async {
    if (classId <= 0) return;
    _isClassAdvisorScheduleLoading = true;
    _classAdvisorScheduleErrorMessage = null;
    notifyListeners();

    try {
      final response =
          await _apiClient.get(ApiConfig.facultyClassTimetable(classId));
      if (response is Map && response['timetable'] is List) {
        _classAdvisorClassName = response['class_name'] as String?;
        final List rawList = response['timetable'];
        _classAdvisorSchedule = rawList
            .map((item) => FacultyScheduleItem.fromJson(
                Map<String, dynamic>.from(item as Map)))
            .toList();
        _isClassAdvisorScheduleLoading = false;
        _classAdvisorScheduleErrorMessage = null;
        notifyListeners();
      } else {
        _isClassAdvisorScheduleLoading = false;
        _classAdvisorScheduleErrorMessage =
            'Invalid timetable data format from server';
        notifyListeners();
      }
    } on ApiException catch (e) {
      _isClassAdvisorScheduleLoading = false;
      _classAdvisorScheduleErrorMessage = e.message;
      notifyListeners();
    } catch (e) {
      _isClassAdvisorScheduleLoading = false;
      _classAdvisorScheduleErrorMessage =
          kTemporarilyUnavailableMessage;
      notifyListeners();
    }
  }

  Future<void> checkActiveClassSlot() async {
    try {
      final response = await _apiClient.get(ApiConfig.facultyActiveClass);
      if (response is Map) {
        _hasActiveSlot = response['has_active_class'] as bool? ?? false;
        if (response['active_class'] != null &&
            response['active_class'] is Map) {
          _activeSlot = ActiveClassSlot.fromJson(
              Map<String, dynamic>.from(response['active_class'] as Map));
        } else {
          _activeSlot = null;
        }

        if (response['upcoming_class'] != null &&
            response['upcoming_class'] is Map) {
          _upcomingSlot = ActiveClassSlot.fromJson(
              Map<String, dynamic>.from(response['upcoming_class'] as Map));
          _hasUpcomingSlot = true;
        } else {
          _upcomingSlot = null;
          _hasUpcomingSlot = false;
        }

        _isClassAdvisor = response['is_class_advisor'] as bool? ?? false;
        if (response['advised_class'] != null &&
            response['advised_class'] is Map) {
          _advisedClass = AdvisedClassInfo.fromJson(
              Map<String, dynamic>.from(response['advised_class'] as Map));
        } else {
          _advisedClass = null;
        }

        notifyListeners();
      }
    } catch (_) {}
  }

  Future<void> checkActiveSession() async {
    try {
      final response = await _apiClient.get(ApiConfig.facultySessionsActive);
      if (response is Map && response['has_active_session'] == true) {
        final session = response['session'];
        if (session is Map) {
          _activeSessionId = session['session_id'] as int?;
          _activeSessionStatus = session['status'] as String?;
          if (session.containsKey('roster') && session['roster'] is List) {
            final List rawRoster = session['roster'];
            _roster = rawRoster
                .map((item) => RosterStudentModel.fromJson(
                    Map<String, dynamic>.from(item as Map)))
                .toList();
          }
          notifyListeners();
        }
      } else {
        _activeSessionId = null;
        _activeSessionStatus = null;
        _roster = [];
        notifyListeners();
      }
    } catch (_) {}
  }

  Future<void> startSession() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final response = await _apiClient.post(ApiConfig.facultySessionsStart);
      if (response is Map && response.containsKey('session_id')) {
        _activeSessionId = response['session_id'] as int;
        _activeSessionStatus = response['status'] as String? ?? 'ACTIVE';
        await checkActiveSession();
      }
      _isLoading = false;
      notifyListeners();
    } on ApiException catch (e) {
      _isLoading = false;
      _errorMessage = e.message;
      notifyListeners();
      rethrow;
    } catch (e) {
      _isLoading = false;
      _errorMessage = 'Failed to start session';
      notifyListeners();
      rethrow;
    }
  }

  Future<void> markAttendance({
    required int studentId,
    required String status, // "PRESENT", "ABSENT", "OD"
    String? odReason,
  }) async {
    if (_activeSessionId == null) return;

    try {
      final path = ApiConfig.facultyMarkAttendance(_activeSessionId!);
      await _apiClient.post(
        path,
        body: {
          'student_id': studentId,
          'status': status,
          if (odReason != null) 'od_reason': odReason,
        },
      );

      // Local state update for instant UI feedback
      final idx = _roster.indexWhere((r) => r.studentId == studentId);
      if (idx != -1) {
        _roster[idx].attendanceStatus = status;
        _roster[idx].odReason = odReason;
        notifyListeners();
      }
    } on ApiException catch (e) {
      _errorMessage = e.message;
      notifyListeners();
      rethrow;
    }
  }

  Future<RecognitionResultModel> uploadGroupPhoto(
    File imageFile, {
    List<int>? bytes,
    String? filename,
  }) async {
    if (_activeSessionId == null) {
      throw ApiException(400, "No active session running");
    }

    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final path = ApiConfig.facultyRecognizeImage(_activeSessionId!);
      dynamic response;
      if (bytes != null && bytes.isNotEmpty) {
        response = await _apiClient.multipartPostBytes(
          path,
          fileField: 'file',
          bytes: bytes,
          filename: filename ?? 'group_photo.jpg',
        );
      } else {
        response = await _apiClient.multipartPost(
          path,
          fileField: 'file',
          file: imageFile,
        );
      }

      final result = RecognitionResultModel.fromJson(response);
      _isLoading = false;
      notifyListeners();
      return result;
    } on ApiException catch (e) {
      _isLoading = false;
      _errorMessage = e.message;
      notifyListeners();
      rethrow;
    } catch (e) {
      debugPrint('uploadGroupPhoto error: $e');
      _isLoading = false;
      _errorMessage = 'Failed to process group photo: ${e.toString()}';
      notifyListeners();
      rethrow;
    }
  }

  Future<void> confirmRecognition(List<int> confirmedStudentIds) async {
    if (_activeSessionId == null) {
      throw ApiException(400, "No active session running");
    }

    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final path = ApiConfig.facultyConfirmRecognition(_activeSessionId!);
      final payload = {
        "confirmed_candidates": confirmedStudentIds
            .map((id) => {
                  "student_id": id,
                  "status": "PRESENT",
                  "recognized_via": "GROUP_PHOTO"
                })
            .toList()
      };

      await _apiClient.post(path, body: payload);
      await checkActiveSession();
      _isLoading = false;
      notifyListeners();
    } on ApiException catch (e) {
      _isLoading = false;
      _errorMessage = e.message;
      notifyListeners();
      rethrow;
    } catch (e) {
      _isLoading = false;
      _errorMessage = 'Failed to confirm recognition attendance';
      notifyListeners();
      rethrow;
    }
  }

  Future<void> completeSession() async {
    if (_activeSessionId == null) return;

    _isLoading = true;
    notifyListeners();

    try {
      final path = ApiConfig.facultyCompleteSession(_activeSessionId!);
      await _apiClient.post(path);
      _activeSessionId = null;
      _activeSessionStatus = 'COMPLETED';
      _roster = [];
    } on ApiException catch (e) {
      _errorMessage = e.message;
      rethrow;
    } catch (e) {
      _errorMessage = 'Failed to complete session: $e';
      rethrow;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> loadDashboardData() async {
    await Future.wait([
      fetchSchedule().catchError((e) {
        _isScheduleLoading = false;
        if (_schedule.isEmpty) {
          _scheduleErrorMessage = 'Failed to load faculty schedule';
        }
        notifyListeners();
      }),
      checkActiveClassSlot().catchError((_) {}),
      checkActiveSession().catchError((_) {}),
    ]);
    if (_isClassAdvisor) {
      await fetchClassAdvisorTimetable().catchError((_) {});
    }
  }

  Future<AvailablePeriodsResponse> fetchAvailableAttendancePeriods() async {
    try {
      final response = await _apiClient.get(ApiConfig.facultyAvailablePeriods);
      if (response is Map<String, dynamic>) {
        return AvailablePeriodsResponse.fromJson(response);
      } else if (response is Map) {
        return AvailablePeriodsResponse.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
          0, 'Unable to load attendance periods. Check your connection.');
    }
  }

  Future<FacultyAttendanceRosterResponse> fetchAttendanceRoster(
      int timetableEntryId, String date) async {
    try {
      final path = ApiConfig.facultyAttendanceRoster(timetableEntryId, date);
      final response = await _apiClient.get(
        path,
        retryOnTimeout: false,
        timeout: const Duration(seconds: 12),
      );
      if (response is Map<String, dynamic>) {
        return FacultyAttendanceRosterResponse.fromJson(response);
      } else if (response is Map) {
        return FacultyAttendanceRosterResponse.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
          0, 'Unable to load class roster. Check your connection.');
    }
  }

  Future<Map<String, dynamic>> submitAttendanceWindow({
    required int timetableEntryId,
    required String date,
    required List<Map<String, dynamic>> records,
  }) async {
    try {
      final response = await _apiClient.post(
        ApiConfig.facultyAttendanceSubmit,
        body: {
          'timetable_entry_id': timetableEntryId,
          'date': date,
          'records': records,
        },
      );
      if (response is Map<String, dynamic>) {
        return response;
      } else if (response is Map) {
        return Map<String, dynamic>.from(response);
      }
      return {'message': 'Attendance submitted successfully.'};
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
          0, 'Unable to submit attendance. Check your connection.');
    }
  }

  // ─────────────────────────────────────────────────────────────
  // Class Advisor API Methods
  // ─────────────────────────────────────────────────────────────

  Future<ClassAdvisorAvailablePeriodsResponse>
      fetchClassAdvisorAvailablePeriods() async {
    try {
      final response =
          await _apiClient.get(ApiConfig.facultyClassAdvisorAvailablePeriods);
      if (response is Map<String, dynamic>) {
        return ClassAdvisorAvailablePeriodsResponse.fromJson(response);
      } else if (response is Map) {
        return ClassAdvisorAvailablePeriodsResponse.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
          0, 'Unable to load class advisor periods. Check your connection.');
    }
  }

  Future<ClassAdvisorAttendanceRosterResponse> fetchClassAdvisorRoster(
      int timetableEntryId, String date) async {
    try {
      final path = ApiConfig.facultyClassAdvisorRoster(timetableEntryId, date);
      final response = await _apiClient.get(
        path,
        retryOnTimeout: false,
        timeout: const Duration(seconds: 12),
      );
      if (response is Map<String, dynamic>) {
        return ClassAdvisorAttendanceRosterResponse.fromJson(response);
      } else if (response is Map) {
        return ClassAdvisorAttendanceRosterResponse.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
          0, 'Unable to load class advisor roster. Check your connection.');
    }
  }

  Future<ClassAdvisorAttendanceSubmitResponse> submitClassAdvisorAttendance({
    required int timetableEntryId,
    required String date,
    required List<Map<String, dynamic>> records,
    String? expectedLastUpdated,
  }) async {
    try {
      final response = await _apiClient.post(
        ApiConfig.facultyClassAdvisorSubmit,
        body: {
          'timetable_entry_id': timetableEntryId,
          'date': date,
          'records': records,
          if (expectedLastUpdated != null)
            'expected_last_updated': expectedLastUpdated,
        },
      );
      if (response is Map<String, dynamic>) {
        return ClassAdvisorAttendanceSubmitResponse.fromJson(response);
      } else if (response is Map) {
        return ClassAdvisorAttendanceSubmitResponse.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
          0, 'Unable to submit attendance. Check your connection.');
    }
  }

  Future<ClassDailySummaryResponse> fetchClassAdvisorDailySummary(
      String date) async {
    try {
      final path = ApiConfig.facultyClassAdvisorDailySummary(date);
      final response = await _apiClient.get(
        path,
        retryOnTimeout: false,
        timeout: const Duration(seconds: 12),
      );
      if (response is Map<String, dynamic>) {
        return ClassDailySummaryResponse.fromJson(response);
      } else if (response is Map) {
        return ClassDailySummaryResponse.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
          0, 'Unable to load daily summary. Check your connection.');
    }
  }

  // ─────────────────────────────────────────────────────────────
  // Attendance Reports Methods
  // ─────────────────────────────────────────────────────────────

  Future<FacultyAuthorizedReportOptionsModel>
      fetchReportAuthorizedOptions() async {
    try {
      final response =
          await _apiClient.get(ApiConfig.facultyReportAuthorizedOptions);
      if (response is Map<String, dynamic>) {
        return FacultyAuthorizedReportOptionsModel.fromJson(response);
      } else if (response is Map) {
        return FacultyAuthorizedReportOptionsModel.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(0, 'Unable to load authorized report options.');
    }
  }

  Future<FacultyClassSummaryModel> fetchClassSummaryReport({
    required int classId,
    int? subjectId,
    String? startDate,
    String? endDate,
  }) async {
    try {
      final path = ApiConfig.facultyReportClassSummary(
        classId: classId,
        subjectId: subjectId,
        startDate: startDate,
        endDate: endDate,
      );
      final response = await _apiClient.get(
        path,
        retryOnTimeout: false,
        timeout: const Duration(seconds: 12),
      );
      if (response is Map<String, dynamic>) {
        return FacultyClassSummaryModel.fromJson(response);
      } else if (response is Map) {
        return FacultyClassSummaryModel.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(0, 'Unable to load class summary report.');
    }
  }

  Future<FacultyStudentDetailModel> fetchStudentDetailReport({
    required int studentId,
    int? subjectId,
    String? startDate,
    String? endDate,
  }) async {
    try {
      final path = ApiConfig.facultyReportStudentDetail(
        studentId: studentId,
        subjectId: subjectId,
        startDate: startDate,
        endDate: endDate,
      );
      final response = await _apiClient.get(
        path,
        retryOnTimeout: false,
        timeout: const Duration(seconds: 12),
      );
      if (response is Map<String, dynamic>) {
        return FacultyStudentDetailModel.fromJson(response);
      } else if (response is Map) {
        return FacultyStudentDetailModel.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(0, 'Unable to load student detail report.');
    }
  }

  Future<FacultyDateMatrixModel> fetchDateMatrixReport({
    required int classId,
    required String date,
    int? subjectId,
  }) async {
    try {
      final path = ApiConfig.facultyReportDateMatrix(
        classId: classId,
        date: date,
        subjectId: subjectId,
      );
      final response = await _apiClient.get(
        path,
        retryOnTimeout: false,
        timeout: const Duration(seconds: 12),
      );
      if (response is Map<String, dynamic>) {
        return FacultyDateMatrixModel.fromJson(response);
      } else if (response is Map) {
        return FacultyDateMatrixModel.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(0, 'Unable to load date matrix report.');
    }
  }

  Future<FacultyHistoricalMatrixModel> fetchHistoricalMatrixReport({
    required int classId,
    int? subjectId,
    String? startDate,
    String? endDate,
  }) async {
    try {
      final path = ApiConfig.facultyReportHistoricalMatrix(
        classId: classId,
        subjectId: subjectId,
        startDate: startDate,
        endDate: endDate,
      );
      final response = await _apiClient.get(
        path,
        retryOnTimeout: false,
        timeout: const Duration(seconds: 12),
      );
      if (response is Map<String, dynamic>) {
        return FacultyHistoricalMatrixModel.fromJson(response);
      } else if (response is Map) {
        return FacultyHistoricalMatrixModel.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(0, 'Unable to load historical matrix report.');
    }
  }

  // ─────────────────────────────────────────────────────────────
  // Phase 8: Retrospective Periods & Batch Photo Recognition
  // ─────────────────────────────────────────────────────────────

  Future<FacultyPeriodsForDateResponse> fetchPeriodsForDate(String date) async {
    try {
      final path = ApiConfig.facultyAttendancePeriodsForDate(date);
      final response = await _apiClient.get(
        path,
        retryOnTimeout: false,
        timeout: const Duration(seconds: 12),
      );
      if (response is Map<String, dynamic>) {
        return FacultyPeriodsForDateResponse.fromJson(response);
      } else if (response is Map) {
        return FacultyPeriodsForDateResponse.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(0, 'Unable to load periods for date: $e');
    }
  }

  Future<ClassAdvisorPeriodsForDateResponse> fetchClassAdvisorPeriodsForDate(
      String date) async {
    try {
      final path = ApiConfig.facultyClassAdvisorPeriodsForDate(date);
      final response = await _apiClient.get(
        path,
        retryOnTimeout: false,
        timeout: const Duration(seconds: 12),
      );
      if (response is Map<String, dynamic>) {
        return ClassAdvisorPeriodsForDateResponse.fromJson(response);
      } else if (response is Map) {
        return ClassAdvisorPeriodsForDateResponse.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
          0, 'Unable to load class advisor periods for date: $e');
    }
  }

  Future<BatchRecognitionResultModel> batchRecognizePhotos({
    required int timetableEntryId,
    required String date,
    required List<({String filename, List<int> bytes})> files,
  }) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final path = ApiConfig.facultyAttendanceBatchRecognize;
      final fields = {
        'timetable_entry_id': timetableEntryId.toString(),
        'date': date,
      };

      Future<BatchRecognitionResultModel> sendChunk(
          List<({String filename, List<int> bytes})> chunk) async {
        final response = await _apiClient.multipartPostMultipleFilesBytes(
          path,
          fileField: 'files',
          files: chunk,
          fields: fields,
        );
        if (response is Map<String, dynamic>) {
          return BatchRecognitionResultModel.fromJson(response);
        } else if (response is Map) {
          return BatchRecognitionResultModel.fromJson(
              Map<String, dynamic>.from(response));
        }
        throw ApiException(500, 'Invalid server response format');
      }

      if (files.length <= 1) {
        final result = await sendChunk(files);
        _isLoading = false;
        notifyListeners();
        return result;
      }

      // Process multi-photo batches 1 photo per request to prevent gateway 408
      // timeouts and oversized multipart payloads on mobile connections.
      final List<BatchRecognitionResultModel> partialResults = [];
      ApiException? lastApiException;

      for (final file in files) {
        try {
          final singleResult = await sendChunk([file]);
          partialResults.add(singleResult);
        } on ApiException catch (e) {
          lastApiException = e;
          partialResults.add(BatchRecognitionResultModel(
            totalPhotos: 1,
            photosProcessed: 0,
            photosFailed: 1,
            totalFacesDetected: 0,
            uniqueRecognizedCount: 0,
            recognizedStudents: const [],
            photoSummaries: [
              BatchPhotoSummary(
                filename: file.filename,
                facesDetected: 0,
                recognizedCount: 0,
                status: 'ERROR',
                errorDetail: e.message,
              ),
            ],
          ));
        }
      }

      final merged = BatchRecognitionResultModel.merge(partialResults);
      if (merged.photosProcessed == 0 && lastApiException != null) {
        throw lastApiException;
      }

      _isLoading = false;
      notifyListeners();
      return merged;
    } on ApiException catch (e) {
      _isLoading = false;
      _errorMessage = e.message;
      notifyListeners();
      rethrow;
    } catch (e) {
      _isLoading = false;
      _errorMessage = 'Batch photo recognition failed: $e';
      notifyListeners();
      throw ApiException(0, 'Batch photo recognition failed: $e');
    }
  }

  // ─────────────────────────────────────────────────────────────
  // Phase 9: Faculty Date-Range Attendance Report & Exports
  // ─────────────────────────────────────────────────────────────

  Future<AttendanceRangeReportModel> fetchAttendanceRangeReport({
    required int classId,
    required String fromDate,
    required String toDate,
    int? subjectId,
  }) async {
    try {
      final path = ApiConfig.facultyReportRange(
        classId: classId,
        fromDate: fromDate,
        toDate: toDate,
        subjectId: subjectId,
      );
      final response = await _apiClient.get(
        path,
        retryOnTimeout: false,
        timeout: const Duration(seconds: 12),
      );
      if (response is Map<String, dynamic>) {
        return AttendanceRangeReportModel.fromJson(response);
      } else if (response is Map) {
        return AttendanceRangeReportModel.fromJson(
            Map<String, dynamic>.from(response));
      }
      throw ApiException(500, 'Invalid server response format');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(0, 'Unable to load date range attendance report: $e');
    }
  }

  Future<List<int>> downloadAttendanceRangePdf({
    required int classId,
    required String fromDate,
    required String toDate,
    int? subjectId,
  }) async {
    final path = ApiConfig.facultyReportRangePdf(
      classId: classId,
      fromDate: fromDate,
      toDate: toDate,
      subjectId: subjectId,
    );
    return await _apiClient.getBytes(path);
  }

  Future<List<int>> downloadAttendanceRangeExcel({
    required int classId,
    required String fromDate,
    required String toDate,
    int? subjectId,
  }) async {
    final path = ApiConfig.facultyReportRangeExcel(
      classId: classId,
      fromDate: fromDate,
      toDate: toDate,
      subjectId: subjectId,
    );
    return await _apiClient.getBytes(path);
  }

  /// Update Faculty Self-Service Profile Details
  Future<bool> updateProfileDetails({
    String? fullName,
    String? email,
    String? phone,
    String? avatarId,
  }) async {
    final payload = <String, dynamic>{};
    if (fullName != null && fullName.trim().isNotEmpty)
      payload['full_name'] = fullName.trim();
    if (email != null) payload['email'] = email.trim();
    if (phone != null) payload['phone'] = phone.trim();
    if (avatarId != null && avatarId.trim().isNotEmpty)
      payload['avatar_id'] = avatarId.trim();

    try {
      final response = await _apiClient.patch(
        ApiConfig.facultyProfile,
        body: payload,
      );
      return response is Map &&
          (response['success'] == true || response.containsKey('user_id'));
    } catch (e) {
      debugPrint('[FacultyService] updateProfileDetails error: $e');
      rethrow;
    }
  }

  /// Update Faculty Avatar
  Future<bool> updateAvatar(String avatarId) async {
    try {
      final response = await _apiClient.patch(
        ApiConfig.facultyAvatar,
        body: {'avatar_id': avatarId},
      );
      return response is Map && response['success'] == true;
    } catch (e) {
      debugPrint('[FacultyService] updateAvatar error: $e');
      rethrow;
    }
  }
}
