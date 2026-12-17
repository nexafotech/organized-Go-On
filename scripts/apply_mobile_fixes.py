import re

def fix_hod_dashboard():
    path = "mobile/lib/hod/screens/hod_dashboard_screen.dart"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = r'(\s+child: Row\(\s+mainAxisAlignment: MainAxisAlignment\.spaceBetween,\s+children: \[\s+Row\()([\s\S]+?)(label: const Text\(\'Timetable\', style: TextStyle\(fontSize: 12, fontWeight: FontWeight\.bold\)\),\s+style: TextButton\.styleFrom\(\s+foregroundColor: isDark \? colors\.textPrimary : const Color\(0xFF2B1A13\),\s+padding: const EdgeInsets\.symmetric\(horizontal: 10, vertical: 4\),\s+\),\s+\),\s+\],\s+\),\s+\),)'

    replacement = '''            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Expanded(
                  child: Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(8),
                        decoration: BoxDecoration(
                          color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13).withValues(alpha: 0.08),
                          shape: BoxShape.circle,
                        ),
                        child: Icon(
                          Icons.school_rounded,
                          color: isDark ? colors.textPrimary : const Color(0xFF2B1A13),
                          size: 20,
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Wrap(
                              crossAxisAlignment: WrapCrossAlignment.center,
                              spacing: 8,
                              runSpacing: 4,
                              children: [
                                Text(
                                  'My Teaching',
                                  style: TextStyle(
                                    fontSize: 16,
                                    fontWeight: FontWeight.w800,
                                    color: colors.textPrimary,
                                  ),
                                ),
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                  decoration: BoxDecoration(
                                    color: todayClasses.isNotEmpty ? Colors.blue.shade100 : (isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1)),
                                    borderRadius: BorderRadius.circular(6),
                                  ),
                                  child: Text(
                                    todayClasses.isNotEmpty ? '${todayClasses.length} TODAY' : 'NO CLASSES TODAY',
                                    style: TextStyle(
                                      fontSize: 10,
                                      fontWeight: FontWeight.bold,
                                      color: todayClasses.isNotEmpty ? Colors.blue.shade900 : colors.textSecondary,
                                    ),
                                  ),
                                ),
                              ],
                            ),
                            Text(
                              hasAssignments
                                  ? '${teaching.allAssignments.length} assigned subject(s) in ${data.department}'
                                  : 'Personal teaching assignments & attendance',
                              style: TextStyle(fontSize: 11, color: colors.textSecondary),
                              overflow: TextOverflow.ellipsis,
                              maxLines: 1,
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 8),
                TextButton.icon(
                  onPressed: () {
                    setState(() {
                      _isMyTeachingTimetable = true;
                      _currentNavIndex = 2; // Timetable tab
                    });
                  },
                  icon: const Icon(Icons.calendar_month_rounded, size: 15),
                  label: const Text('Timetable', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                  style: TextButton.styleFrom(
                    foregroundColor: isDark ? colors.textPrimary : const Color(0xFF2B1A13),
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    visualDensity: VisualDensity.compact,
                  ),
                ),
              ],
            ),
          ),'''

    new_content, count = re.subn(pattern, replacement, content)
    if count == 1:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)
        print("Successfully updated HOD dashboard My Teaching layout!")
    else:
        print(f"HOD regex substitution failed (matched {count})")

