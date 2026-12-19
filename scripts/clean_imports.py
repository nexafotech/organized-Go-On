with open('mobile/lib/student/screens/student_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace("import 'package:flutter/foundation.dart';\n", "")
text = text.replace("import 'package:flutter/foundation.dart';\r\n", "")
text = text.replace("import '../../widgets/common/web_push_notification_card.dart';\n", "")
text = text.replace("import '../../widgets/common/web_push_notification_card.dart';\r\n", "")

with open('mobile/lib/student/screens/student_dashboard_screen.dart', 'w', encoding='utf-8') as f:
    f.write(text)
print('Cleaned imports successfully')
