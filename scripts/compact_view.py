with open('mobile/lib/widgets/common/server_unreachable_view.dart', 'r', encoding='utf-8') as f:
    txt = f.read()

# Make animation size and vertical padding ultra compact for 600px test window
old_calc = '''              final double screenHeight =
                  constraints.maxHeight.isFinite ? constraints.maxHeight : 600.0;
              final double animationSize =
                  (screenHeight * 0.25).clamp(120.0, 220.0);'''

new_calc = '''              final double screenHeight =
                  constraints.maxHeight.isFinite ? constraints.maxHeight : 600.0;
              final double animationSize =
                  (screenHeight * 0.20).clamp(100.0, 180.0);'''

txt = txt.replace(old_calc, new_calc, 1)

txt = txt.replace('const SizedBox(height: 12),\n\n                    // 3. CONCISE HEADLINE', 'const SizedBox(height: 8),\n\n                    // 3. CONCISE HEADLINE', 1)
txt = txt.replace('const SizedBox(height: 6),\n\n                    // 4. USER-FRIENDLY DESCRIPTION', 'const SizedBox(height: 4),\n\n                    // 4. USER-FRIENDLY DESCRIPTION', 1)
txt = txt.replace('const SizedBox(height: 12),\n                      Container(\n                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),', 'const SizedBox(height: 8),\n                      Container(\n                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),', 1)
txt = txt.replace('const SizedBox(height: 16),\n\n                    // 6. PRIMARY ACTION', 'const SizedBox(height: 12),\n\n                    // 6. PRIMARY ACTION', 1)

with open('mobile/lib/widgets/common/server_unreachable_view.dart', 'w', encoding='utf-8') as f:
    f.write(txt)
print('Compacted vertical layout in server_unreachable_view.dart!')
