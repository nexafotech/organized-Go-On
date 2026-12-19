with open('app/api/auth.py', 'r', encoding='utf-8') as f:
    text = f.read()

print("File length:", len(text))
print("Has admin@123:", "admin@123" in text)
print("Has locked_until:", "locked_until" in text)
print("Has change_password:", "change_password" in text)
