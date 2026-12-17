# Patch mobile/lib/principal/screens/principal_dashboard_screen.dart
with open("mobile/lib/principal/screens/principal_dashboard_screen.dart", "r", encoding="utf-8") as f:
    p_code = f.read()

# 1. Add import
if "import '../../core/utils/file_saver.dart';" not in p_code:
    p_code = p_code.replace(
        "import '../../models/principal_models.dart';",
        "import '../../models/principal_models.dart';\nimport '../../core/utils/file_saver.dart';"
    )

# 2. Add _isExporting flag
old_state_def = "class _PrincipalDashboardScreenState extends State<PrincipalDashboardScreen> with SingleTickerProviderStateMixin {\n    late TabController _tabController;"
new_state_def = "class _PrincipalDashboardScreenState extends State<PrincipalDashboardScreen> with SingleTickerProviderStateMixin {\n    late TabController _tabController;\n  bool _isExporting = false;"
if old_state_def in p_code:
    p_code = p_code.replace(old_state_def, new_state_def)

# 3. Replace _downloadReport
old_download = """  void _downloadReport(BuildContext context, String type, String format) async {
    final ps = Provider.of<PrincipalService>(context, listen: false);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Generating $format report for $type...')));
    final bytes = await ps.downloadReportBytes(type: type, format: format);
    if (mounted) {
      if (bytes != null && bytes.isNotEmpty) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
          content: Text('Successfully generated $format report (${bytes.length} bytes)!'),
          backgroundColor: const Color(0xFF16A34A),
        ));
      } else {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
          content: Text('Failed to generate report.'),
          backgroundColor: Color(0xFFDC2626),
        ));
      }
    }
  }"""

new_download = """  void _downloadReport(BuildContext context, String type, String format) async {
    if (_isExporting) return;
    setState(() {
      _isExporting = true;
    });

    final ps = Provider.of<PrincipalService>(context, listen: false);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Row(
        children: [
          const SizedBox(
            width: 16,
            height: 16,
            child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
          ),
          const SizedBox(width: 12),
          Text('Generating $format report for $type...'),
        ],
      ),
      duration: const Duration(seconds: 2),
    ));

    try {
      final bytes = await ps.downloadReportBytes(type: type, format: format);
      if (!mounted) return;

      if (bytes != null && bytes.isNotEmpty) {
        final ext = format == 'excel' ? 'xlsx' : 'pdf';
        final mimeType = format == 'excel'
            ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            : 'application/pdf';
        final dateStr = DateTime.now().toIso8601String().substring(0, 10);
        final fileName = 'go-On_${type}_report_$dateStr.$ext';

        final saveResult = await saveFile(bytes, fileName, mimeType: mimeType);
        if (!mounted) return;

        if (saveResult.success) {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            backgroundColor: const Color(0xFF16A34A),
            duration: const Duration(seconds: 5),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${format.toUpperCase()} generated: ${saveResult.fileName}',
                  style: const TextStyle(fontWeight: FontWeight.bold, color: Colors.white),
                ),
                const SizedBox(height: 2),
                Text(
                  'Saved to: ${saveResult.destinationDisplay}',
                  style: const TextStyle(fontSize: 11, color: Colors.white70),
                ),
              ],
            ),
            action: saveResult.canOpen
                ? SnackBarAction(
                    label: 'OPEN',
                    textColor: Colors.yellowAccent,
                    onPressed: () => openFile(saveResult, mimeType: mimeType),
                  )
                : null,
          ));
        } else {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text('Failed to save file: ${saveResult.errorMessage ?? "Unknown error"}'),
            backgroundColor: const Color(0xFFDC2626),
          ));
        }
      } else {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
          content: Text('Failed to generate report or dataset is empty.'),
          backgroundColor: Color(0xFFDC2626),
        ));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
          content: Text('Export error: $e'),
          backgroundColor: const Color(0xFFDC2626),
        ));
      }
    } finally {
      if (mounted) {
        setState(() {
          _isExporting = false;
        });
      }
    }
  }"""

if old_download in p_code:
    p_code = p_code.replace(old_download, new_download)
    print("Replaced _downloadReport in principal_dashboard_screen.dart")

with open("mobile/lib/principal/screens/principal_dashboard_screen.dart", "w", encoding="utf-8") as f:
    f.write(p_code)
print("Updated principal_dashboard_screen.dart")


# Patch mobile/lib/hod/screens/hod_dashboard_screen.dart
with open("mobile/lib/hod/screens/hod_dashboard_screen.dart", "r", encoding="utf-8") as f:
    h_code = f.read()

