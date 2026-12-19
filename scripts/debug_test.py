with open('mobile/test/server_connection_failure_view_test.dart', 'r', encoding='utf-8') as f:
    text = f.read()

target = "if (err != null) print('OVERFLOW_ERROR at ' + size.toString() + ': ' + err.toString());"
replacement = """if (err != null) {
          if (err is FlutterError) {
            for (final d in err.diagnostics) {
              print('DIAG: ' + d.toString());
            }
          }
        }"""

if target in text:
    text = text.replace(target, replacement)
    with open('mobile/test/server_connection_failure_view_test.dart', 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    print("Replaced!")
else:
    print("Target not found")
