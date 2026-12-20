import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_tokens.dart';
import '../../services/hod_service.dart';
import '../../services/notification_service.dart';
import '../../utils/timezone_utils.dart';
import '../../widgets/common/notification_toast.dart';
import 'hod_support_detail_screen.dart';
import 'hod_messages_sheet.dart';
import '../../widgets/holiday/holiday_management_sheet.dart';

class HodNotificationsSheet extends StatefulWidget {
  const HodNotificationsSheet({Key? key}) : super(key: key);

  static Future<void> show(BuildContext context) {
    return showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => const HodNotificationsSheet(),
    );
  }

  @override
  State<HodNotificationsSheet> createState() => _HodNotificationsSheetState();
}

class _HodNotificationsSheetState extends State<HodNotificationsSheet> {
  bool _isLoading = true;
  String? _error;
  List<Map<String, dynamic>> _notifications = [];
  bool _unreadOnly = false;
  bool _isMarkingAll = false;
  final Set<int> _deletingIds = {};

  @override
  void initState() {
    super.initState();
    _loadNotifications();
  }

  Future<void> _loadNotifications() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    final hodService = Provider.of<HodService>(context, listen: false);
    final notifService = Provider.of<NotificationService>(context, listen: false);

    try {
      final items = await hodService.fetchNotifications(unreadOnly: false);
      try {
        notifService.applyAuthoritativeCounts(
          unreadCount: hodService.unreadNotifications,
          totalCount: hodService.totalNotifications,
        );
      } catch (_) {}
      if (mounted) {
        setState(() {
          _notifications = items;
          _isLoading = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = 'Failed to load notifications. Please try again.';
          _isLoading = false;
        });
      }
    }
  }

  Future<void> _markItemRead(int notifId) async {
    final hodService = Provider.of<HodService>(context, listen: false);
    final notifService = Provider.of<NotificationService>(context, listen: false);

    // Optimistically update local item
    setState(() {
      final index = _notifications.indexWhere((n) => n['id'] == notifId);
      if (index != -1) {
        _notifications[index]['is_read'] = true;
      }
    });

    await hodService.markNotificationRead(notifId);
    try {
      notifService.applyAuthoritativeCounts(
        unreadCount: hodService.unreadNotifications,
        totalCount: hodService.totalNotifications,
        broadcastEvent: 'read',
      );
    } catch (_) {}
  }

  Future<void> _markAllRead() async {
    if (_isMarkingAll) return;
    setState(() => _isMarkingAll = true);

    final hodService = Provider.of<HodService>(context, listen: false);
    final notifService = Provider.of<NotificationService>(context, listen: false);

    // Optimistically mark all read locally
    setState(() {
      for (final n in _notifications) {
        n['is_read'] = true;
      }
    });

    await hodService.markAllNotificationsRead();
    try {
      notifService.applyAuthoritativeCounts(
        unreadCount: hodService.unreadNotifications,
        totalCount: hodService.totalNotifications,
        broadcastEvent: 'read_all',
      );
    } catch (_) {}

    if (mounted) {
      setState(() => _isMarkingAll = false);
    }
  }

  Future<void> _confirmAndDelete(Map<String, dynamic> item) async {
    final notifId = item['id'] as int;
    if (_deletingIds.contains(notifId)) return;

    if (item['is_pinned'] == true) {
      if (mounted) {
        NotificationToast.showPinnedWarning(context);
      }
      return;
    }

    final colors = context.colors;
    final title = (item['title'] ?? 'this notification').toString();

    final confirmed = await showDialog<bool>(
      context: context,
      barrierDismissible: true,
      builder: (ctx) {
        return AlertDialog(
          backgroundColor: colors.surface,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: BorderSide(color: colors.glassBorder),
          ),
          title: Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: colors.error.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Icon(
                  Icons.delete_outline_rounded,
                  color: colors.error,
                  size: 22,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  'Delete Notification?',
                  style: TextStyle(
                    color: colors.textPrimary,
                    fontSize: 17,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ],
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Are you sure you want to delete this notification?',
                style: TextStyle(
                  color: colors.textPrimary,
                  fontSize: 13.5,
                  height: 1.4,
                ),
              ),
              const SizedBox(height: 10),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: colors.surfaceElevated,
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: colors.border),
                ),
                child: Text(
                  title,
                  style: TextStyle(
                    color: colors.textPrimary,
                    fontSize: 12.5,
                    fontWeight: FontWeight.w600,
                  ),
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              const SizedBox(height: 10),
              Text(
                'It will be permanently removed from your notification list.',
                style: TextStyle(
                  color: colors.textSecondary,
                  fontSize: 12,
                ),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(false),
              child: Text(
                'Cancel',
                style: TextStyle(color: colors.textSecondary),
              ),
            ),
            ElevatedButton.icon(
              onPressed: () => Navigator.of(ctx).pop(true),
              icon: const Icon(Icons.delete_outline_rounded, size: 16),
              label: const Text('Delete'),
              style: ElevatedButton.styleFrom(
                backgroundColor: colors.error,
                foregroundColor: colors.onError,
                elevation: 0,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(10),
                ),
              ),
            ),
          ],
        );
      },
    );

    if (confirmed != true || !mounted) return;

    setState(() {
      _deletingIds.add(notifId);
    });

    final hodService = Provider.of<HodService>(context, listen: false);
    final notifService = Provider.of<NotificationService>(context, listen: false);
    final wasUnread = item['is_read'] != true;

    final success = await hodService.deleteNotification(
      notifId,
      wasUnread: wasUnread,
    );

    if (!mounted) return;

    setState(() {
      _deletingIds.remove(notifId);
      if (success) {
        _notifications.removeWhere((n) => n['id'] == notifId);
      }
    });

    if (success) {
      try {
        notifService.applyAuthoritativeCounts(
          unreadCount: hodService.unreadNotifications,
          totalCount: hodService.totalNotifications,
          broadcastEvent: 'delete',
        );
      } catch (_) {}
      if (mounted) {
        NotificationToast.showSuccess(context, 'Notification deleted');
      }
    } else {
      NotificationToast.showError(
        context,
        'Failed to delete notification. Please try again.',
      );
    }
  }

  void _handleNotificationAction(Map<String, dynamic> item) {
    _markItemRead(item['id'] as int);

    // Parse data_payload if present
    Map<String, dynamic> data = {};
    if (item['data_payload'] != null) {
      try {
        if (item['data_payload'] is Map) {
          data = Map<String, dynamic>.from(item['data_payload'] as Map);
        } else if (item['data_payload'] is String) {
          data = jsonDecode(item['data_payload'] as String);
        }
      } catch (_) {}
    }

    final route = data['route']?.toString().toLowerCase() ?? '';
    final type = data['type']?.toString().toLowerCase() ?? '';
    final channel = (item['channel_id'] ?? '').toString().toUpperCase();
    final ticketId = int.tryParse(data['ticket_id']?.toString() ?? '');

    Navigator.of(context).pop(); // Close notifications sheet

    if (ticketId != null || route.contains('support') || type.contains('support')) {
      if (ticketId != null) {
        Navigator.of(context).push(
          MaterialPageRoute(
            builder: (_) => HodSupportDetailScreen(ticketId: ticketId),
          ),
        );
      }
    } else if (channel.contains('HOLIDAY') || route.contains('holiday') || type.contains('holiday')) {
      HolidayManagementSheet.show(context);
    } else if (channel.contains('ADMIN') || route.contains('announcement') || type.contains('announcement') || route.contains('message')) {
      HodDepartmentMessagesSheet.show(context);
    }
  }

  String _formatRelativeTime(String? raw) {
    if (raw == null || raw.isEmpty) return '';
    try {
      final dt = TimezoneUtils.parseUtc(raw);
      final diff = DateTime.now().toUtc().difference(dt);
      if (diff.inSeconds < 60) return 'Just now';
      if (diff.inMinutes < 60) return '${diff.inMinutes}m ago';
      if (diff.inHours < 24) return '${diff.inHours}h ago';
      if (diff.inDays < 7) return '${diff.inDays}d ago';
      final ist = TimezoneUtils.toIst(dt);
      final hour = ist.hour.toString().padLeft(2, '0');
      final minute = ist.minute.toString().padLeft(2, '0');
      return '${ist.day}/${ist.month} $hour:$minute';
    } catch (_) {
      return raw.length >= 16 ? raw.substring(0, 16) : raw;
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final isDark = colors.isDark;
    final hodService = Provider.of<HodService>(context);
    final notifService = Provider.of<NotificationService>(context);

    final localUnreadCount =
        _notifications.where((n) => n['is_read'] == false).length;
    final int? authUnread = NotificationService.readAuthoritativeUnread(notifService);
    final int unreadCount = _isLoading
        ? (authUnread ??
            (hodService.unreadNotifications > 0
                ? hodService.unreadNotifications
                : notifService.unreadCount))
        : (hodService.unreadNotifications > 0 || _notifications.isEmpty
            ? hodService.unreadNotifications
            : localUnreadCount);
    final int? hodTotal = HodService.readTotalNotifications(hodService);
    final int? notifTotal = NotificationService.readAuthoritativeTotal(notifService);
    final int resolvedTotal = (hodTotal != null && hodTotal >= _notifications.length)
        ? hodTotal
        : ((notifTotal != null && notifTotal >= _notifications.length)
            ? notifTotal
            : _notifications.length);
    final String allTabLabel = _isLoading && _notifications.isEmpty && resolvedTotal == 0 && unreadCount > 0
        ? 'All'
        : 'All ($resolvedTotal)';

    final displayedList = _unreadOnly
        ? _notifications.where((n) => n['is_read'] == false).toList()
        : _notifications;

    final screenWidth = MediaQuery.of(context).size.width;
    final isDesktop = screenWidth > 700;

    return Center(
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth: isDesktop ? 620 : double.infinity,
          maxHeight: MediaQuery.of(context).size.height * 0.88,
        ),
        child: Container(
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceElevated : colors.surface,
            borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
            boxShadow: [
              BoxShadow(
                color: colors.scrim.withValues(alpha: isDark ? 0.35 : 0.12),
                blurRadius: 16,
                offset: const Offset(0, -4),
              ),
            ],
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              // Drag Indicator handle
              Center(
                child: Container(
                  margin: const EdgeInsets.only(top: 10, bottom: 4),
                  width: 40,
                  height: 4,
                  decoration: BoxDecoration(
                    color: colors.textSecondary.withValues(alpha: 0.25),
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),

              // Header Bar
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(7),
                      decoration: BoxDecoration(
                        color: (unreadCount > 0 ? colors.accent : colors.primary).withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: Icon(
                        unreadCount > 0 ? Icons.notifications_active_rounded : Icons.notifications_outlined,
                        size: 20,
                        color: unreadCount > 0 ? colors.accent : colors.textPrimary,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Wrap(
                            crossAxisAlignment: WrapCrossAlignment.center,
                            spacing: 8,
                            runSpacing: 4,
                            children: [
                              Text(
                                'Notifications',
                                style: TextStyle(
                                  fontSize: 17,
                                  fontWeight: FontWeight.bold,
                                  color: colors.textPrimary,
                                ),
                              ),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                decoration: BoxDecoration(
                                  color: unreadCount > 0
                                      ? colors.error.withValues(alpha: 0.14)
                                      : colors.success.withValues(alpha: 0.14),
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: Text(
                                  unreadCount > 0 ? '$unreadCount Unread' : 'All Caught Up',
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontWeight: FontWeight.bold,
                                    color: unreadCount > 0 ? colors.error : colors.success,
                                  ),
                                ),
                              ),
                            ],
                          ),
                          Text(
                            'Department alerts & administrative communications',
                            style: TextStyle(fontSize: 11.5, color: colors.textSecondary),
                          ),
                        ],
                      ),
                    ),
                    if (unreadCount > 0)
                      TextButton(
                        onPressed: _isMarkingAll ? null : _markAllRead,
                        style: TextButton.styleFrom(
                          visualDensity: VisualDensity.compact,
                          foregroundColor: colors.accent,
                        ),
                        child: _isMarkingAll
                            ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                            : const Text('Mark All Read', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                      ),
                    IconButton(
                      icon: const Icon(Icons.close_rounded),
                      color: colors.textSecondary,
                      visualDensity: VisualDensity.compact,
                      onPressed: () => Navigator.of(context).pop(),
                      tooltip: 'Close',
                    ),
                  ],
                ),
              ),

              // Filter Tabs (All / Unread Only)
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
                child: Row(
                  children: [
                    FilterChip(
                      selected: !_unreadOnly,
                      label: Text(allTabLabel, style: const TextStyle(fontSize: 12)),
                      onSelected: (val) {
                        if (_unreadOnly) {
                          setState(() => _unreadOnly = false);
                        }
                      },
                      selectedColor: colors.accent.withValues(alpha: 0.18),
                      checkmarkColor: colors.accent,
                      labelStyle: TextStyle(
                        color: !_unreadOnly ? colors.accentStrong : colors.textSecondary,
                        fontWeight: !_unreadOnly ? FontWeight.bold : FontWeight.normal,
                      ),
                    ),
                    const SizedBox(width: 8),
                    FilterChip(
                      selected: _unreadOnly,
                      label: Text('Unread Only ($unreadCount)', style: const TextStyle(fontSize: 12)),
                      onSelected: (val) {
                        if (!_unreadOnly) {
                          setState(() => _unreadOnly = true);
                        }
                      },
                      selectedColor: colors.error.withValues(alpha: 0.14),
                      checkmarkColor: colors.error,
                      labelStyle: TextStyle(
                        color: _unreadOnly ? colors.error : colors.textSecondary,
                        fontWeight: _unreadOnly ? FontWeight.bold : FontWeight.normal,
                      ),
                    ),
                    const Spacer(),
                    IconButton(
                      icon: const Icon(Icons.refresh_rounded, size: 18),
                      color: colors.textSecondary,
                      visualDensity: VisualDensity.compact,
                      tooltip: 'Refresh Notifications',
                      onPressed: _loadNotifications,
                    ),
                  ],
                ),
              ),
              const Divider(height: 1),

              // Notification List Body
              Expanded(
                child: _isLoading
                    ? Center(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const CircularProgressIndicator(strokeWidth: 2.5),
                            const SizedBox(height: 12),
                            Text('Loading notifications...', style: TextStyle(fontSize: 13, color: colors.textSecondary)),
                          ],
                        ),
                      )
                    : _error != null
                        ? Center(
                            child: Padding(
                              padding: const EdgeInsets.all(24),
                              child: Column(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  Icon(Icons.error_outline, size: 40, color: colors.error),
                                  const SizedBox(height: 10),
                                  Text(_error!, style: TextStyle(color: colors.textPrimary, fontSize: 13)),
                                  const SizedBox(height: 12),
                                  ElevatedButton.icon(
                                    onPressed: _loadNotifications,
                                    icon: const Icon(Icons.refresh_rounded, size: 16),
                                    label: const Text('Try Again'),
                                  ),
                                ],
                              ),
                            ),
                          )
                        : displayedList.isEmpty
                            ? Center(
                                child: Padding(
                                  padding: const EdgeInsets.all(32),
                                  child: Column(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      Icon(
                                        _unreadOnly ? Icons.mark_email_read_outlined : Icons.inbox_outlined,
                                        size: 48,
                                        color: colors.textSecondary.withValues(alpha: 0.5),
                                      ),
                                      const SizedBox(height: 12),
                                      Text(
                                        _unreadOnly ? 'No unread notifications' : 'No notifications received yet',
                                        style: TextStyle(
                                          fontSize: 15,
                                          fontWeight: FontWeight.bold,
                                          color: colors.textPrimary,
                                        ),
                                      ),
                                      const SizedBox(height: 4),
                                      Text(
                                        _unreadOnly
                                            ? 'You are all caught up with your department alerts.'
                                            : 'Administrative messages and announcements will appear here.',
                                        style: TextStyle(fontSize: 12, color: colors.textSecondary),
                                        textAlign: TextAlign.center,
                                      ),
                                    ],
                                  ),
                                ),
                              )
                            : ListView.separated(
                                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                                itemCount: displayedList.length,
                                separatorBuilder: (_, __) => const SizedBox(height: 8),
                                itemBuilder: (context, index) {
                                  final n = displayedList[index];
                                  final notifId = n['id'] as int;
                                  final isRead = n['is_read'] == true;
                                  final isPinned = n['is_pinned'] == true;
                                  final isDeleting = _deletingIds.contains(notifId);
                                  final channel = (n['channel_id'] ?? '').toString().toUpperCase();
                                  final title = n['title'] ?? 'Notice';
                                  final body = n['body'] ?? '';
                                  final createdAt = n['created_at']?.toString();

                                  // Badge styling based on channel
                                  Color badgeColor;
                                  IconData channelIcon;
                                  String badgeLabel;

                                  if (channel.contains('HOLIDAY')) {
                                    badgeColor = colors.success;
                                    channelIcon = Icons.event_available_rounded;
                                    badgeLabel = 'Holiday Alert';
                                  } else if (channel.contains('ADMIN')) {
                                    badgeColor = isDark ? colors.info : const Color(0xFF0284C7);
                                    channelIcon = Icons.shield_outlined;
                                    badgeLabel = 'Super Admin';
                                  } else if (channel.contains('PRINCIPAL')) {
                                    badgeColor = colors.accentStrong;
                                    channelIcon = Icons.school_outlined;
                                    badgeLabel = 'Principal';
                                  } else if (channel.contains('TIMETABLE') || channel.contains('NEXT_CLASS')) {
                                    badgeColor = isDark ? colors.accent : const Color(0xFF7C3AED);
                                    channelIcon = Icons.schedule_rounded;
                                    badgeLabel = 'Timetable';
                                  } else {
                                    badgeColor = colors.primary;
                                    channelIcon = Icons.campaign_outlined;
                                    badgeLabel = 'College Alert';
                                  }

                                  return InkWell(
                                    onTap: () => _handleNotificationAction(n),
                                    borderRadius: BorderRadius.circular(14),
                                    child: Container(
                                      padding: const EdgeInsets.all(12),
                                      decoration: BoxDecoration(
                                        color: isRead
                                            ? (isDark ? colors.surfaceElevated : const Color(0xFFFAF7F2))
                                            : (isDark
                                                ? colors.accent.withValues(alpha: 0.12)
                                                : const Color(0xFFFBF4ED)),
                                        borderRadius: BorderRadius.circular(14),
                                        border: Border.all(
                                          color: !isRead
                                              ? (isDark ? colors.accent.withValues(alpha: 0.45) : const Color(0xFFDCC8B6))
                                              : (isDark ? colors.border : const Color(0xFFE6DCD0)),
                                          width: !isRead ? 1.4 : 1.0,
                                        ),
                                      ),
                                      child: Column(
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        children: [
                                          // Badge & Timestamp Header
                                          Row(
                                            children: [
                                              Container(
                                                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2.5),
                                                decoration: BoxDecoration(
                                                  color: badgeColor.withValues(alpha: 0.12),
                                                  borderRadius: BorderRadius.circular(6),
                                                ),
                                                child: Row(
                                                  mainAxisSize: MainAxisSize.min,
                                                  children: [
                                                    Icon(channelIcon, size: 12, color: badgeColor),
                                                    const SizedBox(width: 4),
                                                    Text(
                                                      badgeLabel,
                                                      style: TextStyle(
                                                        fontSize: 10,
                                                        fontWeight: FontWeight.bold,
                                                        color: badgeColor,
                                                      ),
                                                    ),
                                                  ],
                                                ),
                                              ),
                                              if (!isRead) ...[
                                                const SizedBox(width: 6),
                                                Container(
                                                  padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1.5),
                                                  decoration: BoxDecoration(
                                                    color: colors.error,
                                                    borderRadius: BorderRadius.circular(4),
                                                  ),
                                                  child: Text(
                                                    'NEW',
                                                    style: TextStyle(
                                                      color: colors.onError,
                                                      fontSize: 10.0,
                                                      fontWeight: FontWeight.w900,
                                                    ),
                                                  ),
                                                ),
                                              ],
                                              const Spacer(),
                                              Text(
                                                _formatRelativeTime(createdAt),
                                                style: TextStyle(
                                                  fontSize: 10.5,
                                                  color: colors.textSecondary,
                                                ),
                                              ),
                                            ],
                                          ),
                                          const SizedBox(height: 7),

                                          // Notification Title
                                          Text(
                                            title,
                                            style: TextStyle(
                                              fontSize: 13.5,
                                              fontWeight: isRead ? FontWeight.w600 : FontWeight.bold,
                                              color: colors.textPrimary,
                                            ),
                                          ),
                                          const SizedBox(height: 3),

                                          // Message Body Preview
                                          Text(
                                            body,
                                            style: TextStyle(
                                              fontSize: 12.5,
                                              height: 1.35,
                                              color: isRead ? colors.textSecondary : colors.textPrimary,
                                            ),
                                            maxLines: 4,
                                            overflow: TextOverflow.ellipsis,
                                          ),
                                          const SizedBox(height: 8),

                                          // Action footer (Delete / Mark as read / Open detail)
                                          Row(
                                            children: [
                                              Tooltip(
                                                message: isPinned
                                                    ? 'Pinned (Cannot Delete)'
                                                    : 'Delete Notification',
                                                child: InkWell(
                                                  key: ValueKey('hod_notif_delete_$notifId'),
                                                  onTap: isDeleting
                                                      ? null
                                                      : () => _confirmAndDelete(n),
                                                  borderRadius: BorderRadius.circular(8),
                                                  child: Padding(
                                                    padding: const EdgeInsets.symmetric(
                                                      horizontal: 6,
                                                      vertical: 4,
                                                    ),
                                                    child: isDeleting
                                                        ? SizedBox(
                                                            width: 14,
                                                            height: 14,
                                                            child: CircularProgressIndicator(
                                                              strokeWidth: 1.8,
                                                              color: colors.error,
                                                            ),
                                                          )
                                                        : Row(
                                                            mainAxisSize: MainAxisSize.min,
                                                            children: [
                                                              Icon(
                                                                isPinned
                                                                    ? Icons.lock_outline_rounded
                                                                    : Icons.delete_outline_rounded,
                                                                size: 16,
                                                                color: isPinned
                                                                    ? colors.textSecondary
                                                                    : colors.error,
                                                              ),
                                                              const SizedBox(width: 4),
                                                              Text(
                                                                isPinned ? 'Pinned' : 'Delete',
                                                                style: TextStyle(
                                                                  fontSize: 11,
                                                                  fontWeight: FontWeight.w600,
                                                                  color: isPinned
                                                                      ? colors.textSecondary
                                                                      : colors.error,
                                                                ),
                                                              ),
                                                            ],
                                                          ),
                                                  ),
                                                ),
                                              ),
                                              const Spacer(),
                                              if (!isRead)
                                                TextButton.icon(
                                                  onPressed: () => _markItemRead(notifId),
                                                  icon: const Icon(Icons.check_rounded, size: 14),
                                                  label: const Text('Mark Read', style: TextStyle(fontSize: 11)),
                                                  style: TextButton.styleFrom(
                                                    visualDensity: VisualDensity.compact,
                                                    padding: const EdgeInsets.symmetric(horizontal: 8),
                                                    foregroundColor: colors.textSecondary,
                                                  ),
                                                ),
                                              const SizedBox(width: 4),
                                              InkWell(
                                                onTap: () => _handleNotificationAction(n),
                                                borderRadius: BorderRadius.circular(6),
                                                child: Padding(
                                                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 4),
                                                  child: Row(
                                                    mainAxisSize: MainAxisSize.min,
                                                    children: [
                                                      Text(
                                                        'Open Details',
                                                        style: TextStyle(
                                                          fontSize: 11,
                                                          fontWeight: FontWeight.bold,
                                                          color: colors.accent,
                                                        ),
                                                      ),
                                                      const SizedBox(width: 2),
                                                      Icon(Icons.arrow_forward_rounded, size: 12, color: colors.accent),
                                                    ],
                                                  ),
                                                ),
                                              ),
                                            ],
                                          ),
                                        ],
                                      ),
                                    ),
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
}
