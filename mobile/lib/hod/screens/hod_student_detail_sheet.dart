import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/theme/app_tokens.dart';
import '../../services/hod_service.dart';

class HodStudentDetailSheet extends StatelessWidget {
  final int studentId;

  const HodStudentDetailSheet({Key? key, required this.studentId}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final isDark = colors.isDark;
    final hodService = Provider.of<HodService>(context, listen: false);

    return Container(
      height: MediaQuery.of(context).size.height * 0.75,
      padding: const EdgeInsets.all(AppSpacing.md),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: const BorderRadius.vertical(top: Radius.circular(20)),
      ),
      child: FutureBuilder<Map<String, dynamic>?>(
        future: hodService.fetchStudentDetail(studentId),
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          final data = snapshot.data;
          if (data == null) {
            return const Center(child: Text('Student details unavailable.'));
          }

          final stu = data['student'] as Map<String, dynamic>;
          final overallPct = (data['overall_percentage'] as num?)?.toDouble() ?? 0.0;
          final totalClasses = (data['total_classes'] as int?) ?? 0;
          final attendedClasses = (data['attended_classes'] as int?) ?? 0;
          final subjects = (data['subjects'] as List<dynamic>?) ?? [];
          final recentHistory = (data['recent_history'] as List<dynamic>?) ?? [];
          final isShortage = overallPct < 75.0 && totalClasses > 0;

          return Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          stu['full_name'] ?? 'Student',
                          style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: colors.textPrimary),
                        ),
                        Text(
                          '${stu['roll_number']} • ${stu['class_name']}',
                          style: TextStyle(fontSize: 13, color: colors.textSecondary),
                        ),
                      ],
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                    decoration: BoxDecoration(
                      color: isShortage ? colors.absentBg : colors.presentBg,
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(
                        color: (isShortage ? colors.absent : colors.present).withValues(alpha: 0.35),
                      ),
                    ),
                    child: Text(
                      '${overallPct.toStringAsFixed(1)}%',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.bold,
                        color: isShortage ? colors.absent : colors.present,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Text(
                'Total Classes: $totalClasses | Attended: $attendedClasses',
                style: TextStyle(fontSize: 12, color: colors.textSecondary),
              ),
              const Divider(height: 20),
              Text(
                'Subject-wise Breakdown',
                style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: colors.textPrimary),
              ),
              const SizedBox(height: 8),
              Expanded(
                child: ListView(
                  children: [
                    ...subjects.map((sub) {
                      final sName = sub['subject_name'] ?? '—';
                      final sAtt = sub['attended'] ?? 0;
                      final sTot = sub['total'] ?? 0;
                      final sPct = (sub['percentage'] as num?)?.toDouble() ?? 0.0;
                      final sShort = sPct < 75.0 && sTot > 0;

                      return Container(
                        margin: const EdgeInsets.only(bottom: 8),
                        padding: const EdgeInsets.all(10),
                        decoration: BoxDecoration(
                          color: isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1),
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(sName, style: TextStyle(fontWeight: FontWeight.w600, color: colors.textPrimary)),
                                  Text('$sAtt / $sTot classes', style: TextStyle(fontSize: 11, color: colors.textSecondary)),
                                ],
                              ),
                            ),
                            const SizedBox(width: 12),
                            Text(
                              '${sPct.toStringAsFixed(1)}%',
                              style: TextStyle(
                                fontWeight: FontWeight.bold,
                                color: sShort ? colors.absent : colors.present,
                              ),
                            ),
                          ],
                        ),
                      );
                    }),
                    if (recentHistory.isNotEmpty) ...[
                      const SizedBox(height: 12),
                      Builder(
                        builder: (_) {
                          bool showAllHistory = false;
                          return StatefulBuilder(
                            builder: (ctx, setLocalState) {
                              final visibleHistory = showAllHistory ? recentHistory : recentHistory.take(8).toList();
                              return Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Row(
                                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                    children: [
                                      Text(
                                        'Recent Attendance Log (${recentHistory.length})',
                                        style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: colors.textPrimary),
                                      ),
                                      if (recentHistory.length > 8)
                                        TextButton(
                                          style: TextButton.styleFrom(visualDensity: VisualDensity.compact),
                                          onPressed: () => setLocalState(() => showAllHistory = !showAllHistory),
                                          child: Text(
                                            showAllHistory ? 'Show fewer' : 'Show all (${recentHistory.length})',
                                            style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.link),
                                          ),
                                        ),
                                    ],
                                  ),
                                  const SizedBox(height: 8),
                                  ...visibleHistory.map((h) {
                                    final st = h['status'] ?? '—';
                                    final color = st == 'PRESENT' ? colors.present : (st == 'ABSENT' ? colors.absent : colors.warning);
                                    return Padding(
                                      padding: const EdgeInsets.symmetric(vertical: 3),
                                      child: Row(
                                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                        children: [
                                          Text(h['date'] ?? '—', style: TextStyle(fontSize: 12, color: colors.textSecondary)),
                                          Text(st, style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: color)),
                                        ],
                                      ),
                                    );
                                  }),
                                ],
                              );
                            },
                          );
                        },
                      ),
                    ],
                  ],
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}
