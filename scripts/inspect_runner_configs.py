with open('mobile/ios/Runner.xcodeproj/project.pbxproj', 'r', encoding='utf-8') as f:
    text = f.read()

import re
m = re.search(r'97C147051CF9000F007C117D /\* Build configuration list for PBXNativeTarget "Runner" \*/ = \{([^}]+)\};', text)
if m:
    print(m.group(0))
    ids = re.findall(r'([A-F0-9]{24}) /\* (Debug|Release|Profile) \*/', m.group(1))
    for cid, cname in ids:
        cm = re.search(rf'{cid} /\* {cname} \*/ = \{{[^}}]*buildSettings = \{{(.*?)\}};\s*name = {cname};', text, re.DOTALL)
        if cm:
            print(f'\n=== CONFIG {cname} ({cid}) ===')
            for line in cm.group(1).splitlines():
                line_str = line.strip()
                if line_str:
                    print('  ', line_str)
