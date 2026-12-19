with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'function (?:initAdminAuthModal|checkAdminAuth|loginAdmin|handleAdminLogin)[^{]*\{', text)
print("Auth functions:", matches)

# Find where checkAdminAuth is defined
idx = text.find('function checkAdminAuth')
if idx != -1:
    print("\ncheckAdminAuth snippet:")
    print(text[idx:idx+1200])

idx2 = text.find('function handleAdminLogin')
if idx2 != -1:
    print("\nhandleAdminLogin snippet:")
    print(text[idx2:idx2+1200])
