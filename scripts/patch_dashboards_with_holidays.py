# Patch dashboards with HolidayManagementSheet

# 1. HOD Dashboard
with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    hod_content = f.read()

hod_import_target = "import 'hod_messages_sheet.dart';"
hod_import_replacement = """import 'hod_messages_sheet.dart';
import '../../widgets/holiday/holiday_management_sheet.dart';"""
if hod_import_target in hod_content:
    hod_content = hod_content.replace(hod_import_target, hod_import_replacement, 1)

hod_btn_target = """          IconButton(
            key: const ValueKey('hod_messages_appbar_button'),
            visualDensity: VisualDensity.compact,
            icon: Icon(Icons.campaign_outlined, color: colors.textPrimary),
            tooltip: 'Department Messages & Announcements',
            onPressed: () => HodDepartmentMessagesSheet.show(context),
          ),"""
hod_btn_replacement = """          IconButton(
            key: const ValueKey('hod_messages_appbar_button'),
            visualDensity: VisualDensity.compact,
            icon: Icon(Icons.campaign_outlined, color: colors.textPrimary),
            tooltip: 'Department Messages & Announcements',
            onPressed: () => HodDepartmentMessagesSheet.show(context),
          ),
          IconButton(
            key: const ValueKey('hod_holidays_appbar_button'),
            visualDensity: VisualDensity.compact,
            icon: Icon(Icons.event_available_outlined, color: colors.textPrimary),
            tooltip: 'Holiday Management',
            onPressed: () => HolidayManagementSheet.show(context),
          ),"""
if hod_btn_target in hod_content:
    hod_content = hod_content.replace(hod_btn_target, hod_btn_replacement, 1)

with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'w', encoding='utf-8') as f:
    f.write(hod_content)
print('HOD dashboard patched.')

# 2. Principal Dashboard
with open('mobile/lib/principal/screens/principal_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    p_content = f.read()

p_import_target = "import 'principal_support_detail_screen.dart';"
p_import_replacement = """import 'principal_support_detail_screen.dart';
import '../../widgets/holiday/holiday_management_sheet.dart';"""
if p_import_target in p_content:
    p_content = p_content.replace(p_import_target, p_import_replacement, 1)

p_btn_target = """        actions: [
          IconButton(
            visualDensity: VisualDensity.compact,
            icon: const Icon(Icons.refresh_rounded),
            tooltip: 'Refresh College Data',
            onPressed: _refreshAll,
          ),"""
p_btn_replacement = """        actions: [
          IconButton(
            key: const ValueKey('principal_holidays_appbar_button'),
            visualDensity: VisualDensity.compact,
            icon: const Icon(Icons.event_available_outlined),
            tooltip: 'Holiday Management',
            onPressed: () => HolidayManagementSheet.show(context),
          ),
          IconButton(
            visualDensity: VisualDensity.compact,
            icon: const Icon(Icons.refresh_rounded),
            tooltip: 'Refresh College Data',
            onPressed: _refreshAll,
          ),"""
if p_btn_target in p_content:
    p_content = p_content.replace(p_btn_target, p_btn_replacement, 1)

with open('mobile/lib/principal/screens/principal_dashboard_screen.dart', 'w', encoding='utf-8') as f:
    f.write(p_content)
print('Principal dashboard patched.')

# 3. Admin Student Face Screen (Super Admin Flutter Dashboard)
with open('mobile/lib/admin/screens/admin_student_face_screen.dart', 'r', encoding='utf-8') as f:
    admin_content = f.read()

admin_import_target = "import 'admin_class_advisor_screen.dart';"
admin_import_replacement = """import 'admin_class_advisor_screen.dart';
import '../../widgets/holiday/holiday_management_sheet.dart';"""
if admin_import_target in admin_content:
    admin_content = admin_content.replace(admin_import_target, admin_import_replacement, 1)

admin_btn_target = """        actions: [
          IconButton(
            icon: const Icon(Icons.folder_shared_rounded),
            color: colors.onHero,
            tooltip: 'Folder Face Enrollment',
            onPressed: _openFolderEnrollmentDialog,
          ),"""
admin_btn_replacement = """        actions: [
          IconButton(
            key: const ValueKey('admin_holidays_appbar_button'),
            icon: const Icon(Icons.event_available_rounded),
            color: colors.onHero,
            tooltip: 'Holiday Management',
            onPressed: () => HolidayManagementSheet.show(context),
          ),
          IconButton(
            icon: const Icon(Icons.folder_shared_rounded),
            color: colors.onHero,
            tooltip: 'Folder Face Enrollment',
            onPressed: _openFolderEnrollmentDialog,
          ),"""
if admin_btn_target in admin_content:
    admin_content = admin_content.replace(admin_btn_target, admin_btn_replacement, 1)

with open('mobile/lib/admin/screens/admin_student_face_screen.dart', 'w', encoding='utf-8') as f:
    f.write(admin_content)
print('Admin face screen patched.')
