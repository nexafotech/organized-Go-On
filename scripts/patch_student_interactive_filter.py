with open("mobile/lib/student/screens/student_dashboard_screen.dart", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Add _dailyFilter to state
old_state = """class _StudentDashboardScreenState extends State<StudentDashboardScreen> {
  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();
  final ScrollController _dashboardScrollController = ScrollController();
  int _currentIndex = 0;
  bool _showOnlyPast5Days = true;"""

new_state = """class _StudentDashboardScreenState extends State<StudentDashboardScreen> {
  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();
  final ScrollController _dashboardScrollController = ScrollController();
  int _currentIndex = 0;
  bool _showOnlyPast5Days = true;
  String _dailyFilter = 'ALL'; // 'ALL', 'FULL', 'HALF', 'PARTIAL'"""

assert old_state in content, "old_state not found"
content = content.replace(old_state, new_state)

# 2. Add filter automation triggers to _onAutomationFeature
old_feat = """    } else if (feat == 'SHOW_5_DAYS') {
      setState(() {
        _showOnlyPast5Days = true;
      });
    }"""

new_feat = """    } else if (feat == 'SHOW_5_DAYS') {
      setState(() {
        _showOnlyPast5Days = true;
      });
    } else if (feat == 'FILTER_FULL') {
      setState(() {
        _dailyFilter = 'FULL';
      });
    } else if (feat == 'FILTER_HALF') {
      setState(() {
        _dailyFilter = 'HALF';
      });
    } else if (feat == 'FILTER_PARTIAL') {
      setState(() {
        _dailyFilter = 'PARTIAL';
      });
    } else if (feat == 'FILTER_ALL') {
      setState(() {
        _dailyFilter = 'ALL';
      });
    }"""

assert old_feat in content, "old_feat not found"
content = content.replace(old_feat, new_feat)

# 3. Update the builder for daily attendance history with filter logic and interactive summary bar
old_builder_section = """                Builder(
                  builder: (context) {
                    final allEntries =
                        List<DateWiseEntryModel>.from(studentService.dateWise)
                          ..sort((a, b) => b.date.compareTo(a.date));
                    final displayEntries = _showOnlyPast5Days
                        ? allEntries.take(5).toList()
                        : allEntries;
                    final hasMoreThan5 = allEntries.length > 5;"""

new_builder_section = """                Builder(
                  builder: (context) {
                    final allEntries =
                        List<DateWiseEntryModel>.from(studentService.dateWise)
                          ..sort((a, b) => b.date.compareTo(a.date));

                    List<DateWiseEntryModel> filtered = allEntries;
                    if (_dailyFilter == 'FULL') {
                      filtered = allEntries.where((e) {
                        final nm = (e.dailyResult ?? '').toUpperCase();
                        return nm.contains('FULL') && nm.contains('PRESENT');
                      }).toList();
                    } else if (_dailyFilter == 'HALF') {
                      filtered = allEntries.where((e) {
                        final nm = (e.dailyResult ?? '').toUpperCase();
                        return nm.contains('HALF');
                      }).toList();
                    } else if (_dailyFilter == 'PARTIAL') {
                      filtered = allEntries.where((e) {
                        final nm = (e.dailyResult ?? '').toUpperCase();
                        return nm.contains('PARTIAL');
                      }).toList();
                    }

                    final displayEntries = (_showOnlyPast5Days && _dailyFilter == 'ALL')
                        ? filtered.take(5).toList()
                        : filtered;
                    final hasMoreThan5 = allEntries.length > 5;"""

assert old_builder_section in content, "old_builder_section not found"
content = content.replace(old_builder_section, new_builder_section)

# 4. Make summary bar items interactive
old_summary_bar = """                              child: Row(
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
                              ),"""

new_summary_bar = """                              child: Row(
                                mainAxisAlignment: MainAxisAlignment.spaceAround,
                                children: [
                                  InkWell(
                                    onTap: () => setState(() => _dailyFilter = _dailyFilter == 'ALL' ? 'ALL' : 'ALL'),
                                    borderRadius: BorderRadius.circular(8),
                                    child: AnimatedContainer(
                                      duration: const Duration(milliseconds: 200),
                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                      decoration: BoxDecoration(
                                        color: _dailyFilter == 'ALL' ? colors.primary.withValues(alpha: 0.15) : Colors.transparent,
                                        borderRadius: BorderRadius.circular(8),
                                        border: Border.all(color: _dailyFilter == 'ALL' ? colors.primary : Colors.transparent, width: 1),
                                      ),
                                      child: Column(
                                        children: [
                                          Text('${allEntries.length}', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: _dailyFilter == 'ALL' ? colors.primary : colors.textPrimary)),
                                          const SizedBox(height: 1),
                                          Text('Recorded', style: TextStyle(fontSize: 10, color: _dailyFilter == 'ALL' ? colors.primary : colors.textSecondary, fontWeight: FontWeight.w600)),
                                        ],
                                      ),
                                    ),
                                  ),
                                  Container(height: 20, width: 1, color: colors.border.withValues(alpha: 0.5)),
                                  InkWell(
                                    onTap: () => setState(() => _dailyFilter = _dailyFilter == 'FULL' ? 'ALL' : 'FULL'),
                                    borderRadius: BorderRadius.circular(8),
                                    child: AnimatedContainer(
                                      duration: const Duration(milliseconds: 200),
                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                      decoration: BoxDecoration(
                                        color: _dailyFilter == 'FULL' ? colors.present.withValues(alpha: 0.15) : Colors.transparent,
                                        borderRadius: BorderRadius.circular(8),
                                        border: Border.all(color: _dailyFilter == 'FULL' ? colors.present : Colors.transparent, width: 1),
                                      ),
                                      child: Column(
                                        children: [
                                          Text('$fDays', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: colors.present)),
                                          const SizedBox(height: 1),
                                          Text('Full Days', style: TextStyle(fontSize: 10, color: _dailyFilter == 'FULL' ? colors.present : colors.textSecondary, fontWeight: FontWeight.w600)),
                                        ],
                                      ),
                                    ),
                                  ),
                                  Container(height: 20, width: 1, color: colors.border.withValues(alpha: 0.5)),
                                  InkWell(
                                    onTap: () => setState(() => _dailyFilter = _dailyFilter == 'HALF' ? 'ALL' : 'HALF'),
                                    borderRadius: BorderRadius.circular(8),
                                    child: AnimatedContainer(
                                      duration: const Duration(milliseconds: 200),
                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                      decoration: BoxDecoration(
                                        color: _dailyFilter == 'HALF' ? const Color(0xFF00B4D8).withValues(alpha: 0.15) : Colors.transparent,
                                        borderRadius: BorderRadius.circular(8),
                                        border: Border.all(color: _dailyFilter == 'HALF' ? const Color(0xFF00B4D8) : Colors.transparent, width: 1),
                                      ),
                                      child: Column(
                                        children: [
                                          Text('$hDays', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: Color(0xFF00B4D8))),
                                          const SizedBox(height: 1),
                                          Text('Half Days', style: TextStyle(fontSize: 10, color: _dailyFilter == 'HALF' ? const Color(0xFF00B4D8) : colors.textSecondary, fontWeight: FontWeight.w600)),
                                        ],
                                      ),
                                    ),
                                  ),
                                  Container(height: 20, width: 1, color: colors.border.withValues(alpha: 0.5)),
                                  InkWell(
                                    onTap: () => setState(() => _dailyFilter = _dailyFilter == 'PARTIAL' ? 'ALL' : 'PARTIAL'),
                                    borderRadius: BorderRadius.circular(8),
                                    child: AnimatedContainer(
                                      duration: const Duration(milliseconds: 200),
                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                      decoration: BoxDecoration(
                                        color: _dailyFilter == 'PARTIAL' ? colors.warning.withValues(alpha: 0.15) : Colors.transparent,
                                        borderRadius: BorderRadius.circular(8),
                                        border: Border.all(color: _dailyFilter == 'PARTIAL' ? colors.warning : Colors.transparent, width: 1),
                                      ),
                                      child: Column(
                                        children: [
                                          Text('$pDays', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: colors.warning)),
                                          const SizedBox(height: 1),
                                          Text('Partial', style: TextStyle(fontSize: 10, color: _dailyFilter == 'PARTIAL' ? colors.warning : colors.textSecondary, fontWeight: FontWeight.w600)),
                                        ],
                                      ),
                                    ),
                                  ),
                                ],
                              ),"""

assert old_summary_bar in content, "old_summary_bar not found"
content = content.replace(old_summary_bar, new_summary_bar)

with open("mobile/lib/student/screens/student_dashboard_screen.dart", "w", encoding="utf-8") as f:
    f.write(content)

print("Successfully added interactive quick-filters to student_dashboard_screen.dart!")
