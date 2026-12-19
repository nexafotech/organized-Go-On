with open('mobile/test/server_connection_failure_view_test.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re

pattern = re.compile(r'final err = tester\.takeException\(\);.*?expect\(err, isNull\);', re.DOTALL)
replacement = """final err = tester.takeException();
        if (err is FlutterError) {
          for (final d in err.diagnostics) {
            print('DIAG_NODE: ' + d.toString());
          }
        }
        expect(err, isNull);"""

text = pattern.sub(replacement, text)

with open('mobile/test/server_connection_failure_view_test.dart', 'w', encoding='utf-8', newline='') as f:
    f.write(text)
print("Updated successfully!")
