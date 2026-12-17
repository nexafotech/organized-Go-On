import re

path = r"mobile/lib/hod/screens/hod_profile_screen.dart"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# Replace any variant of 'Administrative Role' tile
pattern = r"_buildInfoTile\(context,\s*'Administrative Role',\s*'.*?',\s*Icons\.verified_user_outlined\)"
replacement = "_buildInfoTile(context, 'Administrative Role', 'HOD has full authorization in this dept', Icons.verified_user_outlined)"

new_content, count = re.subn(pattern, replacement, content)
assert count == 1, f"Expected 1 replacement, got {count}"

with open(path, "w", encoding="utf-8") as f:
    f.write(new_content)

print(f"Successfully replaced Administrative Role text ({count} match)")
