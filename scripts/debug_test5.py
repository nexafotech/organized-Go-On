with open('mobile/test/server_connection_failure_view_test.dart', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace the test check with finding the overflowing render flex
old_code = """        expect(find.text("Server can't be reached"), findsOneWidget);
        final err = tester.takeException();
        if (err != null) {
          print('ERROR_CLASS: ' + err.runtimeType.toString());
          for (final prop in err.diagnostics) {
            print('DIAG_PROP: ' + prop.name.toString() + ' -> ' + prop.toDescription().toString());
            if (prop.value is FlutterErrorDetails) {
              final det = prop.value as FlutterErrorDetails;
              print('DET_INFO: ${det.informationCollector?.call().map((x) => x.toString()).join("\\n")}');
            }
          }
        }
        expect(err, isNull);"""

new_code = """        expect(find.text("Server can't be reached"), findsOneWidget);
        for (final ro in tester.allRenderObjects) {
          if (ro is RenderFlex) {
            final desc = ro.toStringDeep();
            if (desc.contains('OVERFLOWING')) {
              print('FOUND_OVERFLOWING_RENDERFLEX at size $size:');
              print(desc.split('\\n').take(15).join('\\n'));
            }
          }
        }
        final err = tester.takeException();
        expect(err, isNull);"""

if old_code in text:
    text = text.replace(old_code, new_code)
    with open('mobile/test/server_connection_failure_view_test.dart', 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    print("Replaced with render flex finder!")
else:
    print("old_code not found")
