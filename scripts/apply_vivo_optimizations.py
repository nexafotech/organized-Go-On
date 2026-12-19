import os

def apply_principal_optimization():
    path = "mobile/lib/principal/screens/principal_dashboard_screen.dart"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    target_start = "                  return Card(\n                    margin: const EdgeInsets.only(bottom: 12),\n                    color: colors.surface,\n                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12), side: BorderSide(color: colors.border)),\n                    child: ListTile("
    # Let's also handle CRLF
    target_start_crlf = target_start.replace("\n", "\r\n")

    replacement = """                  return Card(
                    margin: const EdgeInsets.only(bottom: 12),
                    color: colors.surface,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12), side: BorderSide(color: colors.border)),
                    child: InkWell(
                      borderRadius: BorderRadius.circular(12),
                      onTap: () {
                        Navigator.push(
                          context,
                          MaterialPageRoute(
                            builder: (_) => PrincipalSupportDetailScreen(ticketId: t.id),
                          ),
                        ).then((_) => service.fetchSupportTickets());
                      },
                      child: Padding(
                        padding: const EdgeInsets.all(14),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                CircleAvatar(
                                  radius: 14,
                                  backgroundColor: colors.primary.withValues(alpha: 0.12),
                                  child: Icon(Icons.confirmation_number_outlined, size: 16, color: colors.primary),
                                ),
                                const SizedBox(width: 8),
                                Text(t.ticketNumber, style: TextStyle(fontWeight: FontWeight.bold, color: colors.primary, fontSize: 13)),
                                const SizedBox(width: 8),
                                if (t.unreadReplies > 0)
                                  Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                    decoration: BoxDecoration(color: const Color(0xFFE65100), borderRadius: BorderRadius.circular(4)),
                                    child: Text('${t.unreadReplies} New', style: const TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.bold)),
                                  ),
                                const Spacer(),
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                  decoration: BoxDecoration(
                                    color: _getStatusColor(t.status).withValues(alpha: 0.15),
                                    borderRadius: BorderRadius.circular(6),
                                  ),
                                  child: Text(
                                    t.status.replaceAll('_', ' '),
                                    style: TextStyle(color: _getStatusColor(t.status), fontWeight: FontWeight.bold, fontSize: 11),
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 10),
                            Text(
                              t.title,
                              style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
                            ),
                            const SizedBox(height: 6),
                            Row(
                              children: [
                                Icon(Icons.category_outlined, size: 13, color: colors.textSecondary),
                                const SizedBox(width: 4),
                                Text(t.category, style: TextStyle(fontSize: 11, color: colors.textSecondary)),
                                const SizedBox(width: 14),
                                Icon(Icons.flag_outlined, size: 13, color: colors.textSecondary),
                                const SizedBox(width: 4),
                                Text('Priority: ${t.priority}', style: TextStyle(fontSize: 11, color: colors.textSecondary)),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                  );"""

    # Find the block starting at `return Card(` with `PrincipalSupportDetailScreen` and ending at `                  );\n                },`
    lines = content.splitlines(keepends=True)
    found_start = -1
    found_end = -1
    for i, line in enumerate(lines):
        if "PrincipalSupportDetailScreen(ticketId: t.id)" in line:
            # find card start backwards
            for j in range(i, -1, -1):
                if "return Card(" in lines[j]:
                    found_start = j
                    break
            # find card end forwards
            for j in range(i, len(lines)):
                if lines[j].strip() == ");" and lines[j+1].strip() == "},":
                    found_end = j + 1
                    break
            break

    if found_start != -1 and found_end != -1:
        print(f"Principal: Found block lines {found_start+1} to {found_end}")
        newline_char = "\r\n" if "\r\n" in lines[found_start] else "\n"
        replacement_lines = [l + newline_char for l in replacement.splitlines()]
        new_lines = lines[:found_start] + replacement_lines + lines[found_end:]
        with open(path, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
        print("Principal optimization applied successfully.")
    else:
        print("Principal block not found!")

def apply_faculty_optimization():
    path = "mobile/lib/faculty/screens/faculty_dashboard_screen.dart"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    lines = content.splitlines(keepends=True)
    found_start = -1
    found_end = -1
    for i, line in enumerate(lines):
        if "// Section Header: Today's Schedule + View Timetable Action" in line:
            found_start = i
            # Find the closing of this Row
            for j in range(i, len(lines)):
                if "const SizedBox(height: AppSpacing.sm)," in lines[j]:
                    found_end = j
                    break
            break

    if found_start != -1 and found_end != -1:
        print(f"Faculty: Found block lines {found_start+1} to {found_end}")
        newline_char = "\r\n" if "\r\n" in lines[found_start] else "\n"
        replacement = """        // Section Header: Today's Schedule + View Timetable Action
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Expanded(
              child: Row(
                children: [
                  Icon(Icons.calendar_today_rounded,
                      size: 18, color: colors.primary),
                  const SizedBox(width: 8),
                  Flexible(
                    child: Text(
                      "Today's Schedule ($todayName)",
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: typography.titleMedium.copyWith(
                        fontWeight: FontWeight.bold,
                        color: colors.textPrimary,
                        fontSize: 15,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 6),
            TextButton(
              onPressed: navigateToTimetable,
              style: TextButton.styleFrom(
                visualDensity: VisualDensity.compact,
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    'View Timetable',
                    style: TextStyle(
                      color: colors.primary,
                      fontWeight: FontWeight.bold,
                      fontSize: 13,
                    ),
                  ),
                  const SizedBox(width: 4),
                  Icon(Icons.arrow_forward_rounded,
                      size: 14, color: colors.primary),
                ],
              ),
            ),
          ],
        ),"""
        replacement_lines = [l + newline_char for l in replacement.splitlines()]
        new_lines = lines[:found_start] + replacement_lines + lines[found_end:]
        with open(path, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
        print("Faculty optimization applied successfully.")
    else:
        print("Faculty block not found!")

def apply_student_optimization():
    path = "mobile/lib/student/screens/student_dashboard_screen.dart"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    lines = content.splitlines(keepends=True)
    newline_char = "\r\n" if "\r\n" in lines[0] else "\n"

    # 1. Add key definition
    for i, line in enumerate(lines):
        if "final ScrollController _dashboardScrollController = ScrollController();" in line:
            lines.insert(i + 1, f"  final GlobalKey _attendanceSectionKey = GlobalKey();{newline_char}")
            break

    # 2. Update SCROLL_ATTENDANCE
    for i, line in enumerate(lines):
        if "} else if (feat == 'SCROLL_ATTENDANCE') {" in line:
            # find end of block (before SCROLL_CARDS)
            for j in range(i, len(lines)):
                if "} else if (feat == 'SCROLL_CARDS') {" in lines[j]:
                    rep = [
                        f"    }} else if (feat == 'SCROLL_ATTENDANCE') {{{newline_char}",
                        f"      debugPrint('[StudentDashboard] SCROLL_ATTENDANCE received. Clients: ${{_dashboardScrollController.hasClients}}');{newline_char}",
                        f"      if (_attendanceSectionKey.currentContext != null) {{{newline_char}",
                        f"        Scrollable.ensureVisible({newline_char}",
                        f"          _attendanceSectionKey.currentContext!,{newline_char}",
                        f"          duration: const Duration(milliseconds: 500),{newline_char}",
                        f"          curve: Curves.easeInOut,{newline_char}",
                        f"          alignment: 0.05,{newline_char}",
                        f"        );{newline_char}",
                        f"      }} else if (_dashboardScrollController.hasClients) {{{newline_char}",
                        f"        _dashboardScrollController.animateTo({newline_char}",
                        f"          1550.0,{newline_char}",
                        f"          duration: const Duration(milliseconds: 500),{newline_char}",
                        f"          curve: Curves.easeInOut,{newline_char}",
                        f"        );{newline_char}",
                        f"      }}{newline_char}",
                    ]
                    lines = lines[:i] + rep + lines[j:]
                    break
            break

    # 3. Add key to Attendance History column
    for i, line in enumerate(lines):
        if "SectionHeader(" in line and i + 1 < len(lines) and "title: 'Daily Attendance History'" in lines[i+1]:
            # find the Column right above SectionHeader
            for j in range(i, -1, -1):
                if "return Column(" in lines[j]:
                    lines[j] = lines[j].replace("return Column(", "return Column(\n                      key: _attendanceSectionKey,").replace("\n", newline_char)
                    break
            break

    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)
    print("Student optimization applied successfully.")

if __name__ == "__main__":
    apply_principal_optimization()
    apply_faculty_optimization()
    apply_student_optimization()
