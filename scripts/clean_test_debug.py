with open('mobile/test/server_connection_failure_view_test.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
pattern = re.compile(r'final err = tester\.takeException\(\);.*?expect\(err, isNull\);', re.DOTALL)
replacement = "expect(tester.takeException(), isNull);"
text = pattern.sub(replacement, text)

# Remove the rendering import if needed, or leave it
with open('mobile/test/server_connection_failure_view_test.dart', 'w', encoding='utf-8', newline='') as f:
    f.write(text)
print("Cleaned up test file!")
