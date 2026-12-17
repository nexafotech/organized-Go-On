with open('app/api/hod.py', 'r', encoding='utf-8') as f:
    text = f.read()

idx = 0
while True:
    idx = text.find('@router.get("/reports', idx)
    if idx == -1:
        break
    print(f'=== Found at index {idx} ===')
    print(text[idx:idx+1200])
    print('=' * 60)
    idx += 20