def fix_principal_dashboard():
    path = "mobile/lib/principal/screens/principal_dashboard_screen.dart"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Shortage Alert Row -> Wrap
    t1_old = '''          // ── ATTENDANCE SHORTAGE ALERT HEADER & COUNT BADGE ──
          Row(
            children: [
              Text(
                'Attendance Shortage Alert (<${_selectedShortageThreshold.toInt()}% Threshold)',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
              ),
              const SizedBox(width: 8),
              Container('''
    t1_new = '''          // ── ATTENDANCE SHORTAGE ALERT HEADER & COUNT BADGE ──
          Wrap(
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            runSpacing: 6,
            children: [
              Text(
                'Attendance Shortage Alert (<${_selectedShortageThreshold.toInt()}% Threshold)',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
              ),
              Container('''
    assert t1_old in content, "Shortage Alert target not found"
    content = content.replace(t1_old, t1_new)

    # 2. Dept Attendance Breakdown Row -> Wrap
    t2_old = '''          // ── DEPARTMENT → CLASS / SECTION ATTENDANCE BREAKDOWN ──
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Department → Class Today\\'s Attendance',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
              ),
              Row(
                children: [
                  Container('''
    t2_new = '''          // ── DEPARTMENT → CLASS / SECTION ATTENDANCE BREAKDOWN ──
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            runSpacing: 8,
            children: [
              Text(
                'Department → Class Today\\'s Attendance',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
              ),
              Wrap(
                spacing: 8,
                runSpacing: 6,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  Container('''
    assert t2_old in content, "Dept Attendance target not found"
    content = content.replace(t2_old, t2_new)

    # 3. Report Card Buttons Row -> Wrap
    t3_old = '''            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                OutlinedButton.icon(
                  onPressed: onExcel,
                  icon: const Icon(Icons.table_chart, size: 16, color: Color(0xFF16A34A)),
                  label: const Text('Export Excel (.xlsx)'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: colors.textPrimary,
                    side: BorderSide(color: colors.border),
                  ),
                ),
                const SizedBox(width: 10),
                ElevatedButton.icon(
                  onPressed: onPdf,
                  icon: const Icon(Icons.picture_as_pdf, size: 16),
                  label: const Text('Export PDF'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: colors.hero,
                    foregroundColor: colors.onHero,
                  ),
                ),
              ],
            ),'''
    t3_new = '''            Wrap(
              spacing: 10,
              runSpacing: 8,
              alignment: WrapAlignment.end,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                OutlinedButton.icon(
                  onPressed: onExcel,
                  icon: const Icon(Icons.table_chart, size: 16, color: Color(0xFF16A34A)),
                  label: const Text('Excel (.xlsx)'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: colors.textPrimary,
                    side: BorderSide(color: colors.border),
                    visualDensity: VisualDensity.compact,
                  ),
                ),
                ElevatedButton.icon(
                  onPressed: onPdf,
                  icon: const Icon(Icons.picture_as_pdf, size: 16),
                  label: const Text('Export PDF'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: colors.hero,
                    foregroundColor: colors.onHero,
                    visualDensity: VisualDensity.compact,
                  ),
                ),
              ],
            ),'''
    assert t3_old in content, "Report card buttons target not found"
    content = content.replace(t3_old, t3_new)

    # 4. Custom Report Preview Buttons Row -> Wrap
    t4_old = '''                // Action Buttons (Generate Preview & Reset)
                Row(
                  children: [
                    ElevatedButton.icon(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: colors.hero,
                        foregroundColor: colors.onHero,
                        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                      ),
                      onPressed: (_isGeneratingCustomPreview || _customReportDateError != null)
                          ? null
                          : _generateCustomReportPreview,
                      icon: _isGeneratingCustomPreview
                          ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                          : const Icon(Icons.visibility_outlined, size: 18),
                      label: Text(_isGeneratingCustomPreview ? "Generating Preview..." : "Generate Preview"),
                    ),
                    const SizedBox(width: 12),
                    OutlinedButton.icon(
                      style: OutlinedButton.styleFrom(
                        foregroundColor: colors.textPrimary,
                        side: BorderSide(color: colors.border),
                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                      ),
                      onPressed: _resetCustomReportFilters,
                      icon: const Icon(Icons.restart_alt, size: 18),
                      label: const Text("Reset Filters"),
                    ),
                  ],
                ),'''
    t4_new = '''                // Action Buttons (Generate Preview & Reset)
                Wrap(
                  spacing: 12,
                  runSpacing: 10,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    ElevatedButton.icon(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: colors.hero,
                        foregroundColor: colors.onHero,
                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                        visualDensity: VisualDensity.compact,
                      ),
                      onPressed: (_isGeneratingCustomPreview || _customReportDateError != null)
                          ? null
                          : _generateCustomReportPreview,
                      icon: _isGeneratingCustomPreview
                          ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                          : const Icon(Icons.visibility_outlined, size: 18),
                      label: Text(_isGeneratingCustomPreview ? "Generating..." : "Generate Preview"),
                    ),
                    OutlinedButton.icon(
                      style: OutlinedButton.styleFrom(
                        foregroundColor: colors.textPrimary,
                        side: BorderSide(color: colors.border),
                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                        visualDensity: VisualDensity.compact,
                      ),
                      onPressed: _resetCustomReportFilters,
                      icon: const Icon(Icons.restart_alt, size: 18),
                      label: const Text("Reset Filters"),
                    ),
                  ],
                ),'''
    assert t4_old in content, "Custom report action buttons target not found"
    content = content.replace(t4_old, t4_new)

    # 5. Announcement Title Expanded
    t5_old = '''                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Text(a.title, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                              Container('''
    t5_new = '''                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Text(a.title, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                              ),
                              const SizedBox(width: 8),
                              Container('''
    assert t5_old in content, "Announcement title target not found"
    content = content.replace(t5_old, t5_new)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Successfully updated Principal dashboard mobile layouts!")

if __name__ == "__main__":
    fix_hod_dashboard()
    fix_principal_dashboard()
