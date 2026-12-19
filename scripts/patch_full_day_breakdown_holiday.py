with open('mobile/lib/widgets/attendance/full_day_breakdown_card.dart', 'r', encoding='utf-8') as f:
    content = f.read()

target1 = """  final VoidCallback? onViewDetails;

  const FullDayBreakdownCard({
    Key? key,
    this.entry,
    this.subjects,
    this.timetable,
    this.onViewDetails,
  }) : super(key: key);"""

replacement1 = """  final VoidCallback? onViewDetails;
  final Map<String, dynamic>? holidayInfo;

  const FullDayBreakdownCard({
    Key? key,
    this.entry,
    this.subjects,
    this.timetable,
    this.onViewDetails,
    this.holidayInfo,
  }) : super(key: key);"""

assert target1 in content, 'target1 not found'
content = content.replace(target1, replacement1, 1)

target2 = """            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                // Header Row: Date & Status Pill"""

replacement2 = """            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (holidayInfo != null) ...[
                  Container(
                    margin: const EdgeInsets.only(bottom: 14),
                    padding: const EdgeInsets.all(14),
                    decoration: BoxDecoration(
                      color: (holidayInfo!['holiday_type'] == 'HALF_DAY' ? Colors.teal : Colors.deepPurple).withValues(alpha: 0.10),
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(
                        color: (holidayInfo!['holiday_type'] == 'HALF_DAY' ? Colors.teal : Colors.deepPurple).withValues(alpha: 0.35),
                        width: 1.2,
                      ),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Icon(
                              holidayInfo!['holiday_type'] == 'HALF_DAY' ? Icons.event_available_rounded : Icons.celebration_rounded,
                              color: holidayInfo!['holiday_type'] == 'HALF_DAY' ? Colors.teal : Colors.deepPurple,
                              size: 20,
                            ),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                holidayInfo!['holiday_type'] == 'HALF_DAY' ? 'HALF-DAY HOLIDAY' : 'HOLIDAY',
                                style: TextStyle(
                                  fontSize: 13,
                                  fontWeight: FontWeight.w900,
                                  letterSpacing: 0.8,
                                  color: holidayInfo!['holiday_type'] == 'HALF_DAY' ? Colors.teal : Colors.deepPurple,
                                ),
                              ),
                            ),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                              decoration: BoxDecoration(
                                color: Colors.white.withValues(alpha: 0.7),
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Text(
                                holidayInfo!['scope'] == 'INSTITUTION' ? 'INSTITUTION-WIDE' : 'DEPARTMENT: ${holidayInfo!['department'] ?? ""}',
                                style: TextStyle(
                                  fontSize: 9.5,
                                  fontWeight: FontWeight.bold,
                                  color: holidayInfo!['holiday_type'] == 'HALF_DAY' ? Colors.teal : Colors.deepPurple,
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Text(
                          holidayInfo!['title'] ?? 'Holiday',
                          style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
                        ),
                        if (holidayInfo!['description'] != null && holidayInfo!['description'].toString().trim().isNotEmpty) ...[
                          const SizedBox(height: 4),
                          Text(
                            holidayInfo!['description'],
                            style: TextStyle(fontSize: 12, color: colors.textSecondary),
                          ),
                        ],
                        const SizedBox(height: 10),
                        Container(
                          width: double.infinity,
                          padding: const EdgeInsets.all(10),
                          decoration: BoxDecoration(
                            color: colors.surface,
                            borderRadius: BorderRadius.circular(10),
                          ),
                          child: Text(
                            holidayInfo!['explanation'] ?? 'Attendance is not required for holiday-exempt sessions.',
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w600,
                              color: colors.textPrimary,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
                // Header Row: Date & Status Pill"""

assert target2 in content, 'target2 not found'
content = content.replace(target2, replacement2, 1)

with open('mobile/lib/widgets/attendance/full_day_breakdown_card.dart', 'w', encoding='utf-8') as f:
    f.write(content)

print('Successfully patched full_day_breakdown_card.dart.')
