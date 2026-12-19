import sys

# 1. Student Dashboard
p1 = 'mobile/lib/student/screens/student_dashboard_screen.dart'
txt1 = open(p1, 'r', encoding='utf-8').read()
t1 = 'AppUpdateBanner.checkPostUpdateNotice(context);'
r1 = '''AppUpdateBanner.checkPostUpdateNotice(context);
      if (kIsWeb) {
        Future.delayed(const Duration(milliseconds: 1200), () {
          if (mounted) WebPushPermissionDialog.showIfNeeded(context);
        });
      }'''
if 'WebPushPermissionDialog.showIfNeeded' not in txt1:
    assert t1 in txt1, "Target 1 not found in Student Dashboard"
    txt1 = txt1.replace(t1, r1, 1)
    open(p1, 'w', encoding='utf-8').write(txt1)
    print("Patched StudentDashboard")
else:
    print("StudentDashboard already patched")

# 2. Faculty Dashboard
p2 = 'mobile/lib/faculty/screens/faculty_dashboard_screen.dart'
txt2 = open(p2, 'r', encoding='utf-8').read()
t2 = 'AppUpdateBanner.checkPostUpdateNotice(context);'
r2 = '''AppUpdateBanner.checkPostUpdateNotice(context);
      if (kIsWeb) {
        Future.delayed(const Duration(milliseconds: 1200), () {
          if (mounted) WebPushPermissionDialog.showIfNeeded(context);
        });
      }'''
if 'WebPushPermissionDialog.showIfNeeded' not in txt2:
    assert t2 in txt2, "Target 2 not found in Faculty Dashboard"
    txt2 = txt2.replace(t2, r2, 1)
    open(p2, 'w', encoding='utf-8').write(txt2)
    print("Patched FacultyDashboard")
else:
    print("FacultyDashboard already patched")

# 3. HOD Dashboard
p3 = 'mobile/lib/hod/screens/hod_dashboard_screen.dart'
txt3 = open(p3, 'r', encoding='utf-8').read()
t3 = 'notifService.refreshUnreadCount(ApiClient());\n      } catch (_) {}'
r3 = '''notifService.refreshUnreadCount(ApiClient());
      } catch (_) {}
      if (kIsWeb) {
        Future.delayed(const Duration(milliseconds: 1200), () {
          if (mounted) WebPushPermissionDialog.showIfNeeded(context);
        });
      }'''
if 'WebPushPermissionDialog.showIfNeeded' not in txt3:
    assert t3 in txt3, "Target 3 not found in HOD Dashboard"
    txt3 = txt3.replace(t3, r3, 1)
    open(p3, 'w', encoding='utf-8').write(txt3)
    print("Patched HodDashboard")
else:
    print("HodDashboard already patched")

# 4. Principal Dashboard
p4 = 'mobile/lib/principal/screens/principal_dashboard_screen.dart'
txt4 = open(p4, 'r', encoding='utf-8').read()
t4 = '''      if (authService.currentUser?.forcePasswordChange == true) {
        ChangePasswordDialog.show(context, isMandatory: true);
      }'''
r4 = '''      if (authService.currentUser?.forcePasswordChange == true) {
        ChangePasswordDialog.show(context, isMandatory: true);
      }
      if (kIsWeb) {
        Future.delayed(const Duration(milliseconds: 1200), () {
          if (mounted) WebPushPermissionDialog.showIfNeeded(context);
        });
      }'''
if 'WebPushPermissionDialog.showIfNeeded' not in txt4:
    assert t4 in txt4, "Target 4 not found in Principal Dashboard"
    txt4 = txt4.replace(t4, r4, 1)
    open(p4, 'w', encoding='utf-8').write(txt4)
    print("Patched PrincipalDashboard")
else:
    print("PrincipalDashboard already patched")

# 5. Admin Dashboard
p5 = 'mobile/lib/admin/screens/admin_student_face_screen.dart'
txt5 = open(p5, 'r', encoding='utf-8').read()
if 'import \'package:flutter/foundation.dart\';' not in txt5:
    txt5 = 'import \'package:flutter/foundation.dart\';\n' + txt5

t5 = '''    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadData();
    });'''
r5 = '''    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadData();
      if (kIsWeb) {
        Future.delayed(const Duration(milliseconds: 1200), () {
          if (mounted) WebPushPermissionDialog.showIfNeeded(context);
        });
      }
    });'''
if 'WebPushPermissionDialog.showIfNeeded' not in txt5:
    assert t5 in txt5, "Target 5 not found in Admin Dashboard"
    txt5 = txt5.replace(t5, r5, 1)
    open(p5, 'w', encoding='utf-8').write(txt5)
    print("Patched AdminStudentFaceScreen")
else:
    print("AdminStudentFaceScreen already patched")

print("All dashboards checked and patched successfully!")
