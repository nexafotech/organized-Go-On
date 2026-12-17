with open('app/core/config.py', 'r', encoding='utf-8') as f:
    text = f.read()

safe_text = text.encode('ascii', errors='replace').decode('ascii')
print(safe_text)
