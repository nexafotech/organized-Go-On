import os

code_custom_report = '''
  // ─────────────────────────────────────────────────────────────────────────
  // Module 5: Custom Attendance Report Methods & Widgets
  // ─────────────────────────────────────────────────────────────────────────

  void _initReportsTab() {
    if (!_hasInitialReportLoad) {
      _hasInitialReportLoad = true;
      _loadReportOptions();
      _generateCustomReportPreview();
    }
  }

  Future<void> _loadReportOptions() async {
    setState(() => _isLoadingReportOptions = true);
    final ps = Provider.of<PrincipalService>(context, listen: false);
    final opts = await ps.fetchReportOptions();
    if (mounted && opts != null) {
      setState(() {
        _customReportOptions = opts;
        _isLoadingReportOptions = false;
        if (opts["default_from_date"] != null) {
          final d = DateTime.tryParse(opts["default_from_date"]);
          if (d != null) _customReportFromDate = d;
        }
        if (opts["default_to_date"] != null) {
          final d = DateTime.tryParse(opts["default_to_date"]);
          if (d != null) _customReportToDate = d;
        }
      });
    } else if (mounted) {
      setState(() => _isLoadingReportOptions = false);
    }
  }

  Future<void> _generateCustomReportPreview() async {
    if (_customReportToDate.isBefore(_customReportFromDate)) {
      setState(() => _customReportDateError = "To Date cannot be earlier than From Date.");
      return;
    }
    setState(() {
      _customReportDateError = null;
      _isGeneratingCustomPreview = true;
      _customReportPreviewError = null;
    });

    final ps = Provider.of<PrincipalService>(context, listen: false);
    final fromStr = "${_customReportFromDate.year}-${_customReportFromDate.month.toString().padLeft(2, '0')}-${_customReportFromDate.day.toString().padLeft(2, '0')}";
    final toStr = "${_customReportToDate.year}-${_customReportToDate.month.toString().padLeft(2, '0')}-${_customReportToDate.day.toString().padLeft(2, '0')}";

    final deptParam = (_customReportScope == "college") ? "All Departments" : _customReportDept;
    final classIdParam = (_customReportScope == "class") ? _customReportClassId : null;

    final res = await ps.fetchCustomReportPreview(
      fromDate: fromStr,
      toDate: toStr,
      department: deptParam,
      year: _customReportYear,
      classId: classIdParam,
      status: _customReportStatus,
    );

    if (mounted) {
      setState(() {
        _isGeneratingCustomPreview = false;
        if (res != null) {
          _customReportPreview = res;
          _customReportPreviewError = null;
        } else {
          _customReportPreviewError = ps.errorMessage ?? "Failed to load report preview.";
        }
      });
    }
  }

  Future<void> _downloadCustomReport(String format) async {
    if (_isExporting) return;
    if (_customReportToDate.isBefore(_customReportFromDate)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("Invalid date range: To Date cannot be earlier than From Date.")),
      );
      return;
    }

    setState(() => _isExporting = true);
    final ps = Provider.of<PrincipalService>(context, listen: false);

    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Row(
        children: [
          const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)),
          const SizedBox(width: 12),
          Text("Generating custom $format report..."),
        ],
      ),
      duration: const Duration(seconds: 2),
    ));

    final fromStr = "${_customReportFromDate.year}-${_customReportFromDate.month.toString().padLeft(2, '0')}-${_customReportFromDate.day.toString().padLeft(2, '0')}";
    final toStr = "${_customReportToDate.year}-${_customReportToDate.month.toString().padLeft(2, '0')}-${_customReportToDate.day.toString().padLeft(2, '0')}";
    final deptParam = (_customReportScope == "college") ? "All Departments" : _customReportDept;
    final classIdParam = (_customReportScope == "class") ? _customReportClassId : null;

    try {
      final bytes = await ps.downloadCustomReportBytes(
        format: format,
        fromDate: fromStr,
        toDate: toStr,
        department: deptParam,
        year: _customReportYear,
        classId: classIdParam,
        status: _customReportStatus,
      );

      if (!mounted) return;

      if (bytes != null && bytes.isNotEmpty) {
        final ext = format == "excel" ? "xlsx" : "pdf";
        final mimeType = format == "excel"
            ? "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            : "application/pdf";
        final dateTag = fromStr == toStr ? fromStr : "${fromStr}_to_$toStr";
        final fileName = "go-On_custom_attendance_${dateTag}.$ext";

        final saveResult = await saveFile(bytes, fileName, mimeType: mimeType);
        if (!mounted) return;

        if (saveResult.success) {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            backgroundColor: const Color(0xFF16A34A),
            content: Text("Report successfully downloaded: ${saveResult.fileName}"),
          ));
        } else {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            backgroundColor: const Color(0xFFDC2626),
            content: Text("Failed to save report: ${saveResult.errorMessage ?? 'Unknown error'}"),
          ));
        }
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text("Failed to download report: Empty response")),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text("Export error: $e")));
      }
    } finally {
      if (mounted) setState(() => _isExporting = false);
    }
  }

  void _resetCustomReportFilters() {
    setState(() {
      _customReportScope = "college";
      _customReportDept = "All Departments";
      _customReportClassId = null;
      _customReportYear = "All Years";
      _customReportStatus = "All Statuses";
      _customReportFromDate = DateTime(2026, 10, 24);
      _customReportToDate = DateTime(2026, 10, 24);
      _customReportDateError = null;
    });
    _generateCustomReportPreview();
  }

  Widget _buildCustomReportSection(BuildContext context, dynamic colors, bool isDark) {
    final opts = _customReportOptions;
    final deptsList = (opts?["departments"] as List? ?? ["All Departments"]).map((e) => e.toString()).toList();
    final allRawClasses = (opts?["classes"] as List? ?? []);

    // Filter classes belonging to selected department
    final filteredClasses = allRawClasses.where((c) {
      if (_customReportDept == "All Departments") return true;
      return (c["department"]?.toString() ?? "") == _customReportDept;
    }).toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: 24),
        Row(
          children: [
            Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                color: colors.hero.withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Icon(Icons.tune, color: colors.textPrimary, size: 20),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    "Custom Attendance Report",
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 18, color: colors.textPrimary),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    "Configure scope, department, class, year of study, and date range for tailored exports.",
                    style: TextStyle(fontSize: 13, color: colors.textSecondary),
                  ),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: 16),

        // Controls Card
        Card(
          color: colors.surface,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14), side: BorderSide(color: colors.border)),
          child: Padding(
            padding: const EdgeInsets.all(18.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // 1. Scope Selector
                Text("Report Scope", style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textSecondary)),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 10,
                  runSpacing: 8,
                  children: [
                    ChoiceChip(
                      label: const Text("College-Wide"),
                      selected: _customReportScope == "college",
                      avatar: const Icon(Icons.account_balance, size: 16),
                      onSelected: (val) {
                        if (val) {
                          setState(() {
                            _customReportScope = "college";
                            _customReportDept = "All Departments";
                            _customReportClassId = null;
                          });
                        }
                      },
                    ),
                    ChoiceChip(
                      label: const Text("Specific Department"),
                      selected: _customReportScope == "department",
                      avatar: const Icon(Icons.business, size: 16),
                      onSelected: (val) {
                        if (val) {
                          setState(() {
                            _customReportScope = "department";
                            _customReportClassId = null;
                            if (_customReportDept == "All Departments" && deptsList.length > 1) {
                              _customReportDept = deptsList[1];
                            }
                          });
                        }
                      },
                    ),
                    ChoiceChip(
                      label: const Text("Specific Class / Section"),
                      selected: _customReportScope == "class",
                      avatar: const Icon(Icons.class_outlined, size: 16),
                      onSelected: (val) {
                        if (val) {
                          setState(() {
                            _customReportScope = "class";
                            if (_customReportDept == "All Departments" && deptsList.length > 1) {
                              _customReportDept = deptsList[1];
                            }
                          });
                        }
                      },
                    ),
                  ],
                ),
                const SizedBox(height: 16),

                // 2. Selectors Grid (Department, Class, Year, Status)
                LayoutBuilder(
                  builder: (ctx, constraints) {
                    final isNarrow = constraints.maxWidth < 600;
                    return Wrap(
                      spacing: 12,
                      runSpacing: 12,
                      children: [
                        // Department Dropdown
                        SizedBox(
                          width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 36) / 4,
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text("Department", style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),
                              const SizedBox(height: 6),
                              DropdownButtonFormField<String>(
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
                              ),
                            ],
                          ),
                        ),

                        // Class / Section Dropdown
                        SizedBox(
                          width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 36) / 4,
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text("Class / Section", style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),
                              const SizedBox(height: 6),
                              DropdownButtonFormField<int?>(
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
                              ),
                            ],
                          ),
                        ),

                        // Year of Study Dropdown
                        SizedBox(
                          width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 36) / 4,
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text("Year of Study", style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),
                              const SizedBox(height: 6),
                              DropdownButtonFormField<String>(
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
                              ),
                            ],
                          ),
                        ),

                        // Attendance Status Dropdown
                        SizedBox(
                          width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 36) / 4,
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text("Attendance Status", style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),
                              const SizedBox(height: 6),
                              DropdownButtonFormField<String>(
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
                              ),
                            ],
                          ),
                        ),
                      ],
                    );
                  },
                ),
                const SizedBox(height: 16),

                // 3. Date Range Selector
                Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text("From Date", style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),
                          const SizedBox(height: 6),
                          OutlinedButton.icon(
                            style: OutlinedButton.styleFrom(
                              alignment: Alignment.centerLeft,
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                              side: BorderSide(color: colors.border),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                            ),
                            icon: Icon(Icons.calendar_month, size: 16, color: colors.primary),
                            label: Text(
                              "${_customReportFromDate.year}-${_customReportFromDate.month.toString().padLeft(2, '0')}-${_customReportFromDate.day.toString().padLeft(2, '0')}",
                              style: TextStyle(fontWeight: FontWeight.w600, color: colors.textPrimary),
                            ),
                            onPressed: () async {
                              final picked = await showDatePicker(
                                context: context,
                                initialDate: _customReportFromDate,
                                firstDate: DateTime(2025),
                                lastDate: DateTime(2030),
                              );
                              if (picked != null) {
                                setState(() {
                                  _customReportFromDate = picked;
                                  if (_customReportToDate.isBefore(_customReportFromDate)) {
                                    _customReportDateError = "To Date cannot be earlier than From Date.";
                                  } else {
                                    _customReportDateError = null;
                                  }
                                });
                              }
                            },
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text("To Date", style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),
                          const SizedBox(height: 6),
                          OutlinedButton.icon(
                            style: OutlinedButton.styleFrom(
                              alignment: Alignment.centerLeft,
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                              side: BorderSide(color: colors.border),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                            ),
                            icon: Icon(Icons.calendar_month, size: 16, color: colors.primary),
                            label: Text(
                              "${_customReportToDate.year}-${_customReportToDate.month.toString().padLeft(2, '0')}-${_customReportToDate.day.toString().padLeft(2, '0')}",
                              style: TextStyle(fontWeight: FontWeight.w600, color: colors.textPrimary),
                            ),
                            onPressed: () async {
                              final picked = await showDatePicker(
                                context: context,
                                initialDate: _customReportToDate,
                                firstDate: DateTime(2025),
                                lastDate: DateTime(2030),
                              );
                              if (picked != null) {
                                setState(() {
                                  _customReportToDate = picked;
                                  if (_customReportToDate.isBefore(_customReportFromDate)) {
                                    _customReportDateError = "To Date cannot be earlier than From Date.";
                                  } else {
                                    _customReportDateError = null;
                                  }
                                });
                              }
                            },
                          ),
                        ],
                      ),
                    ),
                  ],
                ),

                // Date Error Warning
                if (_customReportDateError != null) ...[
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      const Icon(Icons.error_outline, size: 16, color: Color(0xFFDC2626)),
                      const SizedBox(width: 6),
                      Text(_customReportDateError!, style: const TextStyle(fontSize: 12, color: Color(0xFFDC2626), fontWeight: FontWeight.w600)),
                    ],
                  ),
                ],
                const SizedBox(height: 18),

                // Action Buttons (Generate Preview & Reset)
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
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 18),

        // Preview Area
        _buildPreviewDisplay(context, colors, isDark),
      ],
    );
  }

  Widget _buildPreviewDisplay(BuildContext context, dynamic colors, bool isDark) {
    if (_isGeneratingCustomPreview) {
      return Card(
        color: colors.surface,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14), side: BorderSide(color: colors.border)),
        child: const Padding(
          padding: EdgeInsets.all(40.0),
          child: Center(
            child: Column(
              children: [
                CircularProgressIndicator(),
                SizedBox(height: 14),
                Text("Retrieving authoritative attendance records and computing preview..."),
              ],
            ),
          ),
        ),
      );
    }

    if (_customReportPreviewError != null) {
      return Card(
        color: colors.surface,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14), side: BorderSide(color: colors.border)),
        child: Padding(
          padding: const EdgeInsets.all(24.0),
          child: Column(
            children: [
              const Icon(Icons.warning_amber_rounded, size: 36, color: Color(0xFFDC2626)),
              const SizedBox(height: 10),
              Text(_customReportPreviewError!, style: TextStyle(color: colors.textPrimary, fontWeight: FontWeight.bold)),
              const SizedBox(height: 12),
              ElevatedButton(onPressed: _generateCustomReportPreview, child: const Text("Retry Preview")),
            ],
          ),
        ),
      );
    }

    final p = _customReportPreview;
    if (p == null) {
      return const SizedBox.shrink();
    }

    final records = (p["records"] as List? ?? []);
    final summaries = (p["class_summaries"] as List? ?? []);
    final totalStudents = p["total_students"] ?? 0;
    final totalSessions = p["total_sessions"] ?? 0;
    final presentCount = p["present_count"] ?? 0;
    final absentCount = p["absent_count"] ?? 0;
    final attRate = p["attendance_rate"] ?? 0.0;
    final fromDate = p["from_date"] ?? "";
    final toDate = p["to_date"] ?? "";
    final dateDisplay = (fromDate == toDate) ? fromDate : "$fromDate to $toDate";

    return Card(
      color: colors.surface,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14), side: BorderSide(color: colors.border)),
      child: Padding(
        padding: const EdgeInsets.all(18.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Preview Header
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(
                    color: const Color(0xFF16A34A).withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: const Icon(Icons.fact_check_outlined, color: Color(0xFF16A34A), size: 20),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text("Report Preview (${records.length} Records)", style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16, color: colors.textPrimary)),
                      const SizedBox(height: 2),
                      Text("Date Range: $dateDisplay • Department: ${p['department']} • Class: ${p['class_name']} • Year: ${p['year']}", style: TextStyle(fontSize: 12, color: colors.textSecondary)),
                    ],
                  ),
                ),
                // Export Buttons
                ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF16A34A),
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                  onPressed: records.isEmpty ? null : () => _downloadCustomReport("excel"),
                  icon: const Icon(Icons.table_chart, size: 16),
                  label: const Text("Export Excel (.xlsx)"),
                ),
                const SizedBox(width: 8),
                ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: colors.hero,
                    foregroundColor: colors.onHero,
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                  onPressed: records.isEmpty ? null : () => _downloadCustomReport("pdf"),
                  icon: const Icon(Icons.picture_as_pdf, size: 16),
                  label: const Text("Export PDF"),
                ),
              ],
            ),
            const SizedBox(height: 16),

            // KPI Summary Metrics
            LayoutBuilder(
              builder: (ctx, constraints) {
                final isNarrow = constraints.maxWidth < 600;
                final cardWidth = isNarrow ? (constraints.maxWidth - 10) / 2 : (constraints.maxWidth - 40) / 5;
                return Wrap(
                  spacing: 10,
                  runSpacing: 10,
                  children: [
                    _buildPreviewMetricTile("Total Students", "$totalStudents", Icons.people_outline, colors.textPrimary, cardWidth, colors),
                    _buildPreviewMetricTile("Class Sessions", "$totalSessions", Icons.event_note, colors.textPrimary, cardWidth, colors),
                    _buildPreviewMetricTile("Present Marks", "$presentCount", Icons.check_circle_outline, const Color(0xFF16A34A), cardWidth, colors),
                    _buildPreviewMetricTile("Absent Marks", "$absentCount", Icons.cancel_outlined, const Color(0xFFDC2626), cardWidth, colors),
                    _buildPreviewMetricTile("Attendance Rate", "$attRate%", Icons.pie_chart_outline, colors.primary, cardWidth, colors),
                  ],
                );
              },
            ),
            const SizedBox(height: 18),

            // Empty State
            if (records.isEmpty) ...[
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(32),
                decoration: BoxDecoration(
                  color: isDark ? colors.surfaceElevated : const Color(0xFFFBF9F7),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: colors.border),
                ),
                child: Column(
                  children: [
                    Icon(Icons.folder_open_outlined, size: 48, color: colors.textSecondary),
                    const SizedBox(height: 12),
                    Text(
                      "No attendance records matched the specified criteria for this date range.",
                      style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: colors.textPrimary),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      "Try selecting a different date range, department, or clearing the class filter.",
                      style: TextStyle(fontSize: 12, color: colors.textSecondary),
                    ),
                  ],
                ),
              ),
            ] else ...[
              // Summary Table by Class
              if (summaries.isNotEmpty) ...[
                Text("Class Performance Breakdown", style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: colors.textPrimary)),
                const SizedBox(height: 8),
                SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: DataTable(
                    headingRowColor: WidgetStateProperty.all(isDark ? colors.surfaceElevated : const Color(0xFFF3ECE6)),
                    dataRowMinHeight: 38,
                    dataRowMaxHeight: 44,
                    columnSpacing: 18,
                    columns: const [
                      DataColumn(label: Text("Department", style: TextStyle(fontWeight: FontWeight.bold))),
                      DataColumn(label: Text("Class / Section", style: TextStyle(fontWeight: FontWeight.bold))),
                      DataColumn(label: Text("Year", style: TextStyle(fontWeight: FontWeight.bold))),
                      DataColumn(label: Text("Enrolled", style: TextStyle(fontWeight: FontWeight.bold))),
                      DataColumn(label: Text("Sessions", style: TextStyle(fontWeight: FontWeight.bold))),
                      DataColumn(label: Text("Present", style: TextStyle(fontWeight: FontWeight.bold))),
                      DataColumn(label: Text("Absent", style: TextStyle(fontWeight: FontWeight.bold))),
                      DataColumn(label: Text("Rate (%)", style: TextStyle(fontWeight: FontWeight.bold))),
                      DataColumn(label: Text("Status", style: TextStyle(fontWeight: FontWeight.bold))),
                    ],
                    rows: summaries.map((s) {
                      final statusStr = s["status"]?.toString() ?? "";
                      final isCompleted = statusStr == "Completed";
                      final isNoSess = statusStr.contains("No sessions");
                      return DataRow(
                        cells: [
                          DataCell(Text(s["department"]?.toString() ?? "")),
                          DataCell(Text(s["class_name"]?.toString() ?? "")),
                          DataCell(Text(s["year"]?.toString() ?? "")),
                          DataCell(Text("${s['enrolled']}")),
                          DataCell(Text("${s['sessions']}")),
                          DataCell(Text("${s['present']}", style: const TextStyle(color: Color(0xFF16A34A), fontWeight: FontWeight.bold))),
                          DataCell(Text("${s['absent']}", style: const TextStyle(color: Color(0xFFDC2626), fontWeight: FontWeight.bold))),
                          DataCell(Text("${s['rate']}", style: const TextStyle(fontWeight: FontWeight.bold))),
                          DataCell(Container(
                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                            decoration: BoxDecoration(
                              color: isCompleted
                                  ? const Color(0xFF16A34A).withValues(alpha: 0.12)
                                  : (isNoSess ? Colors.grey.withValues(alpha: 0.12) : Colors.orange.withValues(alpha: 0.12)),
                              borderRadius: BorderRadius.circular(6),
                            ),
                            child: Text(
                              statusStr,
                              style: TextStyle(
                                fontSize: 11,
                                fontWeight: FontWeight.w600,
                                color: isCompleted
                                    ? const Color(0xFF16A34A)
                                    : (isNoSess ? colors.textSecondary : Colors.orange.shade800),
                              ),
                            ),
                          )),
                        ],
                      );
                    }).toList(),
                  ),
                ),
                const SizedBox(height: 20),
              ],

              // Detailed Records Table (First 100 with notice)
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text("Detailed Student Attendance Logs (${records.length} Records)", style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: colors.textPrimary)),
                  if (records.length > 50)
                    Text("Showing preview of all records", style: TextStyle(fontSize: 12, color: colors.textSecondary, fontStyle: FontStyle.italic)),
                ],
              ),
              const SizedBox(height: 8),
              Container(
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: colors.border),
                ),
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(10),
                  child: SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(minWidth: 800),
                      child: DataTable(
                        headingRowColor: WidgetStateProperty.all(isDark ? colors.surfaceElevated : const Color(0xFFF3ECE6)),
                        dataRowMinHeight: 36,
                        dataRowMaxHeight: 42,
                        columnSpacing: 16,
                        columns: const [
                          DataColumn(label: Text("#", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Roll No", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Student Name", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Class", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Subject", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Date", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Status", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Marked By", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Marked At", style: TextStyle(fontWeight: FontWeight.bold))),
                        ],
                        rows: records.take(100).map((r) {
                          final statusStr = r["status"]?.toString() ?? "";
                          final isPres = statusStr == "PRESENT" || statusStr == "OD";
                          final isAbs = statusStr == "ABSENT";
                          return DataRow(
                            cells: [
                              DataCell(Text("${r['id']}")),
                              DataCell(Text(r["roll_number"]?.toString() ?? "", style: const TextStyle(fontWeight: FontWeight.w600))),
                              DataCell(Text(r["student_name"]?.toString() ?? "")),
                              DataCell(Text(r["class_name"]?.toString() ?? "")),
                              DataCell(Text(r["subject"]?.toString() ?? "")),
                              DataCell(Text(r["date"]?.toString() ?? "")),
                              DataCell(Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                decoration: BoxDecoration(
                                  color: isPres
                                      ? const Color(0xFF16A34A).withValues(alpha: 0.12)
                                      : (isAbs ? const Color(0xFFDC2626).withValues(alpha: 0.12) : Colors.orange.withValues(alpha: 0.12)),
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: Text(
                                  statusStr,
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontWeight: FontWeight.bold,
                                    color: isPres
                                        ? const Color(0xFF16A34A)
                                        : (isAbs ? const Color(0xFFDC2626) : Colors.orange.shade800),
                                  ),
                                ),
                              )),
                              DataCell(Text(r["marked_by"]?.toString() ?? "")),
                              DataCell(Text(r["marked_at"]?.toString() ?? "")),
                            ],
                          );
                        }).toList(),
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildPreviewMetricTile(String title, String value, IconData icon, Color color, double width, dynamic colors) {
    return Container(
      width: width,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: colors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, size: 16, color: color),
              const SizedBox(width: 6),
              Expanded(child: Text(title, style: TextStyle(fontSize: 11, color: colors.textSecondary), overflow: TextOverflow.ellipsis)),
            ],
          ),
          const SizedBox(height: 6),
          Text(value, style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: color)),
        ],
      ),
    );
  }
'''

