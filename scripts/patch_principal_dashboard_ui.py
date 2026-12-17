with open("mobile/lib/principal/screens/principal_dashboard_screen.dart", "r", encoding="utf-8") as f:
    s = f.read()

# Add import
if "principal_profile_screen.dart" not in s:
    s = "import 'principal_profile_screen.dart';\n" + s

# Add My Profile to AppBar actions
old_actions = """          // Menu for Audit Trail (Module 9), Preferences (Module 10) & Logout
          PopupMenuButton<String>(
            icon: const Icon(Icons.more_vert),
            onSelected: (val) {
              if (val == 'preferences') {
                _openPreferencesDialog(context);
              } else if (val == 'audit') {
                _openAuditTrailDialog(context);
              } else if (val == 'logout') {
                _handleLogout(context);
              }
            },
            itemBuilder: (ctx) => [
              const PopupMenuItem(
                value: 'preferences',
                child: Row(children: [Icon(Icons.tune, size: 18), SizedBox(width: 8), Text('My Preferences')]),
              ),
              const PopupMenuItem(
                value: 'audit',
                child: Row(children: [Icon(Icons.history, size: 18), SizedBox(width: 8), Text('Activity Audit Trail')]),
              ),
              const PopupMenuDivider(),
              const PopupMenuItem(
                value: 'logout',
                child: Row(children: [Icon(Icons.logout, size: 18, color: Colors.red), SizedBox(width: 8), Text('Sign Out', style: TextStyle(color: Colors.red))]),
              ),
            ],
          ),"""

new_actions = """          // Profile Button
          IconButton(
            icon: const Icon(Icons.account_circle_outlined),
            tooltip: 'My Principal Profile',
            onPressed: () {
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const PrincipalProfileScreen()),
              );
            },
          ),
          // Menu for Audit Trail (Module 9), Preferences (Module 10) & Logout
          PopupMenuButton<String>(
            icon: const Icon(Icons.more_vert),
            onSelected: (val) {
              if (val == 'profile') {
                Navigator.of(context).push(
                  MaterialPageRoute(builder: (_) => const PrincipalProfileScreen()),
                );
              } else if (val == 'preferences') {
                _openPreferencesDialog(context);
              } else if (val == 'audit') {
                _openAuditTrailDialog(context);
              } else if (val == 'logout') {
                _handleLogout(context);
              }
            },
            itemBuilder: (ctx) => [
              const PopupMenuItem(
                value: 'profile',
                child: Row(children: [Icon(Icons.person_outline, size: 18), SizedBox(width: 8), Text('My Profile')]),
              ),
              const PopupMenuDivider(),
              const PopupMenuItem(
                value: 'preferences',
                child: Row(children: [Icon(Icons.tune, size: 18), SizedBox(width: 8), Text('My Preferences')]),
              ),
              const PopupMenuItem(
                value: 'audit',
                child: Row(children: [Icon(Icons.history, size: 18), SizedBox(width: 8), Text('Activity Audit Trail')]),
              ),
              const PopupMenuDivider(),
              const PopupMenuItem(
                value: 'logout',
                child: Row(children: [Icon(Icons.logout, size: 18, color: Colors.red), SizedBox(width: 8), Text('Sign Out', style: TextStyle(color: Colors.red))]),
              ),
            ],
          ),"""

if old_actions in s:
    s = s.replace(old_actions, new_actions)
    print("Added Profile to AppBar actions in principal_dashboard_screen.dart")
else:
    print("Could not match old_actions in principal_dashboard_screen.dart")

# Fix overall attendance rate in overview banner
old_overview_rate = """                      Text(
                        '${metrics?.overallAttendanceRate.toStringAsFixed(1) ?? "100.0"}%',
                        style: const TextStyle(color: Colors.white, fontSize: 32, fontWeight: FontWeight.bold),
                      ),"""

new_overview_rate = """                      Text(
                        (metrics != null && metrics.todaySessionsCount > 0)
                            ? '${metrics.overallAttendanceRate.toStringAsFixed(1)}%'
                            : (metrics != null ? 'No Sessions' : '--'),
                        style: const TextStyle(color: Colors.white, fontSize: (metrics != null && metrics.todaySessionsCount > 0) ? 32 : 24, fontWeight: FontWeight.bold),
                      ),"""

if old_overview_rate in s:
    s = s.replace(old_overview_rate, new_overview_rate)
    print("Fixed overall attendance rate in overview banner")

# Fix attendance tab overall rate
old_att_rate = """_buildAttendanceMetric('Overall Rate', '${summary?.attendanceRate.toStringAsFixed(1) ?? "100.0"}%', colors.primary, colors),"""

new_att_rate = """_buildAttendanceMetric(
                'Overall Rate',
                (summary != null && summary.totalMarkedRecords > 0)
                    ? '${summary.attendanceRate.toStringAsFixed(1)}%'
                    : (summary != null ? 'No Records' : '--'),
                colors.primary,
                colors,
              ),"""

if old_att_rate in s:
    s = s.replace(old_att_rate, new_att_rate)
    print("Fixed overall rate in attendance tab")

# Add error banner to Overview tab
old_overview_listview = """    return RefreshIndicator(
      onRefresh: _refreshAll,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // College Attendance Banner"""

new_overview_listview = """    return RefreshIndicator(
      onRefresh: _refreshAll,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (service.errorMessage != null && service.dashboardData == null)
            Container(
              margin: const EdgeInsets.only(bottom: 16),
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: colors.errorBg,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: colors.error.withValues(alpha: 0.4)),
              ),
              child: Row(
                children: [
                  Icon(Icons.error_outline, color: colors.error),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      'Failed to load dashboard: ${service.errorMessage}',
                      style: TextStyle(color: colors.error, fontSize: 13),
                    ),
                  ),
                  TextButton(
                    onPressed: _refreshAll,
                    child: const Text('Retry'),
                  ),
                ],
              ),
            ),
          // College Attendance Banner"""

if old_overview_listview in s:
    s = s.replace(old_overview_listview, new_overview_listview)
    print("Added error banner to overview tab")

with open("mobile/lib/principal/screens/principal_dashboard_screen.dart", "w", encoding="utf-8") as f:
    f.write(s)
print("principal_dashboard_screen.dart updated successfully!")
