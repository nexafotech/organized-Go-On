import json

with open(r'C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\.system_generated\logs\transcript.jsonl', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print(f"Total lines: {len(lines)}")
for i in range(max(0, len(lines) - 20), len(lines)):
    try:
        data = json.loads(lines[i])
        step = data.get('step_index')
        t = data.get('type')
        source = data.get('source')
        content = data.get('content') or ''
        if t == 'USER_INPUT' or source == 'USER_EXPLICIT':
            print(f"Index {i} | Step {step} | Type {t} | Source {source} | Content:\n{content[:300]}\n---")
    except Exception as e:
        print(f"Err on line {i}: {e}")
