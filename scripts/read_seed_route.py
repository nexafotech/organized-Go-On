with open('app/api/admin.py', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('@router.post("/import/college-seed"')
print("=== /import/college-seed ===")
print(text[pos:pos+2000])
