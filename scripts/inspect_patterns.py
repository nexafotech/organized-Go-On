with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    lines = f.readlines()

patterns = {}
for i, line in enumerate(lines):
    stripped = line.strip()
    for c in ['0xFF2B1A13', '0xFFFFF8F0', '0xFFF1EAE1', '0xFFDCCFBF', '0xFF4A3428', '0xFFE5DDD2', '0xFFE8E0D5', '0xFFFAF7F2']:
        if c in stripped:
            patterns.setdefault(stripped, []).append(i + 1)

print(f"Total unique pattern lines: {len(patterns)}")
for pat, line_nos in sorted(patterns.items(), key=lambda x: len(x[1]), reverse=True):
    print(f"({len(line_nos)}x) L{line_nos[0]}: {pat[:100]}")
