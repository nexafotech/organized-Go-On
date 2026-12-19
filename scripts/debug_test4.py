with open('mobile/test/server_connection_failure_view_test.dart', 'r', encoding='utf-8') as f:
    text = f.read()

target = "print('DET_INFO: ' + det.informationCollector?.call().map((x) => x.toString()).join('\\n').toString());"
replacement = "print('DET_INFO: ${det.informationCollector?.call().map((x) => x.toString()).join(\"\\\\n\")}');"

if target in text:
    text = text.replace(target, replacement)
    with open('mobile/test/server_connection_failure_view_test.dart', 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    print("Replaced!")
else:
    print("Target not found")
