import os

file_path = os.path.join('mobile', 'lib', 'principal', 'screens', 'principal_dashboard_screen.dart')
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace DropdownButtonFormField with DropdownButton wrapped in Container for maximum reactivity and clean styling
# 1. Dept dropdown
old_dept_dropdown = """                              DropdownButtonFormField<String>(
                                isExpanded: true,
                                value: deptsList.contains(_customReportDept) ? _customReportDept : deptsList.first,
                                decoration: InputDecoration(
                                  contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: colors.border)),
                                  enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: colors.border)),
                                ),
                                items: deptsList.map((d) => DropdownMenuItem(value: d, child: Text(d, overflow: TextOverflow.ellipsis))).toList(),
                                onChanged: (_customReportScope == "college") ? null : (val) {
                                  if (val != null) {
                                    setState(() {
                                      _customReportDept = val;
                                      _customReportClassId = null; // Clear invalid class on dept change
                                    });
                                  }
                                },
                              ),"""

new_dept_dropdown = """                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                                decoration: BoxDecoration(
                                  border: Border.all(color: colors.border),
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: DropdownButtonHideUnderline(
                                  child: DropdownButton<String>(
                                    isExpanded: true,
                                    value: deptsList.contains(_customReportDept) ? _customReportDept : deptsList.first,
                                    items: deptsList.map((d) => DropdownMenuItem(value: d, child: Text(d, overflow: TextOverflow.ellipsis))).toList(),
                                    onChanged: (_customReportScope == "college") ? null : (val) {
                                      if (val != null) {
                                        setState(() {
                                          _customReportDept = val;
                                          _customReportClassId = null; // Clear invalid class on dept change
                                        });
                                      }
                                    },
                                  ),
                                ),
                              ),"""

# 2. Class dropdown
old_class_dropdown = """                              DropdownButtonFormField<int?>(
                                isExpanded: true,
                                value: _customReportClassId,
                                decoration: InputDecoration(
                                  contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: colors.border)),
                                  enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: colors.border)),
                                ),
                                items: [
                                  const DropdownMenuItem<int?>(value: null, child: Text("All Classes / Sections")),
                                  ...filteredClasses.map((c) => DropdownMenuItem<int?>(
                                    value: c["id"] as int,
                                    child: Text(c["name"]?.toString() ?? "Class ${c['id']}", overflow: TextOverflow.ellipsis),
                                  )),
                                ],
                                onChanged: (_customReportScope != "class") ? null : (val) {
                                  setState(() => _customReportClassId = val);
                                },
                              ),"""

new_class_dropdown = """                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                                decoration: BoxDecoration(
                                  border: Border.all(color: colors.border),
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: DropdownButtonHideUnderline(
                                  child: DropdownButton<int?>(
                                    isExpanded: true,
                                    value: _customReportClassId,
                                    items: [
                                      const DropdownMenuItem<int?>(value: null, child: Text("All Classes / Sections")),
                                      ...filteredClasses.map((c) => DropdownMenuItem<int?>(
                                        value: c["id"] as int,
                                        child: Text(c["name"]?.toString() ?? "Class ${c['id']}", overflow: TextOverflow.ellipsis),
                                      )),
                                    ],
                                    onChanged: (_customReportScope != "class") ? null : (val) {
                                      setState(() => _customReportClassId = val);
                                    },
                                  ),
                                ),
                              ),"""

# 3. Year dropdown
old_year_dropdown = """                              DropdownButtonFormField<String>(
                                isExpanded: true,
                                value: _customReportYear,
                                decoration: InputDecoration(
                                  contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: colors.border)),
                                  enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: colors.border)),
                                ),
                                items: const [
                                  DropdownMenuItem(value: "All Years", child: Text("All Years")),
                                  DropdownMenuItem(value: "1st Year", child: Text("1st Year")),
                                  DropdownMenuItem(value: "2nd Year", child: Text("2nd Year")),
                                  DropdownMenuItem(value: "3rd Year", child: Text("3rd Year")),
                                  DropdownMenuItem(value: "4th Year", child: Text("4th Year")),
                                ],
                                onChanged: (val) {
                                  if (val != null) setState(() => _customReportYear = val);
                                },
                              ),"""

new_year_dropdown = """                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                                decoration: BoxDecoration(
                                  border: Border.all(color: colors.border),
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: DropdownButtonHideUnderline(
                                  child: DropdownButton<String>(
                                    isExpanded: true,
                                    value: _customReportYear,
                                    items: const [
                                      DropdownMenuItem(value: "All Years", child: Text("All Years")),
                                      DropdownMenuItem(value: "1st Year", child: Text("1st Year")),
                                      DropdownMenuItem(value: "2nd Year", child: Text("2nd Year")),
                                      DropdownMenuItem(value: "3rd Year", child: Text("3rd Year")),
                                      DropdownMenuItem(value: "4th Year", child: Text("4th Year")),
                                    ],
                                    onChanged: (val) {
                                      if (val != null) setState(() => _customReportYear = val);
                                    },
                                  ),
                                ),
                              ),"""

# 4. Status dropdown
old_status_dropdown = """                              DropdownButtonFormField<String>(
                                isExpanded: true,
                                value: _customReportStatus,
                                decoration: InputDecoration(
                                  contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: colors.border)),
                                  enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: colors.border)),
                                ),
                                items: const [
                                  DropdownMenuItem(value: "All Statuses", child: Text("All Statuses")),
                                  DropdownMenuItem(value: "Present", child: Text("Present Only")),
                                  DropdownMenuItem(value: "Absent", child: Text("Absent Only")),
                                ],
                                onChanged: (val) {
                                  if (val != null) setState(() => _customReportStatus = val);
                                },
                              ),"""

new_status_dropdown = """                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                                decoration: BoxDecoration(
                                  border: Border.all(color: colors.border),
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: DropdownButtonHideUnderline(
                                  child: DropdownButton<String>(
                                    isExpanded: true,
                                    value: _customReportStatus,
                                    items: const [
                                      DropdownMenuItem(value: "All Statuses", child: Text("All Statuses")),
                                      DropdownMenuItem(value: "Present", child: Text("Present Only")),
                                      DropdownMenuItem(value: "Absent", child: Text("Absent Only")),
                                    ],
                                    onChanged: (val) {
                                      if (val != null) setState(() => _customReportStatus = val);
                                    },
                                  ),
                                ),
                              ),"""

# Replace in content
c_norm = content.replace('\r\n', '\n')
for old, new in [
    (old_dept_dropdown.replace('\r\n', '\n'), new_dept_dropdown),
    (old_class_dropdown.replace('\r\n', '\n'), new_class_dropdown),
    (old_year_dropdown.replace('\r\n', '\n'), new_year_dropdown),
    (old_status_dropdown.replace('\r\n', '\n'), new_status_dropdown),
]:
    assert old in c_norm, "Old dropdown not found in file"
    c_norm = c_norm.replace(old, new, 1)

# Remove unused _isLoadingReportOptions field or use it
c_norm = c_norm.replace("  bool _isLoadingReportOptions = false;\n", "")
c_norm = c_norm.replace("setState(() => _isLoadingReportOptions = true);", "")
c_norm = c_norm.replace("_isLoadingReportOptions = false;", "")
c_norm = c_norm.replace("setState(() => _isLoadingReportOptions = false);", "")

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(c_norm)

print("Updated dropdowns to DropdownButton with clean Container styling!")
