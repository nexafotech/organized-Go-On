with open('mobile/ios/Runner.xcodeproj/project.pbxproj', 'r', encoding='utf-8') as f:
    text = f.read()

import re
m = re.search(r'97C146E91CF9000F007C117D /\* Build configuration list for PBXProject "Runner" \*/ = \{([^}]+)\};', text)
if m:
    print(m.group(0))
    ids = re.findall(r'([A-F0-9]{24}) /\* (Debug|Release|Profile) \*/', m.group(1))
    for cid, cname in ids:
        cm = re.search(rf'{cid} /\* {cname} \*/ = \{{[^}}]*buildSettings = \{{(.*?)\}};\s*name = {cname};', text, re.DOTALL)
        if cm:
            print(f'\n=== PROJECT CONFIG {cname} ({cid}) ===')
            for line in cm.group(1).splitlines():
                if any(k in line for k in ['CODE_SIGN', 'DEVELOPMENT_TEAM', 'PROVISIONING', 'IPHONEOS_DEPLOYMENT_TARGET']):
                    print('  ', line.strip())
