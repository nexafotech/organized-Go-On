import re

# -------------------------------------------------------------
# 1. Patch mobile/lib/core/network/api_client.dart
# -------------------------------------------------------------
with open("mobile/lib/core/network/api_client.dart", "r", encoding="utf-8") as f:
    client_code = f.read()

target_h = "    if (isJson) {\n      headers['Content-Type'] = 'application/json';\n      headers['Accept'] = 'application/json';\n    }"
repl_h = "    if (isJson) {\n      headers['Content-Type'] = 'application/json';\n      headers['Accept'] = 'application/json';\n    }\n    headers['Cache-Control'] = 'no-cache, no-store, must-revalidate';\n    headers['Pragma'] = 'no-cache';"

if target_h not in client_code:
    target_h = target_h.replace("\n", "\r\n")
    repl_h = repl_h.replace("\n", "\r\n")

if target_h in client_code:
    client_code = client_code.replace(target_h, repl_h, 1)
    with open("mobile/lib/core/network/api_client.dart", "w", encoding="utf-8") as f:
        f.write(client_code)
    print("Patched api_client.dart")
else:
    print("Notice: target_h not found in api_client.dart (might already be patched)")

# -------------------------------------------------------------
# 2. Patch mobile/lib/models/student_model.dart
# -------------------------------------------------------------
with open("mobile/lib/models/student_model.dart", "r", encoding="utf-8") as f:
    model_code = f.read()

# Add fields
target_f = "  final String? avatarId;\n"
repl_f = "  final String? avatarId;\n  final bool isFaceEnrolled;\n  final int faceTemplatesCount;\n  final String biometricStatus;\n"
if target_f not in model_code:
    target_f = target_f.replace("\n", "\r\n")
    repl_f = repl_f.replace("\n", "\r\n")
assert target_f in model_code, "target_f not found in student_model.dart"
model_code = model_code.replace(target_f, repl_f, 1)

# Add constructor params
target_c = "    this.missableFutureClasses,\n    this.avatarId,\n  });"
repl_c = "    this.missableFutureClasses,\n    this.avatarId,\n    this.isFaceEnrolled = false,\n    this.faceTemplatesCount = 0,\n    this.biometricStatus = 'ENROLLMENT_INCOMPLETE',\n  });"
if target_c not in model_code:
    target_c = target_c.replace("\n", "\r\n")
    repl_c = repl_c.replace("\n", "\r\n")
assert target_c in model_code, "target_c not found in student_model.dart"
model_code = model_code.replace(target_c, repl_c, 1)

# Add copyWith params
target_cw = "    String? avatarId,\n  }) {"
repl_cw = "    String? avatarId,\n    bool? isFaceEnrolled,\n    int? faceTemplatesCount,\n    String? biometricStatus,\n  }) {"
if target_cw not in model_code:
    target_cw = target_cw.replace("\n", "\r\n")
    repl_cw = repl_cw.replace("\n", "\r\n")
assert target_cw in model_code, "target_cw not found in student_model.dart"
model_code = model_code.replace(target_cw, repl_cw, 1)

target_cw_ret = "      avatarId: avatarId ?? this.avatarId,\n    );"
repl_cw_ret = "      avatarId: avatarId ?? this.avatarId,\n      isFaceEnrolled: isFaceEnrolled ?? this.isFaceEnrolled,\n      faceTemplatesCount: faceTemplatesCount ?? this.faceTemplatesCount,\n      biometricStatus: biometricStatus ?? this.biometricStatus,\n    );"
if target_cw_ret not in model_code:
    target_cw_ret = target_cw_ret.replace("\n", "\r\n")
    repl_cw_ret = repl_cw_ret.replace("\n", "\r\n")
assert target_cw_ret in model_code, "target_cw_ret not found in student_model.dart"
model_code = model_code.replace(target_cw_ret, repl_cw_ret, 1)

