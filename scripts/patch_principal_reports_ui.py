import os

file_path = os.path.join('mobile', 'lib', 'principal', 'screens', 'principal_dashboard_screen.dart')
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. State variables to add
state_vars = """
  // Module 5: Custom Attendance Report State
  String _customReportScope = 'college'; // 'college', 'department', 'class'
  String _customReportDept = 'All Departments';
  int? _customReportClassId;
  String _customReportYear = 'All Years';
  String _customReportStatus = 'All Statuses';
  DateTime _customReportFromDate = DateTime(2026, 10, 24);
  DateTime _customReportToDate = DateTime(2026, 10, 24);
  String? _customReportDateError;
  bool _isLoadingReportOptions = false;
  bool _isGeneratingCustomPreview = false;
  Map<String, dynamic>? _customReportOptions;
  Map<String, dynamic>? _customReportPreview;
  String? _customReportPreviewError;
  bool _hasInitialReportLoad = false;
"""

# Insert state variables after _expandedClassIds
target_var = "  final Set<int> _expandedClassIds = {};"
if target_var in content and "_customReportScope" not in content:
    content = content.replace(target_var, target_var + "\n" + state_vars, 1)

# 2. Hook tab switch in _refreshSelectedTab
target_tab3 = """      case 3:
        // Reports tab - on-demand exports
        break;"""
new_tab3 = """      case 3:
        // Reports tab - on-demand exports
        _initReportsTab();
        break;"""
if target_tab3 in content:
    content = content.replace(target_tab3, new_tab3, 1)

# Write updated file
with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Added state variables and tab hook!")
