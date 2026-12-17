with open('app/api/__init__.py', 'r', encoding='utf-8') as f:
    text = f.read()

safe_text = text.encode('ascii', errors='replace').decode('ascii')
print(safe_text)
