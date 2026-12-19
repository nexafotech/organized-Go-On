with open("scripts/test_web_push_comprehensive.py", "r", encoding="utf-8") as f:
    text = f.read()

text = text.replace('wait_until="networkidle"', 'wait_until="domcontentloaded"')

with open("scripts/test_web_push_comprehensive.py", "w", encoding="utf-8") as f:
    f.write(text)

print("Updated wait_until to domcontentloaded successfully!")
