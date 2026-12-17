import shutil
import re

pbx_path = 'mobile/ios/Runner.xcodeproj/project.pbxproj'
bak_path = 'mobile/ios/Runner.xcodeproj/project.pbxproj.bak'

# 1. Backup
shutil.copyfile(pbx_path, bak_path)
print(f"1. Created backup at {bak_path}")

with open(pbx_path, 'r', encoding='utf-8') as f:
    text = f.read()

# 2. Add Runner.entitlements to PBXFileReference if missing
file_ref_line = '\t\t780000012EC3CC0400C636F2 /* Runner.entitlements */ = {isa = PBXFileReference; lastKnownFileType = text.plist.entitlements; path = Runner.entitlements; sourceTree = "<group>"; };\n'
if 'Runner.entitlements' not in text:
    info_ref_target = '97C147021CF9000F007C117D /* Info.plist */'
    idx = text.find(info_ref_target)
    assert idx != -1, "Info.plist reference not found"
    line_end = text.find('\n', idx) + 1
    text = text[:line_end] + file_ref_line + text[line_end:]
    print("2. Added Runner.entitlements PBXFileReference.")

# 3. Add to Runner PBXGroup children
group_child_line = '\t\t\t\t780000012EC3CC0400C636F2 /* Runner.entitlements */,\n'
if group_child_line not in text:
    group_target = '97C147021CF9000F007C117D /* Info.plist */,'
    idx = text.find(group_target)
    assert idx != -1, "Info.plist child not found in group"
    line_end = text.find('\n', idx) + 1
    text = text[:line_end] + group_child_line + text[line_end:]
    print("3. Added Runner.entitlements to Runner PBXGroup.")

# 4. TargetAttributes for Runner
old_target_attr = '''					97C146ED1CF9000F007C117D = {
						CreatedOnToolsVersion = 7.3.1;
						LastSwiftMigration = 1100;
					};'''

new_target_attr = '''					97C146ED1CF9000F007C117D = {
						CreatedOnToolsVersion = 7.3.1;
						DevelopmentTeam = "";
						LastSwiftMigration = 1100;
						ProvisioningStyle = Automatic;
					};'''

if old_target_attr in text:
    text = text.replace(old_target_attr, new_target_attr, 1)
    print("4. Updated TargetAttributes for Runner with Automatic ProvisioningStyle.")

# 5. Build settings for Runner target configurations
# For 97C147061CF9000F007C117D (Debug), 97C147071CF9000F007C117D (Release), 249021D4217E4FDB00AE95B9 (Profile)
configs = [
    ('97C147061CF9000F007C117D /* Debug */', 'Debug'),
    ('97C147071CF9000F007C117D /* Release */', 'Release'),
    ('249021D4217E4FDB00AE95B9 /* Profile */', 'Profile')
]

for cid, cname in configs:
    pattern = rf'({re.escape(cid)} = \{{[^}}]*buildSettings = \{{)'
    m = re.search(pattern, text)
    if m:
        # Check if CODE_SIGN_STYLE is already inside this block
        block_end = text.find('};', m.end())
        block_content = text[m.end():block_end]
        additions = []
        if 'CODE_SIGN_STYLE' not in block_content:
            additions.append('\t\t\t\tCODE_SIGN_STYLE = Automatic;')
        if 'CODE_SIGN_ENTITLEMENTS' not in block_content:
            additions.append('\t\t\t\tCODE_SIGN_ENTITLEMENTS = Runner/Runner.entitlements;')
        if 'DEVELOPMENT_TEAM' not in block_content:
            additions.append('\t\t\t\tDEVELOPMENT_TEAM = "";')
        
        if additions:
            insertion = '\n' + '\n'.join(additions)
            text = text[:m.end()] + insertion + text[m.end():]
            print(f"5. Added signing build settings to Runner {cname} config.")

with open(pbx_path, 'w', encoding='utf-8') as f:
    f.write(text)

print("SUCCESS: project.pbxproj updated cleanly!")
