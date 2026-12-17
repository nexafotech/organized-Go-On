with open('mobile/lib/services/hod_service.dart', 'r', encoding='utf-8') as f:
    text = f.read()

target_getter = '  int get unreadNotifications => _unreadNotifications;'
replacement_getter = '''  int get unreadNotifications => _unreadNotifications;
  HodMyTeachingData? get myTeaching => _dashboardData?.myTeaching;'''

assert target_getter in text
text = text.replace(target_getter, replacement_getter)

target_fetch = '''      final res = await _apiClient.get('/api/v1/hod/dashboard');
      if (res != null) {
        _dashboardData = HodDashboardData.fromJson(Map<String, dynamic>.from(res as Map));
        _unreadNotifications = _dashboardData!.metrics.unreadNotificationsCount;
      }
      _isLoading = false;
      notifyListeners();
      return _dashboardData;
    } catch (e) {'''

replacement_fetch = '''      final res = await _apiClient.get('/api/v1/hod/dashboard');
      if (res != null) {
        _dashboardData = HodDashboardData.fromJson(Map<String, dynamic>.from(res as Map));
        _unreadNotifications = _dashboardData!.metrics.unreadNotificationsCount;
      }
      _isLoading = false;
      notifyListeners();
      return _dashboardData;
    } catch (e) {'''

method_code = '''
  // 1b. My Teaching
  Future<HodMyTeachingData?> fetchMyTeaching() async {
    try {
      final res = await _apiClient.get('/api/v1/hod/my-teaching');
      if (res != null) {
        final teaching = HodMyTeachingData.fromJson(Map<String, dynamic>.from(res as Map));
        if (_dashboardData != null) {
          _dashboardData = HodDashboardData(
            department: _dashboardData!.department,
            hodName: _dashboardData!.hodName,
            employeeId: _dashboardData!.employeeId,
            metrics: _dashboardData!.metrics,
            todayAttendance: _dashboardData!.todayAttendance,
            unmarkedClassesCount: _dashboardData!.unmarkedClassesCount,
            unmarkedClasses: _dashboardData!.unmarkedClasses,
            facultyAbsencesToday: _dashboardData!.facultyAbsencesToday,
            activeSubstitutionsToday: _dashboardData!.activeSubstitutionsToday,
            ongoingClasses: _dashboardData!.ongoingClasses,
            upcomingClasses: _dashboardData!.upcomingClasses,
            hasOngoingClass: _dashboardData!.hasOngoingClass,
            currentIstTime: _dashboardData!.currentIstTime,
            myTeaching: teaching,
          );
        }
        notifyListeners();
        return teaching;
      }
      return null;
    } catch (_) {
      return null;
    }
  }
'''

target_anchor = '  // 2. Students & Classes'
assert target_anchor in text
text = text.replace(target_anchor, method_code.strip() + '\n\n' + target_anchor)

with open('mobile/lib/services/hod_service.dart', 'w', encoding='utf-8') as f:
    f.write(text)

print('mobile/lib/services/hod_service.dart updated!')
