import 'dart:async';
import 'package:flutter/material.dart';

/// Semantic toast types for notification actions and feedback
enum NotificationToastType {
  warning,
  success,
  info,
  error,
}

/// Shared high-contrast notification feedback toast component.
/// Ensures legible, accessible contrast across both Light (Cream & Espresso) and Dark (Obsidian) themes.
class NotificationToast {
  static const Color toastBg =
      Color(0xFF171417); // Explicit near-black background
  static const Color toastText = Color(0xFFFFFFFF); // Explicit crisp white text
  static const Color warningGold = Color(0xFFF59E0B); // Amber/gold warning icon
  static const Color successGreen = Color(0xFF10B981); // Emerald success icon
  static const Color infoBlue = Color(0xFF818CF8); // Indigo info icon
  static const Color errorRed = Color(0xFFF43F5E); // Crimson error icon

  /// Displays the authoritative pinned notification deletion warning toast
  static void showPinnedWarning(BuildContext context) {
    showWarning(
      context,
      'Pinned notifications cannot be deleted. Unpin first.',
      duration: const Duration(seconds: 2),
    );
  }

  /// Displays a warning toast with amber icon and near-black background
  static void showWarning(
    BuildContext context,
    String message, {
    Duration duration = const Duration(seconds: 3),
  }) {
    show(
      context,
      message: message,
      type: NotificationToastType.warning,
      duration: duration,
    );
  }

  /// Displays a success toast with emerald check icon and near-black background
  static void showSuccess(
    BuildContext context,
    String message, {
    Duration duration = const Duration(seconds: 2),
  }) {
    show(
      context,
      message: message,
      type: NotificationToastType.success,
      duration: duration,
    );
  }

  /// Displays an error toast with red error icon and near-black background
  static void showError(
    BuildContext context,
    String message, {
    Duration duration = const Duration(seconds: 4),
  }) {
    show(
      context,
      message: message,
      type: NotificationToastType.error,
      duration: duration,
    );
  }

  /// Displays an informational toast with indigo icon and near-black background
  static void showInfo(
    BuildContext context,
    String message, {
    Duration duration = const Duration(seconds: 2),
  }) {
    show(
      context,
      message: message,
      type: NotificationToastType.info,
      duration: duration,
    );
  }

