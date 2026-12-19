with open('mobile/lib/principal/screens/principal_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    content = f.read()

start_marker = '            // Preview Header\n            Row('
end_marker = '            const SizedBox(height: 16),\n\n            // KPI Summary Metrics'

start_idx = content.find(start_marker)
end_idx = content.find(end_marker)
print('Found:', start_idx, end_idx)
assert start_idx != -1 and end_idx != -1

replacement = '''            // Preview Header
            LayoutBuilder(
              builder: (ctx, constraints) {
                final isNarrow = constraints.maxWidth < 700;
                final titleWidget = Row(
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
                          Text("Date Range: $dateDisplay | Dept: ${p['department']} | Class: ${p['class_name']} | Year: ${p['year']}", style: TextStyle(fontSize: 12, color: colors.textSecondary)),
                        ],
                      ),
                    ),
                  ],
                );

                final exportButtons = Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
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
                );

                if (isNarrow) {
                  return Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      titleWidget,
                      const SizedBox(height: 12),
                      exportButtons,
                    ],
                  );
                }

                return Row(
                  children: [
                    Expanded(child: titleWidget),
                    const SizedBox(width: 16),
                    exportButtons,
                  ],
                );
              },
            ),'''

new_content = content[:start_idx] + replacement + content[end_idx:]
with open('mobile/lib/principal/screens/principal_dashboard_screen.dart', 'w', encoding='utf-8') as f:
    f.write(new_content)
print('Successfully replaced Preview Header with responsive LayoutBuilder!')