# Add fromJson
target_fj = "      avatarId: json['avatar_id'] as String?,\n    );"
repl_fj = "      avatarId: json['avatar_id'] as String?,\n      isFaceEnrolled: json['is_face_enrolled'] as bool? ?? ((json['face_templates_count'] as int? ?? 0) >= 3),\n      faceTemplatesCount: json['face_templates_count'] as int? ?? 0,\n      biometricStatus: json['biometric_status'] as String? ?? 'ENROLLMENT_INCOMPLETE',\n    );"
if target_fj not in model_code:
    target_fj = target_fj.replace("\n", "\r\n")
    repl_fj = repl_fj.replace("\n", "\r\n")
assert target_fj in model_code, "target_fj not found in student_model.dart"
model_code = model_code.replace(target_fj, repl_fj, 1)

with open("mobile/lib/models/student_model.dart", "w", encoding="utf-8") as f:
    f.write(model_code)
print("Patched student_model.dart")

# -------------------------------------------------------------
# 3. Patch mobile/lib/services/biometric_enrollment_service.dart
# -------------------------------------------------------------
with open("mobile/lib/services/biometric_enrollment_service.dart", "r", encoding="utf-8") as f:
    serv_code = f.read()

target_srv = "  void clearValidation() {\n    _lastValidation = null;"
repl_srv = """  void clearStatus() {
    _status = null;
    _lastValidation = null;
    _errorMessage = null;
    _successMessage = null;
    notifyListeners();
  }

  void clearValidation() {
    _lastValidation = null;"""

if target_srv not in serv_code:
    target_srv = target_srv.replace("\n", "\r\n")
    repl_srv = repl_srv.replace("\n", "\r\n")
assert target_srv in serv_code, "target_srv not found in biometric_enrollment_service.dart"
serv_code = serv_code.replace(target_srv, repl_srv, 1)

with open("mobile/lib/services/biometric_enrollment_service.dart", "w", encoding="utf-8") as f:
    f.write(serv_code)
print("Patched biometric_enrollment_service.dart")

# -------------------------------------------------------------
# 4. Patch mobile/test/biometric_enrollment_test.dart
# -------------------------------------------------------------
with open("mobile/test/biometric_enrollment_test.dart", "r", encoding="utf-8") as f:
    test_code = f.read()

target_mock = "  @override\n  void clearValidation() {"
repl_mock = "  @override\n  void clearStatus() {\n    _status = null;\n    _lastValidation = null;\n    notifyListeners();\n  }\n\n  @override\n  void clearValidation() {"

if target_mock not in test_code:
    target_mock = target_mock.replace("\n", "\r\n")
    repl_mock = repl_mock.replace("\n", "\r\n")
assert target_mock in test_code, "target_mock not found in biometric_enrollment_test.dart"
test_code = test_code.replace(target_mock, repl_mock, 1)

with open("mobile/test/biometric_enrollment_test.dart", "w", encoding="utf-8") as f:
    f.write(test_code)
print("Patched biometric_enrollment_test.dart")

# -------------------------------------------------------------
# 5. Patch mobile/lib/student/screens/biometric_enrollment_screen.dart
# -------------------------------------------------------------
with open("mobile/lib/student/screens/biometric_enrollment_screen.dart", "r", encoding="utf-8") as f:
    screen_code = f.read()

target_sync = """  void _syncCurrentStep(EnrollmentStatusModel? status) {
    if (status == null) return;
    if (status.templatesCount == 0) {
      _currentStep = 'FRONTAL';
    } else if (status.templatesCount == 1) {
      _currentStep = 'LEFT_15';
    } else if (status.templatesCount == 2) {
      _currentStep = 'RIGHT_15';
    } else {
      _currentStep = 'COMPLETE';
    }
    _activePose = _resolvePose();
  }"""

