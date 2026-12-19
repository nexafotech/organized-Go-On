import re

for fpath in [
    'mobile/lib/principal/screens/principal_dashboard_screen.dart',
    'mobile/lib/principal/screens/principal_profile_screen.dart',
    'mobile/lib/hod/screens/hod_dashboard_screen.dart',
    'mobile/lib/hod/screens/hod_profile_screen.dart'
]:
    with open(fpath, 'r', encoding='utf-8') as f:
        text = f.read()
    print("=" * 60)
    print("File:", fpath)
    # Search for avatar usages
    matches = re.findall(r'(\b\w*avatar\w*\b|\bCircleAvatar\b|\bClipOval\b|\bClipRRect\b)', text, re.IGNORECASE)
    print("Matches:", set(matches))
    for m in re.finditer(r'(CircleAvatar|ClipOval|avatar_id|avatarUrl|userAvatar|buildAvatar|Image\.network|Image\.asset|NetworkImage)', text):
        start = max(0, m.start() - 100)
        end = min(len(text), m.end() + 200)
        print("--- Match context: ---")
        print(text[start:end])
        print("----------------------")
        break
