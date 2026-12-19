import re
import sys

def patch_file(path, replacements):
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content
    for target, rep in replacements:
        if target not in content:
            print(f"FAILED to find target in {path}:\n{target[:100]}...")
            return False
        content = content.replace(target, rep)

    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(content)
    print(f"Successfully patched {path}")
    return True

# 1. Patch login_screen.dart
login_path = "mobile/lib/auth/screens/login_screen.dart"
with open(login_path, 'r', encoding='utf-8') as f:
    login_content = f.read()

# Replace _ServerConfigDialog class definition with typedef
server_dialog_class_start = "class _ServerConfigDialog extends StatefulWidget {"
if server_dialog_class_start in login_content:
    idx = login_content.find(server_dialog_class_start)
    login_content = login_content[:idx] + "typedef _ServerConfigDialog = ServerConfigDialog;\n"
    print("Replaced _ServerConfigDialog in login_screen.dart with typedef")

# Update _isServerUnreachable block
old_login_block = """    if (_isServerUnreachable) {
      return ServerConnectionFailureView(
        isRetrying: _isCheckingConnection,
        onRetry: _retryServerConnection,
        onSignInAgain: () {
          setState(() {
            _isServerUnreachable = false;
            _localErrorMessage = null;
          });
        },
        onConfigureServer: _showServerConfigDialog,
        technicalDetails: _connectionErrorDetail,
      );
    }"""

new_login_block = """    if (_isServerUnreachable) {
      return ServerConnectionFailureView(
        title: 'Server Unavailable',
        retryButtonText: 'Sign In Again',
        isRetrying: _isCheckingConnection,
        onRetry: _retryServerConnection,
        onSignInAgain: () {
          setState(() {
            _isServerUnreachable = false;
            _localErrorMessage = null;
          });
        },
        onConfigureServer: _showServerConfigDialog,
        technicalDetails: _connectionErrorDetail,
      );
    }"""

# Normalize newlines for replacement
login_content = login_content.replace(old_login_block.replace('\r\n', '\n'), new_login_block)
login_content = login_content.replace(old_login_block, new_login_block)
with open(login_path, 'w', encoding='utf-8', newline='') as f:
    f.write(login_content)

# 2. Patch splash_screen.dart
splash_path = "mobile/lib/auth/screens/splash_screen.dart"
with open(splash_path, 'r', encoding='utf-8') as f:
    splash_content = f.read()

old_splash_block = """        child: ServerConnectionFailureView(
          isRetrying: _isCheckingConnection,
          onRetry: _retryConnection,
          onSignInAgain: () => _navigateSafely(null),
          technicalDetails: _technicalDetails,
        ),"""

new_splash_block = """        child: ServerConnectionFailureView(
          title: 'Server Unavailable',
          retryButtonText: 'Sign In Again',
          isRetrying: _isCheckingConnection,
          onRetry: _retryConnection,
          onSignInAgain: () => _navigateSafely(null),
          technicalDetails: _technicalDetails,
        ),"""

splash_content = splash_content.replace(old_splash_block.replace('\r\n', '\n'), new_splash_block)
splash_content = splash_content.replace(old_splash_block, new_splash_block)
with open(splash_path, 'w', encoding='utf-8', newline='') as f:
    f.write(splash_content)
print("Patched splash_screen.dart")

# 3. Patch student_profile_screen.dart
profile_path = "mobile/lib/student/screens/student_profile_screen.dart"
with open(profile_path, 'r', encoding='utf-8') as f:
    profile_content = f.read()

old_profile_summary = """    if (summary == null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.xl),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Container(
                padding: const EdgeInsets.all(AppSpacing.md),
                decoration: BoxDecoration(
                  color: colors.surfaceMuted,
                  shape: BoxShape.circle,
                ),
                child: Icon(Icons.person_off_outlined,
                    size: 48, color: colors.textMuted),
              ),
              const SizedBox(height: AppSpacing.md),
              Text(
                'Student profile details unavailable',
                style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                    color: colors.textPrimary),
              ),
              const SizedBox(height: AppSpacing.xs),
              Text(
                'Unable to retrieve your student information from the server.',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 13, color: colors.textSecondary),
              ),
              const SizedBox(height: AppSpacing.lg),
              PrimaryButton(
                text: 'Retry',
                icon: Icons.refresh_rounded,
                onPressed: () => studentService.fetchStudentSummary(),
              ),
            ],
          ),
        ),
      );
    }"""

