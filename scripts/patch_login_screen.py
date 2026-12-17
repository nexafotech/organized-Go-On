path = 'mobile/lib/auth/screens/login_screen.dart'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace _checkServerHealthBackground
old_health = '''  Future<void> _checkServerHealthBackground() async {
    try {
      final connectivity = ServerConnectivityService();
      final result = await connectivity.checkConnectivity();
      if (!mounted) return;
      setState(() {
        if (result.isReachable) {
          _backendHealth = BackendHealthState.connected;
          _isServerUnreachable = false;
          _checkAppUpdateSilently();
        } else {
          _backendHealth = BackendHealthState.disconnected;
        }
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _backendHealth = BackendHealthState.disconnected;
      });
    }
  }'''

new_health = '''  Future<void> _checkServerHealthBackground() async {
    try {
      final connectivity = ServerConnectivityService();
      var result = await connectivity.checkConnectivity();

      // If current baseUrl is unreachable or returns 404, automatically discover active candidate endpoint!
      if (!result.isReachable || result.status != ServerConnectionStatus.connected) {
        final activeEndpoint = await connectivity.discoverActiveEndpoint();
        if (activeEndpoint != null) {
          ApiConfig.setBaseUrl(activeEndpoint);
          await _prefsService.saveCustomBackendUrl(activeEndpoint);
          result = await connectivity.checkConnectivity();
        }
      }

      if (!mounted) return;
      setState(() {
        if (result.isReachable && result.status == ServerConnectionStatus.connected) {
          _backendHealth = BackendHealthState.connected;
          _isServerUnreachable = false;
          _checkAppUpdateSilently();
        } else {
          _backendHealth = BackendHealthState.disconnected;
        }
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _backendHealth = BackendHealthState.disconnected;
      });
    }
  }

  void _navigateToDashboard(UserModel user) {
    if (user.isPrincipal) {
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const PrincipalDashboardScreen()),
      );
    } else if (user.isHod) {
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const HodDashboardScreen()),
      );
    } else if (user.isAdmin) {
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const AdminStudentFaceScreen()),
      );
    } else if (user.isFaculty) {
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const FacultyDashboardScreen()),
      );
    } else {
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const StudentDashboardScreen()),
      );
    }
  }'''

content = content.replace(old_health, new_health)

# Replace navigation in _handleSignIn
old_nav = '''      if (user != null) {
        NotificationService().setAppReadyForNavigation(true);
        NotificationService().dispatchPendingDeepLink();
        if (user.isPrincipal) {
          Navigator.of(context).pushReplacement(
            MaterialPageRoute(builder: (_) => const PrincipalDashboardScreen()),
          );
        } else if (user.isHod) {
          Navigator.of(context).pushReplacement(
            MaterialPageRoute(builder: (_) => const HodDashboardScreen()),
          );
        } else if (user.isAdmin) {
          Navigator.of(context).pushReplacement(
            MaterialPageRoute(builder: (_) => const AdminStudentFaceScreen()),
          );
        } else if (user.isFaculty) {
          Navigator.of(context).pushReplacement(
            MaterialPageRoute(builder: (_) => const FacultyDashboardScreen()),
          );
        } else if (user.isStudent) {
          Navigator.of(context).pushReplacement(
            MaterialPageRoute(builder: (_) => const StudentDashboardScreen()),
          );
        } else {
          Navigator.of(context).pushReplacement(
            MaterialPageRoute(builder: (_) => const StudentDashboardScreen()),
          );
        }
      }
    } on ApiException catch (e) {'''

new_nav = '''      if (user != null) {
        NotificationService().setAppReadyForNavigation(true);
        NotificationService().dispatchPendingDeepLink();
        _navigateToDashboard(user);
      }
    } on ApiException catch (e) {
      if (!mounted) return;
      if (e.statusCode == 404) {
        // Route not found or stale endpoint: attempt dynamic auto-discovery and retry once
        try {
          final connectivity = ServerConnectivityService();
          final activeEndpoint = await connectivity.discoverActiveEndpoint();
          if (activeEndpoint != null && activeEndpoint != ApiConfig.baseUrl) {
            ApiConfig.setBaseUrl(activeEndpoint);
            await _prefsService.saveCustomBackendUrl(activeEndpoint);
            final retryUser = await authService.login(
              _identifierController.text.trim(),
              _passwordController.text,
            );
            if (!mounted) return;
            if (retryUser != null) {
              await _prefsService.saveKeepMeSignedIn(_keepMeSignedIn);
              NotificationService().setAppReadyForNavigation(true);
              NotificationService().dispatchPendingDeepLink();
              _navigateToDashboard(retryUser);
              return;
            }
          }
        } catch (_) {}
      }'''

content = content.replace(old_nav, new_nav)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Successfully patched login_screen.dart')
