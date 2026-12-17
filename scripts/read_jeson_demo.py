import os

demo_dir = 'jeson demo'
if os.path.exists(demo_dir):
    for f in os.listdir(demo_dir):
        p = os.path.join(demo_dir, f)
        if os.path.isfile(p):
            with open(p, 'r', encoding='utf-8') as fp:
                txt = fp.read()
                print(f"=== {f} (size {len(txt)}) ===")
                print(txt[:400])
