with open('mobile/lib/widgets/common/server_unreachable_view.dart', 'r', encoding='utf-8') as f:
    txt = f.read()

# 1. Title and Message defaults
old_defaults = '''    final String displayTitle = widget.title ?? "Server Unavailable";
    final String defaultDescription = "We couldn't connect to go-On. Please try signing in again.";'''

new_defaults = '''    final bool isServerUnavailableTitle = widget.title == "Server Unavailable";
    final String displayTitle = widget.title ?? "Server can't be reached";
    final String defaultDescription = isServerUnavailableTitle
        ? "We couldn't connect to go-On. Please try signing in again."
        : "We're unable to connect to the go-On server right now. Please check your internet connection and try again.";'''

txt = txt.replace(old_defaults, new_defaults, 1)

# 2. Primary button text default
old_btn = '''    final String primaryButtonText =
        widget.retryButtonText ?? 'Sign In Again';'''

new_btn = '''    final String primaryButtonText = widget.retryButtonText ??
        (isServerUnavailableTitle ? 'Sign In Again' : 'Retry Connection');'''

txt = txt.replace(old_btn, new_btn, 1)

# 3. Server settings button
old_settings = '''                    // 1. TOP-RIGHT SERVER SETTINGS GHOST BUTTON
                    Align(
                      alignment: Alignment.topRight,
                      child: Padding(
                        padding: const EdgeInsets.only(bottom: AppSpacing.xs),
                        child: IconButton(
                          key: const Key('server_settings_button'),
                          icon: Icon(
                            Icons.settings_ethernet_rounded,
                            size: 19,
                            color: colors.isDark
                                ? Colors.white.withValues(alpha: 0.35)
                                : const Color(0xFFB8ADA3),
                          ),
                          tooltip: 'Server Settings',
                          visualDensity: VisualDensity.compact,
                          onPressed: _openServerSettings,
                        ),
                      ),
                    ),'''

new_settings = '''                    // 1. TOP-RIGHT SERVER SETTINGS GHOST BUTTON
                    Align(
                      alignment: Alignment.topRight,
                      child: Padding(
                        padding: const EdgeInsets.only(bottom: AppSpacing.xs),
                        child: TextButton.icon(
                          key: const Key('server_settings_button'),
                          icon: Icon(
                            Icons.settings_ethernet_rounded,
                            size: 16,
                            color: colors.isDark
                                ? Colors.white.withValues(alpha: 0.45)
                                : const Color(0xFF8C7D70),
                          ),
                          label: Text(
                            'Server Settings',
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w500,
                              color: colors.isDark
                                  ? Colors.white.withValues(alpha: 0.6)
                                  : const Color(0xFF7A6B5E),
                            ),
                          ),
                          onPressed: _openServerSettings,
                        ),
                      ),
                    ),'''

txt = txt.replace(old_settings, new_settings, 1)

# 4. Primary button as ElevatedButton
old_primary_container = '''                    // 6. PRIMARY ACTION: ROUNDED PILL BUTTON WITH REFRESH ICON
                    Container(
                      height: 52,
                      decoration: BoxDecoration(
                        color: buttonBgColor,
                        borderRadius: BorderRadius.circular(26),
                        boxShadow: [
                          BoxShadow(
                            color: Colors.black.withValues(
                                alpha: colors.isDark ? 0.35 : 0.12),
                            blurRadius: 10,
                            offset: const Offset(0, 4),
                          ),
                        ],
                      ),
                      child: Material(
                        color: Colors.transparent,
                        child: InkWell(
                          key: const Key('server_unavailable_primary_button'),
                          borderRadius: BorderRadius.circular(26),
                          onTap:
                              _isProcessing ? null : _handlePrimaryAction,
                          child: Center(
                            child: _isProcessing
                                ? const SizedBox(
                                    width: 22,
                                    height: 22,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2.2,
                                      valueColor: AlwaysStoppedAnimation<Color>(
                                          Colors.white),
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
                                        _isNavigating
                                            ? 'Opening Sign In...'
                                            : primaryButtonText,
                                        style: const TextStyle(
                                          color: Colors.white,
                                          fontSize: 16,
                                          fontWeight: FontWeight.w600,
                                          letterSpacing: -0.2,
                                        ),
                                      ),
                                    ],
                                  ),
                          ),
                        ),
                      ),
                    ),'''

new_primary_container = '''                    // 6. PRIMARY ACTION: ROUNDED PILL BUTTON WITH REFRESH ICON
                    SizedBox(
                      height: 52,
                      child: ElevatedButton(
                        key: const Key('server_unavailable_primary_button'),
                        onPressed: _isProcessing ? null : _handlePrimaryAction,
                        style: ElevatedButton.styleFrom(
                          backgroundColor: buttonBgColor,
                          foregroundColor: Colors.white,
                          disabledBackgroundColor: buttonBgColor.withValues(alpha: 0.6),
                          disabledForegroundColor: Colors.white70,
                          elevation: 4,
                          shadowColor: Colors.black.withValues(
                              alpha: colors.isDark ? 0.35 : 0.12),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(26),
                          ),
                        ),
                        child: _isProcessing
                            ? const SizedBox(
                                width: 22,
                                height: 22,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2.2,
                                  valueColor: AlwaysStoppedAnimation<Color>(
                                      Colors.white),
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
                                    _isNavigating
                                        ? 'Opening Sign In...'
                                        : primaryButtonText,
                                    style: const TextStyle(
                                      color: Colors.white,
                                      fontSize: 16,
                                      fontWeight: FontWeight.w600,
                                      letterSpacing: -0.2,
                                    ),
                                  ),
                                ],
                              ),
                      ),
                    ),'''

txt = txt.replace(old_primary_container, new_primary_container, 1)

# 5. Fallback userFriendlyMessage in parseError
old_parse_fallback = '''    else:
      return _ParsedConnectionError(
        userFriendlyMessage:
            "We're having trouble connecting to the Go-On server. Please check your internet connection and try again.",'''

new_parse_fallback = '''    else:
      final String fallbackMsg = (rawDetails != null && rawDetails.trim().isNotEmpty)
          ? "We're having trouble connecting to the Go-On server. Please check your internet connection and try again."
          : "Unable to reach the server. Check your connection or server address.";
      return _ParsedConnectionError(
        userFriendlyMessage: fallbackMsg,'''

txt = txt.replace(old_parse_fallback, new_parse_fallback, 1)

with open('mobile/lib/widgets/common/server_unreachable_view.dart', 'w', encoding='utf-8') as f:
    f.write(txt)
print('Patched server_unreachable_view.dart successfully!')
