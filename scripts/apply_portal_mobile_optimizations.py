import os

principal_path = r"e:\originalam\mobile\lib\principal\screens\principal_dashboard_screen.dart"
with open(principal_path, 'r', encoding='utf-8') as f:
    p_content = f.read()

# 1. Fix TabBar height
p_content = p_content.replace(
    'preferredSize: const Size.fromHeight(48),',
    'preferredSize: const Size.fromHeight(62),'
)

# 2. Fix Department Summaries Row clipping
old_dept_row = """          // Department Breakdown Section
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
          ),"""

new_dept_row = """          // Department Breakdown Section
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                child: Text(
                  'Department Summaries',
                  style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold, color: colors.textPrimary),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              TextButton.icon(
                onPressed: () => _tabController.animateTo(1),
                icon: const Icon(Icons.arrow_forward_rounded, size: 16),
                label: const Text('View All'),
                style: TextButton.styleFrom(
                  visualDensity: VisualDensity.compact,
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                ),
              ),
            ],
          ),"""

if old_dept_row in p_content:
    p_content = p_content.replace(old_dept_row, new_dept_row)
    print("Fixed Department Summaries row in principal_dashboard_screen.dart")
else:
    # try with normalized newlines
    norm_old = old_dept_row.replace('\r\n', '\n')
    norm_content = p_content.replace('\r\n', '\n')
    if norm_old in norm_content:
        norm_content = norm_content.replace(norm_old, new_dept_row.replace('\r\n', '\n'))
        p_content = norm_content
        print("Fixed Department Summaries row (normalized) in principal_dashboard_screen.dart")
    else:
        print("WARNING: Could not find old_dept_row in principal_dashboard_screen.dart")

# 3. Fix Faculty Members count header
p_content = p_content.replace(
"""                              Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Text(
                                    'Faculty Members (${(detail['faculty'] as List? ?? []).length})',
                                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: colors.textPrimary),
                                  ),
                                  Text('Assigned subjects & sections', style: TextStyle(fontSize: 11, color: colors.textSecondary)),
                                ],
                              ),""",
"""                              Wrap(
                                alignment: WrapAlignment.spaceBetween,
                                crossAxisAlignment: WrapCrossAlignment.center,
                                spacing: 8,
                                runSpacing: 4,
                                children: [
                                  Text(
                                    'Faculty Members (${(detail['faculty'] as List? ?? []).length})',
                                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: colors.textPrimary),
                                  ),
                                  Text('Assigned subjects & sections', style: TextStyle(fontSize: 11, color: colors.textSecondary)),
                                ],
                              ),"""
)

# 4. Fix Detailed Student Attendance Logs header
p_content = p_content.replace(
"""              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text("Detailed Student Attendance Logs (${records.length} Records)", style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: colors.textPrimary)),
                  if (records.length > 50)
                    Text("Showing preview of all records", style: TextStyle(fontSize: 12, color: colors.textSecondary, fontStyle: FontStyle.italic)),
                ],
              ),""",
"""              Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: 8,
                runSpacing: 4,
                children: [
                  Text("Detailed Student Attendance Logs (${records.length} Records)", style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13.5, color: colors.textPrimary)),
                  if (records.length > 50)
                    Text("Showing preview of all records", style: TextStyle(fontSize: 11.5, color: colors.textSecondary, fontStyle: FontStyle.italic)),
                ],
              ),"""
)

with open(principal_path, 'w', encoding='utf-8') as f:
    f.write(p_content)

print("Saved principal_dashboard_screen.dart optimizations!")

# NOW HOD DASHBOARD
hod_path = r"e:\originalam\mobile\lib\hod\screens\hod_dashboard_screen.dart"
with open(hod_path, 'r', encoding='utf-8') as f:
    h_content = f.read()

# 1. Fix HOD Substitutions Header Wrap
h_content = h_content.replace(
"""            Row(

            mainAxisAlignment: MainAxisAlignment.spaceBetween,

            children: [

              Text('Substitutions', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: colors.textPrimary)),

              ElevatedButton.icon(""",
"""            Wrap(

            alignment: WrapAlignment.spaceBetween,

            crossAxisAlignment: WrapCrossAlignment.center,

            spacing: 8,

            runSpacing: 6,

            children: [

              Text('Substitutions', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: colors.textPrimary)),

              ElevatedButton.icon("""
)

# 2. Fix HOD Support Tickets Header Wrap
h_content = h_content.replace(
"""          child: Row(

            mainAxisAlignment: MainAxisAlignment.spaceBetween,

            children: [

              Text('Support Tickets', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: colors.textPrimary)),

              ElevatedButton.icon(""",
"""          child: Wrap(

            alignment: WrapAlignment.spaceBetween,

            crossAxisAlignment: WrapCrossAlignment.center,

            spacing: 8,

            runSpacing: 6,

            children: [

              Text('Support Tickets', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: colors.textPrimary)),

              ElevatedButton.icon("""
)

# 3. Fix HOD Detailed Attendance Records Wrap
h_content = h_content.replace(
"""        Row(

          mainAxisAlignment: MainAxisAlignment.spaceBetween,

          children: [

            Text('Detailed Attendance Records ($recordsCount records)', style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: colors.textPrimary)),

            if (recordsCount > 50)

              Text('Showing first 50 records in preview', style: TextStyle(fontSize: 11, fontStyle: FontStyle.italic, color: colors.textSecondary)),

          ],

        ),""",
"""        Wrap(

          alignment: WrapAlignment.spaceBetween,

          crossAxisAlignment: WrapCrossAlignment.center,

          spacing: 8,

          runSpacing: 4,

          children: [

            Text('Detailed Attendance Records ($recordsCount records)', style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: colors.textPrimary)),

            if (recordsCount > 50)

              Text('Showing first 50 records in preview', style: TextStyle(fontSize: 11, fontStyle: FontStyle.italic, color: colors.textSecondary)),

          ],

        ),"""
)

with open(hod_path, 'w', encoding='utf-8') as f:
    f.write(h_content)

print("Saved hod_dashboard_screen.dart optimizations!")
