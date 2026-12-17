import zipfile
import plistlib
import os

ipa_path = 'dist/go-on-latest.ipa'

with zipfile.ZipFile(ipa_path, 'r') as z:
    names = z.namelist()
    print(f"Total entries in IPA: {len(names)}")
    
    # Check Runner binary
    runner_binary = [n for n in names if n.endswith('Payload/Runner.app/Runner')]
    print(f"Runner binary found: {runner_binary}")
    if runner_binary:
        info = z.getinfo(runner_binary[0])
        print(f"  Runner binary uncompressed size: {info.file_size / (1024*1024):.2f} MB")
        header = z.read(runner_binary[0])[:16]
        print(f"  Magic header (hex): {header.hex()}")

    # Check Info.plist
    plist_name = 'Payload/Runner.app/Info.plist'
    if plist_name in names:
        plist_data = z.read(plist_name)
        try:
            parsed = plistlib.loads(plist_data)
            print(f"Bundle ID: {parsed.get('CFBundleIdentifier')}")
            print(f"Bundle Version: {parsed.get('CFBundleVersion')}")
            print(f"Short Version: {parsed.get('CFBundleShortVersionString')}")
            print(f"Minimum OS Version: {parsed.get('MinimumOSVersion')}")
            print(f"Executable: {parsed.get('CFBundleExecutable')}")
        except Exception as e:
            print("Error parsing Info.plist:", e)

    # Check CodeSignature
    signatures = [n for n in names if '_CodeSignature' in n]
    print(f"Total signature entries: {len(signatures)}")
    for s in signatures[:5]:
        print(f"  {s}")

    # Check Frameworks
    frameworks = sorted(set([n.split('/Frameworks/')[1].split('/')[0] for n in names if '/Frameworks/' in n and len(n.split('/Frameworks/')) > 1]))
    print(f"Frameworks found: {frameworks}")

    # Check app assets
    flutter_assets = [n for n in names if 'flutter_assets' in n]
    print(f"Total Flutter assets: {len(flutter_assets)}")
