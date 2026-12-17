with open("scripts/test_web_push_comprehensive.py", "r", encoding="utf-8") as f:
    text = f.read()

target = "import sys\nimport os\n"
if target not in text:
    target = target.replace("\n", "\r\n")

replacement = target + 'sys.path.insert(0, os.path.abspath("."))\n'.replace("\n", "\r\n" if "\r\n" in target else "\n")
text = text.replace(target, replacement, 1)

with open("scripts/test_web_push_comprehensive.py", "w", encoding="utf-8") as f:
    f.write(text)

print("Updated sys.path in scripts/test_web_push_comprehensive.py")
