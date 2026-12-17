import json

with open(r'C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\.system_generated\logs\transcript_full.jsonl', 'r', encoding='utf-8') as f:
    lines = f.readlines()

data = json.loads(lines[47070])
content = data.get('content', '')
with open(r'e:\originalam\scripts\full_user_request_untruncated.txt', 'w', encoding='utf-8') as f_out:
    f_out.write(content)
print(f"Wrote {len(content)} characters to scripts/full_user_request_untruncated.txt")
