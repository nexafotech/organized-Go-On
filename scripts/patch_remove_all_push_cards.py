import os
import re

def patch_file(path, old, new, description):
    if not os.path.exists(path):
        print(f"Skipping {path} (file not found)")
        return False
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
    if old in content:
        content = content.replace(old, new)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Successfully patched {description} in {path}")
        return True
    else:
        # Check normalized line endings
        norm_content = content.replace('\r\n', '\n')
        norm_old = old.replace('\r\n', '\n')
        if norm_old in norm_content:
            norm_content = norm_content.replace(norm_old, new.replace('\r\n', '\n'))
            # restore CRLF if original had CRLF
            if '\r\n' in content:
                norm_content = norm_content.replace('\n', '\r\n')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(norm_content)
            print(f"Successfully patched (normalized) {description} in {path}")
            return True
        else:
            print(f"WARNING: Target not found for {description} in {path}")
            return False

def run_patches():
    # 1. web_push_notification_card.dart
    old_build = """  @override
  Widget build(BuildContext context) {
    if (!kIsWeb || _state == 'loading') {
      return const SizedBox.shrink();
    }

    final colors = context.colors;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Container(
      margin: const EdgeInsets.only(bottom: 16),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: isDark ? const Color(0xFF1E1A18) : colors.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: isDark ? const Color(0xFF2E2722) : colors.border,
          width: 1.2,
        ),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.04),
            blurRadius: 10,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: _buildStateContent(colors, isDark),
    );
  }"""
    new_build = """  @override
  Widget build(BuildContext context) {
    return const SizedBox.shrink();
  }"""
    patch_file('mobile/lib/widgets/common/web_push_notification_card.dart', old_build, new_build, "WebPushNotificationCard.build")

    # 2. student_dashboard_screen.dart
    old_student = "                if (kIsWeb) const WebPushNotificationCard(),\n"
    patch_file('mobile/lib/student/screens/student_dashboard_screen.dart', old_student, "", "student_dashboard_screen")

    # 3. principal_dashboard_screen.dart
    old_principal = "          if (kIsWeb) const WebPushNotificationCard(),\n"
    patch_file('mobile/lib/principal/screens/principal_dashboard_screen.dart', old_principal, "", "principal_dashboard_screen")

    # 4. hod_dashboard_screen.dart
    old_hod = """        // Web Push Notification Permission Prompt (Web Only)

        if (kIsWeb) ...[

          const WebPushNotificationCard(),

          const SizedBox(height: AppSpacing.md),

        ],"""
    patch_file('mobile/lib/hod/screens/hod_dashboard_screen.dart', old_hod, "        // Web push notification card removed", "hod_dashboard_screen")

    # 5. faculty_dashboard_screen.dart
    old_faculty = """                  // 2. Web Push Notification Permission & Status Card (Mobile Web / Chrome)
                  if (kIsWeb)
                    const WebPushNotificationCard(),"""
    patch_file('mobile/lib/faculty/screens/faculty_dashboard_screen.dart', old_faculty, "                  // Web push card removed", "faculty_dashboard_screen")

    # 6. faculty_notification_history_screen.dart
    old_fac_notif_1 = "            const WebPushNotificationCard(),\n"
    patch_file('mobile/lib/faculty/screens/faculty_notification_history_screen.dart', old_fac_notif_1, "", "faculty_notification_history 1")

    old_fac_notif_2 = """      itemCount: items.length + (kIsWeb ? 1 : 0),
      itemBuilder: (context, index) {
        if (kIsWeb && index == 0) {
          return const WebPushNotificationCard();
        }
        final item = items[kIsWeb ? index - 1 : index];
        return _buildNotificationCard(item, notifService, colors);
      },"""
    new_fac_notif_2 = """      itemCount: items.length,
      itemBuilder: (context, index) {
        final item = items[index];
        return _buildNotificationCard(item, notifService, colors);
      },"""
    patch_file('mobile/lib/faculty/screens/faculty_notification_history_screen.dart', old_fac_notif_2, new_fac_notif_2, "faculty_notification_history 2")

    # 7. goon-webpush.js
    for js_path in ['client/goon-webpush.js', 'mobile/build/web/goon-webpush.js', 'mobile/web/goon-webpush.js']:
        if not os.path.exists(js_path): continue
        with open(js_path, 'r', encoding='utf-8') as f:
            content = f.read()
        # Replace renderCard function body
        sub_pattern = r'renderCard:\s*async\s*function\([^\)]*\)\s*\{[\s\S]*?\n    \},'
        if re.search(sub_pattern, content):
            new_content = re.sub(sub_pattern, 'renderCard: async function(containerId, options) {\n      return;\n    },', content, count=1)
            with open(js_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print(f"Patched renderCard in {js_path}")
        else:
            print(f"Could not find renderCard regex in {js_path}")

    # 8. main.dart.js in client/ and mobile/build/web/
    for dart_js_path in ['client/main.dart.js', 'mobile/build/web/main.dart.js']:
        if not os.path.exists(dart_js_path): continue
        with open(dart_js_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 8a. Replace F(a){...} on Tw.prototype
        old_F = 'F(a){var s,r,q,p,o,n=null,m=this.d\nif(m==="loading")return B.aM\ns=A.am(a)\nr=A.a1(a).ax.a===B.aF\nm=r?B.WY:s.b\nq=A.e(14)\np=A.I(r?B.Yw:s.at,1.2)\no=A.a([new A.aF(0,B.E,B.D.m(0.04),B.du,10)],t.V)\nreturn A.m(n,this.ar9(s,r),B.h,n,n,new A.l(m,n,p,q,o,n,n,B.k),n,n,n,B.a26,B.X,n,n,n)},'
        new_F = 'F(a){return B.aM},'
        if old_F in content:
            content = content.replace(old_F, new_F)
            print(f"Patched F(a) in {dart_js_path}")
        else:
            norm_content = content.replace('\r\n', '\n')
            if old_F in norm_content:
                norm_content = norm_content.replace(old_F, new_F)
                content = norm_content
                print(f"Patched F(a) (normalized) in {dart_js_path}")
            else:
                print(f"WARNING: Could not find old_F in {dart_js_path}")

        # 8b. Replace B.jZ=new A.NU(null) with B.jZ=B.aM
        old_jZ = 'B.jZ=new A.NU(null)'
        new_jZ = 'B.jZ=B.aM'
        if old_jZ in content:
            content = content.replace(old_jZ, new_jZ)
            print(f"Patched B.jZ in {dart_js_path}")
        else:
            print(f"WARNING: Could not find old_jZ in {dart_js_path}")

        with open(dart_js_path, 'w', encoding='utf-8') as f:
            f.write(content)

if __name__ == '__main__':
    run_patches()