repl_sync = """  void _syncCurrentStep(EnrollmentStatusModel? status) {
    if (status == null) return;
    if (status.templatesCount == 0) {
      _currentStep = 'FRONTAL';
    } else if (status.templatesCount == 1) {
      _currentStep = 'LEFT_15';
    } else if (status.templatesCount == 2) {
      _currentStep = 'RIGHT_15';
    } else {
      _currentStep = 'COMPLETE';
    }
    _activePose = _resolvePose();
    if (status.templatesCount >= 3) {
      _showingIntro = false;
    }
    if (mounted) {
      setState(() {});
    }
  }"""

if target_sync not in screen_code:
    target_sync = target_sync.replace("\n", "\r\n")
    repl_sync = repl_sync.replace("\n", "\r\n")
assert target_sync in screen_code, "target_sync not found in biometric_enrollment_screen.dart"
screen_code = screen_code.replace(target_sync, repl_sync, 1)

# In initState, ensure setState on completion
target_init = """      service.fetchEnrollmentStatus().then((_) {
        _syncCurrentStep(service.status);
      });"""

repl_init = """      service.fetchEnrollmentStatus().then((_) {
        if (mounted) {
          _syncCurrentStep(service.status);
        }
      });"""

if target_init not in screen_code:
    target_init = target_init.replace("\n", "\r\n")
    repl_init = repl_init.replace("\n", "\r\n")
assert target_init in screen_code, "target_init not found in biometric_enrollment_screen.dart"
screen_code = screen_code.replace(target_init, repl_init, 1)

with open("mobile/lib/student/screens/biometric_enrollment_screen.dart", "w", encoding="utf-8") as f:
    f.write(screen_code)
print("Patched biometric_enrollment_screen.dart")

# -------------------------------------------------------------
# 6. Patch mobile/lib/student/screens/student_profile_screen.dart
# -------------------------------------------------------------
with open("mobile/lib/student/screens/student_profile_screen.dart", "r", encoding="utf-8") as f:
    prof_code = f.read()

target_card = """                // Academic & Student Information
                GlassCard(
                  variant: GlassCardVariant.standard,
                  padding: const EdgeInsets.symmetric(vertical: AppSpacing.sm),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Padding(
                        padding: const EdgeInsets.symmetric(
                            horizontal: AppSpacing.md, vertical: AppSpacing.xs),
                        child: Text(
                          'Academic Details',
                          style: TextStyle(
                            fontSize: 15,
                            fontWeight: FontWeight.bold,
                            color: colors.primary,
                          ),
                        ),
                      ),
                      Divider(height: 1, color: colors.glassBorder),
                      _buildInfoTile(context, 'Full Name', summary.fullName,
                          Icons.badge_outlined),
                      Divider(height: 1, indent: 56, color: colors.glassBorder),
                      _buildInfoTile(context, 'Register Number',
                          summary.registerNumber, Icons.pin_outlined),
                      Divider(height: 1, indent: 56, color: colors.glassBorder),
                      _buildInfoTile(
                          context,
                          'College Email',
                          summary.email ?? 'Not specified',
                          Icons.email_outlined),
                      Divider(height: 1, indent: 56, color: colors.glassBorder),
                      _buildInfoTile(
                          context,
                          'Contact Phone',
                          (summary.phone != null &&
                                  summary.phone!.trim().isNotEmpty)
                              ? summary.phone!
                              : 'Not specified',
                          Icons.phone_outlined),
                      Divider(height: 1, indent: 56, color: colors.glassBorder),
                      _buildInfoTile(
                          context,
                          'Class Section',
                          summary.className ?? 'Not assigned',
                          Icons.school_outlined),
                      Divider(height: 1, indent: 56, color: colors.glassBorder),
                      _buildInfoTile(context, 'Department',
                          summary.department ?? 'N/A', Icons.business_outlined),
                      Divider(height: 1, indent: 56, color: colors.glassBorder),
                      _buildInfoTile(context, 'Academic Semester',
                          semesterDisplay, Icons.calendar_today_outlined),
                    ],
                  ),
                ),
                const SizedBox(height: AppSpacing.md),"""

