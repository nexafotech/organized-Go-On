import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def patch_faculty_dashboard():
    path = os.path.join(BASE_DIR, "mobile", "lib", "faculty", "screens", "faculty_dashboard_screen.dart")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Replace CaviarDreams in header and detail views
    old_font_1 = """                // Faculty User Name in Caviar Dreams Font
                Text(
                  facultyName,
                  style: TextStyle(
                    fontFamily: 'CaviarDreams',
                    fontFamilyFallback: const ['sans-serif'],
                    color: colors.textPrimary,
                    fontSize: 26,
                    fontWeight: FontWeight.bold,
                    letterSpacing: 0.2,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),"""
    new_font_1 = """                // Faculty User Name in Clean Sans-Serif Typography
                Text(
                  facultyName,
                  style: TextStyle(
                    color: colors.textPrimary,
                    fontSize: 24,
                    fontWeight: FontWeight.w800,
                    letterSpacing: -0.3,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),"""
    if old_font_1 in content:
        content = content.replace(old_font_1, new_font_1)
        print("Patched faculty header font.")
    else:
        # Regex fallback
        content = re.sub(
            r"fontFamily:\s*'CaviarDreams',\s*fontFamilyFallback:\s*const\s*\['sans-serif'\],",
            "",
            content
        )
        print("Regex patched CaviarDreams in faculty dashboard.")

    # 2. Remove redundant full-width OutlinedButton "View Timetable →"
    redundant_btn_pattern = re.compile(
        r'\s*// Compact "View Timetable →" Action Button\s*'
        r'SizedBox\(\s*width:\s*double\.infinity,\s*child:\s*OutlinedButton\.icon\([\s\S]*?navigateToTimetable,\s*\),\s*\),\s*const SizedBox\(height: AppSpacing\.md\),',
        re.MULTILINE
    )
    if redundant_btn_pattern.search(content):
        content = redundant_btn_pattern.sub('', content)
        print("Removed redundant full-width View Timetable button.")
    else:
        print("Warning: Redundant button pattern not matched.")

    # 3. Responsive maxWidth: change 1080.0 to 880.0 for balanced desktop reading
    content = content.replace("maxWidth: 1080.0", "maxWidth: 880.0")

    # 4. Padding for bottom nav clearance
    content = content.replace(
        "padding: const EdgeInsets.fromLTRB(\n                  AppSpacing.md, AppSpacing.sm, AppSpacing.md, 110),",
        "padding: const EdgeInsets.fromLTRB(\n                  AppSpacing.md, AppSpacing.sm, AppSpacing.md, 130),"
    )

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Saved faculty_dashboard_screen.dart")

def patch_student_dashboard():
    path = os.path.join(BASE_DIR, "mobile", "lib", "student", "screens", "student_dashboard_screen.dart")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    content = re.sub(
        r"fontFamily:\s*'CaviarDreams',\s*fontFamilyFallback:\s*const\s*\['sans-serif'\],",
        "",
        content
    )
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Saved student_dashboard_screen.dart")

def patch_go_on_brand():
    path = os.path.join(BASE_DIR, "mobile", "lib", "widgets", "common", "go_on_brand.dart")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    content = content.replace("fontFamily: 'CaviarDreams',", "")
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Saved go_on_brand.dart")

