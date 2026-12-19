with open('mobile/lib/core/theme/app_tokens.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
m_light = re.search(r'static const AppColors light =', text)
if m_light:
    print("LIGHT:")
    print(text[m_light.start():m_light.start()+1500].encode('ascii', errors='replace').decode('ascii'))

m_dark = re.search(r'static const AppColors dark =', text)
if m_dark:
    print("\nDARK:")
    print(text[m_dark.start():m_dark.start()+1500].encode('ascii', errors='replace').decode('ascii'))
