with open('mobile/lib/widgets/common/server_unreachable_view.dart', 'r', encoding='utf-8') as f:
    txt = f.read()

# Only show secondary Retry Connection if primaryButtonText != 'Retry Connection'
old_secondary = '''                    // 7. SECONDARY ACTION (Text button "Retry Connection")
                    Center(
                      child: TextButton('''

new_secondary = '''                    // 7. SECONDARY ACTION (Text button "Retry Connection")
                    if (primaryButtonText != 'Retry Connection')
                      Center(
                        child: TextButton('''

txt = txt.replace(old_secondary, new_secondary, 1)

# Also ensure height is 48
txt = txt.replace('height: 52,\n                      child: ElevatedButton(', 'height: 48,\n                      child: ElevatedButton(', 1)

with open('mobile/lib/widgets/common/server_unreachable_view.dart', 'w', encoding='utf-8') as f:
    f.write(txt)
print('Updated server_unreachable_view.dart secondary button condition!')

with open('mobile/lib/student/screens/student_profile_screen.dart', 'r', encoding='utf-8') as f:
    st_txt = f.read()

# Replace Row with Wrap in Biometric Card Header
old_bio_header = '''                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Expanded(
                            child: Row(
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
                              Expanded(
                                child: Text(
                                  'Biometric Status',
                                  overflow: TextOverflow.ellipsis,
                                  style: TextStyle(
                                    fontSize: 15,
                                    fontWeight: FontWeight.bold,
                                    color: colors.primary,
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),'''

new_bio_header = '''                      Wrap(
                        alignment: WrapAlignment.spaceBetween,
                        crossAxisAlignment: WrapCrossAlignment.center,
                        spacing: 8,
                        runSpacing: 6,
                        children: [
                          Row(
                            mainAxisSize: MainAxisSize.min,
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
                          ),'''

st_txt = st_txt.replace(old_bio_header, new_bio_header, 1)

with open('mobile/lib/student/screens/student_profile_screen.dart', 'w', encoding='utf-8') as f:
    f.write(st_txt)
print('Updated student_profile_screen.dart with responsive Wrap!')
