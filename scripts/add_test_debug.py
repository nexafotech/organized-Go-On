with open('mobile/test/server_connection_failure_view_test.dart', 'r', encoding='utf-8') as f:
    txt = f.read()

txt = txt.replace('expect(tester.takeException(), isNull);', """final ex = tester.takeException();
        if (ex != null) {
          debugPrint('EX_DEBUG at size ' + size.toString() + ': ' + ex.toString());
        }
        expect(ex, isNull);""", 1)

with open('mobile/test/server_connection_failure_view_test.dart', 'w', encoding='utf-8') as f:
    f.write(txt)
print('Added debugPrint!')
