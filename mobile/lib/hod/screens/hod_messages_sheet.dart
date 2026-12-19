import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_tokens.dart';
import '../../models/hod_models.dart';
import '../../services/hod_service.dart';
import '../../utils/timezone_utils.dart';
import '../../widgets/widgets.dart';

/// Modal Sheet allowing the HOD to compose department messages,
/// forward Principal/Super Admin announcements, and view sent message history.
class HodDepartmentMessagesSheet extends StatefulWidget {
  final int initialTab; // 0: History, 1: Compose, 2: Forward

  const HodDepartmentMessagesSheet({
    Key? key,
    this.initialTab = 0,
  }) : super(key: key);

  static Future<void> show(BuildContext context, {int initialTab = 0}) {
    return showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => HodDepartmentMessagesSheet(initialTab: initialTab),
    );
  }

  @override
  State<HodDepartmentMessagesSheet> createState() =>
      _HodDepartmentMessagesSheetState();
}

class _HodDepartmentMessagesSheetState extends State<HodDepartmentMessagesSheet>
    with SingleTickerProviderStateMixin {
  late TabController _tabController;

  // Compose Form state
  final _composeFormKey = GlobalKey<FormState>();
  final _titleController = TextEditingController();
  final _bodyController = TextEditingController();
  String _selectedAudience = 'ALL'; // ALL, FACULTY, STUDENTS
  int? _selectedClassId;
  String _selectedPriority = 'NORMAL'; // NORMAL, IMPORTANT, URGENT
  bool _isSending = false;
  RecipientsPreview? _recipientsPreview;
  bool _isLoadingPreview = false;

  // Forwarding state
  ForwardableAnnouncementItem? _selectedForwardAnnouncement;
  final _forwardNoteController = TextEditingController();
  String _forwardAudience = 'ALL';
  int? _forwardClassId;
  String _forwardPriority = 'NORMAL';
  bool _isForwarding = false;
  RecipientsPreview? _forwardRecipientsPreview;
  bool _isLoadingForwardPreview = false;
  List<ForwardableAnnouncementItem> _forwardableAnnouncements = [];
  bool _isLoadingForwardable = false;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(
      length: 3,
      vsync: this,
      initialIndex: widget.initialTab.clamp(0, 2),
    );
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadData();
    });
  }

  @override
  void dispose() {
    _tabController.dispose();
    _titleController.dispose();
    _bodyController.dispose();
    _forwardNoteController.dispose();
    super.dispose();
  }

  Future<void> _loadData() async {
    final hodService = Provider.of<HodService>(context, listen: false);
    if (hodService.classes.isEmpty) {
      hodService.fetchClasses();
    }
    hodService.fetchDepartmentMessages();
    _loadRecipientsPreview();
    _loadForwardableAnnouncements();
  }

  Future<void> _loadRecipientsPreview() async {
    setState(() => _isLoadingPreview = true);
    final hodService = Provider.of<HodService>(context, listen: false);
    final preview = await hodService.fetchRecipientsPreview(
      targetAudience: _selectedAudience,
      targetClassId: _selectedClassId,
    );
    if (mounted) {
      setState(() {
        _recipientsPreview = preview;
        _isLoadingPreview = false;
      });
    }
  }

  Future<void> _loadForwardPreview() async {
    setState(() => _isLoadingForwardPreview = true);
    final hodService = Provider.of<HodService>(context, listen: false);
    final preview = await hodService.fetchRecipientsPreview(
      targetAudience: _forwardAudience,
      targetClassId: _forwardClassId,
    );
    if (mounted) {
      setState(() {
        _forwardRecipientsPreview = preview;
        _isLoadingForwardPreview = false;
      });
    }
  }

  Future<void> _loadForwardableAnnouncements() async {
    setState(() => _isLoadingForwardable = true);
    final hodService = Provider.of<HodService>(context, listen: false);
    final list = await hodService.fetchForwardableAnnouncements();
    if (mounted) {
      setState(() {
        _forwardableAnnouncements = list;
        _isLoadingForwardable = false;
      });
    }
  }

  Future<void> _handleSendMessage() async {
    if (!_composeFormKey.currentState!.validate()) return;
    if (_isSending) return;

    setState(() => _isSending = true);
    final hodService = Provider.of<HodService>(context, listen: false);

    try {
      final res = await hodService.sendDepartmentMessage(
        title: _titleController.text.trim(),
        content: _bodyController.text.trim(),
        priority: _selectedPriority,
        targetAudience: _selectedAudience,
        targetClassId: _selectedClassId,
      );

      if (mounted) {
        setState(() => _isSending = false);
        final count = res['recipients_count'] ?? 0;
        NotificationToast.showSuccess(
          context,
          'Message dispatched to $count recipient(s)',
        );
        _titleController.clear();
        _bodyController.clear();
        _tabController.animateTo(0); // Go to history tab
      }
    } catch (e) {
      if (mounted) {
        setState(() => _isSending = false);
        final errStr = e.toString();
        final friendly = errStr.contains('Authentication credentials not loaded')
            ? 'Session expired or not authenticated. Please sign in again.'
            : 'Failed to dispatch message: $errStr';
        NotificationToast.showError(
          context,
          friendly,
        );
      }
    }
  }

  Future<void> _handleForwardAnnouncement() async {
    if (_selectedForwardAnnouncement == null) return;
    if (_isForwarding) return;

    setState(() => _isForwarding = true);
    final hodService = Provider.of<HodService>(context, listen: false);

    try {
      final res = await hodService.forwardAnnouncement(
        announcementId: _selectedForwardAnnouncement!.id,
        targetAudience: _forwardAudience,
        targetClassId: _forwardClassId,
        forwardingNote: _forwardNoteController.text.trim(),
        priority: _forwardPriority,
      );

      if (mounted) {
        setState(() {
          _isForwarding = false;
          _selectedForwardAnnouncement = null;
        });
        final count = res['recipients_count'] ?? 0;
        NotificationToast.showSuccess(
          context,
          'Announcement forwarded to $count recipient(s)',
        );
        _forwardNoteController.clear();
        _tabController.animateTo(0); // Go to history tab
      }
    } catch (e) {
      if (mounted) {
        setState(() => _isForwarding = false);
        NotificationToast.showError(
          context,
          'Failed to forward announcement: ${e.toString()}',
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final isDark = colors.isDark;
    final hodService = Provider.of<HodService>(context);

    return Container(
      constraints: BoxConstraints(
        maxHeight: MediaQuery.of(context).size.height * 0.90,
      ),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // Drag handle
          Center(
            child: Container(
              margin: const EdgeInsets.only(top: 10, bottom: 6),
              width: 36,
              height: 4,
              decoration: BoxDecoration(
                color: colors.textSecondary.withValues(alpha: 0.3),
                borderRadius: BorderRadius.circular(2),
              ),
            ),
          ),

          // Title Bar
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
            child: Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(
                    color: colors.primary.withValues(alpha: 0.12),
                    shape: BoxShape.circle,
                  ),
                  child: Icon(Icons.campaign_rounded, size: 22, color: colors.primary),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Department Communications',
                        style: TextStyle(
                          fontSize: 17,
                          fontWeight: FontWeight.bold,
                          color: colors.textPrimary,
                        ),
                      ),
                      Text(
                        'Scoped strictly to ${hodService.dashboardData?.department ?? "your department"}',
                        style: TextStyle(
                          fontSize: 12,
                          color: colors.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ),
                IconButton(
                  icon: const Icon(Icons.close_rounded),
                  color: colors.textSecondary,
                  onPressed: () => Navigator.of(context).pop(),
                ),
              ],
            ),
          ),

          // Tabs
          TabBar(
            controller: _tabController,
            labelColor: colors.primary,
            unselectedLabelColor: colors.textSecondary,
            indicatorColor: colors.primary,
            indicatorWeight: 3,
            labelPadding: const EdgeInsets.symmetric(horizontal: 6),
            labelStyle: const TextStyle(fontWeight: FontWeight.bold, fontSize: 12),
            tabs: const [
              Tab(
                icon: Icon(Icons.history_rounded, size: 18),
                child: FittedBox(fit: BoxFit.scaleDown, child: Text('Sent Messages')),
              ),
              Tab(
                icon: Icon(Icons.edit_note_rounded, size: 18),
                child: FittedBox(fit: BoxFit.scaleDown, child: Text('Compose Message')),
              ),
              Tab(
                icon: Icon(Icons.forward_to_inbox_rounded, size: 18),
                child: FittedBox(fit: BoxFit.scaleDown, child: Text('Forward Circulars')),
              ),
            ],
          ),
          const Divider(height: 1),

          // Tab content
          Expanded(
            child: TabBarView(
              controller: _tabController,
              children: [
                _buildHistoryTab(colors, isDark, hodService),
                _buildComposeTab(colors, isDark, hodService),
                _buildForwardTab(colors, isDark, hodService),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // ─────────────────────────────────────────────────────────────────────────────
  // Tab 1: Sent Messages History
  // ─────────────────────────────────────────────────────────────────────────────

  Widget _buildHistoryTab(AppColors colors, bool isDark, HodService hodService) {
    if (hodService.isMessagesLoading && hodService.departmentMessages.isEmpty) {
      return const Center(child: CircularProgressIndicator());
    }

    final messages = hodService.departmentMessages;

    if (messages.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24.0),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.inbox_outlined, size: 48, color: colors.textSecondary.withValues(alpha: 0.5)),
              const SizedBox(height: 12),
              Text(
                'No Messages Sent Yet',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
              ),
              const SizedBox(height: 6),
              Text(
                'Publish a new message to your department faculty and students or forward an institutional announcement.',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 13, color: colors.textSecondary),
              ),
              const SizedBox(height: 16),
              ElevatedButton.icon(
                onPressed: () => _tabController.animateTo(1),
                icon: const Icon(Icons.add_rounded, size: 18),
                label: const Text('Compose New Message'),
              ),
            ],
          ),
        ),
      );
    }

    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: messages.length,
      itemBuilder: (context, index) {
        final item = messages[index];
        final isHigh = item.priority.toUpperCase() == 'URGENT' || item.priority.toUpperCase() == 'IMPORTANT';
        final priorityColor = item.priority.toUpperCase() == 'URGENT'
            ? colors.error
            : (item.priority.toUpperCase() == 'IMPORTANT' ? Colors.orange : colors.primary);

        return Container(
          margin: const EdgeInsets.only(bottom: 12),
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceMuted : const Color(0xFFFAF7F2),
            borderRadius: BorderRadius.circular(14),
            border: Border.all(
              color: isHigh ? priorityColor.withValues(alpha: 0.5) : colors.border,
              width: isHigh ? 1.5 : 1.0,
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Header Row: Badges
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: Wrap(
                      spacing: 6,
                      runSpacing: 4,
                      children: [
                      // Priority Badge
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                        decoration: BoxDecoration(
                          color: priorityColor.withValues(alpha: 0.15),
                          borderRadius: BorderRadius.circular(6),
                          border: Border.all(color: priorityColor.withValues(alpha: 0.4)),
                        ),
                        child: Text(
                          item.priority.toUpperCase(),
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.bold,
                            color: priorityColor,
                          ),
                        ),
                      ),

                      // Audience Badge
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                        decoration: BoxDecoration(
                          color: colors.primary.withValues(alpha: 0.1),
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: Text(
                          item.targetClassName != null
                              ? 'CLASS: ${item.targetClassName}'
                              : 'AUDIENCE: ${item.targetAudience}',
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.bold,
                            color: colors.primary,
                          ),
                        ),
                      ),

                      // Forwarded Badge
                      if (item.isForwarded)
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                          decoration: BoxDecoration(
                            color: Colors.purple.withValues(alpha: 0.15),
                            borderRadius: BorderRadius.circular(6),
                          ),
                          child: const Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Icon(Icons.forward_to_inbox_rounded, size: 10, color: Colors.purple),
                              SizedBox(width: 3),
                              Text(
                                'FORWARDED',
                                style: TextStyle(
                                  fontSize: 10,
                                  fontWeight: FontWeight.bold,
                                  color: Colors.purple,
                                ),
                              ),
                            ],
                          ),
                        ),
                    ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  if (item.createdAt != null)
                    Text(
                      TimezoneUtils.formatRelativeTime(item.createdAt!),
                      style: TextStyle(fontSize: 11, color: colors.textSecondary),
                    ),
                ],
              ),
              const SizedBox(height: 8),

              // Title
              Text(
                item.title,
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.bold,
                  color: colors.textPrimary,
                ),
              ),
              const SizedBox(height: 6),

              // Content preview
              Text(
                item.content,
                maxLines: 4,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(fontSize: 13, height: 1.4, color: colors.textSecondary),
              ),
              const SizedBox(height: 10),

              // Footer: Recipient Count reached & timestamp
              Row(
                children: [
                  Icon(Icons.people_outline_rounded, size: 14, color: colors.textSecondary),
                  const SizedBox(width: 4),
                  Text(
                    'Reached ${item.recipientsCount} recipient(s)',
                    style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: colors.textSecondary),
                  ),
                  const Spacer(),
                  if (item.createdAt != null)
                    Text(
                      TimezoneUtils.formatIstDateTime(item.createdAt!),
                      style: TextStyle(fontSize: 10, color: colors.textSecondary),
                    ),
                ],
              ),
            ],
          ),
        );
      },
    );
  }

  // ─────────────────────────────────────────────────────────────────────────────
  // Tab 2: Compose Department Message
  // ─────────────────────────────────────────────────────────────────────────────

  Widget _buildComposeTab(AppColors colors, bool isDark, HodService hodService) {
    final classes = hodService.classes;

    return Form(
      key: _composeFormKey,
      child: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          // Section Info
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: colors.primary.withValues(alpha: 0.08),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: colors.primary.withValues(alpha: 0.2)),
            ),
            child: Row(
              children: [
                Icon(Icons.info_outline_rounded, color: colors.primary, size: 20),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Compose an authoritative announcement for your department. Recipients will receive real in-app notifications and Web Push.',
                    style: TextStyle(fontSize: 12, color: colors.textPrimary),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),

          // Message Title
          TextFormField(
            key: const ValueKey('compose_message_title'),
            controller: _titleController,
            decoration: InputDecoration(
              labelText: 'Message Title / Subject *',
              hintText: 'e.g. Lab Safety Guidelines & Schedule Update',
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
              prefixIcon: const Icon(Icons.title_rounded, size: 20),
            ),
            validator: (v) {
              if (v == null || v.trim().length < 3) {
                return 'Title must be at least 3 characters.';
              }
              return null;
            },
          ),
          const SizedBox(height: 14),

          // Recipient Group Selector
          DropdownButtonFormField<String>(
            key: const ValueKey('compose_message_audience'),
            initialValue: _selectedAudience,
            isExpanded: true,
            decoration: InputDecoration(
              labelText: 'Target Recipient Group *',
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
              prefixIcon: const Icon(Icons.group_rounded, size: 20),
            ),
            items: const [
              DropdownMenuItem(
                value: 'ALL',
                child: Text('Both Faculty & Students (Entire Department)', overflow: TextOverflow.ellipsis),
              ),
              DropdownMenuItem(
                value: 'FACULTY',
                child: Text('Faculty Only (All Department Faculty)', overflow: TextOverflow.ellipsis),
              ),
              DropdownMenuItem(
                value: 'STUDENTS',
                child: Text('Students Only (All Department Students)', overflow: TextOverflow.ellipsis),
              ),
            ],
            onChanged: (val) {
              if (val != null) {
                setState(() => _selectedAudience = val);
                _loadRecipientsPreview();
              }
            },
          ),
          const SizedBox(height: 14),

          // Optional Target Class Selector
          DropdownButtonFormField<int?>(
            key: const ValueKey('compose_message_class'),
            initialValue: _selectedClassId,
            isExpanded: true,
            decoration: InputDecoration(
              labelText: 'Specific Class / Section (Optional)',
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
              prefixIcon: const Icon(Icons.class_rounded, size: 20),
            ),
            items: [
              const DropdownMenuItem<int?>(
                value: null,
                child: Text('All Department Classes', overflow: TextOverflow.ellipsis),
              ),
              ...classes.map(
                (c) => DropdownMenuItem<int?>(
                  value: c.id,
                  child: Text(c.name, overflow: TextOverflow.ellipsis),
                ),
              ),
            ],
            onChanged: (val) {
              setState(() => _selectedClassId = val);
              _loadRecipientsPreview();
            },
          ),
          const SizedBox(height: 14),

          // Priority Selector
          DropdownButtonFormField<String>(
            key: const ValueKey('compose_message_priority'),
            initialValue: _selectedPriority,
            isExpanded: true,
            decoration: InputDecoration(
              labelText: 'Message Priority / Importance *',
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
              prefixIcon: const Icon(Icons.flag_rounded, size: 20),
            ),
            items: const [
              DropdownMenuItem(value: 'NORMAL', child: Text('Normal Priority', overflow: TextOverflow.ellipsis)),
              DropdownMenuItem(value: 'IMPORTANT', child: Text('Important', overflow: TextOverflow.ellipsis)),
              DropdownMenuItem(value: 'URGENT', child: Text('Urgent (Immediate Attention)', overflow: TextOverflow.ellipsis)),
            ],
            onChanged: (val) {
              if (val != null) {
                setState(() => _selectedPriority = val);
              }
            },
          ),
          const SizedBox(height: 14),

          // Message Body
          TextFormField(
            key: const ValueKey('compose_message_body'),
            controller: _bodyController,
            maxLines: 5,
            decoration: InputDecoration(
              labelText: 'Message Body *',
              hintText: 'Enter full announcement details, instructions, or notices...',
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
              alignLabelWithHint: true,
            ),
            validator: (v) {
              if (v == null || v.trim().length < 3) {
                return 'Message body must be at least 3 characters.';
              }
              return null;
            },
          ),
          const SizedBox(height: 16),

          // Live Recipient Count Preview Banner
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: isDark ? colors.surfaceElevated : colors.surfaceMuted,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: colors.primary.withValues(alpha: 0.3)),
            ),
            child: _isLoadingPreview
                ? const Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
                      SizedBox(width: 10),
                      Text('Calculating authorized recipients...', style: TextStyle(fontSize: 12)),
                    ],
                  )
                : Row(
                    children: [
                      const Icon(Icons.mark_email_read_rounded, size: 20, color: Colors.green),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          _recipientsPreview != null
                              ? 'Will reach ${_recipientsPreview!.facultyCount} faculty and ${_recipientsPreview!.studentCount} students (Total: ${_recipientsPreview!.totalCount}) in ${_recipientsPreview!.department}'
                              : 'Calculating authorized department recipients...',
                          style: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.bold,
                            color: colors.textPrimary,
                          ),
                        ),
                      ),
                    ],
                  ),
          ),
          const SizedBox(height: 20),

          // Send Button
          ElevatedButton.icon(
            key: const ValueKey('send_department_message_button'),
            onPressed: _isSending ? null : _handleSendMessage,
            icon: _isSending
                ? SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: colors.onPrimary))
                : const Icon(Icons.send_rounded, size: 18),
            label: Text(_isSending ? 'Dispatching...' : 'Send Department Message'),
            style: ElevatedButton.styleFrom(
              backgroundColor: colors.primary,
              foregroundColor: colors.onPrimary,
              padding: const EdgeInsets.symmetric(vertical: 14),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
            ),
          ),
        ],
      ),
    );
  }

  // ─────────────────────────────────────────────────────────────────────────────
  // Tab 3: Forward Announcements
  // ─────────────────────────────────────────────────────────────────────────────

  Widget _buildForwardTab(AppColors colors, bool isDark, HodService hodService) {
    final classes = hodService.classes;

    if (_selectedForwardAnnouncement != null) {
      // Forward Details Form
      final ann = _selectedForwardAnnouncement!;

      return ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Row(
            children: [
              IconButton(
                icon: const Icon(Icons.arrow_back_rounded),
                onPressed: () => setState(() => _selectedForwardAnnouncement = null),
              ),
              const SizedBox(width: 4),
              Expanded(
                child: Text(
                  'Forward Circular to Department',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),

          // Original Announcement Card
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: isDark ? colors.surfaceMuted : const Color(0xFFFAF7F2),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: Colors.purple.withValues(alpha: 0.3)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                      decoration: BoxDecoration(
                        color: Colors.purple.withValues(alpha: 0.15),
                        borderRadius: BorderRadius.circular(6),
                      ),
                      child: Text(
                        'ORIGINAL CIRCULAR (${ann.priority})',
                        style: const TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: Colors.purple),
                      ),
                    ),
                    const Spacer(),
                    Text(
                      'By ${ann.creatorName} (${ann.creatorRole})',
                      style: TextStyle(fontSize: 11, color: colors.textSecondary),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  ann.title,
                  style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: colors.textPrimary),
                ),
                const SizedBox(height: 6),
                Text(
                  ann.content,
                  maxLines: 4,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(fontSize: 12, color: colors.textSecondary),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),

          // Destination Audience within Department
          DropdownButtonFormField<String>(
            key: const ValueKey('forward_message_audience'),
            initialValue: _forwardAudience,
            isExpanded: true,
            decoration: InputDecoration(
              labelText: 'Destination Audience *',
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
              prefixIcon: const Icon(Icons.group_rounded, size: 20),
            ),
            items: const [
              DropdownMenuItem(value: 'ALL', child: Text('Both Faculty & Students', overflow: TextOverflow.ellipsis)),
              DropdownMenuItem(value: 'FACULTY', child: Text('Faculty Only', overflow: TextOverflow.ellipsis)),
              DropdownMenuItem(value: 'STUDENTS', child: Text('Students Only', overflow: TextOverflow.ellipsis)),
            ],
            onChanged: (val) {
              if (val != null) {
                setState(() => _forwardAudience = val);
                _loadForwardPreview();
              }
            },
          ),
          const SizedBox(height: 14),

          // Optional Class Selector
          DropdownButtonFormField<int?>(
            key: const ValueKey('forward_message_class'),
            initialValue: _forwardClassId,
            isExpanded: true,
            decoration: InputDecoration(
              labelText: 'Specific Class / Section (Optional)',
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
              prefixIcon: const Icon(Icons.class_rounded, size: 20),
            ),
            items: [
              const DropdownMenuItem<int?>(
                value: null,
                child: Text('All Department Classes', overflow: TextOverflow.ellipsis),
              ),
              ...classes.map(
                (c) => DropdownMenuItem<int?>(
                  value: c.id,
                  child: Text(c.name, overflow: TextOverflow.ellipsis),
                ),
              ),
            ],
            onChanged: (val) {
              setState(() => _forwardClassId = val);
              _loadForwardPreview();
            },
          ),
          const SizedBox(height: 14),

          // Forwarding Note (Optional)
          TextFormField(
            key: const ValueKey('forward_message_note'),
            controller: _forwardNoteController,
            maxLines: 3,
            decoration: InputDecoration(
              labelText: 'HOD Forwarding Note / Remark (Optional)',
              hintText: 'e.g. Please follow these guidelines strictly during tomorrow\'s session — HOD CSE',
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
              alignLabelWithHint: true,
            ),
          ),
          const SizedBox(height: 16),

          // Live Recipient Count Preview Banner
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: isDark ? colors.surfaceElevated : colors.surfaceMuted,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: colors.primary.withValues(alpha: 0.3)),
            ),
            child: _isLoadingForwardPreview
                ? const Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
                      SizedBox(width: 10),
                      Text('Calculating authorized recipients...', style: TextStyle(fontSize: 12)),
                    ],
                  )
                : Row(
                    children: [
                      const Icon(Icons.mark_email_read_rounded, size: 20, color: Colors.green),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          _forwardRecipientsPreview != null
                              ? 'Will forward to ${_forwardRecipientsPreview!.facultyCount} faculty and ${_forwardRecipientsPreview!.studentCount} students (Total: ${_forwardRecipientsPreview!.totalCount}) in ${_forwardRecipientsPreview!.department}'
                              : 'Calculating authorized department recipients...',
                          style: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.bold,
                            color: colors.textPrimary,
                          ),
                        ),
                      ),
                    ],
                  ),
          ),
          const SizedBox(height: 20),

          // Forward Action Button
          ElevatedButton.icon(
            key: const ValueKey('confirm_forward_announcement_button'),
            onPressed: _isForwarding ? null : _handleForwardAnnouncement,
            icon: _isForwarding
                ? SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: colors.onPrimary))
                : const Icon(Icons.forward_to_inbox_rounded, size: 18),
            label: Text(_isForwarding ? 'Forwarding...' : 'Forward to Department'),
            style: ElevatedButton.styleFrom(
              backgroundColor: colors.primary,
              foregroundColor: colors.onPrimary,
              padding: const EdgeInsets.symmetric(vertical: 14),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
            ),
          ),
        ],
      );
    }

    if (_isLoadingForwardable) {
      return const Center(child: CircularProgressIndicator());
    }

    if (_forwardableAnnouncements.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24.0),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.mark_chat_read_outlined, size: 48, color: colors.textSecondary.withValues(alpha: 0.5)),
              const SizedBox(height: 12),
              Text(
                'No Institutional Announcements',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
              ),
              const SizedBox(height: 6),
              Text(
                'There are currently no active announcements from the Principal or Super Admin eligible for forwarding.',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 13, color: colors.textSecondary),
              ),
            ],
          ),
        ),
      );
    }

    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: _forwardableAnnouncements.length,
      itemBuilder: (context, index) {
        final item = _forwardableAnnouncements[index];
        final priorityColor = item.priority.toUpperCase() == 'URGENT'
            ? colors.error
            : (item.priority.toUpperCase() == 'IMPORTANT' ? Colors.orange : colors.primary);

        return Container(
          margin: const EdgeInsets.only(bottom: 12),
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceMuted : const Color(0xFFFAF7F2),
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: colors.border),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Header
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                    decoration: BoxDecoration(
                      color: priorityColor.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      item.priority.toUpperCase(),
                      style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: priorityColor),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      'From: ${item.creatorName} (${item.creatorRole})',
                      style: TextStyle(fontSize: 11, color: colors.textSecondary),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  const SizedBox(width: 8),
                  if (item.createdAt != null)
                    Text(
                      TimezoneUtils.formatRelativeTime(item.createdAt!),
                      style: TextStyle(fontSize: 11, color: colors.textSecondary),
                    ),
                ],
              ),
              const SizedBox(height: 8),

              // Title
              Text(
                item.title,
                style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: colors.textPrimary),
              ),
              const SizedBox(height: 6),

              // Content preview
              Text(
                item.content,
                maxLines: 3,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(fontSize: 13, color: colors.textSecondary),
              ),
              const SizedBox(height: 12),

              // Forward Button
              Align(
                alignment: Alignment.centerRight,
                child: ElevatedButton.icon(
                  key: ValueKey('forward_announcement_${item.id}_button'),
                  onPressed: () {
                    setState(() {
                      _selectedForwardAnnouncement = item;
                      _forwardPriority = item.priority;
                    });
                    _loadForwardPreview();
                  },
                  icon: const Icon(Icons.forward_to_inbox_rounded, size: 16),
                  label: const Text('Forward to Department'),
                  style: ElevatedButton.styleFrom(
                    visualDensity: VisualDensity.compact,
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
