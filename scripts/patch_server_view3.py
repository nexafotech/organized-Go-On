with open('mobile/lib/widgets/common/server_unreachable_view.dart', 'r', encoding='utf-8') as f:
    txt = f.read()

# 1. Update animationSize and screenHeight
old_size = '''              final double screenHeight = constraints.maxHeight;
              final double animationSize =
                  (screenHeight * 0.35).clamp(180.0, 300.0);'''

new_size = '''              final double screenHeight =
                  constraints.maxHeight.isFinite ? constraints.maxHeight : 600.0;
              final double animationSize =
                  (screenHeight * 0.25).clamp(120.0, 220.0);'''

txt = txt.replace(old_size, new_size, 1)

# 2. Update vertical spacing around elements
txt = txt.replace('const SizedBox(height: 24),\n\n                    // 3. CONCISE HEADLINE', 'const SizedBox(height: 12),\n\n                    // 3. CONCISE HEADLINE', 1)
txt = txt.replace('const SizedBox(height: 10),\n\n                    // 4. USER-FRIENDLY DESCRIPTION', 'const SizedBox(height: 6),\n\n                    // 4. USER-FRIENDLY DESCRIPTION', 1)
txt = txt.replace('const SizedBox(height: 18),\n                      Container(\n                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),', 'const SizedBox(height: 12),\n                      Container(\n                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),', 1)
txt = txt.replace('const SizedBox(height: 28),\n\n                    // 6. PRIMARY ACTION', 'const SizedBox(height: 16),\n\n                    // 6. PRIMARY ACTION', 1)

# 3. Update padding on scroll view
txt = txt.replace('''                padding: const EdgeInsets.symmetric(
                  horizontal: AppSpacing.lg,
                  vertical: AppSpacing.md,
                ),''', '''                padding: const EdgeInsets.symmetric(
                  horizontal: AppSpacing.md,
                  vertical: AppSpacing.xs,
                ),''', 1)

with open('mobile/lib/widgets/common/server_unreachable_view.dart', 'w', encoding='utf-8') as f:
    f.write(txt)
print('Updated server_unreachable_view.dart layout spacing!')

with open('mobile/lib/student/screens/student_profile_screen.dart', 'r', encoding='utf-8') as f:
    st_txt = f.read()

st_txt = st_txt.replace('''                              const SizedBox(width: AppSpacing.sm),
                              Flexible(
                                child: Text(
                                  'Biometric Status',''', '''                              const SizedBox(width: AppSpacing.sm),
                              Expanded(
                                child: Text(
                                  'Biometric Status',''', 1)

with open('mobile/lib/student/screens/student_profile_screen.dart', 'w', encoding='utf-8') as f:
    f.write(st_txt)
print('Updated student_profile_screen.dart with Expanded!')