repl_card = """                // Academic & Student Information
                GlassCard(
                  variant: GlassCardVariant.standard,
                  padding: const EdgeInsets.symmetric(vertical: AppSpacing.sm),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Padding(
                        padding: const EdgeInsets.symmetric(
                            horizontal: AppSpacing.md, vertical: AppSpacing.xs),
                        child: Text(
                          'Academic Details',
                          style: TextStyle(
                            fontSize: 15,
                            fontWeight: FontWeight.bold,
                            color: colors.primary,
                          ),
                        ),
                      ),
                      Divider(height: 1, color: colors.glassBorder),
                      _buildInfoTile(context, 'Full Name', summary.fullName,
                          Icons.badge_outlined),
                      Divider(height: 1, indent: 56, color: colors.glassBorder),
                      _buildInfoTile(context, 'Register Number',
                          summary.registerNumber, Icons.pin_outlined),
                      Divider(height: 1, indent: 56, color: colors.glassBorder),
                      _buildInfoTile(
                          context,
                          'College Email',
                          summary.email ?? 'Not specified',
                          Icons.email_outlined),
                      Divider(height: 1, indent: 56, color: colors.glassBorder),
                      _buildInfoTile(
                          context,
                          'Contact Phone',
                          (summary.phone != null &&
                                  summary.phone!.trim().isNotEmpty)
                              ? summary.phone!
                              : 'Not specified',
                          Icons.phone_outlined),
                      Divider(height: 1, indent: 56, color: colors.glassBorder),
                      _buildInfoTile(
                          context,
                          'Class Section',
                          summary.className ?? 'Not assigned',
                          Icons.school_outlined),
                      Divider(height: 1, indent: 56, color: colors.glassBorder),
                      _buildInfoTile(context, 'Department',
                          summary.department ?? 'N/A', Icons.business_outlined),
                      Divider(height: 1, indent: 56, color: colors.glassBorder),
                      _buildInfoTile(context, 'Academic Semester',
                          semesterDisplay, Icons.calendar_today_outlined),
                    ],
                  ),
                ),
                const SizedBox(height: AppSpacing.md),

                // Biometric Face Recognition Status Card
                GlassCard(
                  variant: GlassCardVariant.standard,
                  padding: const EdgeInsets.all(AppSpacing.cardInnerPadding),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Row(
                            children: [
                              Container(
                                padding: const EdgeInsets.all(AppSpacing.xs),
                                decoration: BoxDecoration(
                                  color: (summary.isFaceEnrolled || summary.faceTemplatesCount >= 3)
                                      ? colors.present.withValues(alpha: 0.15)
                                      : colors.warning.withValues(alpha: 0.15),
                                  shape: BoxShape.circle,
                                ),
                                child: Icon(
                                  (summary.isFaceEnrolled || summary.faceTemplatesCount >= 3)
                                      ? Icons.face_retouching_natural_rounded
                                      : Icons.face_unlock_rounded,
                                  size: 18,
                                  color: (summary.isFaceEnrolled || summary.faceTemplatesCount >= 3)
                                      ? colors.present
                                      : colors.warning,
                                ),
                              ),
                              const SizedBox(width: AppSpacing.sm),
                              Text(
                                'Biometric Status',
                                style: TextStyle(
                                  fontSize: 15,
                                  fontWeight: FontWeight.bold,
                                  color: colors.primary,
                                ),
                              ),
                            ],
                          ),
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                            decoration: BoxDecoration(
                              color: (summary.isFaceEnrolled || summary.faceTemplatesCount >= 3)
                                  ? colors.presentBg
                                  : colors.warningBg,
                              borderRadius: AppRadius.pillBorder,
                              border: Border.all(
                                color: (summary.isFaceEnrolled || summary.faceTemplatesCount >= 3)
                                    ? colors.present
                                    : colors.warning,
                                width: 1,
                              ),
                            ),
                            child: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Icon(
                                  (summary.isFaceEnrolled || summary.faceTemplatesCount >= 3)
                                      ? Icons.verified_rounded
                                      : Icons.error_outline_rounded,
                                  size: 12,
                                  color: (summary.isFaceEnrolled || summary.faceTemplatesCount >= 3)
                                      ? colors.present
                                      : colors.warning,
                                ),
                                const SizedBox(width: 4),
                                Text(
                                  (summary.isFaceEnrolled || summary.faceTemplatesCount >= 3)
                                      ? 'Enrolled (3/3)'
                                      : 'Not Enrolled (${summary.faceTemplatesCount}/3)',
                                  style: TextStyle(
                                    color: (summary.isFaceEnrolled || summary.faceTemplatesCount >= 3)
                                        ? colors.present
                                        : colors.warning,
                                    fontSize: 11,
                                    fontWeight: FontWeight.bold,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: AppSpacing.sm),
                      Text(
                        (summary.isFaceEnrolled || summary.faceTemplatesCount >= 3)
                            ? 'Your face biometrics are verified and active for AI classroom attendance.'
                            : 'Face enrollment is missing or was reset. Facial registration is required to be recognized in class.',
                        style: TextStyle(fontSize: 12, color: colors.textSecondary),
                      ),
                      const SizedBox(height: AppSpacing.sm),
                      OutlinedButton.icon(
                        style: OutlinedButton.styleFrom(
                          foregroundColor: colors.primary,
                          side: BorderSide(color: colors.primary.withValues(alpha: 0.3)),
                          shape: RoundedRectangleBorder(borderRadius: AppRadius.pillBorder),
                          padding: const EdgeInsets.symmetric(vertical: 8),
                        ),
                        icon: Icon(
                          (summary.isFaceEnrolled || summary.faceTemplatesCount >= 3)
                              ? Icons.visibility_outlined
                              : Icons.add_a_photo_outlined,
                          size: 16,
                        ),
                        label: Text(
                          (summary.isFaceEnrolled || summary.faceTemplatesCount >= 3)
                              ? 'View Enrollment Details'
                              : 'Enroll Face Biometrics Now',
                          style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 12),
                        ),
                        onPressed: () {
                          Navigator.push(
                            context,
                            MaterialPageRoute(builder: (_) => const BiometricEnrollmentScreen()),
                          ).then((_) {
                            studentService.fetchStudentSummary();
                          });
                        },
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: AppSpacing.md),"""

