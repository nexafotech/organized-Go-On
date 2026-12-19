path = r"mobile/lib/widgets/holiday/holiday_management_sheet.dart"
with open(path, "r", encoding="utf-8") as f:
    c = f.read()
c = c.replace("String _filterStatus = 'ACTIVE';", "String _filterStatus = 'ALL';")
with open(path, "w", encoding="utf-8") as f:
    f.write(c)
print("Updated _filterStatus default to ALL successfully")
