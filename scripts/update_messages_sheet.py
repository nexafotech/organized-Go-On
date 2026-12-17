file_path = 'mobile/lib/hod/screens/hod_messages_sheet.dart'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

replacements = [
    ("backgroundColor: isDark ? colors.primary : const Color(0xFF2B1A13),\n                      foregroundColor: const Color(0xFFFFF8F0),", "backgroundColor: colors.primary,\n                      foregroundColor: colors.onPrimary,"),
    ("backgroundColor: isDark ? colors.primary : const Color(0xFF2B1A13),\n                    foregroundColor: const Color(0xFFFFF8F0),", "backgroundColor: colors.primary,\n                    foregroundColor: colors.onPrimary,"),
    ("color: isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1),", "color: isDark ? colors.surfaceElevated : colors.surfaceMuted,"),
    ("border: Border.all(color: isDark ? colors.border : const Color(0xFFDCCFBF)),", "border: Border.all(color: colors.border),"),
    (": (isDark ? colors.border : const Color(0xFFDCCFBF))", ": colors.border"),
]

for old, new in replacements:
    count = content.count(old)
    if count > 0:
        content = content.replace(old, new)
        print(f"MessagesSheet replaced {count}x: {old[:50]}...")

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated hod_messages_sheet.dart successfully!")
