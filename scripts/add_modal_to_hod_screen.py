import re

path = 'mobile/lib/hod/screens/hod_dashboard_screen.dart'
with open(path, 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Add _isDepartmentTimetable to State
old_state_vars = """  String _substitutionFilterScope = 'all';
  bool _isMyTeachingTimetable = false;"""

new_state_vars = """  String _substitutionFilterScope = 'all';
  bool _isMyTeachingTimetable = false;
  bool _isDepartmentTimetable = true;"""

assert old_state_vars in code.replace('\r\n', '\n'), "old_state_vars not found"
code_unix = code.replace('\r\n', '\n').replace(old_state_vars, new_state_vars)

# 2. Add _showTimetableEntryDetailModal helper method
modal_code = """
  void _showTimetableEntryDetailModal(
    BuildContext context, {
    required String periodName,
    required String periodTime,
    required String className,
    required String subjectName,
    required String subjectCode,
    required String regularFaculty,
    required String effectiveFaculty,
    required String room,
    required String academicYear,
    required String dayOfWeek,
    required bool isSubstituted,
    Map<String, dynamic>? substitution,
    bool hasConflict = false,
    String? conflictDetail,
  }) {
    final colors = context.colors;
    final isDark = colors.isDark;

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) {
        return Container(
          decoration: BoxDecoration(
            color: isDark ? colors.surfaceElevated : Colors.white,
            borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
          ),
          padding: EdgeInsets.fromLTRB(20, 12, 20, MediaQuery.of(ctx).padding.bottom + 20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 40,
                  height: 4,
                  decoration: BoxDecoration(
                    color: isDark ? Colors.white24 : Colors.black12,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),
              const SizedBox(height: 16),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          subjectName.isNotEmpty ? subjectName : 'Scheduled Period',
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.bold,
                            color: colors.textPrimary,
                          ),
                        ),
                        if (subjectCode.isNotEmpty && subjectCode != '—')
                          Padding(
                            padding: const EdgeInsets.only(top: 4),
                            child: Container(
                              padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                              decoration: BoxDecoration(
                                color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13).withValues(alpha: 0.08),
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Text(
                                subjectCode,
                                style: TextStyle(
                                  fontSize: 12,
                                  fontWeight: FontWeight.w700,
                                  color: colors.primary,
                                ),
                              ),
                            ),
                          ),
                      ],
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                    decoration: BoxDecoration(
                      color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text(
                      className,
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.bold,
                        color: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              const Divider(height: 1),
              const SizedBox(height: 14),

              // Timetable Details Grid
              _buildDetailRow(colors, Icons.calendar_today_rounded, 'Day & Schedule', '$dayOfWeek • $periodName ($periodTime)'),
              const SizedBox(height: 10),
              _buildDetailRow(colors, Icons.meeting_room_rounded, 'Room / Venue', room.isNotEmpty && room != '—' ? 'Room $room' : 'Not assigned'),
              const SizedBox(height: 10),
              _buildDetailRow(
                colors,
                Icons.person_rounded,
                'Faculty Member',
                isSubstituted ? '$effectiveFaculty (Substitute)' : effectiveFaculty,
                isHighlight: isSubstituted,
              ),
              if (academicYear.isNotEmpty && academicYear != '—') ...[
                const SizedBox(height: 10),
                _buildDetailRow(colors, Icons.school_rounded, 'Academic Year', academicYear),
              ],

              // Substitution banner if applicable
              if (isSubstituted) ...[
                const SizedBox(height: 14),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.orange.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: Colors.orange.shade400),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(Icons.swap_horiz_rounded, size: 18, color: Colors.orange.shade800),
                          const SizedBox(width: 6),
                          Text(
                            'Active Faculty Substitution',
                            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: Colors.orange.shade900),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Text(
                        'Regular Faculty: $regularFaculty\\nSubstitute: ${substitution?['substitute_faculty_name'] ?? effectiveFaculty}\\nReason: ${substitution?['reason'] ?? "Official substitution"}',
                        style: TextStyle(fontSize: 12, color: isDark ? Colors.orange.shade200 : Colors.orange.shade900),
                      ),
                    ],
                  ),
                ),
              ],

              // Conflict alert banner if applicable
              if (hasConflict) ...[
                const SizedBox(height: 14),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.red.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: Colors.red.shade400),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(Icons.warning_amber_rounded, size: 18, color: Colors.red.shade700),
                          const SizedBox(width: 6),
                          Text(
                            'Timetable Conflict Alert',
                            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: Colors.red.shade900),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Text(
                        conflictDetail ?? 'Faculty member has simultaneous assignments in this period.',
                        style: TextStyle(fontSize: 12, color: isDark ? Colors.red.shade200 : Colors.red.shade900),
                      ),
                    ],
                  ),
                ),
              ],

              const SizedBox(height: 20),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: () {
                        Navigator.pop(ctx);
                        _openSubstitutionWizard(context);
                      },
                      icon: const Icon(Icons.swap_horiz_rounded, size: 16),
                      label: const Text('Arrange Substitute'),
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(vertical: 12),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  ElevatedButton(
                    onPressed: () => Navigator.pop(ctx),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                      foregroundColor: isDark ? colors.textPrimary : const Color(0xFFFFF8F0),
                      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                    ),
                    child: const Text('Close'),
                  ),
                ],
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildDetailRow(AppColors colors, IconData icon, String label, String value, {bool isHighlight = false}) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 18, color: isHighlight ? Colors.orange.shade800 : colors.textSecondary),
        const SizedBox(width: 10),
        SizedBox(
          width: 110,
          child: Text(
            label,
            style: TextStyle(fontSize: 12, color: colors.textSecondary),
          ),
        ),
        Expanded(
          child: Text(
            value,
            style: TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w600,
              color: isHighlight ? Colors.orange.shade900 : colors.textPrimary,
            ),
          ),
        ),
      ],
    );
  }
"""

# Insert modal before _buildOverviewTab
target_before_overview = "  // TAB 0: OVERVIEW\n  // ───────────────────────────────────────────────────────────────────────────\n  Widget _buildOverviewTab("
assert target_before_overview in code_unix, "target_before_overview not found"
code_unix = code_unix.replace(target_before_overview, modal_code + "\n  " + target_before_overview)

with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(code_unix)

print("Added modal method to hod_dashboard_screen.dart")