if target_card not in prof_code:
    target_card = target_card.replace("\n", "\r\n")
    repl_card = repl_card.replace("\n", "\r\n")
assert target_card in prof_code, "target_card not found in student_profile_screen.dart"
prof_code = prof_code.replace(target_card, repl_card, 1)

# Also update the primary button onPressed to refresh summary on return
target_nav = """                        onPressed: () {
                          Navigator.push(
                            context,
                            MaterialPageRoute(
                                builder: (_) =>
                                    const BiometricEnrollmentScreen()),
                          );
                        },"""

repl_nav = """                        onPressed: () {
                          Navigator.push(
                            context,
                            MaterialPageRoute(
                                builder: (_) =>
                                    const BiometricEnrollmentScreen()),
                          ).then((_) {
                            studentService.fetchStudentSummary();
                          });
                        },"""

if target_nav not in prof_code:
    target_nav = target_nav.replace("\n", "\r\n")
    repl_nav = repl_nav.replace("\n", "\r\n")
assert target_nav in prof_code, "target_nav not found in student_profile_screen.dart"
prof_code = prof_code.replace(target_nav, repl_nav, 1)

with open("mobile/lib/student/screens/student_profile_screen.dart", "w", encoding="utf-8") as f:
    f.write(prof_code)
print("Patched student_profile_screen.dart")
