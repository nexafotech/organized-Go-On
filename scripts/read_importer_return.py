with open('app/services/college_importer.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for j in range(1715, 1750):
    print(f"{j+1}: {lines[j].rstrip()}")
