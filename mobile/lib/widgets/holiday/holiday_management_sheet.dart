import 'package:flutter/material.dart';
import '../../core/theme/app_theme.dart';
import '../../core/theme/app_tokens.dart';
import '../../models/holiday_model.dart';
import '../../models/user_model.dart';
import '../../services/holiday_service.dart';
import '../../services/auth_service.dart';
import '../../core/storage/app_preferences.dart';
import '../../widgets/widgets.dart';

class HolidayManagementSheet extends StatefulWidget {
  const HolidayManagementSheet({Key? key}) : super(key: key);

  static void show(BuildContext context) {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => const HolidayManagementSheet(),
    );
  }

  @override
  State<HolidayManagementSheet> createState() => _HolidayManagementSheetState();
}

class _HolidayManagementSheetState extends State<HolidayManagementSheet> {
  final HolidayService _holidayService = HolidayService();
  final AuthService _authService = AuthService();

  UserModel? _currentUser;
  List<HolidayModel> _holidays = [];
  bool _isLoading = true;

  String _filterScope = 'ALL'; // ALL, INSTITUTION, DEPARTMENT
  String _filterType = 'ALL'; // ALL, FULL_DAY, HALF_DAY
  String _filterStatus = 'ALL'; // ALL, ACTIVE, CANCELLED

  @override
  void initState() {
    super.initState();
    _loadUserAndHolidays();
  }

  Future<void> _loadUserAndHolidays() async {
    setState(() => _isLoading = true);
    _currentUser =
        _authService.currentUser ?? await AppPreferencesService().getCachedUser();
    await _fetchData();
  }

  Future<void> _fetchData() async {
    final list = await _holidayService.fetchHolidays(
      scope: _filterScope == 'ALL' ? null : _filterScope,
      holidayType: _filterType == 'ALL' ? null : _filterType,
      statusFilter: _filterStatus == 'ALL' ? null : _filterStatus,
    );
    if (mounted) {
      setState(() {
        _holidays = list;
        _isLoading = false;
      });
    }
  }

  bool get _canDeclareHoliday {
    if (_currentUser == null) return false;
    return _currentUser!.isAdmin ||
        _currentUser!.isPrincipal ||
        _currentUser!.isHod;
  }

  bool _canManageHoliday(HolidayModel holiday) {
    if (_currentUser == null) return false;
    if (_currentUser!.isAdmin || _currentUser!.isPrincipal) return true;
    if (_currentUser!.isHod) {
      if (holiday.isInstitution) return false;
      final dept = _currentUser!.department ?? '';
      return holiday.department != null &&
          holiday.department!.trim().toLowerCase() ==
              dept.trim().toLowerCase();
    }
    return false;
  }