  /// Master method for displaying floating notification snackbars with explicit high-contrast styling
  static void show(
    BuildContext context, {
    required String message,
    NotificationToastType type = NotificationToastType.info,
    Duration duration = const Duration(seconds: 2),
  }) {
    final messenger = ScaffoldMessenger.maybeOf(context);
    if (messenger == null) return;

    IconData iconData;
    Color iconColor;

    switch (type) {
      case NotificationToastType.warning:
        iconData = Icons.warning_amber_rounded;
        iconColor = warningGold;
        break;
      case NotificationToastType.success:
        iconData = Icons.check_circle_rounded;
        iconColor = successGreen;
        break;
      case NotificationToastType.error:
        iconData = Icons.error_outline_rounded;
        iconColor = errorRed;
        break;
      case NotificationToastType.info:
        iconData = Icons.info_outline_rounded;
        iconColor = infoBlue;
        break;
    }

    messenger.hideCurrentSnackBar();
    messenger.showSnackBar(
      SnackBar(
        content: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              iconData,
              color: iconColor,
              size: 20,
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                message,
                style: const TextStyle(
                  color: toastText,
                  fontSize: 13.5,
                  fontWeight: FontWeight.w600,
                  letterSpacing: -0.1,
                  height: 1.25,
                ),
              ),
            ),
          ],
        ),
        backgroundColor: toastBg,
        behavior: SnackBarBehavior.floating,
        elevation: 6,
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        margin: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(24),
          side: const BorderSide(
            color: Color(0x28FFFFFF), // 16% subtle white contour border
            width: 0.8,
          ),
        ),
        duration: duration,
      ),
    );
  }

  static OverlayEntry? _activeOverlayEntry;

  static OverlayState? _resolveOverlay(BuildContext context, OverlayState? explicit) {
    if (explicit != null && explicit.mounted) return explicit;
    if (context is StatefulElement && context.state is NavigatorState) {
      final navOverlay = (context.state as NavigatorState).overlay;
      if (navOverlay != null && navOverlay.mounted) return navOverlay;
    }
    try {
      final nav = Navigator.maybeOf(context, rootNavigator: true);
      if (nav?.overlay != null && nav!.overlay!.mounted) return nav.overlay;
    } catch (_) {}
    try {
      final direct = Overlay.maybeOf(context, rootOverlay: true);
      if (direct != null && direct.mounted) return direct;
    } catch (_) {}
    return null;
  }

  /// Displays an in-app popup for incoming alerts/messages across Android, iOS, and Web.
  /// Prefers a top-floating Overlay heads-up banner (visible above dialogs/sheets and even
  /// when system tray notifications are silenced by DND), with ScaffoldMessenger fallback.
  static void showInAppMessagePopup(
    BuildContext context, {
    required String senderName,
    required String title,
    required String message,
    required VoidCallback onOpen,
    Duration duration = const Duration(seconds: 6),
    OverlayState? overlay,
  }) {
    final OverlayState? resolvedOverlay = _resolveOverlay(context, overlay);

    if (resolvedOverlay != null && resolvedOverlay.mounted) {
      try {
        _activeOverlayEntry?.remove();
      } catch (_) {}
      _activeOverlayEntry = null;

      late OverlayEntry entry;
      entry = OverlayEntry(
        builder: (overlayContext) => _FloatingHeadsUpBanner(
          senderName: senderName,
          title: title,
          message: message,
          duration: duration,
          onOpen: () {
            if (_activeOverlayEntry == entry) {
              _activeOverlayEntry = null;
            }
            if (entry.mounted) entry.remove();
            onOpen();
          },
          onDismissed: () {
            if (_activeOverlayEntry == entry) {
              _activeOverlayEntry = null;
            }
            if (entry.mounted) entry.remove();
          },
        ),
      );
      _activeOverlayEntry = entry;
      resolvedOverlay.insert(entry);
      return;
    }

    final messenger = ScaffoldMessenger.maybeOf(context);
    if (messenger == null) return;

    messenger.hideCurrentSnackBar();
    messenger.showSnackBar(
      SnackBar(
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(Icons.notifications_active_rounded, color: infoBlue, size: 18),
                const SizedBox(width: 8),
                Text(
                  senderName,
                  style: const TextStyle(
                    color: infoBlue,
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const Spacer(),
                const Text(
                  'Just now',
                  style: TextStyle(color: Color(0x99FFFFFF), fontSize: 10),
                ),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              title,
              style: const TextStyle(
                color: Colors.white,
                fontWeight: FontWeight.w700,
                fontSize: 13,
              ),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
            const SizedBox(height: 2),
            Text(
              message,
              style: const TextStyle(
                color: Color(0xD9FFFFFF),
                fontSize: 12,
              ),
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
            ),
          ],
        ),
        action: SnackBarAction(
          label: 'OPEN',
          textColor: warningGold,
          onPressed: onOpen,
        ),
        backgroundColor: const Color(0xFF0F172A),
        behavior: SnackBarBehavior.floating,
        elevation: 8,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(12),
          side: const BorderSide(color: Color(0xFF334155), width: 1),
        ),
        duration: duration,
      ),
    );
  }
}

class _FloatingHeadsUpBanner extends StatefulWidget {
  final String senderName;
  final String title;
  final String message;
  final Duration duration;
  final VoidCallback onOpen;
  final VoidCallback onDismissed;

  const _FloatingHeadsUpBanner({
    required this.senderName,
    required this.title,
    required this.message,
    required this.duration,
    required this.onOpen,
    required this.onDismissed,
  });

