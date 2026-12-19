path1 = "mobile/lib/principal/screens/principal_dashboard_screen.dart"
with open(path1, "r", encoding="utf-8") as f:
    t1 = f.read()

import re
# withOpacity(X) -> withValues(alpha: X)
t1 = re.sub(r'\.withOpacity\(([^\)]+)\)', r'.withValues(alpha: \1)', t1)
# In DropdownButtonFormField, value: -> initialValue:
t1 = t1.replace("DropdownButtonFormField<String>(\n                  value:", "DropdownButtonFormField<String>(\n                  initialValue:")
t1 = t1.replace("DropdownButtonFormField<String>(\r\n                  value:", "DropdownButtonFormField<String>(\r\n                  initialValue:")

# In ListTile trailing DropdownButton<int>, wait, DropdownButton uses value: but DropdownButtonFormField uses initialValue:
# Let's check line 1153:
# DropdownButton<int>( value: threshold, ... is fine, let's see which line was 1153
with open(path1, "w", encoding="utf-8") as f:
    f.write(t1)
print("Updated principal_dashboard_screen.dart")

path2 = "mobile/lib/principal/screens/principal_support_detail_screen.dart"
with open(path2, "r", encoding="utf-8") as f:
    t2 = f.read()

t2 = re.sub(r'\.withOpacity\(([^\)]+)\)', r'.withValues(alpha: \1)', t2)

with open(path2, "w", encoding="utf-8") as f:
    f.write(t2)
print("Updated principal_support_detail_screen.dart")