  void _openDeclareHolidayDialog({HolidayModel? editing}) {
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => _HolidayFormDialog(
        currentUser: _currentUser!,
        existingHoliday: editing,
        onSaved: _fetchData,
      ),
    );
  }

  void _openHolidayDetailsSheet(HolidayModel h) {
    final colors = context.colors;
    final canManage = !h.isCancelled && _canManageHoliday(h);

    showDialog(
      context: context,
      builder: (ctx) => Dialog(
        backgroundColor: colors.isDark ? colors.surfaceElevated : colors.surface,
        insetPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 20),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(22),
          side: BorderSide(color: colors.borderStrong),
        ),
        child: ConstrainedBox(
          constraints: BoxConstraints(
            maxWidth: 520,
            maxHeight: MediaQuery.sizeOf(context).height * 0.85,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // Header
              Padding(
                padding: const EdgeInsets.fromLTRB(18, 16, 10, 12),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(9),
                      decoration: BoxDecoration(
                        color: colors.primary.withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Icon(Icons.event_note_rounded,
                          color: colors.primary, size: 22),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Holiday Details',
                            style: TextStyle(
                              fontSize: 16,
                              fontWeight: FontWeight.w800,
                              color: colors.textPrimary,
                            ),
                          ),
                          Text(
                            h.formattedDateRange,
                            style: TextStyle(
                              fontSize: 12,
                              color: colors.textSecondary,
                            ),
                          ),
                        ],
                      ),
                    ),
                    IconButton(
                      icon: Icon(Icons.close_rounded, color: colors.textSecondary),
                      onPressed: () => Navigator.of(ctx).pop(),
                    ),
                  ],
                ),
              ),
              const Divider(height: 1),
              Flexible(
                child: SingleChildScrollView(
                  padding: const EdgeInsets.all(18),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Wrap(
                        spacing: 8,
                        runSpacing: 6,
                        children: [
                          _buildScopePill(h, colors),
                          _buildTypePill(h, colors),
                          _buildStatusPill(h, colors),
                        ],
                      ),
                      const SizedBox(height: 14),
                      Text(
                        h.title,
                        style: TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                          color: colors.textPrimary,
                          decoration: h.isCancelled
                              ? TextDecoration.lineThrough
                              : null,
                        ),
                      ),
                      if (h.description != null &&
                          h.description!.trim().isNotEmpty) ...[
                        const SizedBox(height: 8),
                        Text(
                          h.description!,
                          style: TextStyle(
                            fontSize: 13.5,
                            height: 1.4,
                            color: colors.textSecondary,
                          ),
                        ),
                      ],
                      const SizedBox(height: 16),
                      Container(
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: colors.surfaceMuted,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(color: colors.border),
                        ),
                        child: Column(
                          children: [
                            _detailRow(Icons.calendar_today_rounded, 'Date Range',
                                h.formattedDateRange, colors),
                            const SizedBox(height: 8),
                            _detailRow(
                              Icons.schedule_rounded,
                              'Schedule Impact',
                              h.isFullDay
                                  ? 'Full Day Exempt'
                                  : 'Half Day (${h.halfDayPeriod ?? "Session"} Exempt)',
                              colors,
                            ),
                            const SizedBox(height: 8),
                            _detailRow(
                              Icons.apartment_rounded,
                              'Target Scope',
                              h.isInstitution
                                  ? 'All Departments (Institution-wide)'
                                  : (h.department ?? 'Department'),
                              colors,
                            ),
                            const SizedBox(height: 8),
                            _detailRow(
                              Icons.person_outline_rounded,
                              'Declared By',
                              '${h.creatorName ?? "Admin"} (${h.creatorRole})',
                              colors,
                            ),
                          ],
                        ),
                      ),
                      if (h.isCancelled && h.cancellationReason != null) ...[
                        const SizedBox(height: 12),
                        Container(
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: colors.errorBg,
                            borderRadius: BorderRadius.circular(12),
                            border: Border.all(
                                color: colors.error.withValues(alpha: 0.35)),
                          ),
                          child: Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Icon(Icons.info_outline_rounded,
                                  size: 16, color: colors.error),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  'Cancellation Reason: ${h.cancellationReason}',
                                  style: TextStyle(
                                    fontSize: 12,
                                    color: colors.error,
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
              const Divider(height: 1),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 12, 16, 14),
                child: Wrap(
                  alignment: WrapAlignment.end,
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    TextButton(
                      onPressed: () => Navigator.of(ctx).pop(),
                      child: const Text('Close'),
                    ),
                    if (canManage) ...[
                      OutlinedButton.icon(
                        style: OutlinedButton.styleFrom(
                          foregroundColor: colors.error,
                          side: BorderSide(
                              color: colors.error.withValues(alpha: 0.6)),
                          padding: const EdgeInsets.symmetric(
                              horizontal: 12, vertical: 10),
                          minimumSize: const Size(0, 42),
                        ),
                        onPressed: () {
                          Navigator.of(ctx).pop();
                          _openCancelHolidayDialog(h);
                        },
                        icon: const Icon(Icons.delete_outline_rounded, size: 17),
                        label: const Text('Cancel Holiday'),
                      ),
                      ElevatedButton.icon(
                        style: ElevatedButton.styleFrom(
                          backgroundColor: colors.primary,
                          foregroundColor: colors.onPrimary,
                          padding: const EdgeInsets.symmetric(
                              horizontal: 14, vertical: 10),
                          minimumSize: const Size(0, 42),
                        ),
                        onPressed: () {
                          Navigator.of(ctx).pop();
                          _openDeclareHolidayDialog(editing: h);
                        },
                        icon: const Icon(Icons.edit_outlined, size: 17),
                        label: const Text('Edit Holiday'),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _detailRow(
      IconData icon, String label, String value, AppColors colors) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 15, color: colors.textSecondary),
        const SizedBox(width: 8),
        SizedBox(
          width: 112,
          child: Text(
            label,
            style: TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: colors.textSecondary,
            ),
          ),
        ),
        Expanded(
          child: Text(
            value,
            style: TextStyle(
              fontSize: 12.5,
              fontWeight: FontWeight.w600,
              color: colors.textPrimary,
            ),
          ),
        ),
      ],
    );
  }

  void _openCancelHolidayDialog(HolidayModel holiday) {
    final reasonController = TextEditingController();
    bool isSubmitting = false;

    showDialog(
      context: context,
      builder: (dialogCtx) => StatefulBuilder(
        builder: (ctx, setDialogState) {
          final colors = context.colors;
          return AlertDialog(
            backgroundColor:
                colors.isDark ? colors.surfaceElevated : colors.surface,
            insetPadding:
                const EdgeInsets.symmetric(horizontal: 16, vertical: 20),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(20),
              side: BorderSide(color: colors.borderStrong),
            ),
            title: Row(
              children: [
                Icon(Icons.cancel_outlined, color: colors.error, size: 22),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Cancel Holiday',
                    style: TextStyle(
                      fontSize: 16.5,
                      fontWeight: FontWeight.bold,
                      color: colors.textPrimary,
                    ),
                  ),
                ),
              ],
            ),
            content: SingleChildScrollView(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 440),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: colors.surfaceMuted,
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: colors.border),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            holiday.title,
                            style: TextStyle(
                              fontSize: 14,
                              fontWeight: FontWeight.bold,
                              color: colors.textPrimary,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            '${holiday.formattedDateRange} • ${holiday.isInstitution ? "Institution-wide" : (holiday.department ?? "Department")}',
                            style: TextStyle(
                              fontSize: 12,
                              color: colors.textSecondary,
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 12),
                    Text(
                      'Cancelling will restore regular class attendance tracking for these dates.',
                      style: TextStyle(fontSize: 12.5, color: colors.textSecondary),
                    ),
                    const SizedBox(height: 12),
                    Text(
                      'Cancellation Reason / Audit Remark *',
                      style: TextStyle(
                        fontSize: 11.5,
                        fontWeight: FontWeight.bold,
                        color: colors.textSecondary,
                      ),
                    ),
                    const SizedBox(height: 6),
                    TextField(
                      controller: reasonController,
                      maxLines: 2,
                      style: TextStyle(color: colors.textPrimary, fontSize: 13.5),
                      decoration: InputDecoration(
                        hintText: 'e.g. Schedule revised, classes resumed',
                        hintStyle:
                            TextStyle(fontSize: 12.5, color: colors.textMuted),
                        filled: true,
                        fillColor: colors.surfaceMuted,
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(10),
                          borderSide: BorderSide(color: colors.borderStrong),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            actionsPadding: const EdgeInsets.fromLTRB(16, 4, 16, 14),
            actions: [
              TextButton(
                onPressed:
                    isSubmitting ? null : () => Navigator.of(dialogCtx).pop(),
                child: Text('Keep Active',
                    style: TextStyle(color: colors.textSecondary)),
              ),
              ElevatedButton(
                style: ElevatedButton.styleFrom(
                  backgroundColor: colors.error,
                  foregroundColor: colors.onError,
                  minimumSize: const Size(0, 42),
                  padding:
                      const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                  shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(10)),
                ),
                onPressed: isSubmitting
                    ? null
                    : () async {
                        final reason = reasonController.text.trim();
                        if (reason.length < 3) {
                          NotificationToast.showError(context,
                              'Please enter a valid cancellation reason.');
                          return;
                        }
                        setDialogState(() => isSubmitting = true);
                        try {
                          await _holidayService.cancelHoliday(holiday.id, reason);
                          if (mounted) {
                            Navigator.of(dialogCtx).pop();
                            NotificationToast.showSuccess(
                              context,
                              'Holiday "${holiday.title}" has been cancelled.',
                            );
                            _fetchData();
                          }
                        } catch (e) {
                          setDialogState(() => isSubmitting = false);
                          if (mounted) {
                            NotificationToast.showError(
                                context, 'Failed to cancel: $e');
                          }
                        }
                      },
                child: isSubmitting
                    ? SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(
                            color: colors.onError, strokeWidth: 2),
                      )
                    : const Text('Confirm Cancel',
                        style: TextStyle(fontWeight: FontWeight.bold)),
              ),
            ],
          );
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final mq = MediaQuery.of(context);
    final screenWidth = mq.size.width;
    final screenHeight = mq.size.height;
    final isLandscape = screenWidth > screenHeight && screenHeight < 520;
    final isCompactHeader = screenWidth < 520;

    final int activeCount = _holidays.where((h) => !h.isCancelled).length;
    final int instCount =
        _holidays.where((h) => !h.isCancelled && h.isInstitution).length;
    final int deptCount =
        _holidays.where((h) => !h.isCancelled && !h.isInstitution).length;

    return Align(
      alignment: Alignment.bottomCenter,
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth: 780,
          maxHeight: screenHeight * (isLandscape ? 0.95 : 0.92),
        ),
        child: Container(
          decoration: BoxDecoration(
            color: colors.surface,
            borderRadius: const BorderRadius.vertical(top: Radius.circular(28)),
            border: Border(top: BorderSide(color: colors.borderStrong)),
            boxShadow: [
              BoxShadow(
                color: Colors.black.withValues(alpha: 0.22),
                blurRadius: 24,
                offset: const Offset(0, -6),
              ),
            ],
          ),
          child: SafeArea(
            top: false,
            child: Column(
              children: [
                // Drag Handle
                Center(
                  child: Container(
                    width: 44,
                    height: 4.5,
                    margin: const EdgeInsets.only(top: 10, bottom: 4),
                    decoration: BoxDecoration(
                      color: colors.borderStrong,
                      borderRadius: BorderRadius.circular(3),
                    ),
                  ),
                ),

                // Responsive Header
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 4, 10, 10),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Row(
                        children: [
                          Container(
                            padding: const EdgeInsets.all(9),
                            decoration: BoxDecoration(
                              color: colors.accent.withValues(alpha: 0.14),
                              borderRadius: BorderRadius.circular(12),
                            ),
                            child: Icon(Icons.event_available_rounded,
                                color: colors.accent, size: 22),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'Holiday Management',
                                  style: TextStyle(
                                    fontSize: 17.5,
                                    fontWeight: FontWeight.w800,
                                    color: colors.textPrimary,
                                  ),
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  'Institution & department holiday calendar',
                                  style: TextStyle(
                                    fontSize: 12,
                                    color: colors.textSecondary,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          if (_canDeclareHoliday && !isCompactHeader) ...[
                            const SizedBox(width: 8),
                            ElevatedButton.icon(
                              style: ElevatedButton.styleFrom(
                                backgroundColor: colors.primary,
                                foregroundColor: colors.onPrimary,
                                minimumSize: const Size(0, 40),
                                padding: const EdgeInsets.symmetric(
                                    horizontal: 14, vertical: 9),
                                shape: RoundedRectangleBorder(
                                    borderRadius: BorderRadius.circular(11)),
                              ),
                              onPressed: () => _openDeclareHolidayDialog(),
                              icon: const Icon(Icons.add_rounded, size: 17),
                              label: const Text(
                                'Declare Holiday',
                                style: TextStyle(
                                    fontSize: 12.5,
                                    fontWeight: FontWeight.bold),
                              ),
                            ),
                          ],
                          IconButton(
                            icon: Icon(Icons.close_rounded,
                                color: colors.textSecondary),
                            tooltip: 'Close',
                            onPressed: () => Navigator.of(context).pop(),
                          ),
                        ],
                      ),
                      if (_canDeclareHoliday && isCompactHeader) ...[
                        const SizedBox(height: 10),
                        SizedBox(
                          width: double.infinity,
                          child: ElevatedButton.icon(
                            style: ElevatedButton.styleFrom(
                              backgroundColor: colors.primary,
                              foregroundColor: colors.onPrimary,
                              minimumSize: const Size(0, 42),
                              padding: const EdgeInsets.symmetric(
                                  horizontal: 14, vertical: 10),
                              shape: RoundedRectangleBorder(
                                  borderRadius: BorderRadius.circular(12)),
                            ),
                            onPressed: () => _openDeclareHolidayDialog(),
                            icon: const Icon(Icons.add_rounded, size: 18),
                            label: const Text(
                              'Declare New Holiday',
                              style: TextStyle(
                                  fontSize: 13.5, fontWeight: FontWeight.bold),
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                ),

                const Divider(height: 1),

                // Content Body (compact summary + filters + list in single smooth scroll for landscape & portrait)
                Expanded(
                  child: ListView(
                    padding: const EdgeInsets.fromLTRB(16, 12, 16, 18),
                    children: [
                      // Dashboard Summary Pills
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          _buildSummaryBadge(
                              'Active', '$activeCount', colors.present, colors),
                          _buildSummaryBadge(
                              'Institution', '$instCount', colors.info, colors),
                          _buildSummaryBadge(
                              'Department',
                              '$deptCount',
                              colors.isDark
                                  ? const Color(0xFF5EEAD4)
                                  : const Color(0xFF0F766E),
                              colors),
                          _buildSummaryBadge('Showing', '${_holidays.length}',
                              colors.textPrimary, colors),
                        ],
                      ),
                      const SizedBox(height: 12),

                      // Responsive Filter Bar (Never overflows off-screen)
                      LayoutBuilder(
                        builder: (ctx, fConstraints) {
                          final wide = fConstraints.maxWidth >= 520;
                          final itemWidth = wide
                              ? (fConstraints.maxWidth - 16) / 3
                              : (fConstraints.maxWidth - 8) / 2;
                          return Wrap(
                            spacing: 8,
                            runSpacing: 8,
                            children: [
                              SizedBox(
                                width: itemWidth,
                                child: _buildFilterDropdown(
                                  label: 'Scope',
                                  value: _filterScope,
                                  items: const [
                                    DropdownMenuItem(
                                        value: 'ALL',
                                        child: Text('All Scopes',
                                            overflow: TextOverflow.ellipsis)),
                                    DropdownMenuItem(
                                        value: 'INSTITUTION',
                                        child: Text('Institution-wide',
                                            overflow: TextOverflow.ellipsis)),
                                    DropdownMenuItem(
                                        value: 'DEPARTMENT',
                                        child: Text('Department',
                                            overflow: TextOverflow.ellipsis)),
                                  ],
                                  onChanged: (v) {
                                    setState(() => _filterScope = v ?? 'ALL');
                                    _fetchData();
                                  },
                                  colors: colors,
                                ),
                              ),
                              SizedBox(
                                width: itemWidth,
                                child: _buildFilterDropdown(
                                  label: 'Type',
                                  value: _filterType,
                                  items: const [
                                    DropdownMenuItem(
                                        value: 'ALL',
                                        child: Text('All Types',
                                            overflow: TextOverflow.ellipsis)),
                                    DropdownMenuItem(
                                        value: 'FULL_DAY',
                                        child: Text('Full-Day',
                                            overflow: TextOverflow.ellipsis)),
                                    DropdownMenuItem(
                                        value: 'HALF_DAY',
                                        child: Text('Half-Day',
                                            overflow: TextOverflow.ellipsis)),
                                  ],
                                  onChanged: (v) {
                                    setState(() => _filterType = v ?? 'ALL');
                                    _fetchData();
                                  },
                                  colors: colors,
                                ),
                              ),
                              SizedBox(
                                width:
                                    wide ? itemWidth : fConstraints.maxWidth,
                                child: _buildFilterDropdown(
                                  label: 'Status',
                                  value: _filterStatus,
                                  items: const [
                                    DropdownMenuItem(
                                        value: 'ALL',
                                        child: Text('All Statuses',
                                            overflow: TextOverflow.ellipsis)),
                                    DropdownMenuItem(
                                        value: 'ACTIVE',
                                        child: Text('Active Only',
                                            overflow: TextOverflow.ellipsis)),
                                    DropdownMenuItem(
                                        value: 'CANCELLED',
                                        child: Text('Cancelled Only',
                                            overflow: TextOverflow.ellipsis)),
                                  ],
                                  onChanged: (v) {
                                    setState(() => _filterStatus = v ?? 'ALL');
                                    _fetchData();
                                  },
                                  colors: colors,
                                ),
                              ),
                            ],
                          );
                        },
                      ),
                      const SizedBox(height: 14),

                      // Holiday List
                      if (_isLoading)
                        const Padding(
                          padding: EdgeInsets.symmetric(vertical: 48),
                          child: Center(child: CircularProgressIndicator()),
                        )
                      else if (_holidays.isEmpty)
                        Container(
                          padding: const EdgeInsets.symmetric(
                              vertical: 40, horizontal: 20),
                          decoration: BoxDecoration(
                            color: colors.surfaceMuted,
                            borderRadius: BorderRadius.circular(16),
                            border: Border.all(color: colors.border),
                          ),
                          child: Column(
                            children: [
                              Icon(Icons.event_busy_rounded,
                                  size: 46, color: colors.textMuted),
                              const SizedBox(height: 10),
                              Text(
                                'No holidays found matching selected filters.',
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  fontSize: 13.5,
                                  color: colors.textSecondary,
                                  fontWeight: FontWeight.w500,
                                ),
                              ),
                            ],
                          ),
                        )
                      else
                        ..._holidays.map(
                          (h) => Padding(
                            padding: const EdgeInsets.only(bottom: 10),
                            child: _buildHolidayCard(h, colors),
                          ),
                        ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildSummaryBadge(
      String label, String value, Color accent, AppColors colors) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: colors.surfaceMuted,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: colors.border),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            '$label: ',
            style: TextStyle(
              fontSize: 11.5,
              color: colors.textSecondary,
              fontWeight: FontWeight.w500,
            ),
          ),
          Text(
            value,
            style: TextStyle(
              fontSize: 12.5,
              color: accent,
              fontWeight: FontWeight.w800,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildFilterDropdown({
    required String label,
    required String value,
    required List<DropdownMenuItem<String>> items,
    required ValueChanged<String?> onChanged,
    required AppColors colors,
  }) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: colors.isDark ? colors.surfaceElevated : colors.surfaceMuted,
        borderRadius: BorderRadius.circular(11),
        border: Border.all(color: colors.borderStrong),
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<String>(
          value: value,
          isDense: true,
          isExpanded: true,
          dropdownColor:
              colors.isDark ? colors.surfaceElevated : colors.surface,
          borderRadius: BorderRadius.circular(12),
          items: items,
          onChanged: onChanged,
          style: TextStyle(
            fontSize: 12.5,
            fontWeight: FontWeight.w600,
            color: colors.textPrimary,
          ),
          icon: Icon(Icons.keyboard_arrow_down_rounded,
              color: colors.textSecondary, size: 18),
        ),
      ),
    );
  }

  Widget _buildScopePill(HolidayModel h, AppColors colors) {
    final Color scopeFg = h.isInstitution
        ? (colors.isDark ? const Color(0xFFA5B4FC) : const Color(0xFF3730A3))
        : (colors.isDark ? const Color(0xFF5EEAD4) : const Color(0xFF0F766E));
    final Color scopeBg = scopeFg.withValues(alpha: colors.isDark ? 0.16 : 0.10);

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3.5),
      decoration: BoxDecoration(
        color: scopeBg,
        borderRadius: BorderRadius.circular(7),
        border: Border.all(color: scopeFg.withValues(alpha: 0.35)),
      ),
      child: Text(
        h.isInstitution
            ? 'INSTITUTION-WIDE'
            : 'DEPT: ${h.department ?? "DEPARTMENT"}',
        style: TextStyle(
          fontSize: 10,
          fontWeight: FontWeight.bold,
          color: scopeFg,
        ),
      ),
    );
  }

  Widget _buildTypePill(HolidayModel h, AppColors colors) {
    final Color typeFg =
        colors.isDark ? const Color(0xFFC4B5FD) : colors.accentStrong;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3.5),
      decoration: BoxDecoration(
        color: colors.accent.withValues(alpha: 0.14),
        borderRadius: BorderRadius.circular(7),
      ),
      child: Text(
        h.isFullDay
            ? 'FULL-DAY'
            : 'HALF-DAY (${h.halfDayPeriod ?? "SESSION"})',
        style: TextStyle(
          fontSize: 10,
          fontWeight: FontWeight.bold,
          color: typeFg,
        ),
      ),
    );
  }

  Widget _buildStatusPill(HolidayModel h, AppColors colors) {
    final isCancelled = h.isCancelled;
    final stColor = isCancelled ? colors.error : colors.present;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3.5),
      decoration: BoxDecoration(
        color: stColor.withValues(alpha: 0.14),
        borderRadius: BorderRadius.circular(7),
      ),
      child: Text(
        h.status,
        style: TextStyle(
          fontSize: 10,
          fontWeight: FontWeight.bold,
          color: stColor,
        ),
      ),
    );
  }

  Widget _buildHolidayCard(HolidayModel h, AppColors colors) {
    final isCancelled = h.isCancelled;
    final canManage = !isCancelled && _canManageHoliday(h);

    return Material(
      color: isCancelled
          ? colors.surfaceMuted.withValues(alpha: 0.6)
          : (colors.isDark ? colors.surfaceElevated : colors.surface),
      borderRadius: BorderRadius.circular(16),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: () => _openHolidayDetailsSheet(h),
        child: Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            border: Border.all(
              color: isCancelled ? colors.border : colors.borderStrong,
              width: 1.1,
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Responsive Top Row: Wrap pills + pinned visible actions
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: Wrap(
                      spacing: 6,
                      runSpacing: 6,
                      children: [
                        _buildScopePill(h, colors),
                        _buildTypePill(h, colors),
                        _buildStatusPill(h, colors),
                      ],
                    ),
                  ),
                  if (canManage) ...[
                    const SizedBox(width: 6),
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        IconButton(
                          icon: Icon(Icons.edit_outlined,
                              color: colors.primary, size: 19),
                          tooltip: 'Edit Holiday',
                          visualDensity: VisualDensity.compact,
                          padding: const EdgeInsets.all(4),
                          constraints: const BoxConstraints(
                              minWidth: 32, minHeight: 32),
                          onPressed: () => _openDeclareHolidayDialog(editing: h),
                        ),
                        IconButton(
                          icon: Icon(Icons.cancel_outlined,
                              color: colors.error, size: 19),
                          tooltip: 'Cancel Holiday',
                          visualDensity: VisualDensity.compact,
                          padding: const EdgeInsets.all(4),
                          constraints: const BoxConstraints(
                              minWidth: 32, minHeight: 32),
                          onPressed: () => _openCancelHolidayDialog(h),
                        ),
                      ],
                    ),
                  ],
                ],
              ),

              const SizedBox(height: 10),

              // Holiday Title
              Text(
                h.title,
                style: TextStyle(
                  fontSize: 15.5,
                  fontWeight: FontWeight.bold,
                  color: isCancelled ? colors.disabledText : colors.textPrimary,
                  decoration: isCancelled ? TextDecoration.lineThrough : null,
                ),
              ),

              if (h.description != null && h.description!.trim().isNotEmpty) ...[
                const SizedBox(height: 4),
                Text(
                  h.description!,
                  style: TextStyle(
                    fontSize: 12.5,
                    height: 1.35,
                    color: colors.textSecondary,
                  ),
                ),
              ],

              const SizedBox(height: 10),

              // Responsive Footer (Wraps cleanly instead of overflowing)
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: 12,
                runSpacing: 4,
                children: [
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(Icons.calendar_today_rounded,
                          size: 13.5, color: colors.accent),
                      const SizedBox(width: 6),
                      Text(
                        h.formattedDateRange,
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                          color: colors.textPrimary,
                        ),
                      ),
                    ],
                  ),
                  Text(
                    'By ${h.creatorName ?? "Admin"} (${h.creatorRole})',
                    style: TextStyle(fontSize: 11, color: colors.textMuted),
                  ),
                ],
              ),

              if (isCancelled && h.cancellationReason != null) ...[
                const SizedBox(height: 8),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(9),
                  decoration: BoxDecoration(
                    color: colors.errorBg,
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(Icons.info_outline, size: 14, color: colors.error),
                      const SizedBox(width: 6),
                      Expanded(
                        child: Text(
                          'Cancellation Reason: ${h.cancellationReason}',
                          style: TextStyle(
                            fontSize: 11.5,
                            color: colors.error,
                            fontWeight: FontWeight.w500,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Declare / Edit Holiday Dialog with Responsive Mobile Layout & Conflict Check
// ─────────────────────────────────────────────────────────────────────────────

class _HolidayFormDialog extends StatefulWidget {
  final UserModel currentUser;
  final HolidayModel? existingHoliday;
  final VoidCallback onSaved;

  const _HolidayFormDialog({
    Key? key,
    required this.currentUser,
    this.existingHoliday,
    required this.onSaved,
  }) : super(key: key);

  @override
  State<_HolidayFormDialog> createState() => _HolidayFormDialogState();
}

class _HolidayFormDialogState extends State<_HolidayFormDialog> {
  final HolidayService _holidayService = HolidayService();
  late final TextEditingController _titleController;
  late final TextEditingController _descController;

  late String _scope;
  String? _department;
  late String _holidayType;
  late String _halfDayPeriod;

  late DateTime _startDate;
  late DateTime _endDate;

  bool _isSubmitting = false;
  String? _conflictWarning;

  final List<String> _departments = [
    'CSE Cyber Security',
    'Mechanical Engineering',
    'Electrical and Electronics Engineering',
    'Electronics and Communication Engineering',
    'Information Technology',
    'Civil Engineering',
  ];

  bool get _isEdit => widget.existingHoliday != null;

  @override
  void initState() {
    super.initState();
    final existing = widget.existingHoliday;
    _titleController = TextEditingController(text: existing?.title ?? '');
    _descController = TextEditingController(text: existing?.description ?? '');

    if (widget.currentUser.isHod) {
      _scope = 'DEPARTMENT';
      _department = widget.currentUser.department ?? 'CSE Cyber Security';
    } else if (existing != null) {
      _scope = existing.scope;
      _department = existing.department ?? 'CSE Cyber Security';
    } else {
      _scope = 'INSTITUTION';
      _department = 'CSE Cyber Security';
    }

    _holidayType = existing?.holidayType ?? 'FULL_DAY';
    _halfDayPeriod = existing?.halfDayPeriod ?? 'MORNING';

    final now = DateTime.now();
    _startDate = existing != null
        ? (DateTime.tryParse(existing.startDate) ?? now)
        : DateTime(now.year, now.month, now.day);
    _endDate = existing != null
        ? (DateTime.tryParse(existing.endDate) ?? _startDate)
        : _startDate;

    _runConflictCheck();
  }

  @override
  void dispose() {
    _titleController.dispose();
    _descController.dispose();
    super.dispose();
  }

  String _formatDate(DateTime dt) {
    return '${dt.year}-${dt.month.toString().padLeft(2, '0')}-${dt.day.toString().padLeft(2, '0')}';
  }

  Future<void> _runConflictCheck() async {
    final startStr = _formatDate(_startDate);
    final endStr = _formatDate(_endDate);
    final res = await _holidayService.checkConflict(
      startDate: startStr,
      endDate: endStr,
      scope: _scope,
      department: _scope == 'DEPARTMENT' ? _department : null,
      holidayType: _holidayType,
      halfDayPeriod: _holidayType == 'HALF_DAY' ? _halfDayPeriod : null,
      excludeId: widget.existingHoliday?.id,
    );
    if (mounted) {
      setState(() {
        _conflictWarning =
            res['has_conflict'] == true ? res['message'] as String? : null;
      });
    }
  }

  Future<void> _submit() async {
    final title = _titleController.text.trim();
    if (title.length < 2) {
      NotificationToast.showError(
          context, 'Please enter a valid holiday title.');
      return;
    }

    final payload = {
      'title': title,
      'description':
          _descController.text.trim().isEmpty ? null : _descController.text.trim(),
      'holiday_type': _holidayType,
      'start_date': _formatDate(_startDate),
      'end_date': _formatDate(_endDate),
      'half_day_period': _holidayType == 'HALF_DAY' ? _halfDayPeriod : null,
      'scope': _scope,
      'department': _scope == 'DEPARTMENT' ? _department : null,
    };

    setState(() => _isSubmitting = true);

    try {
      if (_isEdit) {
        await _holidayService.updateHoliday(widget.existingHoliday!.id, payload);
      } else {
        await _holidayService.createHoliday(payload);
      }
      if (mounted) {
        Navigator.of(context).pop();
        NotificationToast.showSuccess(
          context,
          _isEdit
              ? 'Holiday "$title" successfully updated!'
              : 'Holiday "$title" successfully declared!',
        );
        widget.onSaved();
      }
    } catch (e) {
      setState(() => _isSubmitting = false);
      if (mounted) {
        NotificationToast.showError(context, 'Error saving holiday: $e');
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final isHod = widget.currentUser.isHod;
    final screenH = MediaQuery.sizeOf(context).height;
    final Color deptTeal =
        colors.isDark ? const Color(0xFF5EEAD4) : const Color(0xFF0F766E);

    return Dialog(
      backgroundColor: colors.isDark ? colors.surfaceElevated : colors.surface,
      insetPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 16),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(24),
        side: BorderSide(color: colors.borderStrong),
      ),
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth: 560,
          maxHeight: screenH * 0.90,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Sticky Header
            Padding(
              padding: const EdgeInsets.fromLTRB(18, 16, 10, 12),
              child: Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: colors.primary.withValues(alpha: 0.14),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Icon(
                      _isEdit
                          ? Icons.edit_calendar_rounded
                          : Icons.add_task_rounded,
                      color: colors.primary,
                      size: 21,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          _isEdit ? 'Edit Holiday' : 'Declare Holiday',
                          style: TextStyle(
                            fontSize: 17,
                            fontWeight: FontWeight.bold,
                            color: colors.textPrimary,
                          ),
                        ),
                        Text(
                          'Configure date, scope, and affected sessions',
                          style: TextStyle(
                            fontSize: 11.5,
                            color: colors.textSecondary,
                          ),
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    icon:
                        Icon(Icons.close_rounded, color: colors.textSecondary),
                    onPressed: () => Navigator.of(context).pop(),
                  ),
                ],
              ),
            ),

            const Divider(height: 1),

            // Scrollable Form Body
            Flexible(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Title
                    _sectionLabel('HOLIDAY TITLE *', colors),
                    const SizedBox(height: 6),
                    TextField(
                      controller: _titleController,
                      style:
                          TextStyle(color: colors.textPrimary, fontSize: 14),
                      decoration: InputDecoration(
                        hintText: 'e.g. Annual Cultural Day',
                        hintStyle: TextStyle(color: colors.textMuted),
                        filled: true,
                        fillColor: colors.surfaceMuted,
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(12),
                          borderSide: BorderSide(color: colors.borderStrong),
                        ),
                      ),
                    ),
                    const SizedBox(height: 14),

                    // Description
                    _sectionLabel('REASON / DESCRIPTION (OPTIONAL)', colors),
                    const SizedBox(height: 6),
                    TextField(
                      controller: _descController,
                      maxLines: 2,
                      style:
                          TextStyle(color: colors.textPrimary, fontSize: 14),
                      decoration: InputDecoration(
                        hintText: 'Explanation for students and faculty',
                        hintStyle: TextStyle(color: colors.textMuted),
                        filled: true,
                        fillColor: colors.surfaceMuted,
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(12),
                          borderSide: BorderSide(color: colors.borderStrong),
                        ),
                      ),
                    ),
                    const SizedBox(height: 16),

                    // Scope
                    _sectionLabel('APPLICABLE SCOPE *', colors),
                    const SizedBox(height: 8),
                    if (isHod)
                      Container(
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: deptTeal.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(
                              color: deptTeal.withValues(alpha: 0.4)),
                        ),
                        child: Row(
                          children: [
                            Icon(Icons.lock_rounded, size: 16, color: deptTeal),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                'Locked to your department: ${_department ?? "CSE Cyber Security"}',
                                style: TextStyle(
                                  fontSize: 12.5,
                                  fontWeight: FontWeight.bold,
                                  color: deptTeal,
                                ),
                              ),
                            ),
                          ],
                        ),
                      )
                    else
                      LayoutBuilder(
                        builder: (ctx, c) {
                          final twoCol = c.maxWidth >= 340;
                          final cardW = twoCol
                              ? (c.maxWidth - 10) / 2
                              : c.maxWidth;
                          return Wrap(
                            spacing: 10,
                            runSpacing: 10,
                            children: [
                              SizedBox(
                                width: cardW,
                                child: _buildOptionCard(
                                  label: 'Institution-wide',
                                  subtitle: 'All departments',
                                  icon: Icons.account_balance_rounded,
                                  selected: _scope == 'INSTITUTION',
                                  onTap: () {
                                    setState(() => _scope = 'INSTITUTION');
                                    _runConflictCheck();
                                  },
                                  colors: colors,
                                ),
                              ),
                              SizedBox(
                                width: cardW,
                                child: _buildOptionCard(
                                  label: 'Department',
                                  subtitle: 'Specific dept only',
                                  icon: Icons.apartment_rounded,
                                  selected: _scope == 'DEPARTMENT',
                                  onTap: () {
                                    setState(() => _scope = 'DEPARTMENT');
                                    _runConflictCheck();
                                  },
                                  colors: colors,
                                ),
                              ),
                            ],
                          );
                        },
                      ),

                    // Department Dropdown
                    if (_scope == 'DEPARTMENT' && !isHod) ...[
                      const SizedBox(height: 12),
                      DropdownButtonFormField<String>(
                        initialValue: _departments.contains(_department)
                            ? _department
                            : _departments.first,
                        isExpanded: true,
                        dropdownColor: colors.isDark
                            ? colors.surfaceElevated
                            : colors.surface,
                        style: TextStyle(
                          fontSize: 13,
                          color: colors.textPrimary,
                          fontWeight: FontWeight.w500,
                        ),
                        decoration: InputDecoration(
                          labelText: 'Target Department',
                          filled: true,
                          fillColor: colors.surfaceMuted,
                          border: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(12),
                            borderSide: BorderSide(color: colors.borderStrong),
                          ),
                        ),
                        items: _departments
                            .map((d) => DropdownMenuItem(
                                value: d,
                                child:
                                    Text(d, overflow: TextOverflow.ellipsis)))
                            .toList(),
                        onChanged: (v) {
                          setState(() => _department = v);
                          _runConflictCheck();
                        },
                      ),
                    ],

                    const SizedBox(height: 16),

                    // Duration
                    _sectionLabel('HOLIDAY DURATION *', colors),
                    const SizedBox(height: 8),
                    LayoutBuilder(
                      builder: (ctx, c) {
                        final twoCol = c.maxWidth >= 320;
                        final cardW =
                            twoCol ? (c.maxWidth - 10) / 2 : c.maxWidth;
                        return Wrap(
                          spacing: 10,
                          runSpacing: 10,
                          children: [
                            SizedBox(
                              width: cardW,
                              child: _buildOptionCard(
                                label: 'Full-Day',
                                subtitle: 'All periods exempt',
                                icon: Icons.wb_sunny_outlined,
                                selected: _holidayType == 'FULL_DAY',
                                onTap: () {
                                  setState(() => _holidayType = 'FULL_DAY');
                                  _runConflictCheck();
                                },
                                colors: colors,
                              ),
                            ),
                            SizedBox(
                              width: cardW,
                              child: _buildOptionCard(
                                label: 'Half-Day',
                                subtitle: 'Morning or Afternoon',
                                icon: Icons.timelapse_rounded,
                                selected: _holidayType == 'HALF_DAY',
                                onTap: () {
                                  setState(() => _holidayType = 'HALF_DAY');
                                  _runConflictCheck();
                                },
                                colors: colors,
                              ),
                            ),
                          ],
                        );
                      },
                    ),

                    if (_holidayType == 'HALF_DAY') ...[
                      const SizedBox(height: 12),
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.all(10),
                        decoration: BoxDecoration(
                          color: colors.surfaceMuted,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(color: colors.border),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'Half-Day Exempt Session',
                              style: TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w700,
                                color: colors.textSecondary,
                              ),
                            ),
                            const SizedBox(height: 8),
                            Row(
                              children: [
                                Expanded(
                                  child: _buildOptionCard(
                                    label: 'Morning',
                                    subtitle: 'Periods 1–4',
                                    icon: Icons.wb_twilight_rounded,
                                    selected: _halfDayPeriod == 'MORNING',
                                    onTap: () {
                                      setState(
                                          () => _halfDayPeriod = 'MORNING');
                                      _runConflictCheck();
                                    },
                                    colors: colors,
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: _buildOptionCard(
                                    label: 'Afternoon',
                                    subtitle: 'Periods 5–7',
                                    icon: Icons.nights_stay_outlined,
                                    selected: _halfDayPeriod == 'AFTERNOON',
                                    onTap: () {
                                      setState(
                                          () => _halfDayPeriod = 'AFTERNOON');
                                      _runConflictCheck();
                                    },
                                    colors: colors,
                                  ),
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ],

                    const SizedBox(height: 16),

                    // Dates
                    _sectionLabel('CALENDAR DATES *', colors),
                    const SizedBox(height: 8),
                    LayoutBuilder(
                      builder: (ctx, c) {
                        final twoCol = c.maxWidth >= 320;
                        final cardW =
                            twoCol ? (c.maxWidth - 10) / 2 : c.maxWidth;
                        return Wrap(
                          spacing: 10,
                          runSpacing: 10,
                          children: [
                            SizedBox(
                              width: cardW,
                              child: _buildDatePickerCard(
                                title: 'START DATE',
                                dateText: _formatDate(_startDate),
                                icon: Icons.date_range_rounded,
                                colors: colors,
                                onTap: () async {
                                  final picked = await showDatePicker(
                                    context: context,
                                    initialDate: _startDate,
                                    firstDate: DateTime(2025),
                                    lastDate: DateTime(2030),
                                  );
                                  if (picked != null) {
                                    setState(() {
                                      _startDate = picked;
                                      if (_endDate.isBefore(_startDate)) {
                                        _endDate = _startDate;
                                      }
                                    });
                                    _runConflictCheck();
                                  }
                                },
                              ),
                            ),
                            SizedBox(
                              width: cardW,
                              child: _buildDatePickerCard(
                                title: 'END DATE',
                                dateText: _formatDate(_endDate),
                                icon: Icons.event_rounded,
                                colors: colors,
                                onTap: () async {
                                  final picked = await showDatePicker(
                                    context: context,
                                    initialDate: _endDate,
                                    firstDate: _startDate,
                                    lastDate: DateTime(2030),
                                  );
                                  if (picked != null) {
                                    setState(() => _endDate = picked);
                                    _runConflictCheck();
                                  }
                                },
                              ),
                            ),
                          ],
                        );
                      },
                    ),

                    if (_conflictWarning != null) ...[
                      const SizedBox(height: 14),
                      Container(
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: colors.errorBg,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(
                              color: colors.error.withValues(alpha: 0.4)),
                        ),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Icon(Icons.warning_amber_rounded,
                                size: 18, color: colors.error),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                _conflictWarning!,
                                style: TextStyle(
                                  fontSize: 12,
                                  fontWeight: FontWeight.bold,
                                  color: colors.error,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ),

            const Divider(height: 1),

            // Sticky Bottom Action Bar (Always accessible in portrait & landscape)
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 14),
              child: Row(
                children: [
                  Expanded(
                    flex: 2,
                    child: OutlinedButton(
                      style: OutlinedButton.styleFrom(
                        minimumSize: const Size(0, 44),
                        shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(12)),
                      ),
                      onPressed: _isSubmitting
                          ? null
                          : () => Navigator.of(context).pop(),
                      child: const Text('Cancel'),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    flex: 3,
                    child: ElevatedButton(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: colors.primary,
                        foregroundColor: colors.onPrimary,
                        minimumSize: const Size(0, 44),
                        shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(12)),
                      ),
                      onPressed: (_isSubmitting || _conflictWarning != null)
                          ? null
                          : _submit,
                      child: _isSubmitting
                          ? SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(
                                  color: colors.onPrimary, strokeWidth: 2),
                            )
                          : Text(
                              _isEdit ? 'Save Changes' : 'Declare Holiday',
                              style:
                                  const TextStyle(fontWeight: FontWeight.bold),
                            ),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _sectionLabel(String text, AppColors colors) {
    return Text(
      text,
      style: TextStyle(
        fontSize: 11,
        fontWeight: FontWeight.bold,
        letterSpacing: 0.4,
        color: colors.textSecondary,
      ),
    );
  }

  Widget _buildOptionCard({
    required String label,
    required String subtitle,
    required IconData icon,
    required bool selected,
    required VoidCallback onTap,
    required AppColors colors,
  }) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(12),
      child: AnimatedContainer(
        duration: AppMotion.fast,
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        decoration: BoxDecoration(
          color: selected ? colors.selectedBg : colors.surfaceMuted,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: selected ? colors.primary : colors.borderStrong,
            width: selected ? 1.6 : 1.0,
          ),
        ),
        child: Row(
          children: [
            Icon(
              icon,
              size: 18,
              color: selected
                  ? (colors.isDark ? colors.primary : colors.primary)
                  : colors.textSecondary,
            ),
            const SizedBox(width: 9),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    label,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w700,
                      color: colors.textPrimary,
                    ),
                  ),
                  Text(
                    subtitle,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 11,
                      color: colors.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
            if (selected)
              Icon(Icons.check_circle_rounded, size: 17, color: colors.primary),
          ],
        ),
      ),
    );
  }

  Widget _buildDatePickerCard({
    required String title,
    required String dateText,
    required IconData icon,
    required AppColors colors,
    required VoidCallback onTap,
  }) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(12),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        decoration: BoxDecoration(
          color: colors.surfaceMuted,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: colors.borderStrong),
        ),
        child: Row(
          children: [
            Icon(icon, size: 18, color: colors.primary),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    title,
                    style: TextStyle(
                      fontSize: 10,
                      fontWeight: FontWeight.w700,
                      letterSpacing: 0.4,
                      color: colors.textSecondary,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    dateText,
                    style: TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.bold,
                      color: colors.textPrimary,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