def patch_principal_dashboard():
    path = os.path.join(BASE_DIR, "mobile", "lib", "principal", "screens", "principal_dashboard_screen.dart")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update GridView childAspectRatio from 1.4 to 2.2 on desktop
    content = content.replace(
        "crossAxisCount: MediaQuery.of(context).size.width > 600 ? 4 : 2,\n            shrinkWrap: true,\n            physics: const NeverScrollableScrollPhysics(),\n            crossAxisSpacing: 12,\n            mainAxisSpacing: 12,\n            childAspectRatio: 1.4,",
        "crossAxisCount: MediaQuery.of(context).size.width > 600 ? 4 : 2,\n            shrinkWrap: true,\n            physics: const NeverScrollableScrollPhysics(),\n            crossAxisSpacing: 14,\n            mainAxisSpacing: 14,\n            childAspectRatio: MediaQuery.of(context).size.width > 600 ? 2.2 : 1.5,"
    )

    # 2. Upgrade _buildMetricCard
    old_metric_card = """  Widget _buildMetricCard(BuildContext context, String label, String value, IconData icon, Color accent) {
    final colors = context.colors;
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: colors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(label, style: TextStyle(color: colors.textSecondary, fontSize: 13, fontWeight: FontWeight.w500)),
              Icon(icon, color: accent, size: 20),
            ],
          ),
          Text(value, style: TextStyle(color: colors.textPrimary, fontSize: 24, fontWeight: FontWeight.bold)),
        ],
      ),
    );
  }"""

    new_metric_card = """  Widget _buildMetricCard(BuildContext context, String label, String value, IconData icon, Color accent) {
    final colors = context.colors;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: colors.border.withValues(alpha: 0.8)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: colors.isDark ? 0.2 : 0.04),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: MainAxisAlignment.center,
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
                padding: const EdgeInsets.all(6),
                decoration: BoxDecoration(
                  color: accent.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Icon(icon, color: accent, size: 18),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            value,
            style: TextStyle(
              color: colors.textPrimary,
              fontSize: 26,
              fontWeight: FontWeight.w800,
              letterSpacing: -0.5,
            ),
          ),
        ],
      ),
    );
  }"""
    if old_metric_card in content:
        content = content.replace(old_metric_card, new_metric_card)
        print("Replaced _buildMetricCard.")
    else:
        print("Warning: old_metric_card string not exactly matched.")

    # 3. Constrain TabBarView body with maxWidth: 1100
    old_body = """      body: principalService.isLoading && principalService.dashboardData == null
          ? const Center(child: CircularProgressIndicator())
          : TabBarView(
              controller: _tabController,
              children: [
                _buildOverviewTab(context, principalService),
                _buildDepartmentsTab(context, principalService),
                _buildAttendanceTab(context, principalService),
                _buildReportsTab(context, principalService),
                _buildAnnouncementsTab(context, principalService),
                _buildSupportTab(context, principalService),
              ],
            ),"""

    new_body = """      body: principalService.isLoading && principalService.dashboardData == null
          ? const Center(child: CircularProgressIndicator())
          : Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1100),
                child: TabBarView(
                  controller: _tabController,
                  children: [
                    _buildOverviewTab(context, principalService),
                    _buildDepartmentsTab(context, principalService),
                    _buildAttendanceTab(context, principalService),
                    _buildReportsTab(context, principalService),
                    _buildAnnouncementsTab(context, principalService),
                    _buildSupportTab(context, principalService),
                  ],
                ),
              ),
            ),"""

    if old_body in content:
        content = content.replace(old_body, new_body)
        print("Constrained TabBarView body.")
    else:
        print("Warning: old_body not matched.")

    # 4. TabBar in AppBar bottom: Center with ConstrainedBox
    old_bottom = """        bottom: TabBar(
          controller: _tabController,
          isScrollable: true,
          tabAlignment: TabAlignment.start,
          indicatorColor: colors.primary,
          labelColor: colors.primary,
          unselectedLabelColor: colors.textSecondary,
          tabs: [
            const Tab(icon: Icon(Icons.dashboard_outlined), text: 'Overview'),
            const Tab(icon: Icon(Icons.corporate_fare_outlined), text: 'Departments'),
            const Tab(icon: Icon(Icons.how_to_reg_outlined), text: 'Attendance'),
            const Tab(icon: Icon(Icons.picture_as_pdf_outlined), text: 'Reports'),
            const Tab(icon: Icon(Icons.campaign_outlined), text: 'Announcements'),
            Tab(
              icon: Badge(
                isLabelVisible: principalService.openTicketsCount > 0,
                label: Text('${principalService.openTicketsCount}'),
                child: const Icon(Icons.headset_mic_outlined),
              ),
              text: 'Support',
            ),
          ],
        ),"""

    new_bottom = """        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(48),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 1100),
              child: TabBar(
                controller: _tabController,
                isScrollable: true,
                tabAlignment: TabAlignment.start,
                indicatorColor: colors.primary,
                labelColor: colors.primary,
                unselectedLabelColor: colors.textSecondary,
                tabs: [
                  const Tab(icon: Icon(Icons.dashboard_outlined), text: 'Overview'),
                  const Tab(icon: Icon(Icons.corporate_fare_outlined), text: 'Departments'),
                  const Tab(icon: Icon(Icons.how_to_reg_outlined), text: 'Attendance'),
                  const Tab(icon: Icon(Icons.picture_as_pdf_outlined), text: 'Reports'),
                  const Tab(icon: Icon(Icons.campaign_outlined), text: 'Announcements'),
                  Tab(
                    icon: Badge(
                      isLabelVisible: principalService.openTicketsCount > 0,
                      label: Text('${principalService.openTicketsCount}'),
                      child: const Icon(Icons.headset_mic_outlined),
                    ),
                    text: 'Support',
                  ),
                ],
              ),
            ),
          ),
        ),"""

    if old_bottom in content:
        content = content.replace(old_bottom, new_bottom)
        print("Centered TabBar bottom in AppBar.")
    else:
        print("Warning: old_bottom not matched.")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Saved principal_dashboard_screen.dart")

if __name__ == "__main__":
    patch_faculty_dashboard()
    patch_student_dashboard()
    patch_go_on_brand()
    patch_principal_dashboard()