new_profile_summary = """    if (summary == null) {
      if (studentService.isNetworkError ||
          (studentService.errorMessage != null &&
              (studentService.errorMessage!.toLowerCase().contains('unable to reach') ||
               studentService.errorMessage!.toLowerCase().contains('connection') ||
               studentService.errorMessage!.toLowerCase().contains('server')))) {
        return ServerConnectionFailureView(
          isFullScreen: false,
          onRetry: () => studentService.fetchStudentSummary(),
          onConfigureServer: () => ServerConfigDialog.show(context),
          technicalDetails: studentService.errorMessage,
        );
      }

      return Center(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.xl),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Container(
                padding: const EdgeInsets.all(AppSpacing.md),
                decoration: BoxDecoration(
                  color: colors.surfaceMuted,
                  shape: BoxShape.circle,
                ),
                child: Icon(Icons.person_off_outlined,
                    size: 48, color: colors.textMuted),
              ),
              const SizedBox(height: AppSpacing.md),
              Text(
                'Student profile details unavailable',
                style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                    color: colors.textPrimary),
              ),
              const SizedBox(height: AppSpacing.xs),
              Text(
                'Unable to retrieve your student information from the server.',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 13, color: colors.textSecondary),
              ),
              const SizedBox(height: AppSpacing.lg),
              PrimaryButton(
                text: 'Retry',
                icon: Icons.refresh_rounded,
                onPressed: () => studentService.fetchStudentSummary(),
              ),
            ],
          ),
        ),
      );
    }"""

profile_content = profile_content.replace(old_profile_summary.replace('\r\n', '\n'), new_profile_summary)
profile_content = profile_content.replace(old_profile_summary, new_profile_summary)
with open(profile_path, 'w', encoding='utf-8', newline='') as f:
    f.write(profile_content)
print("Patched student_profile_screen.dart")

# 4. Patch student_timetable_screen.dart
timetable_path = "mobile/lib/student/screens/student_timetable_screen.dart"
with open(timetable_path, 'r', encoding='utf-8') as f:
    timetable_content = f.read()

old_timetable_error = """    if (anyError != null && timetable.isEmpty) {"""
new_timetable_error = """    if (studentService.isNetworkError && timetable.isEmpty) {
      return Scaffold(
        backgroundColor: colors.background,
        body: ServerConnectionFailureView(
          isFullScreen: false,
          onRetry: () => studentService.fetchTimetable(),
          onConfigureServer: () => ServerConfigDialog.show(context),
          technicalDetails: studentService.errorMessage,
        ),
      );
    }

    if (anyError != null && timetable.isEmpty) {"""

timetable_content = timetable_content.replace(old_timetable_error.replace('\r\n', '\n'), new_timetable_error)
timetable_content = timetable_content.replace(old_timetable_error, new_timetable_error)
with open(timetable_path, 'w', encoding='utf-8', newline='') as f:
    f.write(timetable_content)
print("Patched student_timetable_screen.dart")

# 5. Patch student_attendance_report_screen.dart
attendance_path = "mobile/lib/student/screens/student_attendance_report_screen.dart"
with open(attendance_path, 'r', encoding='utf-8') as f:
    attendance_content = f.read()

old_att_body = """    final Widget bodyContent = studentService.isLoading && summary == null
        ? const Center(child: CircularProgressIndicator())
        : RefreshIndicator("""

new_att_body = """    final Widget bodyContent = studentService.isLoading && summary == null
        ? const Center(child: CircularProgressIndicator())
        : studentService.isNetworkError && summary == null
            ? ServerConnectionFailureView(
                isFullScreen: false,
                onRetry: _refreshData,
                onConfigureServer: () => ServerConfigDialog.show(context),
                technicalDetails: studentService.errorMessage,
              )
            : RefreshIndicator("""

attendance_content = attendance_content.replace(old_att_body.replace('\r\n', '\n'), new_att_body)
attendance_content = attendance_content.replace(old_att_body, new_att_body)
with open(attendance_path, 'w', encoding='utf-8', newline='') as f:
    f.write(attendance_content)
print("Patched student_attendance_report_screen.dart")

