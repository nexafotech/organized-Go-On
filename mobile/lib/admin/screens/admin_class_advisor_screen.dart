import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../models/admin_class_advisor_model.dart';
import '../../services/admin_service.dart';
import '../../widgets/widgets.dart';

enum AdvisorFilterStatus { all, assigned, unassigned }

class AdminClassAdvisorScreen extends StatefulWidget {
  const AdminClassAdvisorScreen({super.key});

  @override
  State<AdminClassAdvisorScreen> createState() =>
      _AdminClassAdvisorScreenState();
}

class _AdminClassAdvisorScreenState extends State<AdminClassAdvisorScreen> {
  final TextEditingController _searchController = TextEditingController();
  AdvisorFilterStatus _statusFilter = AdvisorFilterStatus.all;
  String? _selectedAcademicYear;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadData();
    });
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadData() async {
    final adminService = context.read<AdminService>();
    await Future.wait([
      adminService.fetchClasses(),
      adminService.fetchEligibleFaculty(),
    ]);
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final typography = context.typography;
    final adminService = context.watch<AdminService>();

    final classes = adminService.classes;
    final totalClasses = classes.length;
    final assignedCount = classes.where((c) => c.hasAdvisor).length;
    final unassignedCount = totalClasses - assignedCount;

    // Available academic years for filtering
    final academicYears =
        classes.map((c) => c.academicYear).whereType<String>().toSet().toList()
          ..sort();

    // Filter classes
    final query = _searchController.text.trim().toLowerCase();
    final filteredClasses = classes.where((c) {
      if (query.isNotEmpty) {
        final nameMatch = c.name.toLowerCase().contains(query);
        final gradeMatch = (c.gradeLevel ?? '').toLowerCase().contains(query);
        final yearMatch = (c.academicYear ?? '').toLowerCase().contains(query);
        final advNameMatch =
            (c.classAdvisorName ?? '').toLowerCase().contains(query);
        final advEmpMatch =
            (c.classAdvisorEmployeeId ?? '').toLowerCase().contains(query);
        final advDeptMatch =
            (c.classAdvisorDepartment ?? '').toLowerCase().contains(query);
        if (!nameMatch &&
            !gradeMatch &&
            !yearMatch &&
            !advNameMatch &&
            !advEmpMatch &&
            !advDeptMatch) {
          return false;
        }
      }

      if (_selectedAcademicYear != null &&
          c.academicYear != _selectedAcademicYear) {
        return false;
      }

      if (_statusFilter == AdvisorFilterStatus.assigned && !c.hasAdvisor) {
        return false;
      }
      if (_statusFilter == AdvisorFilterStatus.unassigned && c.hasAdvisor) {
        return false;
      }

      return true;
    }).toList();

    return Scaffold(
      backgroundColor: colors.background,
      appBar: AppBar(
        backgroundColor: colors.hero,
        foregroundColor: colors.onHero,
        iconTheme: IconThemeData(color: colors.onHero),
        elevation: 0,
        titleSpacing: 0,
        title: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const GoOnLogo(size: 26),
            const SizedBox(width: 8),
            Flexible(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  FittedBox(
                    fit: BoxFit.scaleDown,
                    alignment: Alignment.centerLeft,
                    child: Text(
                      'Class Advisor Assignment',
                      maxLines: 1,
                      style: typography.titleMedium.copyWith(
                        color: colors.onHero,
                        fontWeight: FontWeight.bold,
                        fontSize: 15,
                      ),
                    ),
                  ),
                  Text(
                    'Institutional Class Supervision',
                    overflow: TextOverflow.ellipsis,
                    style: typography.caption.copyWith(
                      color: colors.onHeroSecondary,
                      fontSize: 11,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh_rounded),
            color: colors.onHero,
            tooltip: 'Refresh',
            onPressed: adminService.isLoading ? null : _loadData,
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: SafeArea(
        child: RefreshIndicator(
          onRefresh: _loadData,
          color: colors.accent,
          child: Column(
            children: [
              // 1. STATS OVERVIEW CARDS
              _buildStatsOverview(
                colors,
                typography,
                total: totalClasses,
                assigned: assignedCount,
                unassigned: unassignedCount,
                eligibleFaculty: adminService.eligibleFaculty.length,
              ),

              // 2. SEARCH & FILTER TOOLBAR
              _buildFilterToolbar(colors, typography, academicYears),

              // 3. MESSAGES (ERROR / SUCCESS BANNER)
              if (adminService.errorMessage != null)
                _buildMessageBanner(
                  colors,
                  message: adminService.errorMessage!,
                  isError: true,
                ),
              if (adminService.successMessage != null)
                _buildMessageBanner(
                  colors,
                  message: adminService.successMessage!,
                  isError: false,
                ),

              // 4. CLASSES LIST
              Expanded(
                child: adminService.isLoading && classes.isEmpty
                    ? const Center(child: CircularProgressIndicator())
                    : filteredClasses.isEmpty
                        ? _buildEmptyState(colors, typography)
                        : ListView.separated(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 16,
                              vertical: 12,
                            ),
                            itemCount: filteredClasses.length,
                            separatorBuilder: (_, __) =>
                                const SizedBox(height: 12),
                            itemBuilder: (context, index) {
                              final cs = filteredClasses[index];
                              return _buildClassCard(
                                context,
                                colors,
                                typography,
                                cs,
                                adminService,
                              );
                            },
                          ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildStatsOverview(
    AppColors colors,
    AppTypography typography, {
    required int total,
    required int assigned,
    required int unassigned,
    required int eligibleFaculty,
  }) {
    return Container(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 12),
      decoration: BoxDecoration(
        color: colors.heroRaised,
        border: Border(bottom: BorderSide(color: colors.border)),
      ),
      child: LayoutBuilder(
        builder: (context, constraints) {
          final items = [
            _buildStatItem(
              colors,
              typography,
              label: 'Total Classes',
              value: '$total',
              icon: Icons.school_outlined,
              color: colors.textPrimary,
            ),
            _buildStatItem(
              colors,
              typography,
              label: 'Assigned',
              value: '$assigned',
              icon: Icons.assignment_turned_in_outlined,
              color: colors.success,
            ),
            _buildStatItem(
              colors,
              typography,
              label: 'Unassigned',
              value: '$unassigned',
              icon: Icons.warning_amber_rounded,
              color: unassigned > 0 ? colors.warning : colors.textMuted,
            ),
            _buildStatItem(
              colors,
              typography,
              label: 'Faculty',
              value: '$eligibleFaculty',
              icon: Icons.badge_outlined,
              color: colors.accent,
            ),
          ];
          if (constraints.maxWidth < 560) {
            return Column(
              children: [
                Row(
                  children: [
                    Expanded(child: items[0]),
                    const SizedBox(width: 8),
                    Expanded(child: items[1]),
                  ],
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(child: items[2]),
                    const SizedBox(width: 8),
                    Expanded(child: items[3]),
                  ],
                ),
              ],
            );
          }
          return Row(
            children: [
              Expanded(child: items[0]),
              const SizedBox(width: 8),
              Expanded(child: items[1]),
              const SizedBox(width: 8),
              Expanded(child: items[2]),
              const SizedBox(width: 8),
              Expanded(child: items[3]),
            ],
          );
        },
      ),
    );
  }

  Widget _buildStatItem(
    AppColors colors,
    AppTypography typography, {
    required String label,
    required String value,
    required IconData icon,
    required Color color,
  }) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: colors.border.withValues(alpha: 0.5)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, size: 14, color: color),
              const SizedBox(width: 4),
              Expanded(
                child: Text(
                  label,
                  overflow: TextOverflow.ellipsis,
                  style: typography.caption.copyWith(
                    color: colors.textMuted,
                    fontSize: 10,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 2),
          Text(
            value,
            style: typography.titleMedium.copyWith(
              color: color,
              fontWeight: FontWeight.bold,
              fontSize: 18,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildFilterToolbar(
    AppColors colors,
    AppTypography typography,
    List<String> academicYears,
  ) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
      color: colors.surface,
      child: Column(
        children: [
          // Search Field
          TextField(
            controller: _searchController,
            onChanged: (_) => setState(() {}),
            decoration: InputDecoration(
              hintText: 'Search class name, advisor, employee ID...',
              prefixIcon:
                  Icon(Icons.search, size: 20, color: colors.textSecondary),
              suffixIcon: _searchController.text.isNotEmpty
                  ? IconButton(
                      icon: const Icon(Icons.clear, size: 18),
                      onPressed: () {
                        _searchController.clear();
                        setState(() {});
                      },
                    )
                  : null,
              isDense: true,
              filled: true,
              fillColor: colors.background,
              contentPadding:
                  const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(12),
                borderSide: BorderSide(color: colors.border),
              ),
              enabledBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(12),
                borderSide: BorderSide(color: colors.border),
              ),
            ),
          ),
          const SizedBox(height: 8),

          // Segmented Filter & Academic Year Filter
          Row(
            children: [
              Expanded(
                child: SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: Row(
                    children: [
                      _buildFilterChip(
                        colors,
                        label: 'All',
                        isSelected: _statusFilter == AdvisorFilterStatus.all,
                        onSelected: () => setState(
                            () => _statusFilter = AdvisorFilterStatus.all),
                      ),
                      const SizedBox(width: 6),
                      _buildFilterChip(
                        colors,
                        label: 'Assigned',
                        isSelected:
                            _statusFilter == AdvisorFilterStatus.assigned,
                        onSelected: () => setState(
                            () => _statusFilter = AdvisorFilterStatus.assigned),
                      ),
                      const SizedBox(width: 6),
                      _buildFilterChip(
                        colors,
                        label: 'Unassigned',
                        isSelected:
                            _statusFilter == AdvisorFilterStatus.unassigned,
                        color: colors.warning,
                        onSelected: () => setState(() =>
                            _statusFilter = AdvisorFilterStatus.unassigned),
                      ),
                    ],
                  ),
                ),
              ),
              if (academicYears.isNotEmpty) ...[
                const SizedBox(width: 8),
                DropdownButtonHideUnderline(
                  child: DropdownButton<String?>(
                    value: _selectedAcademicYear,
                    isDense: true,
                    hint: Text(
                      'All Years',
                      style: typography.caption.copyWith(color: colors.textSecondary),
                    ),
                    items: [
                      DropdownMenuItem<String?>(
                        value: null,
                        child: Text('All Years', style: typography.caption),
                      ),
                      ...academicYears.map(
                        (yr) => DropdownMenuItem<String?>(
                          value: yr,
                          child: Text(yr, style: typography.caption),
                        ),
                      ),
                    ],
                    onChanged: (val) {
                      setState(() => _selectedAcademicYear = val);
                    },
                  ),
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildFilterChip(
    AppColors colors, {
    required String label,
    required bool isSelected,
    required VoidCallback onSelected,
    Color? color,
  }) {
    final activeColor = color ?? colors.accent;
    return GestureDetector(
      onTap: onSelected,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
        decoration: BoxDecoration(
          color: isSelected
              ? activeColor.withValues(alpha: 0.15)
              : colors.background,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(
            color: isSelected ? activeColor : colors.border,
            width: isSelected ? 1.4 : 1.0,
          ),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontSize: 12,
            fontWeight: isSelected ? FontWeight.w700 : FontWeight.w500,
            color: isSelected ? activeColor : colors.textSecondary,
          ),
        ),
      ),
    );
  }

  Widget _buildClassCard(
    BuildContext context,
    AppColors colors,
    AppTypography typography,
    AdminClassSectionModel cs,
    AdminService adminService,
  ) {
    final isAssigned = cs.hasAdvisor;

    return Container(
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: isAssigned
              ? colors.border
              : colors.warning.withValues(alpha: 0.6),
          width: isAssigned ? 1.0 : 1.5,
        ),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.03),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Padding(
        padding: const EdgeInsets.all(14.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Row 1: Class Name & Badges
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        cs.name,
                        style: typography.titleMedium.copyWith(
                          color: colors.textPrimary,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Wrap(
                        spacing: 6,
                        runSpacing: 4,
                        children: [
                          if (cs.gradeLevel != null)
                            Container(
                              padding: const EdgeInsets.symmetric(
                                  horizontal: 6, vertical: 2),
                              decoration: BoxDecoration(
                                color: colors.background,
                                borderRadius: BorderRadius.circular(6),
                                border: Border.all(color: colors.border),
                              ),
                              child: Text(
                                cs.gradeLevel!,
                                style: TextStyle(
                                    fontSize: 11, color: colors.textSecondary),
                              ),
                            ),
                          if (cs.academicYear != null)
                            Container(
                              padding: const EdgeInsets.symmetric(
                                  horizontal: 6, vertical: 2),
                              decoration: BoxDecoration(
                                color: colors.background,
                                borderRadius: BorderRadius.circular(6),
                                border: Border.all(color: colors.border),
                              ),
                              child: Text(
                                cs.academicYear!,
                                style: TextStyle(
                                    fontSize: 11, color: colors.textSecondary),
                              ),
                            ),
                          Container(
                            padding: const EdgeInsets.symmetric(
                                horizontal: 6, vertical: 2),
                            decoration: BoxDecoration(
                              color: colors.accent.withValues(alpha: 0.10),
                              borderRadius: BorderRadius.circular(6),
                            ),
                            child: Text(
                              '${cs.studentCount} Students',
                              style: TextStyle(
                                fontSize: 11,
                                fontWeight: FontWeight.w600,
                                color: colors.accent,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
                // Status Chip
                Container(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: isAssigned
                        ? colors.success.withValues(alpha: 0.12)
                        : colors.warning.withValues(alpha: 0.14),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(
                      color: isAssigned
                          ? colors.success.withValues(alpha: 0.4)
                          : colors.warning.withValues(alpha: 0.5),
                    ),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(
                        isAssigned
                            ? Icons.check_circle_rounded
                            : Icons.warning_amber_rounded,
                        size: 13,
                        color: isAssigned ? colors.success : colors.warning,
                      ),
                      const SizedBox(width: 4),
                      Text(
                        isAssigned ? 'Assigned' : 'Unassigned',
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.bold,
                          color: isAssigned ? colors.success : colors.warning,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Divider(color: colors.border, height: 1),
            const SizedBox(height: 12),

            // Row 2: Advisor Details or Unassigned Notice
            if (isAssigned) ...[
              Row(
                children: [
                  Container(
                    width: 38,
                    height: 38,
                    decoration: BoxDecoration(
                      color: colors.accent.withValues(alpha: 0.12),
                      shape: BoxShape.circle,
                    ),
                    child: Icon(
                      Icons.person_pin_rounded,
                      color: colors.accent,
                      size: 22,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          cs.classAdvisorName ?? 'Unknown Advisor',
                          style: typography.bodyMedium.copyWith(
                            color: colors.textPrimary,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                        Text(
                          '${cs.classAdvisorEmployeeId ?? ''}${cs.classAdvisorDepartment != null ? " • ${cs.classAdvisorDepartment}" : ""}',
                          style: typography.caption.copyWith(
                            color: colors.textSecondary,
                            fontSize: 11,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ] else ...[
              Row(
                children: [
                  Container(
                    width: 36,
                    height: 36,
                    decoration: BoxDecoration(
                      color: colors.warning.withValues(alpha: 0.10),
                      shape: BoxShape.circle,
                    ),
                    child: Icon(
                      Icons.person_off_outlined,
                      color: colors.warning,
                      size: 20,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'No Class Advisor Designated',
                          style: typography.bodyMedium.copyWith(
                            color: colors.warning,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        Text(
                          'Assign faculty to enable attendance supervision and roster management',
                          style: typography.caption.copyWith(
                            color: colors.textMuted,
                            fontSize: 11,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ],
            const SizedBox(height: 12),

            // Row 3: Action Buttons
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                if (isAssigned) ...[
                  TextButton.icon(
                    onPressed: adminService.isActionLoading
                        ? null
                        : () => _confirmRemoveAdvisor(context, cs),
                    icon: Icon(Icons.person_remove_rounded,
                        size: 16, color: colors.error),
                    label: Text('Remove',
                        style: TextStyle(color: colors.error, fontSize: 13)),
                  ),
                  const SizedBox(width: 8),
                ],
                ElevatedButton.icon(
                  onPressed: adminService.isActionLoading
                      ? null
                      : () => _showAssignAdvisorSheet(context, cs),
                  style: ElevatedButton.styleFrom(
                    backgroundColor:
                        isAssigned ? colors.surface : colors.accent,
                    foregroundColor:
                        isAssigned ? colors.accent : colors.onHero,
                    side: isAssigned
                        ? BorderSide(color: colors.accent.withValues(alpha: 0.5))
                        : BorderSide.none,
                    padding: const EdgeInsets.symmetric(
                        horizontal: 14, vertical: 8),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(10),
                    ),
                    elevation: 0,
                  ),
                  icon: Icon(
                    isAssigned ? Icons.edit_rounded : Icons.person_add_rounded,
                    size: 16,
                  ),
                  label: Text(
                    isAssigned ? 'Change Advisor' : 'Assign Advisor',
                    style: const TextStyle(
                        fontSize: 13, fontWeight: FontWeight.bold),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildMessageBanner(
    AppColors colors, {
    required String message,
    required bool isError,
  }) {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.fromLTRB(16, 8, 16, 0),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        color: isError ? colors.errorBg : colors.successBg,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: isError
              ? colors.error.withValues(alpha: 0.4)
              : colors.success.withValues(alpha: 0.4),
        ),
      ),
      child: Row(
        children: [
          Icon(
            isError ? Icons.error_outline : Icons.check_circle_outline,
            size: 18,
            color: isError ? colors.error : colors.success,
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              message,
              style: TextStyle(
                fontSize: 12,
                color: isError ? colors.error : colors.success,
                fontWeight: FontWeight.w500,
              ),
            ),
          ),
          IconButton(
            icon: const Icon(Icons.close, size: 16),
            color: isError ? colors.error : colors.success,
            padding: EdgeInsets.zero,
            constraints: const BoxConstraints(),
            onPressed: () => context.read<AdminService>().clearMessages(),
          ),
        ],
      ),
    );
  }

  Widget _buildEmptyState(AppColors colors, AppTypography typography) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32.0),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.school_outlined, size: 54, color: colors.textMuted),
            const SizedBox(height: 12),
            Text(
              'No Classes Match Filters',
              style: typography.titleMedium.copyWith(
                color: colors.textPrimary,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              'Try clearing search filters or refreshing to view classes.',
              textAlign: TextAlign.center,
              style: typography.caption.copyWith(color: colors.textMuted),
            ),
            const SizedBox(height: 14),
            OutlinedButton.icon(
              onPressed: () {
                _searchController.clear();
                setState(() {
                  _statusFilter = AdvisorFilterStatus.all;
                  _selectedAcademicYear = null;
                });
              },
              icon: const Icon(Icons.clear_all_rounded, size: 18),
              label: const Text('Reset All Filters'),
            ),
          ],
        ),
      ),
    );
  }

  void _showAssignAdvisorSheet(
      BuildContext context, AdminClassSectionModel cs) {
    final adminService = context.read<AdminService>();
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => ChangeNotifierProvider<AdminService>.value(
        value: adminService,
        child: _AssignAdvisorBottomSheet(
          classSection: cs,
        ),
      ),
    );
  }

  Future<void> _confirmRemoveAdvisor(
      BuildContext context, AdminClassSectionModel cs) async {
    final colors = context.colors;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Row(
          children: [
            Icon(Icons.warning_amber_rounded, color: colors.warning),
            const SizedBox(width: 8),
            const Text('Remove Class Advisor'),
          ],
        ),
        content: Text(
          'Are you sure you want to remove ${cs.classAdvisorName ?? "the advisor"} from "${cs.name}"?\n\nThe class will have no designated advisor until a new faculty member is assigned.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: colors.error,
              foregroundColor: Colors.white,
            ),
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('Remove Advisor'),
          ),
        ],
      ),
    );

    if (confirmed == true && context.mounted) {
      await context.read<AdminService>().removeClassAdvisor(cs.id);
    }
  }
}

class _AssignAdvisorBottomSheet extends StatefulWidget {
  final AdminClassSectionModel classSection;

  const _AssignAdvisorBottomSheet({required this.classSection});

  @override
  State<_AssignAdvisorBottomSheet> createState() =>
      _AssignAdvisorBottomSheetState();
}

class _AssignAdvisorBottomSheetState extends State<_AssignAdvisorBottomSheet> {
  int? _selectedFacultyId;
  String _facultySearch = '';

  @override
  void initState() {
    super.initState();
    _selectedFacultyId = widget.classSection.classAdvisorId;
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final typography = context.typography;
    final adminService = context.watch<AdminService>();

    final faculty = adminService.eligibleFaculty.where((f) {
      if (_facultySearch.isEmpty) return true;
      final q = _facultySearch.toLowerCase();
      return f.fullName.toLowerCase().contains(q) ||
          f.employeeId.toLowerCase().contains(q) ||
          (f.department ?? '').toLowerCase().contains(q);
    }).toList();

    final cs = widget.classSection;
    final hasExisting = cs.hasAdvisor;

    return Material(
      color: colors.surface,
      borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
      child: Container(
        padding: EdgeInsets.only(
        left: 20,
        right: 20,
        top: 20,
        bottom: MediaQuery.of(context).viewInsets.bottom + 20,
      ),
      constraints: BoxConstraints(
        maxHeight: MediaQuery.of(context).size.height * 0.85,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // Header Drag Handle
          Center(
            child: Container(
              width: 36,
              height: 4,
              decoration: BoxDecoration(
                color: colors.border,
                borderRadius: BorderRadius.circular(2),
              ),
            ),
          ),
          const SizedBox(height: 14),

          // Title
          Text(
            hasExisting ? 'Change Class Advisor' : 'Assign Class Advisor',
            style: typography.titleMedium.copyWith(
              color: colors.textPrimary,
              fontWeight: FontWeight.bold,
              fontSize: 18,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            'Target Class: ${cs.name}',
            style: TextStyle(
              fontSize: 13,
              color: colors.accent,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 12),

          // Current Advisor Info
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            decoration: BoxDecoration(
              color: colors.background,
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: colors.border),
            ),
            child: Row(
              children: [
                Icon(
                  hasExisting
                      ? Icons.person_pin_rounded
                      : Icons.warning_amber_rounded,
                  size: 18,
                  color: hasExisting ? colors.accent : colors.warning,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    hasExisting
                        ? 'Current Advisor: ${cs.classAdvisorName ?? ""} (${cs.classAdvisorEmployeeId ?? ""})'
                        : 'Currently Unassigned',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w500,
                      color: hasExisting ? colors.textPrimary : colors.warning,
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),

          // Faculty Search Field
          TextField(
            onChanged: (v) => setState(() => _facultySearch = v.trim()),
            decoration: InputDecoration(
              hintText: 'Search eligible faculty...',
              prefixIcon: const Icon(Icons.search, size: 18),
              isDense: true,
              filled: true,
              fillColor: colors.background,
              contentPadding:
                  const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(10),
                borderSide: BorderSide(color: colors.border),
              ),
            ),
          ),
          const SizedBox(height: 10),

          // Faculty Selection List
          Expanded(
            child: faculty.isEmpty
                ? Center(
                    child: Text(
                      'No matching eligible faculty found.',
                      style: typography.caption.copyWith(color: colors.textMuted),
                    ),
                  )
                : ListView.builder(
                    itemCount: faculty.length,
                    itemBuilder: (ctx, idx) {
                      final f = faculty[idx];
                      final isSelected = _selectedFacultyId == f.id;

                      return Container(
                        margin: const EdgeInsets.symmetric(vertical: 3),
                        decoration: BoxDecoration(
                          borderRadius: BorderRadius.circular(10),
                          border: Border.all(
                            color: isSelected
                                ? colors.accent
                                : Colors.transparent,
                          ),
                        ),
                        child: Material(
                          color: isSelected
                              ? colors.accent.withValues(alpha: 0.12)
                              : Colors.transparent,
                          borderRadius: BorderRadius.circular(10),
                          child: ListTile(
                            dense: true,
                            title: Text(
                              f.fullName,
                              style: TextStyle(
                                fontWeight: isSelected
                                    ? FontWeight.bold
                                    : FontWeight.w500,
                                color: colors.textPrimary,
                              ),
                            ),
                            subtitle: Builder(
                              builder: (_) {
                                String? otherClass;
                                for (final c in adminService.classes) {
                                  if (c.classAdvisorId == f.id && c.id != cs.id) {
                                    otherClass = c.name;
                                    break;
                                  }
                                }
                                final deptStr = f.department != null ? ' ? ${f.department}' : '';
                                final advStr = otherClass != null ? ' ? Advises $otherClass' : '';
                                return Text(
                                  '${f.employeeId}$deptStr$advStr',
                                  style: TextStyle(
                                    fontSize: 11,
                                    color: otherClass != null ? colors.warning : colors.textSecondary,
                                    fontWeight: otherClass != null ? FontWeight.w600 : FontWeight.normal,
                                  ),
                                );
                              },
                            ),
                            trailing: isSelected
                                ? Icon(Icons.check_circle_rounded,
                                    color: colors.accent, size: 20)
                                : null,
                            onTap: () {
                              setState(() => _selectedFacultyId = f.id);
                            },
                          ),
                        ),
                      );
                    },
                  ),
          ),
          const SizedBox(height: 14),

          // Save / Cancel Buttons
          Row(
            children: [
              Expanded(
                child: OutlinedButton(
                  onPressed: () => Navigator.of(context).pop(),
                  child: const Text('Cancel'),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: ElevatedButton(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: colors.accent,
                    foregroundColor: colors.onHero,
                  ),
                  onPressed: _selectedFacultyId == null ||
                          adminService.isActionLoading
                      ? null
                      : () => _submitAssignment(context, cs),
                  child: adminService.isActionLoading
                      ? const SizedBox(
                          height: 18,
                          width: 18,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                      : const Text(
                          'Save Assignment',
                          style: TextStyle(fontWeight: FontWeight.bold),
                        ),
                ),
              ),
            ],
          ),
        ],
      ),
    ),
  );
}

  Future<void> _submitAssignment(
      BuildContext context, AdminClassSectionModel cs) async {
    if (_selectedFacultyId == null) return;

    // If reassigning, require confirmation
    if (cs.hasAdvisor && cs.classAdvisorId != _selectedFacultyId) {
      final facultyList = context.read<AdminService>().eligibleFaculty;
      final newFac = facultyList.firstWhere(
        (f) => f.id == _selectedFacultyId,
        orElse: () => AdminFacultyOptionModel(
          id: _selectedFacultyId!,
          employeeId: '',
          fullName: 'Selected Faculty',
        ),
      );

      final confirmed = await showDialog<bool>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: const Text('Confirm Reassignment'),
          content: Text(
            'Replace current advisor "${cs.classAdvisorName ?? ""}" with "${newFac.fullName}" for class "${cs.name}"?',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(false),
              child: const Text('Cancel'),
            ),
            ElevatedButton(
              onPressed: () => Navigator.of(ctx).pop(true),
              child: const Text('Confirm'),
            ),
          ],
        ),
      );

      if (confirmed != true) return;
    }

    if (context.mounted) {
      final success = await context.read<AdminService>().assignClassAdvisor(
            classId: cs.id,
            facultyId: _selectedFacultyId!,
          );
      if (success && context.mounted) {
        Navigator.of(context).pop();
      }
    }
  }
}
