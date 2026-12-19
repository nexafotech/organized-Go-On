file_path = 'mobile/lib/principal/screens/principal_dashboard_screen.dart'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

old_block_start = "          // College Attendance Banner\n          Container(\n            padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 20),"
start_pos = content.find(old_block_start)
assert start_pos != -1, "old_block_start not found"

# Find the end of _buildDepartmentSummaryTile by looking for where _buildDepartmentsTab begins
dept_tab_pos = content.find('Widget _buildDepartmentsTab')
assert dept_tab_pos != -1, "_buildDepartmentsTab not found"

# The module 2 comment is right above it
mod2_idx = content.rfind('// Module 2: Department Oversight', start_pos, dept_tab_pos)
assert mod2_idx != -1, "mod2_idx not found"
# find the start of the comment block above mod2
comment_start = content.rfind('  //', start_pos, mod2_idx)
end_pos = comment_start

new_block = """          // College Attendance Hero Banner (High-Contrast Theme-Adaptive)
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 20),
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
                color: colors.isDark ? colors.borderSubtle : Colors.transparent,
                width: 1,
              ),
              boxShadow: [
                BoxShadow(
                  color: Colors.black.withValues(alpha: colors.isDark ? 0.35 : 0.12),
                  blurRadius: 16,
                  offset: const Offset(0, 5),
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
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                        decoration: BoxDecoration(
                          color: colors.heroChip,
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Text(
                          "COLLEGE TODAY'S ATTENDANCE",
                          style: TextStyle(
                            color: colors.onHero,
                            fontSize: 10.5,
                            fontWeight: FontWeight.w800,
                            letterSpacing: 0.8,
                          ),
                        ),
                      ),
                      const SizedBox(height: 10),
                      Text(
                        (metrics != null && metrics.todaySessionsCount > 0)
                            ? '${metrics.overallAttendanceRate.toStringAsFixed(1)}%'
                            : (metrics != null ? 'No Sessions Today' : '--'),
                        style: TextStyle(
                          color: colors.onHero,
                          fontSize: 30,
                          fontWeight: FontWeight.w800,
                          letterSpacing: -0.6,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        '${metrics?.todaySessionsCount ?? 0} class sessions held across campus today',
                        style: TextStyle(
                          color: colors.onHeroSecondary,
                          fontSize: 13,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ],
                  ),
                ),
                Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: colors.heroChip,
                    shape: BoxShape.circle,
                  ),
                  child: Icon(Icons.school_rounded, color: colors.onHero, size: 36),
                ),
              ],
            ),
          ),
          const SizedBox(height: 18),

          // 4 Main Executive KPI Cards
          GridView.count(
            crossAxisCount: MediaQuery.of(context).size.width > 900 ? 4 : (MediaQuery.of(context).size.width > 600 ? 2 : 2),
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            crossAxisSpacing: 14,
            mainAxisSpacing: 14,
            childAspectRatio: MediaQuery.of(context).size.width > 900 ? 1.85 : (MediaQuery.of(context).size.width > 600 ? 1.65 : 1.55),
            children: [
              _buildMetricCard(context, 'Total Students', '${metrics?.totalStudents ?? 0}', Icons.groups_rounded, const Color(0xFF0284C7), 'Active Enrolled'),
              _buildMetricCard(context, 'Total Faculty', '${metrics?.totalFaculty ?? 0}', Icons.badge_rounded, const Color(0xFF7C3AED), 'Teaching & Staff'),
              _buildMetricCard(context, 'Departments', '${metrics?.totalDepartments ?? 0}', Icons.apartment_rounded, const Color(0xFF16A34A), 'Academic Wings'),
              _buildMetricCard(context, 'Class Sections', '${metrics?.totalClasses ?? 0}', Icons.class_outlined, const Color(0xFFE65100), 'Active Batches'),
            ],
          ),
          const SizedBox(height: 22),

          // Alerts & Action Required
          if ((data?.shortageClassesCount ?? 0) > 0)
            Container(
              margin: const EdgeInsets.only(bottom: 20),
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: const Color(0xFFE65100).withValues(alpha: 0.1),
                border: Border.all(color: const Color(0xFFE65100).withValues(alpha: 0.3)),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Row(
                children: [
                  const Icon(Icons.warning_amber_rounded, color: Color(0xFFE65100), size: 28),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Executive Alerts Requiring Attention',
                          style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: Color(0xFFE65100)),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          '${data?.shortageClassesCount ?? 0} classes below 75% attendance threshold',
                          style: TextStyle(fontSize: 12, color: colors.textSecondary),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),

          // Department Breakdown Section
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Department Summaries',
                style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold, color: colors.textPrimary),
              ),
              TextButton.icon(
                onPressed: () => _tabController.animateTo(1),
                icon: const Icon(Icons.arrow_forward_rounded, size: 16),
                label: const Text('View All Departments'),
              ),
            ],
          ),
          const SizedBox(height: 10),

          if (data?.departments.isEmpty ?? true)
            Container(
              padding: const EdgeInsets.symmetric(vertical: 36, horizontal: 16),
              decoration: BoxDecoration(
                color: colors.surface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: colors.borderSubtle),
              ),
              child: Center(
                child: Column(
                  children: [
                    Icon(Icons.corporate_fare_outlined, size: 40, color: colors.textSecondary.withValues(alpha: 0.5)),
                    const SizedBox(height: 10),
                    Text('No department data available.', style: TextStyle(color: colors.textSecondary, fontSize: 14)),
                  ],
                ),
              ),
            )
          else
            ...data!.departments.map((d) => _buildDepartmentSummaryTile(context, d, hasSessionsToday: (metrics?.todaySessionsCount ?? 0) > 0)),
        ],
      ),
    );
  }

  Widget _buildMetricCard(BuildContext context, String label, String value, IconData icon, Color accent, String subtitle) {
    final colors = context.colors;
    final isDark = colors.isDark;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: colors.border.withValues(alpha: isDark ? 0.6 : 0.8)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: isDark ? 0.25 : 0.04),
            blurRadius: 10,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                child: Text(
                  label,
                  style: TextStyle(
                    color: colors.textSecondary,
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              Container(
                padding: const EdgeInsets.all(7),
                decoration: BoxDecoration(
                  color: accent.withValues(alpha: isDark ? 0.22 : 0.12),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Icon(icon, color: accent, size: 19),
              ),
            ],
          ),
          Text(
            value,
            style: TextStyle(
              color: colors.textPrimary,
              fontSize: 28,
              fontWeight: FontWeight.w800,
              letterSpacing: -0.6,
            ),
          ),
          Row(
            children: [
              Container(
                width: 6,
                height: 6,
                decoration: BoxDecoration(
                  color: accent,
                  shape: BoxShape.circle,
                ),
              ),
              const SizedBox(width: 6),
              Text(
                subtitle,
                style: TextStyle(
                  color: colors.textSecondary.withValues(alpha: 0.85),
                  fontSize: 11.5,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildDeptStatChip(IconData icon, String text, AppColors colors) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 14, color: colors.textSecondary),
        const SizedBox(width: 5),
        Text(
          text,
          style: TextStyle(
            fontSize: 12,
            fontWeight: FontWeight.w600,
            color: colors.textPrimary,
          ),
        ),
      ],
    );
  }

  Widget _buildDepartmentSummaryTile(BuildContext context, DepartmentSummaryItem d, {bool hasSessionsToday = true}) {
    final colors = context.colors;
    final isDark = colors.isDark;
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: colors.border.withValues(alpha: isDark ? 0.6 : 0.8)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: isDark ? 0.25 : 0.04),
            blurRadius: 10,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: () {
            _tabController.animateTo(1);
            _showDepartmentDetailDialog(context, d.department);
          },
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.center,
                  children: [
                    Container(
                      width: 42,
                      height: 42,
                      decoration: BoxDecoration(
                        color: colors.primary.withValues(alpha: isDark ? 0.18 : 0.10),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(
                          color: colors.primary.withValues(alpha: isDark ? 0.35 : 0.18),
                          width: 1,
                        ),
                      ),
                      child: Icon(Icons.apartment_rounded, color: isDark ? colors.primary : colors.heroRaised, size: 22),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            d.department,
                            style: TextStyle(
                              fontWeight: FontWeight.bold,
                              fontSize: 15,
                              color: colors.textPrimary,
                              letterSpacing: -0.2,
                            ),
                          ),
                          const SizedBox(height: 3),
                          Row(
                            children: [
                              Icon(Icons.person_pin_rounded, size: 14, color: colors.textSecondary),
                              const SizedBox(width: 4),
                              Text(
                                'HOD: ${d.hodName}',
                                style: TextStyle(
                                  fontSize: 12.5,
                                  color: colors.textSecondary,
                                  fontWeight: FontWeight.w500,
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    // Attendance / Activity Status Pill
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      decoration: BoxDecoration(
                        color: !hasSessionsToday
                            ? (isDark ? colors.surfaceElevated : colors.surfaceMuted)
                            : (d.todayAttendanceRate >= 75.0 ? const Color(0xFF16A34A) : const Color(0xFFE65100)).withValues(alpha: isDark ? 0.22 : 0.14),
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(
                          color: !hasSessionsToday
                              ? colors.borderSubtle
                              : (d.todayAttendanceRate >= 75.0 ? const Color(0xFF16A34A) : const Color(0xFFE65100)).withValues(alpha: 0.4),
                        ),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            !hasSessionsToday
                                ? Icons.event_available_outlined
                                : (d.todayAttendanceRate >= 75.0 ? Icons.check_circle_rounded : Icons.info_outline_rounded),
                            size: 13,
                            color: !hasSessionsToday
                                ? colors.textSecondary
                                : (d.todayAttendanceRate >= 75.0 ? const Color(0xFF16A34A) : const Color(0xFFE65100)),
                          ),
                          const SizedBox(width: 5),
                          Text(
                            !hasSessionsToday ? 'No Sessions Today' : '${d.todayAttendanceRate.toStringAsFixed(1)}% Active',
                            style: TextStyle(
                              color: !hasSessionsToday
                                  ? colors.textSecondary
                                  : (d.todayAttendanceRate >= 75.0 ? const Color(0xFF16A34A) : const Color(0xFFE65100)),
                              fontSize: 12,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                // Metrics chips bar
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  decoration: BoxDecoration(
                    color: isDark ? colors.surfaceElevated.withValues(alpha: 0.5) : colors.surfaceMuted.withValues(alpha: 0.5),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Row(
                    children: [
                      _buildDeptStatChip(Icons.badge_outlined, '${d.facultyCount} Faculty', colors),
                      const SizedBox(width: 16),
                      _buildDeptStatChip(Icons.groups_outlined, '${d.studentCount} Students', colors),
                      const SizedBox(width: 16),
                      _buildDeptStatChip(Icons.school_outlined, '${d.classCount} Classes', colors),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

"""

updated_content = content[:start_pos] + new_block + content[end_pos:]

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(updated_content)

print("Updated principal overview successfully!")
