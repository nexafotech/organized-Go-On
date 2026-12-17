import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/theme/app_tokens.dart';
import '../../widgets/widgets.dart';
import '../../services/auth_service.dart';
import '../../auth/screens/login_screen.dart';
import '../../auth/widgets/change_password_dialog.dart';
import '../../faculty/widgets/faculty_edit_profile_sheet.dart';

class PrincipalProfileScreen extends StatelessWidget {
  const PrincipalProfileScreen({Key? key}) : super(key: key);

  void _confirmLogout(BuildContext context) {
    final colors = context.colors;
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: colors.surface,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.dialog),
          side: BorderSide(color: colors.border),
        ),
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(AppSpacing.xs),
              decoration: BoxDecoration(
                color: colors.errorBg,
                borderRadius: BorderRadius.circular(AppRadius.small),
              ),
              child: Icon(Icons.logout_rounded, color: colors.error, size: 20),
            ),
            const SizedBox(width: AppSpacing.sm),
            Text(
              'Confirm Sign Out',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
                color: colors.textPrimary,
              ),
            ),
          ],
        ),
        content: Text(
          'Are you sure you want to sign out of your Principal account?',
          style: TextStyle(fontSize: 14, color: colors.textSecondary),
        ),
        actionsPadding: const EdgeInsets.symmetric(
          horizontal: AppSpacing.md,
          vertical: AppSpacing.sm,
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: Text('Cancel', style: TextStyle(color: colors.textSecondary)),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: colors.error,
              foregroundColor: Colors.white,
              elevation: 0,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(AppRadius.pill),
              ),
            ),
            onPressed: () async {
              Navigator.pop(ctx);
              final authService = Provider.of<AuthService>(context, listen: false);
              await authService.logout();
              if (context.mounted) {
                Navigator.of(context).pushAndRemoveUntil(
                  MaterialPageRoute(builder: (_) => const LoginScreen()),
                  (route) => false,
                );
              }
            },
            child: const Text('Sign Out'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final typography = context.typography;
    final authService = Provider.of<AuthService>(context);
    final user = authService.currentUser;

    if (user == null) {
      return Scaffold(
        backgroundColor: colors.background,
        appBar: AppBar(
          title: const Text('Principal Profile'),
          leading: IconButton(
            icon: const Icon(Icons.arrow_back),
            onPressed: () => Navigator.pop(context),
          ),
        ),
        body: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(Icons.person_off_outlined, size: 48, color: colors.textMuted),
              const SizedBox(height: 12),
              Text(
                'Principal details unavailable',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
              ),
            ],
          ),
        ),
      );
    }

    final employeeIdDisplay = (user.employeeId != null && user.employeeId!.isNotEmpty)
        ? user.employeeId!
        : user.username;
    final institutionDisplay = (user.institution != null && user.institution!.isNotEmpty)
        ? user.institution!
        : ((user.department != null && user.department!.isNotEmpty) ? user.department! : 'Main Campus');

    return Scaffold(
      backgroundColor: colors.background,
      appBar: AppBar(
        title: const Text('Principal Profile', style: TextStyle(fontWeight: FontWeight.bold)),
        elevation: 0,
        backgroundColor: colors.surface,
        foregroundColor: colors.textPrimary,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_rounded),
          tooltip: 'Return to Dashboard',
          onPressed: () => Navigator.pop(context),
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh_rounded),
            tooltip: 'Refresh Profile',
            onPressed: () async {
              await authService.refreshCurrentUser();
              if (context.mounted) {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Profile refreshed from database.'), duration: Duration(seconds: 1)),
                );
              }
            },
          ),
        ],
      ),
      body: Stack(
        children: [
          AppScaffold.buildLiquidAmbientCanvas(context),
          RefreshIndicator(
            color: colors.primary,
            backgroundColor: colors.surface,
            onRefresh: () async {
              await authService.refreshCurrentUser();
            },
            child: SingleChildScrollView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md, vertical: AppSpacing.md),
              child: Align(
                alignment: Alignment.topCenter,
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 720.0),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      // 1. Header Card with Avatar and Role Badges
                      GlassCard(
                        variant: GlassCardVariant.elevated,
                        padding: const EdgeInsets.all(AppSpacing.lg),
                        child: Column(
                          children: [
                            Center(
                              child: UserAvatarWidget(
                                avatarId: user.avatarId,
                                fallbackSeed: user.username.isNotEmpty ? user.username : user.fullName,
                                radius: 46,
                                isFaculty: true,
                                borderWidth: 2.0,
                                borderColor: colors.borderStrong.withValues(alpha: 0.4),
                                showEditBadge: true,
                                onEditTap: () {
                                  AvatarPickerSheet.show(
                                    context: context,
                                    currentAvatarId: user.avatarId ?? '',
                                    userSeed: user.username,
                                    isFaculty: true,
                                    title: 'Choose Principal Avatar',
                                    subtitle: 'Select an avatar for your executive account',
                                    onSave: (id) async {
                                      final ok = await authService.updateFacultyAvatar(id);
                                      if (ok) {
                                        await authService.refreshCurrentUser();
                                      }
                                      return ok;
                                    },
                                  );
                                },
                                onTap: () {
                                  AvatarPickerSheet.show(
                                    context: context,
                                    currentAvatarId: user.avatarId ?? '',
                                    userSeed: user.username,
                                    isFaculty: true,
                                    title: 'Choose Principal Avatar',
                                    subtitle: 'Select an avatar for your executive account',
                                    onSave: (id) async {
                                      final ok = await authService.updateFacultyAvatar(id);
                                      if (ok) {
                                        await authService.refreshCurrentUser();
                                      }
                                      return ok;
                                    },
                                  );
                                },
                              ),
                            ),
                            const SizedBox(height: AppSpacing.md),
                            Text(
                              user.fullName.isNotEmpty ? user.fullName : user.username,
                              textAlign: TextAlign.center,
                              style: typography.titleLarge.copyWith(
                                fontWeight: FontWeight.bold,
                                color: colors.textPrimary,
                                fontSize: 22,
                              ),
                            ),
                            const SizedBox(height: 4),
                            Text(
                              'Executive Identifier: ${user.username}',
                              textAlign: TextAlign.center,
                              style: TextStyle(color: colors.textSecondary, fontSize: 13, fontWeight: FontWeight.w500),
                            ),
                            const SizedBox(height: AppSpacing.md),
                            Wrap(
                              alignment: WrapAlignment.center,
                              spacing: 8,
                              runSpacing: 8,
                              children: [
                                // Role Badge
                                Builder(builder: (_) {
                                  final badgeFg = colors.isDark
                                      ? const Color(0xFF93C5FD)
                                      : const Color(0xFF1E3A8A);
                                  return Container(
                                    padding: const EdgeInsets.symmetric(
                                        horizontal: 12, vertical: 6),
                                    decoration: BoxDecoration(
                                      color: badgeFg.withValues(alpha: 0.14),
                                      borderRadius: BorderRadius.circular(20),
                                      border: Border.all(
                                          color: badgeFg.withValues(alpha: 0.45)),
                                    ),
                                    child: Row(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        Icon(Icons.school,
                                            size: 14, color: badgeFg),
                                        const SizedBox(width: 6),
                                        Text(
                                          'Principal',
                                          style: TextStyle(
                                            fontSize: 12,
                                            fontWeight: FontWeight.bold,
                                            color: badgeFg,
                                          ),
                                        ),
                                      ],
                                    ),
                                  );
                                }),
                                // Institution Badge
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                                  decoration: BoxDecoration(
                                    color: colors.primary.withValues(alpha: 0.1),
                                    borderRadius: BorderRadius.circular(20),
                                    border: Border.all(color: colors.primary.withValues(alpha: 0.3)),
                                  ),
                                  child: Row(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      Icon(Icons.business_outlined, size: 14, color: colors.primary),
                                      SizedBox(width: 6),
                                      Text(
                                        institutionDisplay,
                                        style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.primary),
                                      ),
                                    ],
                                  ),
                                ),
                                // Active Status Badge
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                                  decoration: BoxDecoration(
                                    color: user.isActive ? const Color(0xFF16A34A).withValues(alpha: 0.12) : colors.errorBg,
                                    borderRadius: BorderRadius.circular(20),
                                    border: Border.all(
                                      color: user.isActive ? const Color(0xFF16A34A) : colors.error,
                                    ),
                                  ),
                                  child: Row(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      Icon(
                                        user.isActive ? Icons.check_circle : Icons.cancel,
                                        size: 14,
                                        color: user.isActive ? const Color(0xFF16A34A) : colors.error,
                                      ),
                                      const SizedBox(width: 6),
                                      Text(
                                        user.isActive ? 'Active Account' : 'Inactive',
                                        style: TextStyle(
                                          fontSize: 12,
                                          fontWeight: FontWeight.bold,
                                          color: user.isActive ? const Color(0xFF16A34A) : colors.error,
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),

                      const SizedBox(height: AppSpacing.md),

                      // 2. Institutional Scope & Identifiers
                      GlassCard(
                        variant: GlassCardVariant.standard,
                        padding: const EdgeInsets.all(AppSpacing.md),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Icon(Icons.corporate_fare_rounded, size: 20, color: colors.primary),
                                const SizedBox(width: 8),
                                Text(
                                  'Institutional Assignment',
                                  style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: colors.textPrimary),
                                ),
                              ],
                            ),
                            const Divider(height: 20),
                            _buildInfoTile(context, 'Assigned College / Institution', institutionDisplay, Icons.account_balance),
                            _buildInfoTile(context, 'Employee Identification', employeeIdDisplay, Icons.badge_outlined),
                            _buildInfoTile(context, 'System Username', user.username, Icons.account_circle_outlined),
                            _buildInfoTile(context, 'Role Scope', 'Executive Institutional Oversight (Principal)', Icons.security),
                            const SizedBox(height: 6),
                            Container(
                              padding: const EdgeInsets.all(10),
                              decoration: BoxDecoration(
                                color: colors.surfaceMuted,
                                borderRadius: BorderRadius.circular(8),
                              ),
                              child: Row(
                                children: [
                                  Icon(Icons.lock_outline, size: 16, color: colors.textMuted),
                                  const SizedBox(width: 8),
                                  Expanded(
                                    child: Text(
                                      'Institutional scope and employee ID are verified records managed by the Super Admin.',
                                      style: TextStyle(fontSize: 11, color: colors.textMuted),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                      ),

                      const SizedBox(height: AppSpacing.md),

                      // 3. Contact & Communication Information (Editable)
                      GlassCard(
                        variant: GlassCardVariant.standard,
                        padding: const EdgeInsets.all(AppSpacing.md),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Row(
                                  children: [
                                    Icon(Icons.contact_mail_outlined, size: 20, color: colors.primary),
                                    const SizedBox(width: 8),
                                    Text(
                                      'Contact Details',
                                      style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: colors.textPrimary),
                                    ),
                                  ],
                                ),
                                OutlinedButton.icon(
                                  onPressed: () => FacultyEditProfileSheet.show(context: context, user: user),
                                  icon: const Icon(Icons.edit, size: 14),
                                  label: const Text('Edit Details'),
                                  style: OutlinedButton.styleFrom(
                                    visualDensity: VisualDensity.compact,
                                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                                  ),
                                ),
                              ],
                            ),
                            const Divider(height: 20),
                            _buildInfoTile(
                              context,
                              'Registered Email',
                              user.email.isNotEmpty ? user.email : 'Not registered',
                              Icons.email_outlined,
                            ),
                            _buildInfoTile(
                              context,
                              'Primary Phone',
                              (user.phone != null && user.phone!.isNotEmpty) ? user.phone! : 'Not provided',
                              Icons.phone_outlined,
                            ),
                          ],
                        ),
                      ),

                      const SizedBox(height: AppSpacing.md),

                      // 4. Security & Account Actions
                      GlassCard(
                        variant: GlassCardVariant.standard,
                        padding: const EdgeInsets.all(AppSpacing.md),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Icon(Icons.shield_outlined, size: 20, color: colors.primary),
                                const SizedBox(width: 8),
                                Text(
                                  'Security & Credentials',
                                  style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: colors.textPrimary),
                                ),
                              ],
                            ),
                            const Divider(height: 20),
                            ListTile(
                              contentPadding: EdgeInsets.zero,
                              leading: Container(
                                padding: const EdgeInsets.all(8),
                                decoration: BoxDecoration(
                                  color: colors.primary.withValues(alpha: 0.1),
                                  borderRadius: BorderRadius.circular(8),
                                ),
                                child: Icon(Icons.key_rounded, color: colors.primary, size: 20),
                              ),
                              title: const Text('Change Password', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
                              subtitle: Text(
                                'Update your password using verified current credentials.',
                                style: TextStyle(fontSize: 12, color: colors.textSecondary),
                              ),
                              trailing: ElevatedButton(
                                onPressed: () => ChangePasswordDialog.show(context),
                                style: ElevatedButton.styleFrom(
                                  backgroundColor: colors.primary,
                                  foregroundColor: colors.onPrimary,
                                  visualDensity: VisualDensity.compact,
                                ),
                                child: const Text('Change'),
                              ),
                            ),
                          ],
                        ),
                      ),

                      const SizedBox(height: AppSpacing.lg),

                      // 5. Sign Out Button
                      OutlinedButton.icon(
                        onPressed: () => _confirmLogout(context),
                        icon: const Icon(Icons.logout_rounded, color: Colors.red),
                        label: const Text('Sign Out of Principal Account', style: TextStyle(color: Colors.red, fontWeight: FontWeight.bold)),
                        style: OutlinedButton.styleFrom(
                          side: const BorderSide(color: Colors.red),
                          padding: const EdgeInsets.symmetric(vertical: 14),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                        ),
                      ),

                      const SizedBox(height: AppSpacing.xxl),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildInfoTile(BuildContext context, String label, String value, IconData icon) {
    final colors = context.colors;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12.0),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 18, color: colors.textSecondary),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(label, style: TextStyle(fontSize: 11, color: colors.textSecondary, fontWeight: FontWeight.w500)),
                const SizedBox(height: 2),
                Text(value, style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: colors.textPrimary)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
