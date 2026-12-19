with open('app/api/admin.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for j in range(2620, 2660):
    print(f"{j+1}: {lines[j].rstrip()}")
