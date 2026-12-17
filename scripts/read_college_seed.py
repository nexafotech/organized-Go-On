import os

if os.path.exists('college_seed'):
    for f in os.listdir('college_seed'):
        print('college_seed:', f)
        if f.endswith('.json'):
            with open(os.path.join('college_seed', f), 'r', encoding='utf-8') as fp:
                txt = fp.read()
                print(f"  size: {len(txt)}, sample: {txt[:200]}")
