file_path = 'mobile/lib/hod/screens/hod_dashboard_screen.dart'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Avatar in AppBar
old_avatar = """          PopupMenuButton<String>(

            icon: UserAvatarWidget(

              avatarId: user?.avatarId,

              fallbackSeed: user?.fullName ?? user?.username ?? 'HOD',

              radius: 16,

              isFaculty: true,

            ),"""

new_avatar = """          PopupMenuButton<String>(
            tooltip: 'Profile & Settings',
            padding: EdgeInsets.zero,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 10.0),
              child: Container(
                width: 36,
                height: 36,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  border: Border.all(
                    color: isDark ? colors.border : colors.primary.withValues(alpha: 0.35),
                    width: 1.5,
                  ),
                ),
                child: ClipOval(
                  child: UserAvatarWidget(
                    avatarId: user?.avatarId,
                    fallbackSeed: user?.fullName ?? user?.username ?? 'HOD',
                    radius: 17,
                    isFaculty: true,
                  ),
                ),
              ),
            ),"""

assert old_avatar in content, "old_avatar not found"
content = content.replace(old_avatar, new_avatar, 1)

# 2. Header card in HOD Overview
old_header_card = """        // Welcome Header Card

        Container(

          padding: const EdgeInsets.all(18),

          decoration: BoxDecoration(

            color: isDark ? colors.surfaceElevated : const Color(0xFF2B1A13),

            borderRadius: BorderRadius.circular(18),

            boxShadow: [

              BoxShadow(

                color: Colors.black.withValues(alpha: 0.1),

                blurRadius: 10,

                offset: const Offset(0, 4),

              ),

            ],

          ),

          child: Column(

            crossAxisAlignment: CrossAxisAlignment.start,

            children: [

              Row(

                mainAxisAlignment: MainAxisAlignment.spaceBetween,

                children: [

                  Expanded(

                    child: Column(

                      crossAxisAlignment: CrossAxisAlignment.start,

                      children: [

                        Text(

                          'Department of ${data.department}',

                          style: TextStyle(

                            fontSize: 18,

                            fontWeight: FontWeight.w800,

                            color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),

                          ),

                        ),

                        const SizedBox(height: 4),

                        Text(

                          'HOD: ${data.hodName} (${data.employeeId ?? 'Admin'})',

                          style: TextStyle(

                            fontSize: 13,

                            color: isDark ? colors.textSecondary : const Color(0xFFD9C7B8),

                          ),

                        ),

                      ],

                    ),

                  ),

                  Container(

                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),

                    decoration: BoxDecoration(

                      color: isDark ? colors.surfaceMuted : const Color(0xFF4A3428),

                      borderRadius: BorderRadius.circular(10),

                    ),

                    child: Text(

                      att.weekday.toUpperCase(),

                      style: TextStyle(

                        fontSize: 11,

                        fontWeight: FontWeight.w800,

                        color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),

                      ),

                    ),

                  ),

                ],

              ),

            ],

          ),

        ),"""

new_header_card = """        // Welcome Header Card (High-Contrast Theme-Adaptive)
        Container(
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(
            gradient: LinearGradient(
              colors: [
                colors.hero,
                colors.heroRaised,
              ],
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
            ),
            borderRadius: BorderRadius.circular(18),
            border: Border.all(
              color: isDark ? colors.border : Colors.transparent,
              width: 1,
            ),
            boxShadow: [
              BoxShadow(
                color: Colors.black.withValues(alpha: isDark ? 0.35 : 0.12),
                blurRadius: 16,
                offset: const Offset(0, 5),
              ),
            ],
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Department of ${data.department}',
                          style: TextStyle(
                            fontSize: 19,
                            fontWeight: FontWeight.w800,
                            letterSpacing: -0.3,
                            color: colors.onHero,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'HOD: ${data.hodName} (${data.employeeId ?? 'Admin'})',
                          style: TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w500,
                            color: colors.onHeroSecondary,
                          ),
                        ),
                      ],
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                    decoration: BoxDecoration(
                      color: colors.heroChip,
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Text(
                      att.weekday.toUpperCase(),
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.8,
                        color: colors.onHero,
                      ),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),"""

assert old_header_card in content, "old_header_card not found"
content = content.replace(old_header_card, new_header_card, 1)

