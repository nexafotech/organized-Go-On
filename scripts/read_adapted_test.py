import json

with open('go_on_timetable_adapted_test.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print("Keys:", data.keys())
print("Prerequisites keys:", data.get("prerequisites", {}).keys())
print("Items count:", len(data.get("items", [])))
print("Sample item:", data.get("items", [])[:2])
print("Sample prereqs:", data.get("prerequisites", {}).get("class_section"))
