with open('mobile/lib/widgets/avatar/avatar_picker_sheet.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.finditer(r'(Container|ClipRRect|ClipOval|Decoration|Image)', text)
for m in list(matches)[:10]:
    start = max(0, m.start() - 30)
    end = min(len(text), m.end() + 100)
    print("Match at", m.start(), ":", text[start:end].replace('\n', ' '))
