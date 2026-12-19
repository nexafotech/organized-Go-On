with open('mobile/lib/widgets/common/server_unreachable_view.dart', 'r', encoding='utf-8') as f:
    text = f.read()

target = """                                    const SizedBox(width: 4),
                                    Text(
                                      _showTechnicalDetails ? 'Hide technical details' : 'Show technical details',
                                      style: TextStyle(
                                        fontSize: 11.5,
                                        fontWeight: FontWeight.w500,
                                        color: colors.isDark
                                            ? const Color(0xFF9E9287)
                                            : const Color(0xFF7A7067),
                                      ),
                                    ),"""

replacement = """                                    const SizedBox(width: 4),
                                    Flexible(
                                      child: Text(
                                        _showTechnicalDetails ? 'Hide technical details' : 'Show technical details',
                                        style: TextStyle(
                                          fontSize: 11.5,
                                          fontWeight: FontWeight.w500,
                                          color: colors.isDark
                                              ? const Color(0xFF9E9287)
                                              : const Color(0xFF7A7067),
                                        ),
                                      ),
                                    ),"""

if target in text:
    text = text.replace(target, replacement)
    with open('mobile/lib/widgets/common/server_unreachable_view.dart', 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    print("Fixed Row with Flexible!")
else:
    print("Target not found")
