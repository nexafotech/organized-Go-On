file_path = 'mobile/lib/hod/screens/hod_substitution_sheet.dart'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

replacements = [
    ("color: isDark ? colors.surfaceElevated : const Color(0xFFFFF8F0),", "color: colors.surfaceElevated,"),
    ("backgroundColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),", "backgroundColor: colors.primary,"),
    ("foregroundColor: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),", "foregroundColor: colors.onPrimary,"),
    ("fillColor: isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1),", "fillColor: isDark ? colors.surfaceElevated : colors.surfaceMuted,"),
    ("selectedColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),", "selectedColor: colors.primary,"),
    ("? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textPrimary", "? colors.onPrimary : colors.textPrimary"),
    ("color: isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1),", "color: isDark ? colors.surfaceElevated : colors.surfaceMuted,"),
    ("decoration: BoxDecoration(color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13), borderRadius: BorderRadius.circular(4)),", "decoration: BoxDecoration(color: colors.primary, borderRadius: BorderRadius.circular(4)),"),
    ("style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0)),", "style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: colors.onPrimary),"),
    ("style: TextStyle(fontSize: 10, color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0), fontWeight: FontWeight.bold),", "style: TextStyle(fontSize: 10, color: colors.onPrimary, fontWeight: FontWeight.bold),"),
]

for old, new in replacements:
    count = content.count(old)
    if count > 0:
        content = content.replace(old, new)
        print(f"SubSheet replaced {count}x: {old[:50]}...")

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated hod_substitution_sheet.dart successfully!")
