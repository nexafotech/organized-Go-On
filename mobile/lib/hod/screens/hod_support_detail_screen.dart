import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/theme/app_tokens.dart';
import '../../core/theme/theme_service.dart';
import '../../models/hod_models.dart';
import '../../services/hod_service.dart';
import '../../utils/timezone_utils.dart';

class HodSupportDetailScreen extends StatefulWidget {
  final int ticketId;

  const HodSupportDetailScreen({Key? key, required this.ticketId}) : super(key: key);

  @override
  State<HodSupportDetailScreen> createState() => _HodSupportDetailScreenState();
}

class _HodSupportDetailScreenState extends State<HodSupportDetailScreen> {
  final TextEditingController _replyController = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  bool _isSending = false;

  @override
  void dispose() {
    _replyController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  Future<void> _sendReply(SupportTicketDetailModel ticket) async {
    final text = _replyController.text.trim();
    if (text.isEmpty || _isSending) return;

    setState(() => _isSending = true);
    final success = await Provider.of<HodService>(context, listen: false).replySupportTicket(
      ticketId: ticket.id,
      message: text,
    );

    if (mounted) {
      setState(() => _isSending = false);
      if (success) {
        _replyController.clear();
        setState(() {}); // refresh FutureBuilder
        Future.delayed(const Duration(milliseconds: 300), () {
          if (_scrollController.hasClients) {
            _scrollController.animateTo(
              _scrollController.position.maxScrollExtent,
              duration: const Duration(milliseconds: 300),
              curve: Curves.easeOut,
            );
          }
        });
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Failed to send reply. Please try again.')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final isDark = colors.isDark;
    final hodService = Provider.of<HodService>(context, listen: false);

    return Scaffold(
      backgroundColor: colors.background,
      appBar: AppBar(
        title: const Text('Support Conversation'),
        backgroundColor: isDark ? colors.surfaceElevated : colors.surfaceMuted,
        foregroundColor: colors.textPrimary,
        elevation: 0,
        actions: [
          IconButton(
            icon: Icon(isDark ? Icons.light_mode_outlined : Icons.dark_mode_outlined),
            tooltip: isDark ? 'Switch to Light Theme' : 'Switch to Dark Theme',
            onPressed: () {
              Provider.of<ThemeService>(context, listen: false).toggleTheme();
            },
          ),
          const SizedBox(width: 8),
        ],
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(1.0),
          child: Container(
            color: colors.border,
            height: 1.0,
          ),
        ),
      ),
      body: FutureBuilder<SupportTicketDetailModel?>(
        future: hodService.fetchTicketDetail(widget.ticketId),
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          final ticket = snapshot.data;
          if (ticket == null) {
            return const Center(child: Text('Support ticket not found or unreachable.'));
          }

          final isClosed = ticket.status.toUpperCase() == 'CLOSED' || ticket.status.toUpperCase() == 'RESOLVED';

          return Column(
            children: [
              // Ticket Header Card
              Container(
                width: double.infinity,
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
                decoration: BoxDecoration(
                  color: isDark ? colors.surfaceElevated : colors.surface,
                  border: Border(bottom: BorderSide(color: colors.border)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                          decoration: BoxDecoration(
                            color: (isDark ? colors.accent : colors.accentStrong).withValues(alpha: 0.14),
                            borderRadius: BorderRadius.circular(6),
                            border: Border.all(
                              color: (isDark ? colors.accent : colors.accentStrong).withValues(alpha: 0.35),
                              width: 1,
                            ),
                          ),
                          child: Text(
                            ticket.ticketNumber,
                            style: TextStyle(
                              color: isDark ? colors.accent : colors.accentStrong,
                              fontWeight: FontWeight.bold,
                              fontSize: 13,
                            ),
                          ),
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                          decoration: BoxDecoration(
                            color: _getStatusColor(ticket.status, colors).withValues(alpha: isDark ? 0.22 : 0.12),
                            borderRadius: BorderRadius.circular(6),
                            border: Border.all(
                              color: _getStatusColor(ticket.status, colors).withValues(alpha: 0.40),
                              width: 1,
                            ),
                          ),
                          child: Text(
                            ticket.status,
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.bold,
                              color: _getStatusColor(ticket.status, colors),
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    Text(
                      ticket.title,
                      style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
                    ),
                    const SizedBox(height: 6),
                    Wrap(
                      spacing: 8,
                      runSpacing: 4,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      children: [
                        Text('Category: ', style: TextStyle(fontSize: 12, color: colors.textSecondary)),
                        Text(ticket.category, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textPrimary)),
                        Text('•', style: TextStyle(fontSize: 12, color: colors.textSecondary)),
                        Text('Priority: ', style: TextStyle(fontSize: 12, color: colors.textSecondary)),
                        Text(
                          ticket.priority,
                          style: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w600,
                            color: ticket.priority.toUpperCase() == 'URGENT'
                                ? colors.error
                                : (ticket.priority.toUpperCase() == 'HIGH' ? colors.warning : colors.textPrimary),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),

              // Conversation Chat Stream
              Expanded(
                child: ticket.messages.isEmpty
                    ? Center(child: Text('No messages yet.', style: TextStyle(color: colors.textSecondary)))
                    : ListView.separated(
                        controller: _scrollController,
                        padding: const EdgeInsets.all(AppSpacing.md),
                        itemCount: ticket.messages.length,
                        separatorBuilder: (_, __) => const SizedBox(height: 12),
                        itemBuilder: (context, i) {
                          final m = ticket.messages[i];
                          final isHod = m.senderRole.toUpperCase() == 'HOD';

                          // Bubble Colors & Styling
                          final bubbleBg = isHod
                              ? (isDark ? colors.accent.withValues(alpha: 0.22) : const Color(0xFFEBE0D3))
                              : (isDark ? colors.surfaceElevated : colors.surface);
                          final bubbleBorder = isHod
                              ? (isDark ? colors.accent.withValues(alpha: 0.40) : const Color(0xFFD4C2B0))
                              : colors.border;
                          final senderColor = isHod
                              ? (isDark ? colors.accent : colors.accentStrong)
                              : (isDark ? const Color(0xFF38BDF8) : const Color(0xFF0284C7));
                          final senderIcon = isHod ? Icons.badge_outlined : Icons.shield_outlined;
                          final senderLabel = isHod ? 'You (HOD)' : 'Super Admin';

                          return Align(
                            alignment: isHod ? Alignment.centerRight : Alignment.centerLeft,
                            child: Container(
                              constraints: BoxConstraints(
                                maxWidth: MediaQuery.of(context).size.width > 700
                                    ? 580
                                    : MediaQuery.of(context).size.width * 0.85,
                              ),
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                              decoration: BoxDecoration(
                                color: bubbleBg,
                                borderRadius: BorderRadius.only(
                                  topLeft: const Radius.circular(14),
                                  topRight: const Radius.circular(14),
                                  bottomLeft: Radius.circular(isHod ? 14 : 0),
                                  bottomRight: Radius.circular(isHod ? 0 : 14),
                                ),
                                border: Border.all(color: bubbleBorder, width: 1.0),
                                boxShadow: [
                                  BoxShadow(
                                    color: colors.scrim.withValues(alpha: isDark ? 0.20 : 0.05),
                                    blurRadius: 4,
                                    offset: const Offset(0, 2),
                                  ),
                                ],
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  Row(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      Icon(senderIcon, size: 13, color: senderColor),
                                      const SizedBox(width: 4),
                                      Text(
                                        senderLabel,
                                        style: TextStyle(
                                          fontSize: 11,
                                          fontWeight: FontWeight.bold,
                                          color: senderColor,
                                        ),
                                      ),
                                      const SizedBox(width: 8),
                                      if (m.createdAt != null)
                                        Text(
                                          _formatTime(m.createdAt!),
                                          style: TextStyle(
                                            fontSize: 10,
                                            color: colors.textSecondary,
                                          ),
                                        ),
                                    ],
                                  ),
                                  const SizedBox(height: 6),
                                  Text(
                                    m.message,
                                    style: TextStyle(
                                      fontSize: 14,
                                      height: 1.35,
                                      color: colors.textPrimary,
                                    ),
                                    softWrap: true,
                                  ),
                                ],
                              ),
                            ),
                          );
                        },
                      ),
              ),

              // Reply Input Field
              if (!isClosed)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                  decoration: BoxDecoration(
                    color: isDark ? colors.surfaceElevated : colors.surfaceMuted,
                    border: Border(top: BorderSide(color: colors.border)),
                  ),
                  child: SafeArea(
                    top: false,
                    child: Row(
                      children: [
                        Expanded(
                          child: TextField(
                            controller: _replyController,
                            maxLines: 4,
                            minLines: 1,
                            keyboardType: TextInputType.multiline,
                            style: TextStyle(color: colors.textPrimary, fontSize: 14),
                            decoration: InputDecoration(
                              hintText: 'Type your message to Super Admin...',
                              hintStyle: TextStyle(color: colors.textSecondary, fontSize: 13),
                              filled: true,
                              fillColor: isDark ? colors.surfaceMuted : colors.surface,
                              border: OutlineInputBorder(
                                borderRadius: BorderRadius.circular(24),
                                borderSide: BorderSide(color: colors.border),
                              ),
                              enabledBorder: OutlineInputBorder(
                                borderRadius: BorderRadius.circular(24),
                                borderSide: BorderSide(color: colors.border),
                              ),
                              focusedBorder: OutlineInputBorder(
                                borderRadius: BorderRadius.circular(24),
                                borderSide: BorderSide(color: isDark ? colors.accent : colors.accentStrong, width: 1.5),
                              ),
                              contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Container(
                          decoration: BoxDecoration(
                            color: isDark ? colors.accent.withValues(alpha: 0.20) : colors.primary.withValues(alpha: 0.10),
                            shape: BoxShape.circle,
                          ),
                          child: IconButton(
                            onPressed: _isSending ? null : () => _sendReply(ticket),
                            icon: _isSending
                                ? SizedBox(
                                    width: 20,
                                    height: 20,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                      color: isDark ? colors.accent : colors.accentStrong,
                                    ),
                                  )
                                : Icon(
                                    Icons.send_rounded,
                                    color: isDark ? colors.accent : colors.accentStrong,
                                    size: 20,
                                  ),
                            tooltip: 'Send message',
                          ),
                        ),
                      ],
                    ),
                  ),
                )
              else
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: isDark ? colors.surfaceElevated : colors.surfaceMuted,
                    border: Border(top: BorderSide(color: colors.border)),
                  ),
                  child: Text(
                    'This ticket has been closed. To request further assistance, please raise a new ticket.',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 12, color: colors.textSecondary),
                  ),
                ),
            ],
          );
        },
      ),
    );
  }

  Color _getStatusColor(String status, AppColors colors) {
    switch (status.toUpperCase()) {
      case 'NEW':
        return colors.warning;
      case 'OPEN':
      case 'IN_PROGRESS':
        return colors.info;
      case 'WAITING_FOR_HOD':
        return colors.accent;
      case 'RESOLVED':
        return colors.success;
      case 'CLOSED':
      default:
        return colors.textMuted;
    }
  }

  String _formatTime(String isoTime) {
    try {
      final ist = TimezoneUtils.toIst(TimezoneUtils.parseUtc(isoTime));
      return '${ist.hour.toString().padLeft(2, '0')}:${ist.minute.toString().padLeft(2, '0')}';
    } catch (_) {
      if (isoTime.length >= 16) return isoTime.substring(11, 16);
      return '';
    }
  }
}
