import sys

def main():
    path = 'mobile/lib/admin/screens/admin_student_face_screen.dart'
    with open(path, 'r', encoding='utf-8') as f:
        code = f.read()

    # 1. Update _StudentBioCard
    old_card_info = """                // Student info
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Text(
                            student.rollNumber,
                            style: typography.bodyMedium.copyWith(
                              fontWeight: FontWeight.bold,
                              color: colors.textPrimary,
                            ),
                          ),
                          const SizedBox(width: AppSpacing.xs),
                          if (student.className != null)
                            Container(
                              padding: const EdgeInsets.symmetric(
                                  horizontal: 6, vertical: 2),
                              decoration: BoxDecoration(
                                color: colors.surfaceMuted,
                                borderRadius: AppRadius.pillBorder,
                              ),
                              child: Text(
                                student.className!,
                                style: typography.caption.copyWith(
                                    color: colors.textMuted, fontSize: 10),
                              ),
                            ),
                        ],
                      ),
                      const SizedBox(height: 2),
                      Text(
                        student.fullName,
                        style: typography.bodySmall
                            .copyWith(color: colors.textSecondary),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ],
                  ),
                ),
                // Status Badge
                _buildStatusPill(colors, typography),
                const SizedBox(width: AppSpacing.xs),
                Icon(Icons.chevron_right_rounded,
                    color: colors.textMuted, size: 20),"""

    new_card_info = """                // Student info
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        student.rollNumber,
                        style: typography.bodyMedium.copyWith(
                          fontWeight: FontWeight.bold,
                          color: colors.textPrimary,
                        ),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                      const SizedBox(height: 2),
                      Text(
                        student.fullName,
                        style: typography.bodySmall.copyWith(
                          color: colors.textSecondary,
                          fontWeight: FontWeight.w500,
                        ),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                      if (student.className != null && student.className!.trim().isNotEmpty) ...[
                        const SizedBox(height: 4),
                        Container(
                          padding: const EdgeInsets.symmetric(
                              horizontal: 6, vertical: 2),
                          decoration: BoxDecoration(
                            color: colors.surfaceMuted,
                            borderRadius: AppRadius.pillBorder,
                            border: Border.all(
                              color: colors.glassBorderStrong.withValues(alpha: 0.5),
                              width: 0.8,
                            ),
                          ),
                          child: Text(
                            student.className!,
                            style: typography.caption.copyWith(
                              color: colors.textMuted,
                              fontSize: 9.5,
                              fontWeight: FontWeight.w500,
                            ),
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                const SizedBox(width: AppSpacing.sm),
                // Status Badge & Action
                Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    _buildStatusPill(colors, typography),
                    const SizedBox(width: 4),
                    Icon(
                      Icons.chevron_right_rounded,
                      color: colors.textMuted,
                      size: 20,
                    ),
                  ],
                ),"""

    assert old_card_info in code, 'old_card_info not found in code'
    code = code.replace(old_card_info, new_card_info)

    # 2. Add isSmall responsive check and toolbarHeight to AppBar
    old_appbar = """    final colors = context.colors;
    final typography = context.typography;
    final adminService = context.watch<AdminService>();

    return Scaffold(
      backgroundColor: colors.background,
      appBar: AppBar(
        backgroundColor: colors.hero,
        elevation: 0,
        title: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const GoOnLogo(size: 30),
            const SizedBox(width: 10),
            Flexible(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Admin Face Management',
                    overflow: TextOverflow.ellipsis,
                    style: typography.titleMedium.copyWith(
                        color: colors.onHero, fontWeight: FontWeight.bold),
                  ),
                  Text(
                    'Institutional Biometric Control',
                    overflow: TextOverflow.ellipsis,
                    style: typography.caption
                        .copyWith(color: colors.onHeroSecondary, fontSize: 11),
                  ),
                ],
              ),
            ),
          ],
        ),
        actions: [
          IconButton(
            key: const ValueKey('admin_holidays_appbar_button'),
            icon: const Icon(Icons.event_available_rounded),
            color: colors.onHero,
            tooltip: 'Holiday Management',
            onPressed: () => HolidayManagementSheet.show(context),
          ),
          IconButton(
            icon: const Icon(Icons.folder_shared_rounded),
            color: colors.onHero,
            tooltip: 'Folder Face Enrollment',
            onPressed: _openFolderEnrollmentDialog,
          ),
          IconButton(
            icon: const Icon(Icons.assignment_ind_rounded),
            color: colors.onHero,
            tooltip: 'Class Advisor Assignment',
            onPressed: () {
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => const AdminClassAdvisorScreen(),
                ),
              );
            },
          ),
          IconButton(
            icon: const Icon(Icons.notifications_active_rounded),
            color: colors.onHero,
            tooltip: 'Push Notifications & Reminders',
            onPressed: () {
              Navigator.of(context).push(
                MaterialPageRoute(
                    builder: (_) => const AdminNotificationScreen()),
              );
            },
          ),
          PopupMenuButton<String>(
            icon: Icon(Icons.file_download_outlined, color: colors.onHero),
            tooltip: 'Export Registry',
            onSelected: (format) => _exportBiometrics(format),
            itemBuilder: (ctx) => [
              PopupMenuItem(
                value: 'pdf',
                child: Row(
                  children: [
                    const Icon(Icons.picture_as_pdf_outlined, color: Colors.redAccent, size: 20),
                    const SizedBox(width: 8),
                    Text('Export PDF', style: typography.bodyMedium),
                  ],
                ),
              ),
              PopupMenuItem(
                value: 'excel',
                child: Row(
                  children: [
                    const Icon(Icons.table_chart_outlined, color: Colors.green, size: 20),
                    const SizedBox(width: 8),
                    Text('Export Excel (.xlsx)', style: typography.bodyMedium),
                  ],
                ),
              ),
            ],
          ),
          IconButton(
            icon: const Icon(Icons.refresh_rounded),
            color: colors.onHero,
            tooltip: 'Refresh',
            onPressed: _loadData,
          ),
          IconButton(
            icon: const Icon(Icons.logout_rounded),
            color: colors.onHero,
            tooltip: 'Sign Out',
            onPressed: _confirmSignOut,
          ),
          const SizedBox(width: AppSpacing.sm),
        ],
      ),"""

    new_appbar = """    final colors = context.colors;
    final typography = context.typography;
    final adminService = context.watch<AdminService>();
    final screenWidth = MediaQuery.of(context).size.width;
    final isSmall = screenWidth < 600;

    return Scaffold(
      backgroundColor: colors.background,
      appBar: AppBar(
        toolbarHeight: 64,
        backgroundColor: colors.hero,
        elevation: 0,
        title: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const GoOnLogo(size: 30),
            const SizedBox(width: 10),
            Flexible(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    'Admin Face Management',
                    overflow: TextOverflow.ellipsis,
                    style: typography.titleMedium.copyWith(
                        color: colors.onHero, fontWeight: FontWeight.bold),
                  ),
                  Text(
                    'Institutional Biometric Control',
                    overflow: TextOverflow.ellipsis,
                    style: typography.caption
                        .copyWith(color: colors.onHeroSecondary, fontSize: 11),
                  ),
                ],
              ),
            ),
          ],
        ),
        actions: [
          if (!isSmall) ...[
            IconButton(
              key: const ValueKey('admin_holidays_appbar_button'),
              icon: const Icon(Icons.event_available_rounded),
              color: colors.onHero,
              tooltip: 'Holiday Management',
              onPressed: () => HolidayManagementSheet.show(context),
            ),
            IconButton(
              icon: const Icon(Icons.folder_shared_rounded),
              color: colors.onHero,
              tooltip: 'Folder Face Enrollment',
              onPressed: _openFolderEnrollmentDialog,
            ),
            IconButton(
              icon: const Icon(Icons.assignment_ind_rounded),
              color: colors.onHero,
              tooltip: 'Class Advisor Assignment',
              onPressed: () {
                Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => const AdminClassAdvisorScreen(),
                  ),
                );
              },
            ),
          ],
          IconButton(
            icon: const Icon(Icons.notifications_active_rounded),
            color: colors.onHero,
            tooltip: 'Push Notifications & Reminders',
            onPressed: () {
              Navigator.of(context).push(
                MaterialPageRoute(
                    builder: (_) => const AdminNotificationScreen()),
              );
            },
          ),
          IconButton(
            icon: const Icon(Icons.refresh_rounded),
            color: colors.onHero,
            tooltip: 'Refresh',
            onPressed: _loadData,
          ),
          if (isSmall)
            PopupMenuButton<String>(
              icon: Icon(Icons.more_vert_rounded, color: colors.onHero),
              tooltip: 'More Admin Options',
              color: colors.surfaceElevated,
              onSelected: (val) {
                if (val == 'holidays') {
                  HolidayManagementSheet.show(context);
                } else if (val == 'folder') {
                  _openFolderEnrollmentDialog();
                } else if (val == 'advisor') {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                        builder: (_) => const AdminClassAdvisorScreen()),
                  );
                } else if (val == 'export_pdf') {
                  _exportBiometrics('pdf');
                } else if (val == 'export_excel') {
                  _exportBiometrics('excel');
                } else if (val == 'logout') {
                  _confirmSignOut();
                }
              },
              itemBuilder: (ctx) => [
                PopupMenuItem(
                  value: 'holidays',
                  child: Row(
                    children: [
                      Icon(Icons.event_available_rounded, size: 18, color: colors.textPrimary),
                      const SizedBox(width: 10),
                      Text('Holiday Management', style: typography.bodyMedium),
                    ],
                  ),
                ),
                PopupMenuItem(
                  value: 'folder',
                  child: Row(
                    children: [
                      Icon(Icons.folder_shared_rounded, size: 18, color: colors.textPrimary),
                      const SizedBox(width: 10),
                      Text('Folder Face Enrollment', style: typography.bodyMedium),
                    ],
                  ),
                ),
                PopupMenuItem(
                  value: 'advisor',
                  child: Row(
                    children: [
                      Icon(Icons.assignment_ind_rounded, size: 18, color: colors.textPrimary),
                      const SizedBox(width: 10),
                      Text('Class Advisor Assignment', style: typography.bodyMedium),
                    ],
                  ),
                ),
                const PopupMenuDivider(),
                PopupMenuItem(
                  value: 'export_pdf',
                  child: Row(
                    children: [
                      const Icon(Icons.picture_as_pdf_outlined, color: Colors.redAccent, size: 18),
                      const SizedBox(width: 10),
                      Text('Export PDF', style: typography.bodyMedium),
                    ],
                  ),
                ),
                PopupMenuItem(
                  value: 'export_excel',
                  child: Row(
                    children: [
                      const Icon(Icons.table_chart_outlined, color: Colors.green, size: 18),
                      const SizedBox(width: 10),
                      Text('Export Excel (.xlsx)', style: typography.bodyMedium),
                    ],
                  ),
                ),
                const PopupMenuDivider(),
                PopupMenuItem(
                  value: 'logout',
                  child: Row(
                    children: [
                      const Icon(Icons.logout_rounded, color: Colors.redAccent, size: 18),
                      const SizedBox(width: 10),
                      Text('Sign Out', style: typography.bodyMedium.copyWith(color: Colors.redAccent)),
                    ],
                  ),
                ),
              ],
            )
          else ...[
            PopupMenuButton<String>(
              icon: Icon(Icons.file_download_outlined, color: colors.onHero),
              tooltip: 'Export Registry',
              onSelected: (format) => _exportBiometrics(format),
              itemBuilder: (ctx) => [
                PopupMenuItem(
                  value: 'pdf',
                  child: Row(
                    children: [
                      const Icon(Icons.picture_as_pdf_outlined, color: Colors.redAccent, size: 20),
                      const SizedBox(width: 8),
                      Text('Export PDF', style: typography.bodyMedium),
                    ],
                  ),
                ),
                PopupMenuItem(
                  value: 'excel',
                  child: Row(
                    children: [
                      const Icon(Icons.table_chart_outlined, color: Colors.green, size: 20),
                      const SizedBox(width: 8),
                      Text('Export Excel (.xlsx)', style: typography.bodyMedium),
                    ],
                  ),
                ),
              ],
            ),
            IconButton(
              icon: const Icon(Icons.logout_rounded),
              color: colors.onHero,
              tooltip: 'Sign Out',
              onPressed: _confirmSignOut,
            ),
          ],
          const SizedBox(width: AppSpacing.sm),
        ],
      ),"""

    assert old_appbar in code, 'old_appbar not found in code'
    code = code.replace(old_appbar, new_appbar)

    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(code)

    print('Successfully applied fixes to admin_student_face_screen.dart!')

if __name__ == '__main__':
    main()
