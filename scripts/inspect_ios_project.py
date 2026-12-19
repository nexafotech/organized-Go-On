with open('mobile/ios/Runner.xcodeproj/project.pbxproj', 'r', encoding='utf-8') as f:
    text = f.read()

import re
bundle_ids = re.findall(r'PRODUCT_BUNDLE_IDENTIFIER\s*=\s*([^;]+);', text)
teams = re.findall(r'DEVELOPMENT_TEAM\s*=\s*([^;]+);', text)
sign_styles = re.findall(r'CODE_SIGN_STYLE\s*=\s*([^;]+);', text)
sign_identities = re.findall(r'CODE_SIGN_IDENTITY[^\=]*=\s*([^;]+);', text)
entitlements = re.findall(r'CODE_SIGN_ENTITLEMENTS\s*=\s*([^;]+);', text)
provisioning = re.findall(r'PROVISIONING_PROFILE[^\=]*=\s*([^;]+);', text)

print('PRODUCT_BUNDLE_IDENTIFIER:', set(bundle_ids))
print('DEVELOPMENT_TEAM:', set(teams))
print('CODE_SIGN_STYLE:', set(sign_styles))
print('CODE_SIGN_IDENTITY:', set(sign_identities))
print('CODE_SIGN_ENTITLEMENTS:', set(entitlements))
print('PROVISIONING_PROFILE:', set(provisioning))

# Find build configurations
configs = re.findall(r'/\* (Debug|Release|Profile) \*/ = \{[^}]*isa = XCBuildConfiguration;[^}]*buildSettings = \{([^}]*)\};', text)
for name, settings in configs:
    print(f"\n--- Configuration: {name} ---")
    for s in settings.split(';'):
        s_clean = s.strip()
        if any(k in s_clean for k in ['CODE_SIGN', 'DEVELOPMENT_TEAM', 'PROVISIONING', 'PRODUCT_BUNDLE_IDENTIFIER', 'IPHONEOS_DEPLOYMENT_TARGET']):
            print(' ', s_clean)