# 1. Add file_saver import
if "import '../../core/utils/file_saver.dart';" not in h_code:
    h_code = h_code.replace(
        "import 'hod_student_detail_sheet.dart';",
        "import 'hod_student_detail_sheet.dart';\nimport '../../core/utils/file_saver.dart';"
    )

# 2. Add _isExporting flag in _HodDashboardScreenState
old_hod_state = "class _HodDashboardScreenState extends State<HodDashboardScreen> {\n  int _currentNavIndex = 0;"
new_hod_state = "class _HodDashboardScreenState extends State<HodDashboardScreen> {\n  int _currentNavIndex = 0;\n  bool _isExporting = false;"
if old_hod_state in h_code:
    h_code = h_code.replace(old_hod_state, new_hod_state)

# 3. Add Export action in AppBar
old_appbar_actions = """          IconButton(
            icon: Icon(Icons.refresh_rounded, color: colors.textPrimary),
            tooltip: 'Refresh Department Data',
            onPressed: _refreshData,
          ),"""

new_appbar_actions = """          IconButton(
            icon: Icon(Icons.file_download_outlined, color: colors.textPrimary),
            tooltip: 'Export Department Reports',
            onPressed: () => _showExportSheet(context),
          ),
          IconButton(
            icon: Icon(Icons.refresh_rounded, color: colors.textPrimary),
            tooltip: 'Refresh Department Data',
            onPressed: _refreshData,
          ),"""

if old_appbar_actions in h_code:
    h_code = h_code.replace(old_appbar_actions, new_appbar_actions)

# 4. Add Export section in _buildOverviewTab
old_overview_end = """            ],
          ),
        ),
      ],
    );
  }

  Widget _buildMetricCard(AppColors colors, bool isDark, IconData icon, String value, String label, Color accent) {"""