  @override
  State<_FloatingHeadsUpBanner> createState() => _FloatingHeadsUpBannerState();
}

class _FloatingHeadsUpBannerState extends State<_FloatingHeadsUpBanner> {
  Timer? _autoDismissTimer;
  bool _closed = false;

  @override
  void initState() {
    super.initState();
    _autoDismissTimer = Timer(widget.duration, _dismiss);
  }

  void _dismiss() {
    if (_closed) return;
    _closed = true;
    _autoDismissTimer?.cancel();
    widget.onDismissed();
  }

  @override
  void dispose() {
    _autoDismissTimer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Positioned(
      top: 0,
      left: 0,
      right: 0,
      child: SafeArea(
        bottom: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(12, 8, 12, 0),
          child: Dismissible(
            key: ValueKey('${widget.title}-${widget.message}-${identityHashCode(widget)}'),
            direction: DismissDirection.up,
            onDismissed: (_) => _dismiss(),
            child: Material(
              color: Colors.transparent,
              child: InkWell(
                onTap: () {
                  if (_closed) return;
                  _closed = true;
                  _autoDismissTimer?.cancel();
                  widget.onOpen();
                },
                borderRadius: BorderRadius.circular(16),
                child: Container(
                  padding: const EdgeInsets.fromLTRB(14, 12, 10, 12),
                  decoration: BoxDecoration(
                    color: const Color(0xFF0F172A),
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: const Color(0xFF334155), width: 1.1),
                    boxShadow: const [
                      BoxShadow(
                        color: Color(0x66000000),
                        blurRadius: 16,
                        offset: Offset(0, 6),
                      ),
                    ],
                  ),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        margin: const EdgeInsets.only(top: 2),
                        padding: const EdgeInsets.all(7),
                        decoration: BoxDecoration(
                          color: const Color(0x26818CF8),
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: const Icon(
                          Icons.notifications_active_rounded,
                          color: NotificationToast.infoBlue,
                          size: 18,
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Flexible(
                                  child: Text(
                                    widget.senderName,
                                    style: const TextStyle(
                                      color: NotificationToast.infoBlue,
                                      fontSize: 11.5,
                                      fontWeight: FontWeight.w700,
                                    ),
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                ),
                                const SizedBox(width: 6),
                                const Text(
                                  '• Just now',
                                  style: TextStyle(
                                    color: Color(0x99FFFFFF),
                                    fontSize: 10.5,
                                  ),
                                ),
                              ],
                            ),
                            if (widget.title.trim().isNotEmpty) ...[
                              const SizedBox(height: 3),
                              Text(
                                widget.title,
                                style: const TextStyle(
                                  color: Colors.white,
                                  fontWeight: FontWeight.w700,
                                  fontSize: 13.5,
                                ),
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                              ),
                            ],
                            const SizedBox(height: 2),
                            Text(
                              widget.message,
                              style: const TextStyle(
                                color: Color(0xD9FFFFFF),
                                fontSize: 12.5,
                                height: 1.25,
                              ),
                              maxLines: 3,
                              overflow: TextOverflow.ellipsis,
                            ),
                          ],
                        ),
                      ),
                      TextButton(
                        onPressed: () {
                          if (_closed) return;
                          _closed = true;
                          _autoDismissTimer?.cancel();
                          widget.onOpen();
                        },
                        style: TextButton.styleFrom(
                          foregroundColor: NotificationToast.warningGold,
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                          minimumSize: Size.zero,
                          tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                        ),
                        child: const Text(
                          'OPEN',
                          style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12),
                        ),
                      ),
                      IconButton(
                        onPressed: _dismiss,
                        icon: const Icon(Icons.close_rounded, color: Color(0x99FFFFFF), size: 17),
                        padding: const EdgeInsets.all(2),
                        constraints: const BoxConstraints(),
                        tooltip: 'Dismiss',
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
