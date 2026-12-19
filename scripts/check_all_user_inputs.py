import json

with open(r'C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\.system_generated\logs\transcript.jsonl', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print(f"Total lines: {len(lines)}")
user_inputs = []
for i, line in enumerate(lines):
    try:
        data = json.loads(line)
        if data.get('type') == 'USER_INPUT' or data.get('source') == 'USER_EXPLICIT':
            user_inputs.append((i, data.get('step_index'), data.get('content', '')[:120]))
    except:
        pass

for i, step, c in user_inputs[-5:]:
    print(f"Line {i} | Step {step} | Content: {repr(c)}")
