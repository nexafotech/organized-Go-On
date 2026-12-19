with open('mobile/lib/widgets/common/server_unreachable_view.dart', 'r', encoding='utf-8') as f:
    txt = f.read()

old_fallback = """    // 9. Generic Fallback
    return _ParsedConnectionError(
      userFriendlyMessage:
          "We're having trouble connecting to the Go-On server. Please check your internet connection and try again.","""

new_fallback = """    // 9. Generic Fallback
    final String fallbackMsg = (rawDetails != null && rawDetails.trim().isNotEmpty)
        ? "We're having trouble connecting to the Go-On server. Please check your internet connection and try again."
        : "Unable to reach the server. Check your connection or server address.";
    return _ParsedConnectionError(
      userFriendlyMessage: fallbackMsg,"""

txt = txt.replace(old_fallback, new_fallback, 1)

with open('mobile/lib/widgets/common/server_unreachable_view.dart', 'w', encoding='utf-8') as f:
    f.write(txt)
print('Updated generic fallback in server_unreachable_view.dart!')
