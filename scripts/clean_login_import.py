with open('mobile/lib/auth/screens/login_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace("import 'package:http/http.dart' as http;\n", "")
text = text.replace("import 'package:http/http.dart' as http;\r\n", "")

with open('mobile/lib/auth/screens/login_screen.dart', 'w', encoding='utf-8', newline='') as f:
    f.write(text)
print("Import cleaned successfully")