# 6. Patch student_dashboard_screen.dart
dash_path = "mobile/lib/student/screens/student_dashboard_screen.dart"
with open(dash_path, 'r', encoding='utf-8') as f:
    dash_content = f.read()

old_dash_view = """      if (studentService.isNetworkError) {
        return ServerConnectionFailureView(
          isFullScreen: false,
          onRetry: () => studentService.loadDashboardData(),
          onSignInAgain: () {
            Navigator.of(context).pushAndRemoveUntil(
              MaterialPageRoute(builder: (_) => const LoginScreen()),
              (route) => false,
            );
          },
        );
      }"""

new_dash_view = """      if (studentService.isNetworkError) {
        return ServerConnectionFailureView(
          isFullScreen: false,
          onRetry: () => studentService.loadDashboardData(),
          onConfigureServer: () => ServerConfigDialog.show(context),
          technicalDetails: studentService.errorMessage,
          onSignInAgain: () {
            Navigator.of(context).pushAndRemoveUntil(
              MaterialPageRoute(builder: (_) => const LoginScreen()),
              (route) => false,
            );
          },
        );
      }"""

dash_content = dash_content.replace(old_dash_view.replace('\r\n', '\n'), new_dash_view)
dash_content = dash_content.replace(old_dash_view, new_dash_view)
with open(dash_path, 'w', encoding='utf-8', newline='') as f:
    f.write(dash_content)
print("Patched student_dashboard_screen.dart")

# 7. Patch student_service.dart error handling
student_service_path = "mobile/lib/services/student_service.dart"
with open(student_service_path, 'r', encoding='utf-8') as f:
    service_content = f.read()

old_service_fetch_summary = """    } on ApiException catch (e) {
      _isLoading = false;
      _isNetworkError = e.statusCode == 0;
      _errorMessage = e.message;
      notifyListeners();
    } catch (e) {
      _isLoading = false;
      _isNetworkError = false;
      _errorMessage = 'Failed to load student summary';
      notifyListeners();
    }"""

new_service_fetch_summary = """    } on ApiException catch (e) {
      _isLoading = false;
      _isNetworkError = e.statusCode == 0 || e.statusCode >= 500;
      _errorMessage = e.message;
      notifyListeners();
    } catch (e) {
      _isLoading = false;
      final errStr = e.toString().toLowerCase();
      _isNetworkError = errStr.contains('socket') ||
          errStr.contains('connection') ||
          errStr.contains('timeout') ||
          errStr.contains('clientexception') ||
          errStr.contains('refused') ||
          errStr.contains('handshake') ||
          errStr.contains('reach the server');
      _errorMessage = 'Failed to load student summary: $e';
      notifyListeners();
    }"""

service_content = service_content.replace(old_service_fetch_summary.replace('\r\n', '\n'), new_service_fetch_summary)
service_content = service_content.replace(old_service_fetch_summary, new_service_fetch_summary)

old_service_fetch_timetable = """    } on ApiException catch (e) {
      if (_summary == null) {
        _errorMessage = e.message;
        _isNetworkError = e.statusCode == 0;
        notifyListeners();
      }
    } catch (e) {
      if (_summary == null) {
        _errorMessage = 'Failed to load timetable';
        _isNetworkError = false;
        notifyListeners();
      }
    }"""

new_service_fetch_timetable = """    } on ApiException catch (e) {
      if (_summary == null) {
        _errorMessage = e.message;
        _isNetworkError = e.statusCode == 0 || e.statusCode >= 500;
        notifyListeners();
      }
    } catch (e) {
      if (_summary == null) {
        final errStr = e.toString().toLowerCase();
        _isNetworkError = errStr.contains('socket') ||
            errStr.contains('connection') ||
            errStr.contains('timeout') ||
            errStr.contains('clientexception') ||
            errStr.contains('refused') ||
            errStr.contains('handshake') ||
            errStr.contains('reach the server');
        _errorMessage = 'Failed to load timetable';
        notifyListeners();
      }
    }"""

service_content = service_content.replace(old_service_fetch_timetable.replace('\r\n', '\n'), new_service_fetch_timetable)
service_content = service_content.replace(old_service_fetch_timetable, new_service_fetch_timetable)

with open(student_service_path, 'w', encoding='utf-8', newline='') as f:
    f.write(service_content)
print("Patched student_service.dart")
