import 'dart:async';
import 'package:flutter/material.dart';
import '../../core/network/server_connectivity.dart';
import '../../core/theme/app_theme.dart';
import '../../auth/screens/login_screen.dart';

/// ServerConnectionFailureView — Minimal, public-facing temporary connectivity error view.
///
/// Displays a clean, calm message when the backend is temporarily unavailable,
/// offering simple Retry and (when unauthenticated) Back to Login actions without
/// exposing developer diagnostics, internal URLs, or manual server configuration.
class ServerConnectionFailureView extends StatefulWidget {
  final Future<void> Function()? onRetry;
  final VoidCallback? onSignInAgain;
  final bool isRetrying;
  final String? title;
  final String? message;
  final bool isFullScreen;
  final String? retryButtonText;
  final String? backToLoginText;
  final IconData? icon;

  const ServerConnectionFailureView({
    Key? key,
    this.onRetry,
    this.onSignInAgain,
    this.isRetrying = false,
    this.title,
    this.message,
    this.isFullScreen = true,
    this.retryButtonText,
    this.backToLoginText,
    this.icon,
  }) : super(key: key);

  @override
  State<ServerConnectionFailureView> createState() =>
      _ServerConnectionFailureViewState();
}

class _ServerConnectionFailureViewState
    extends State<ServerConnectionFailureView> {
  static const String _defaultFriendlyMessage =
      "We're temporarily unable to connect. Please try again shortly.";

  bool _isNavigating = false;
  bool _isLocalRetrying = false;

  bool get _isProcessing =>
      widget.isRetrying || _isLocalRetrying || _isNavigating;

  String _sanitizeDisplayMessage(String? raw) {
    if (raw == null || raw.trim().isEmpty) return _defaultFriendlyMessage;
    final lower = raw.toLowerCase();
    if (lower.contains('http://') ||
        lower.contains('https://') ||
        lower.contains('clientexception') ||
        lower.contains('socketexception') ||
        lower.contains('apiexception') ||
        lower.contains('failed to fetch') ||
        lower.contains('errno') ||
        lower.contains('stack') ||
        lower.contains('server address')) {
      return _defaultFriendlyMessage;
    }
    return raw.trim();
  }

  Future<void> _handleRetry() async {
    if (_isProcessing) return;

    if (widget.onRetry != null) {
      setState(() => _isLocalRetrying = true);
      try {
        await widget.onRetry!();
      } finally {
        if (mounted) setState(() => _isLocalRetrying = false);
      }
      return;
    }

    setState(() => _isLocalRetrying = true);
    try {
      final res = await ServerConnectivityService().checkConnectivity();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              res.isReachable
                  ? 'Connection restored.'
                  : _defaultFriendlyMessage,
            ),
            backgroundColor:
                res.isReachable ? context.colors.success : context.colors.error,
            behavior: SnackBarBehavior.floating,
          ),
        );
      }
    } finally {
      if (mounted) setState(() => _isLocalRetrying = false);
    }
  }

  void _handleBackToLogin() {
    if (_isProcessing) return;
    setState(() {
      _isNavigating = true;
    });

    if (widget.onSignInAgain != null) {
      widget.onSignInAgain!();
      return;
    }

    Navigator.of(context).pushAndRemoveUntil(
      MaterialPageRoute(builder: (_) => const LoginScreen()),
      (route) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;

    final String displayTitle = widget.title ?? 'Unable to Connect';
    final String displayMessage = _sanitizeDisplayMessage(widget.message);
    final String retryLabel = widget.retryButtonText ?? 'Retry';
    final String backLabel = widget.backToLoginText ?? 'Back to Login';

    final bool hasRetryAction =
        widget.onRetry != null || widget.onSignInAgain == null;
    final bool hasBackAction = widget.onSignInAgain != null;

    final Color bgColor =
        colors.isDark ? const Color(0xFF191310) : const Color(0xFFFAF6ED);
    final Color titleColor =
        colors.isDark ? const Color(0xFFF3ECE4) : const Color(0xFF1A1A1A);
    final Color messageColor =
        colors.isDark ? const Color(0xFFB0A59A) : const Color(0xFF554E46);
    final Color buttonBgColor =
        colors.isDark ? const Color(0xFF382E28) : const Color(0xFF2B1A13);
    final Color iconCircleBg = colors.isDark
        ? Colors.white.withValues(alpha: 0.06)
        : const Color(0xFF351E13).withValues(alpha: 0.07);
    final Color iconColor =
        colors.isDark ? const Color(0xFFD4C7BA) : const Color(0xFF5D4638);

    final Widget content = SafeArea(
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 420),
          child: SingleChildScrollView(
            physics: const BouncingScrollPhysics(),
            padding: const EdgeInsets.symmetric(
              horizontal: AppSpacing.lg,
              vertical: AppSpacing.xl,
            ),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Center(
                  child: Container(
                    width: 84,
                    height: 84,
                    decoration: BoxDecoration(
                      color: iconCircleBg,
                      shape: BoxShape.circle,
                    ),
                    child: Icon(
                      widget.icon ?? Icons.cloud_off_rounded,
                      size: 40,
                      color: iconColor,
                    ),
                  ),
                ),
                const SizedBox(height: 24),
                Text(
                  displayTitle,
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.w800,
                    color: titleColor,
                    letterSpacing: -0.4,
                  ),
                ),
                const SizedBox(height: 10),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 12),
                  child: Text(
                    displayMessage,
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 14.5,
                      fontWeight: FontWeight.w400,
                      color: messageColor,
                      height: 1.5,
                    ),
                  ),
                ),
                const SizedBox(height: 28),
                if (hasRetryAction)
                  SizedBox(
                    height: 48,
                    child: ElevatedButton(
                      key: const Key('server_unavailable_primary_button'),
                      onPressed: _isProcessing ? null : _handleRetry,
                      style: ElevatedButton.styleFrom(
                        backgroundColor: buttonBgColor,
                        foregroundColor: Colors.white,
                        disabledBackgroundColor:
                            buttonBgColor.withValues(alpha: 0.6),
                        disabledForegroundColor: Colors.white70,
                        elevation: 2,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(24),
                        ),
                      ),
                      child: _isProcessing
                          ? const SizedBox(
                              width: 22,
                              height: 22,
                              child: CircularProgressIndicator(
                                strokeWidth: 2.2,
                                valueColor:
                                    AlwaysStoppedAnimation<Color>(Colors.white),
                              ),
                            )
                          : Row(
                              mainAxisAlignment: MainAxisAlignment.center,
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                const Icon(
                                  Icons.refresh_rounded,
                                  color: Colors.white,
                                  size: 20,
                                ),
                                const SizedBox(width: 8),
                                Text(
                                  retryLabel,
                                  style: const TextStyle(
                                    color: Colors.white,
                                    fontSize: 15.5,
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                              ],
                            ),
                    ),
                  ),
                if (hasBackAction) ...[
                  if (hasRetryAction) const SizedBox(height: 12),
                  if (!hasRetryAction)
                    SizedBox(
                      height: 48,
                      child: ElevatedButton(
                        key: const Key('server_unavailable_primary_button'),
                        onPressed: _isProcessing ? null : _handleBackToLogin,
                        style: ElevatedButton.styleFrom(
                          backgroundColor: buttonBgColor,
                          foregroundColor: Colors.white,
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(24),
                          ),
                        ),
                        child: Text(
                          backLabel,
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 15.5,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    )
                  else
                    TextButton(
                      onPressed: _isProcessing ? null : _handleBackToLogin,
                      child: Text(
                        backLabel,
                        style: TextStyle(
                          color: colors.isDark
                              ? const Color(0xFF9E9287)
                              : const Color(0xFF7A7067),
                          fontSize: 14,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                ],
              ],
            ),
          ),
        ),
      ),
    );

    if (widget.isFullScreen) {
      return Scaffold(
        backgroundColor: bgColor,
        body: content,
      );
    }

    return ColoredBox(
      color: bgColor,
      child: content,
    );
  }
}
