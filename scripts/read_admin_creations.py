with open('app/api/admin.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print("=== create_faculty ===")
for j in range(192, 235):
    print(f"{j+1}: {lines[j].rstrip()}")

print("\n=== create_student ===")
for j in range(747, 790):
    print(f"{j+1}: {lines[j].rstrip()}")
