with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('function exportAdminPage')
print("=== exportAdminPage ===")
print(text[pos:pos+2000])
