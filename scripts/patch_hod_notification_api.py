with open('app/api/hod.py', 'r', encoding='utf-8') as f:
    text = f.read()

old_needle = '"created_at": n.created_at.isoformat() if n.created_at else None,'
new_replacement = '''"data_payload": n.data_payload,
            "notification_type": n.notification_type,
            "is_pinned": getattr(n, "is_pinned", False),
            "created_at": n.created_at.isoformat() if n.created_at else None,'''

if old_needle in text:
    text = text.replace(old_needle, new_replacement, 1)
    with open('app/api/hod.py', 'w', encoding='utf-8') as f:
        f.write(text)
    print('Updated app/api/hod.py successfully!')
else:
    print('Needle not found!')
