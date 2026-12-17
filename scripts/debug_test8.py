with open('mobile/test/server_connection_failure_view_test.dart', 'r', encoding='utf-8') as f:
    text = f.read()

if "import 'package:flutter/rendering.dart';" not in text:
    text = "import 'package:flutter/rendering.dart';\n" + text

with open('mobile/test/server_connection_failure_view_test.dart', 'w', encoding='utf-8', newline='') as f:
    f.write(text)
print("Import added!")