# 3. Direct line-by-line replacements
replacements = [
    # Primary button styling (replace surfaceMuted with colors.primary & colors.onPrimary)
    ("backgroundColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),", "backgroundColor: colors.primary,"),
    ("foregroundColor: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),", "foregroundColor: colors.onPrimary,"),
    ("backgroundColor: isDark ? colors.primary : const Color(0xFF2B1A13),\n                  foregroundColor: const Color(0xFFFFF8F0),", "backgroundColor: colors.primary,\n                  foregroundColor: colors.onPrimary,"),
    ("backgroundColor: isDark ? colors.primary : const Color(0xFF2B1A13),\n                foregroundColor: const Color(0xFFFFF8F0),", "backgroundColor: colors.primary,\n                foregroundColor: colors.onPrimary,"),

    # ChoiceChip selection styling
    ("selectedColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),", "selectedColor: colors.primary,"),
    ("? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0))\n\n                        : colors.textSecondary,", "? colors.onPrimary\n                        : colors.textSecondary,"),
    ("? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0))\n\n                        : colors.textPrimary,", "? colors.onPrimary\n                        : colors.textPrimary,"),
    ("color: isSelected ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textPrimary,", "color: isSelected ? colors.onPrimary : colors.textPrimary,"),
    ("color: isClassSelected ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textSecondary,", "color: isClassSelected ? colors.onPrimary : colors.textSecondary,"),
    ("color: isClassSelected ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textPrimary,", "color: isClassSelected ? colors.onPrimary : colors.textPrimary,"),
    ("color: isSelected ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textSecondary", "color: isSelected ? colors.onPrimary : colors.textSecondary"),
    ("color: isSelected ? (isDark ? colors.textPrimary : const Color(0xFFFFF8F0)) : colors.textPrimary", "color: isSelected ? colors.onPrimary : colors.textPrimary"),

    # Outlined buttons
    ("foregroundColor: isDark ? colors.textPrimary : const Color(0xFF2B1A13),", "foregroundColor: colors.textPrimary,"),
    ("side: BorderSide(color: isDark ? colors.borderStrong : const Color(0xFF2B1A13)),", "side: BorderSide(color: isDark ? colors.borderStrong : colors.border),"),

    # AppBar & NavigationBar
    ("backgroundColor: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),", "backgroundColor: colors.surfaceElevated,"),
    ("color: isDark ? colors.textPrimary : const Color(0xFF2B1A13),", "color: colors.textPrimary,"),
    ("color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),", "color: colors.primary,"),
    ("color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),", "color: colors.onPrimary,"),
    ("badgeBorderColor: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),", "badgeBorderColor: colors.surfaceElevated,"),
    ("color: isDark ? colors.surfaceElevated : const Color(0xFFFFF8F0),", "color: colors.surfaceElevated,"),
    ("color: isDark ? colors.primary : const Color(0xFF2B1A13),", "color: colors.primary,"),
    ("indicatorColor: isDark ? colors.primary.withValues(alpha: 0.25) : const Color(0xFF2B1A13).withValues(alpha: 0.12),", "indicatorColor: colors.primary.withValues(alpha: isDark ? 0.25 : 0.15),"),

    # Surfaces & borders
    ("color: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),", "color: colors.surfaceElevated,"),
    ("border: Border.all(color: isDark ? colors.border : const Color(0xFFDCCFBF)),", "border: Border.all(color: colors.border),"),
    ("border: Border.all(color: isDark ? colors.border : const Color(0xFFE5DDD2)),", "border: Border.all(color: colors.border),"),
    ("border: Border.all(color: isDark ? colors.border : const Color(0xFFE8E0D5)),", "border: Border.all(color: colors.border),"),
    ("border: Border(bottom: BorderSide(color: isDark ? colors.border : const Color(0xFFDCCFBF))),", "border: Border(bottom: BorderSide(color: colors.border)),"),
    ("border: Border(bottom: BorderSide(color: isDark ? colors.border : const Color(0xFFE5DDD2))),", "border: Border(bottom: BorderSide(color: colors.border)),"),
    ("Color borderCol = isDark ? colors.border : const Color(0xFFDCCFBF);", "Color borderCol = colors.border;"),
    ("color: isDark ? colors.surfaceMuted : const Color(0xFFFAF7F2),", "color: colors.surfaceElevated,"),
    ("color: isDark ? colors.surfaceElevated : const Color(0xFFE8E0D5),", "color: colors.surfaceElevated,"),
    ("color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13).withValues(alpha: 0.08),", "color: isDark ? colors.surfaceElevated : colors.surfaceMuted,"),
    ("color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13).withValues(alpha: 0.1),", "color: isDark ? colors.surfaceElevated : colors.surfaceMuted,"),
    ("fillColor: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),", "fillColor: colors.surfaceElevated,"),
    ("tileColor: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),", "tileColor: colors.surfaceElevated,"),
    ("style: const TextStyle(fontSize: 11, color: Color(0xFFFFF8F0), fontWeight: FontWeight.bold),", "style: TextStyle(fontSize: 11, color: colors.onPrimary, fontWeight: FontWeight.bold),"),
    ("style: const TextStyle(fontSize: 10, color: Color(0xFFFFF8F0), fontWeight: FontWeight.bold),", "style: TextStyle(fontSize: 10, color: colors.onPrimary, fontWeight: FontWeight.bold),"),
    ("headingRowColor: WidgetStateProperty.all(isDark ? colors.surfaceMuted : const Color(0xFF2B1A13).withValues(alpha: 0.08)),", "headingRowColor: WidgetStateProperty.all(isDark ? colors.surfaceElevated : colors.surfaceMuted),"),
    ("backgroundColor: const Color(0xFF2B1A13).withValues(alpha: 0.1),", "backgroundColor: colors.primary.withValues(alpha: isDark ? 0.2 : 0.1),"),
    ("color: const Color(0xFF2B1A13).withValues(alpha: 0.1),", "color: colors.primary.withValues(alpha: isDark ? 0.2 : 0.1),"),
    ("color: isDark ? colors.textPrimary : const Color(0xFF2B1A13)", "color: isDark ? colors.textPrimary : colors.primary"),
]

for old, new in replacements:
    count = content.count(old)
    if count > 0:
        content = content.replace(old, new)
        print(f"Replaced {count}x: {old[:50]}...")

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated HOD dashboard screen successfully!")