new_overview_end = """            ],
          ),
        ),
        const SizedBox(height: AppSpacing.md),

        // Department Reports & Exports
        Text(
          'Department Reports & Exports',
          style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: colors.textPrimary),
        ),
        const SizedBox(height: 10),
        _buildExportCard(
          colors,
          isDark,
          title: 'Department Attendance Log',
          description: "Authoritative attendance records for classes in $dept.",
          icon: Icons.calendar_today_rounded,
          onExcel: () => _downloadReport(context, 'attendance', 'excel'),
          onPdf: () => _downloadReport(context, 'attendance', 'pdf'),
        ),
        const SizedBox(height: 10),
        _buildExportCard(
          colors,
          isDark,
          title: 'Faculty Substitution History',
          description: "Official record of temporary faculty substitutions and coverages.",
          icon: Icons.swap_horiz_rounded,
          onExcel: () => _downloadReport(context, 'substitutions', 'excel'),
          onPdf: () => _downloadReport(context, 'substitutions', 'pdf'),
        ),
      ],
    );
  }

  Widget _buildExportCard(
    AppColors colors,
    bool isDark, {
    required String title,
    required String description,
    required IconData icon,
    required VoidCallback onExcel,
    required VoidCallback onPdf,
  }) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: colors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              CircleAvatar(
                radius: 18,
                backgroundColor: const Color(0xFF2B1A13).withValues(alpha: 0.1),
                child: Icon(icon, size: 20, color: const Color(0xFF2B1A13)),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  title,
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.bold,
                    color: colors.textPrimary,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            description,
            style: TextStyle(fontSize: 12, color: colors.textSecondary),
          ),
          const SizedBox(height: 12),
          Row(
            mainAxisAlignment: MainAxisAlignment.end,
            children: [
              OutlinedButton.icon(
                onPressed: _isExporting ? null : onExcel,
                icon: const Icon(Icons.table_chart, size: 16, color: Color(0xFF16A34A)),
                label: const Text('Excel (.xlsx)'),
                style: OutlinedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
              ),
              const SizedBox(width: 8),
              ElevatedButton.icon(
                onPressed: _isExporting ? null : onPdf,
                icon: const Icon(Icons.picture_as_pdf, size: 16),
                label: const Text('PDF'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF2B1A13),
                  foregroundColor: const Color(0xFFFFF8F0),
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  void _showExportSheet(BuildContext context) {
    final colors = context.colors;
    final isDark = colors.isDark;
    showModalBottomSheet(
      context: context,
      backgroundColor: colors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(20.0),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Icon(Icons.file_download_outlined, color: Color(0xFF2B1A13)),
                  const SizedBox(width: 10),
                  Text(
                    'Export Department Reports',
                    style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: colors.textPrimary),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              ListTile(
                contentPadding: EdgeInsets.zero,
                leading: const CircleAvatar(
                  backgroundColor: Color(0xFFE8F5E9),
                  child: Icon(Icons.table_chart, color: Color(0xFF16A34A)),
                ),
                title: const Text('Department Attendance (Excel)'),
                subtitle: const Text('Detailed student attendance list in .xlsx format'),
                trailing: const Icon(Icons.arrow_forward_ios, size: 14),
                onTap: () {
                  Navigator.pop(ctx);
                  _downloadReport(context, 'attendance', 'excel');
                },
              ),
              const Divider(),
              ListTile(
                contentPadding: EdgeInsets.zero,
                leading: const CircleAvatar(
                  backgroundColor: Color(0xFFFFEBEE),
                  child: Icon(Icons.picture_as_pdf, color: Color(0xFFDC2626)),
                ),
                title: const Text('Department Attendance (PDF)'),
                subtitle: const Text('Official formatted attendance report document'),
                trailing: const Icon(Icons.arrow_forward_ios, size: 14),
                onTap: () {
                  Navigator.pop(ctx);
                  _downloadReport(context, 'attendance', 'pdf');
                },
              ),
              const Divider(),
              ListTile(
                contentPadding: EdgeInsets.zero,
                leading: const CircleAvatar(
                  backgroundColor: Color(0xFFEDE7F6),
                  child: Icon(Icons.swap_horiz, color: Colors.deepPurple),
                ),
                title: const Text('Substitution History (PDF)'),
                subtitle: const Text('Faculty leave and substitute arrangements report'),
                trailing: const Icon(Icons.arrow_forward_ios, size: 14),
                onTap: () {
                  Navigator.pop(ctx);
                  _downloadReport(context, 'substitutions', 'pdf');
                },
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _downloadReport(BuildContext context, String type, String format) async {
    if (_isExporting) return;
    setState(() {
      _isExporting = true;
    });

    final hodService = Provider.of<HodService>(context, listen: false);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Row(
        children: [
          const SizedBox(
            width: 16,
            height: 16,
            child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
          ),
          const SizedBox(width: 12),
          Text('Generating $format report for $type...'),
        ],
      ),
      duration: const Duration(seconds: 2),
    ));

    try {
      final bytes = await hodService.downloadReportBytes(
        type: type,
        format: format,
        date: DateTime.now().toIso8601String().substring(0, 10),
      );
      if (!mounted) return;

      if (bytes != null && bytes.isNotEmpty) {
        final ext = format == 'excel' ? 'xlsx' : 'pdf';
        final mimeType = format == 'excel'
            ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            : 'application/pdf';
        final dateStr = DateTime.now().toIso8601String().substring(0, 10);
        final fileName = 'go-On_${type}_report_$dateStr.$ext';

        final saveResult = await saveFile(bytes, fileName, mimeType: mimeType);
        if (!mounted) return;

        if (saveResult.success) {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            backgroundColor: const Color(0xFF16A34A),
            duration: const Duration(seconds: 5),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${format.toUpperCase()} generated: ${saveResult.fileName}',
                  style: const TextStyle(fontWeight: FontWeight.bold, color: Colors.white),
                ),
                const SizedBox(height: 2),
                Text(
                  'Saved to: ${saveResult.destinationDisplay}',
                  style: const TextStyle(fontSize: 11, color: Colors.white70),
                ),
              ],
            ),
            action: saveResult.canOpen
                ? SnackBarAction(
                    label: 'OPEN',
                    textColor: Colors.yellowAccent,
                    onPressed: () => openFile(saveResult, mimeType: mimeType),
                  )
                : null,
          ));
        } else {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text('Failed to save file: ${saveResult.errorMessage ?? "Unknown error"}'),
            backgroundColor: const Color(0xFFDC2626),
          ));
        }
      } else {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
          content: Text('Failed to generate report or department dataset is empty.'),
          backgroundColor: Color(0xFFDC2626),
        ));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
          content: Text('Export error: $e'),
          backgroundColor: const Color(0xFFDC2626),
        ));
      }
    } finally {
      if (mounted) {
        setState(() {
          _isExporting = false;
        });
      }
    }
  }

  Widget _buildMetricCard(AppColors colors, bool isDark, IconData icon, String value, String label, Color accent) {"""

if old_overview_end in h_code:
    h_code = h_code.replace(old_overview_end, new_overview_end)
    print("Added export cards, bottom sheet, and _downloadReport to hod_dashboard_screen.dart")

with open("mobile/lib/hod/screens/hod_dashboard_screen.dart", "w", encoding="utf-8") as f:
    f.write(h_code)
print("Updated hod_dashboard_screen.dart")
