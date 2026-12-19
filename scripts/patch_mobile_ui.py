# Patch student_dashboard_screen.dart
file_path = "mobile/lib/student/screens/student_dashboard_screen.dart"
with open(file_path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Update datewise card badge colors to distinguish HALF DAY PRESENT in teal/info
target_badge = """    if (normalized.contains('FULL') && normalized.contains('PRESENT')) {
      badgeColor = colors.present;
      badgeBg = colors.presentBg;
    } else if (normalized.contains('HALF') || normalized.contains('PARTIAL')) {
      badgeColor = colors.warning;
      badgeBg = colors.warningBg;
    } else if (normalized.contains('ABSENT')) {"""

replacement_badge = """    if (normalized.contains('FULL') && normalized.contains('PRESENT')) {
      badgeColor = colors.present;
      badgeBg = colors.presentBg;
    } else if (normalized.contains('HALF') && normalized.contains('PRESENT')) {
      badgeColor = const Color(0xFF00B4D8);
      badgeBg = const Color(0xFF00B4D8).withValues(alpha: 0.15);
    } else if (normalized.contains('HALF') || normalized.contains('PARTIAL')) {
      badgeColor = colors.warning;
      badgeBg = colors.warningBg;
    } else if (normalized.contains('ABSENT')) {"""

if target_badge in text:
    text = text.replace(target_badge, replacement_badge, 1)
    print("Replaced badge colors in student_dashboard_screen.dart")
else:
    print("Could not find target_badge")

# 2. Update subtitle to clarify NOT ENTERED as "Not Scheduled / Pending"
target_sub = """                  Text(
                    'Afternoon: ${entry.afternoonStatus ?? "N/A"}',
                    style: TextStyle(fontSize: 11, color: colors.textSecondary),
                  ),"""

replacement_sub = """                  Text(
                    'Afternoon: ${entry.afternoonStatus == "NOT ENTERED" ? "Not Held / Pending" : (entry.afternoonStatus ?? "N/A")}',
                    style: TextStyle(fontSize: 11, color: colors.textSecondary),
                  ),"""

if target_sub in text:
    text = text.replace(target_sub, replacement_sub, 1)
    print("Replaced afternoon subtitle in student_dashboard_screen.dart")
else:
    print("Could not find target_sub")

# 3. Add Daily Attendance Summary row directly under SectionHeader
target_header = """                        SectionHeader(
                          title: 'Daily Attendance History',
                          action: allEntries.isNotEmpty"""

# Let's inspect where SectionHeader ends
idx = text.find("SectionHeader(\n                          title: 'Daily Attendance History',")
if idx != -1:
    idx_after_header = text.find("const SizedBox(height: AppSpacing.xs),", idx)
    if idx_after_header != -1:
        summary_insert = """const SizedBox(height: 6),
                        // Authoritative Daily Attendance History Summary Bar
                        if (allEntries.isNotEmpty)
                          Builder(builder: (context) {
                            int fDays = 0;
                            int hDays = 0;
                            int pDays = 0;
                            for (final e in allEntries) {
                              final nm = (e.dailyResult ?? '').toUpperCase();
                              if (nm.contains('FULL') && nm.contains('PRESENT')) {
                                fDays++;
                              } else if (nm.contains('HALF')) {
                                hDays++;
                              } else if (nm.contains('PARTIAL')) {
                                pDays++;
                              }
                            }
                            return Container(
                              margin: const EdgeInsets.only(bottom: AppSpacing.sm),
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                              decoration: BoxDecoration(
                                color: colors.glassSurfaceStrong,
                                borderRadius: BorderRadius.circular(12),
                                border: Border.all(color: colors.glassBorderStrong, width: 1.1),
                              ),
                              child: Row(
                                mainAxisAlignment: MainAxisAlignment.spaceAround,
                                children: [
                                  Column(
                                    children: [
                                      Text('${allEntries.length}', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: colors.textPrimary)),
                                      const SizedBox(height: 1),
                                      Text('Recorded', style: TextStyle(fontSize: 10, color: colors.textSecondary, fontWeight: FontWeight.w600)),
                                    ],
                                  ),
                                  Container(height: 20, width: 1, color: colors.border.withValues(alpha: 0.5)),
                                  Column(
                                    children: [
                                      Text('$fDays', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: colors.present)),
                                      const SizedBox(height: 1),
                                      Text('Full Days', style: TextStyle(fontSize: 10, color: colors.textSecondary, fontWeight: FontWeight.w600)),
                                    ],
                                  ),
                                  Container(height: 20, width: 1, color: colors.border.withValues(alpha: 0.5)),
                                  Column(
                                    children: [
                                      Text('$hDays', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: Color(0xFF00B4D8))),
                                      const SizedBox(height: 1),
                                      Text('Half Days', style: TextStyle(fontSize: 10, color: colors.textSecondary, fontWeight: FontWeight.w600)),
                                    ],
                                  ),
                                  Container(height: 20, width: 1, color: colors.border.withValues(alpha: 0.5)),
                                  Column(
                                    children: [
                                      Text('$pDays', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: colors.warning)),
                                      const SizedBox(height: 1),
                                      Text('Partial', style: TextStyle(fontSize: 10, color: colors.textSecondary, fontWeight: FontWeight.w600)),
                                    ],
                                  ),
                                ],
                              ),
                            );
                          }),
                        """
        text = text[:idx_after_header] + summary_insert + text[idx_after_header:]
        print("Inserted Daily Attendance History Summary Bar")

with open(file_path, "w", encoding="utf-8") as f:
    f.write(text)

# Now patch subject_petal_chart_card.dart to clarify subject header
card_path = "mobile/lib/widgets/attendance/subject_petal_chart_card.dart"
with open(card_path, "r", encoding="utf-8") as f:
    card_text = f.read()

target_card_code = """                          Text(
                            'Code: ${item.code}',
                            style: TextStyle(
                              fontSize: 12,
                              color: colors.textSecondary,
                            ),
                          ),"""

replacement_card_code = """                          Text(
                            'Subject Code: ${item.code} (Teaching Periods)',
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w500,
                              color: colors.textSecondary,
                            ),
                          ),"""

if target_card_code in card_text:
    card_text = card_text.replace(target_card_code, replacement_card_code, 1)
    with open(card_path, "w", encoding="utf-8") as f:
        f.write(card_text)
    print("Updated subject_petal_chart_card.dart successfully")
else:
    print("Could not find target_card_code in subject_petal_chart_card.dart")
