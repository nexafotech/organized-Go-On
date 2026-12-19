import re

for screen in [
    'mobile/lib/principal/screens/principal_dashboard_screen.dart',
    'mobile/lib/hod/screens/hod_dashboard_screen.dart'
]:
    with open(screen, 'r', encoding='utf-8') as f:
        text = f.read()
    print("=" * 60)
    print("Screen:", screen)
    
    # Find Colors.white in TextStyle
    white_texts = re.findall(r'color:\s*Colors\.white[,\s]', text)
    print("Colors.white count:", len(white_texts))
    
    # Find Colors.black in TextStyle
    black_texts = re.findall(r'color:\s*Colors\.black[,\s]', text)
    print("Colors.black count:", len(black_texts))
    
    # Find hardcoded Color(0xFF...)
    hex_colors = set(re.findall(r'Color\((0x[0-9a-fA-F]+)\)', text))
    print("Unique hex colors:", len(hex_colors))
    for h in sorted(hex_colors):
        # Count occurrences
        cnt = text.count(h)
        print(f"  {h}: {cnt} times")
