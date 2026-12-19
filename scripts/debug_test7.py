with open('mobile/test/server_connection_failure_view_test.dart', 'r', encoding='utf-8') as f:
    text = f.read()

target = "expect(err, isNull);"
replacement = """if (err != null) {
          tester.allRenderObjects.whereType<RenderFlex>().forEach((rf) {
            final str = rf.toString();
            if (str.contains('OVERFLOWING') || str.contains('overflowed')) {
              print('OVERFLOWING_WIDGET: ' + rf.toStringDeep());
            }
          });
        }
        expect(err, isNull);"""

if target in text:
    text = text.replace(target, replacement, 1)
    with open('mobile/test/server_connection_failure_view_test.dart', 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    print("Replaced!")
else:
    print("Target not found")