file_path = os.path.join('mobile', 'lib', 'principal', 'screens', 'principal_dashboard_screen.dart')
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace _buildReportsTab with updated version including _buildCustomReportSection
old_reports_tab = """  Widget _buildReportsTab(BuildContext context, PrincipalService service) {
    final colors = context.colors;

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        _buildReportCard(
          context,
          'College-Wide Attendance Report',
          'Export detailed attendance logs across all departments for official institutional auditing.',
          Icons.calendar_today,
          () => _downloadReport(context, 'attendance', 'excel'),
          () => _downloadReport(context, 'attendance', 'pdf'),
          colors,
        ),
        const SizedBox(height: 16),
        _buildReportCard(
          context,
          'Department Comparative Performance Summary',
          'High-level oversight of departmental student counts, faculty workloads, and overall attendance rates.',
          Icons.insights,
          () => _downloadReport(context, 'departments', 'excel'),
          () => _downloadReport(context, 'departments', 'pdf'),
          colors,
        ),
      ],
    );
  }"""

new_reports_tab = """  Widget _buildReportsTab(BuildContext context, PrincipalService service) {
    final colors = context.colors;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        _buildReportCard(
          context,
          'College-Wide Attendance Report',
          'Export detailed attendance logs across all departments for official institutional auditing.',
          Icons.calendar_today,
          () => _downloadReport(context, 'attendance', 'excel'),
          () => _downloadReport(context, 'attendance', 'pdf'),
          colors,
        ),
        const SizedBox(height: 16),
        _buildReportCard(
          context,
          'Department Comparative Performance Summary',
          'High-level oversight of departmental student counts, faculty workloads, and overall attendance rates.',
          Icons.insights,
          () => _downloadReport(context, 'departments', 'excel'),
          () => _downloadReport(context, 'departments', 'pdf'),
          colors,
        ),
        // Custom Attendance Report with selection controls, preview, and exports
        _buildCustomReportSection(context, colors, isDark),
      ],
    );
  }""" + code_custom_report

c_norm = content.replace('\r\n', '\n')
old_norm = old_reports_tab.replace('\r\n', '\n')
new_norm = new_reports_tab.replace('\r\n', '\n')

assert old_norm in c_norm, "Old reports tab not found in file"
c_norm = c_norm.replace(old_norm, new_norm, 1)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(c_norm)

print("Successfully injected Custom Attendance Report full UI into principal_dashboard_screen.dart!")
