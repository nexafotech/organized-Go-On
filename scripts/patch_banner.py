import os

path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'mobile', 'lib', 'principal', 'screens', 'principal_dashboard_screen.dart')
with open(path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

start_idx = None
end_idx = None
for i, line in enumerate(lines):
    if '// College Attendance Banner' in line:
        start_idx = i
    if start_idx is not None and 'const SizedBox(height: 16),' in line and i > start_idx:
        end_idx = i
        break

print(f'Start: {start_idx}, End: {end_idx}')
if start_idx is not None and end_idx is not None:
    new_banner = """          // College Attendance Banner
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 20),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                colors: [
                  colors.primary,
                  colors.primary.withValues(alpha: 0.88),
                ],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(16),
              boxShadow: [
                BoxShadow(
                  color: colors.primary.withValues(alpha: 0.22),
                  blurRadius: 14,
                  offset: const Offset(0, 4),
                ),
              ],
            ),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: Colors.white.withValues(alpha: 0.16),
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: const Text(
                          "COLLEGE TODAY'S ATTENDANCE",
                          style: TextStyle(
                            color: Colors.white,
                            fontSize: 10,
                            fontWeight: FontWeight.w800,
                            letterSpacing: 0.8,
                          ),
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        (metrics != null && metrics.todaySessionsCount > 0)
                            ? '${metrics.overallAttendanceRate.toStringAsFixed(1)}%'
                            : (metrics != null ? 'No Sessions Today' : '--'),
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 28,
                          fontWeight: FontWeight.w800,
                          letterSpacing: -0.5,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        '${metrics?.todaySessionsCount ?? 0} class sessions held across campus today',
                        style: TextStyle(color: Colors.white.withValues(alpha: 0.85), fontSize: 12.5),
                      ),
                    ],
                  ),
                ),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.15),
                    shape: BoxShape.circle,
                  ),
                  child: const Icon(Icons.school_rounded, color: Colors.white, size: 36),
                ),
              ],
            ),
          ),
"""
    lines[start_idx:end_idx] = [new_banner]
    with open(path, 'w', encoding='utf-8') as f:
        f.writelines(lines)
    print('SUCCESS: College Attendance Banner replaced.')
