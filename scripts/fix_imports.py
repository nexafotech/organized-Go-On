with open("app/api/principal.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

new_lines = []
for l in lines:
    if l.strip() == "import io":
        continue
    if l.strip() == "from __future__ import annotations":
        continue
    new_lines.append(l)

final_lines = ["from __future__ import annotations\n", "import io\n"] + new_lines
with open("app/api/principal.py", "w", encoding="utf-8") as f:
    f.writelines(final_lines)
print("Updated principal.py imports successfully!")
