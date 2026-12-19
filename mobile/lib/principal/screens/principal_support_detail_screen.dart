import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/theme/app_tokens.dart';
import '../../core/theme/theme_service.dart';
import '../../models/hod_models.dart';
import '../../services/principal_service.dart';
import '../../utils/timezone_utils.dart';

class PrincipalSupportDetailScreen extends StatefulWidget {
  final int ticketId;

  const PrincipalSupportDetailScreen({Key? key, required this.ticketId}) : super(key: key);

  @override
  State<PrincipalSupportDetailScreen> createState() => _PrincipalSupportDetailScreenState();
}

class _PrincipalSupportDetailScreenState extends State<PrincipalSupportDetailScreen> {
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
    final success = await Provider.of<PrincipalService>(context, listen: false).replyTicket(
      ticket.id,
      text,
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

  Future<void> _closeTicket(SupportTicketDetailModel ticket) async {
    final colors = context.colors;
    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: colors.surfaceElevated,
        title: Text('Close Support Ticket', style: TextStyle(color: colors.textPrimary)),
        content: Text('Are you sure you want to mark ticket ${ticket.ticketNumber} as closed?', style: TextStyle(color: colors.textSecondary)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text('Cancel', style: TextStyle(color: colors.textSecondary))),
          ElevatedButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: ElevatedButton.styleFrom(
              backgroundColor: colors.error,
              foregroundColor: Colors.white,
            ),
            child: const Text('Close Ticket'),
          ),
        ],
      ),
    );

    if (confirm == true && mounted) {
      final success = await Provider.of<PrincipalService>(context, listen: false).closeTicket(ticket.id);
      if (success && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Ticket marked as closed.')),
        );
        setState(() {});
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final isDark = colors.isDark;
    final principalService = Provider.of<PrincipalService>(context, listen: false);

    return Scaffold(
      backgroundColor: colors.background,
      appBar: AppBar(
        title: const Text('Principal Support Thread'),
        centerTitle: false,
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
        future: principalService.fetchTicketDetail(widget.ticketId),
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }

          final ticket = snapshot.data;
          if (ticket == null) {
            return Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(Icons.error_outline, size: 48, color: colors.error),
                  const SizedBox(height: 12),
                  Text('Ticket not found or inaccessible.', style: TextStyle(color: colors.textPrimary)),
                  const SizedBox(height: 12),
                  ElevatedButton(onPressed: () => Navigator.pop(context), child: const Text('Go Back')),
                ],
              ),
            );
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
                        const SizedBox(width: 8),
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
                              color: _getStatusColor(ticket.status, colors),
                              fontWeight: FontWeight.bold,
                              fontSize: 12,
                            ),
                          ),
                        ),
                        const Spacer(),
                        if (!isClosed)
                          OutlinedButton.icon(
                            onPressed: () => _closeTicket(ticket),
                            icon: const Icon(Icons.check_circle_outline, size: 16),
                            label: const Text('Close', style: TextStyle(fontSize: 12)),
                            style: OutlinedButton.styleFrom(
                              visualDensity: VisualDensity.compact,
                              foregroundColor: colors.error,
                              side: BorderSide(color: colors.error),
                            ),
                          ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    Text(
                      ticket.title,
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.bold,
                        color: colors.textPrimary,
                      ),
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

              // Conversation Messages
              Expanded(
                child: ticket.messages.isEmpty
                    ? Center(
                        child: Text('No messages yet.', style: TextStyle(color: colors.textSecondary)),
                      )
                    : ListView.builder(
                        controller: _scrollController,
                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
                        itemCount: ticket.messages.length,
                        itemBuilder: (context, index) {
                          final msg = ticket.messages[index];
                          final isFromAdmin = msg.senderRole.toUpperCase() == 'ADMIN';

                          // Bubble Colors & Styling
                          final bubbleBg = isFromAdmin
                              ? (isDark ? colors.surfaceElevated : colors.surface)
                              : (isDark ? colors.accent.withValues(alpha: 0.22) : const Color(0xFFEBE0D3));
                          final bubbleBorder = isFromAdmin
                              ? colors.border
                              : (isDark ? colors.accent.withValues(alpha: 0.40) : const Color(0xFFD4C2B0));
                          final senderColor = isFromAdmin
                              ? (isDark ? const Color(0xFF38BDF8) : const Color(0xFF0284C7))
                              : (isDark ? colors.accent : colors.accentStrong);
                          final senderIcon = isFromAdmin ? Icons.shield_outlined : Icons.school_outlined;
                          final senderLabel = isFromAdmin ? 'Super Admin' : 'Principal (You)';

                          return Align(
                            alignment: isFromAdmin ? Alignment.centerLeft : Alignment.centerRight,
                            child: Container(
                              margin: const EdgeInsets.only(bottom: 12),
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
                                  bottomLeft: isFromAdmin ? Radius.zero : const Radius.circular(14),
                                  bottomRight: isFromAdmin ? const Radius.circular(14) : Radius.zero,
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
                                      Icon(
                                        senderIcon,
                                        size: 13,
                                        color: senderColor,
                                      ),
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
                                      Text(
                                        _formatMessageTime(msg.createdAt),
                                        style: TextStyle(
                                          fontSize: 10,
                                          color: colors.textSecondary,
                                        ),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 6),
                                  Text(
                                    msg.message,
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

              // Reply Input Bar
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
                            hintText: isClosed
                                ? 'Ticket is closed. Reply to reopen...'
                                : 'Type your reply to Super Admin...',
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
                          onPressed: _isSending ? null : () => _sendReply(ticket),
                          tooltip: 'Send reply',
                        ),
                      ),
                    ],
                  ),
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
        return const Color(0xFFE65100);
      case 'OPEN':
      case 'IN_PROGRESS':
        return const Color(0xFF0284C7);
      case 'WAITING_FOR_PRINCIPAL':
      case 'WAITING_FOR_HOD':
        return const Color(0xFF7C3AED);
      case 'RESOLVED':
        return colors.success;
      case 'CLOSED':
      default:
        return colors.textMuted;
    }
  }

  String _formatMessageTime(String? raw) {
    if (raw == null || raw.isEmpty) return '';
    try {
      final ist = TimezoneUtils.toIst(TimezoneUtils.parseUtc(raw));
      final hour = ist.hour.toString().padLeft(2, '0');
      final minute = ist.minute.toString().padLeft(2, '0');
      return '$hour:$minute';
    } catch (_) {
      if (raw.length >= 16) return raw.substring(11, 16);
      return raw;
    }
  }
}
