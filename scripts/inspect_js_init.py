with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    text = f.read()

print("File ends at index:", len(text))
# Find DOMContentLoaded or window.onload
idx = text.rfind('addEventListener')
if idx != -1:
    print("Last addEventListener at index:", idx)
    print(text[idx:idx+1000])
