import re

path = r'app/api/admin_hod_integration.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Normalize CRLF to \n for matching
is_crlf = '\r\n' in content
content_lf = content.replace('\r\n', '\n')

if 'import json' not in content_lf:
    content_lf = content_lf.replace('import secrets\n', 'import secrets\nimport json\n')

old_notify_pattern = r'def _notify_user\(db: Session, user_id: int, title: str, body: str, channel: str = "GO_ON_ADMIN"\):[\s\S]*?db\.add\(log\)'
new_notify = '''def _notify_user(db: Session, user_id: int, title: str, body: str, channel: str = "GO_ON_ADMIN", data_payload: Optional[str] = None):
    log = NotificationLog(
        user_id=user_id,
        notification_type="ADMIN",
        channel_id=channel,
        title=title,
        body=body,
        data_payload=data_payload,
        status="SENT",
        is_read=False,
        is_deleted=False,
    )
    db.add(log)'''

content_lf, n1 = re.subn(old_notify_pattern, new_notify, content_lf)
print(f'Replaced _notify_user: {n1}')

old_reply_pattern = r'# Notify ticket creator \(HOD or Principal\)\n\s+if ticket\.creator:\n\s+_notify_user\([\s\S]*?channel="GO_ON_ADMIN"\n\s+\)'
new_reply_call = '''# Notify ticket creator (HOD or Principal)
    if ticket.creator:
        payload = json.dumps({
            "route": "support_tickets",
            "ticket_id": ticket.id,
            "ticket_number": ticket.ticket_number,
            "sender_name": "Super Admin",
            "type": "support_reply"
        })
        _notify_user(
            db, ticket.creator.id,
            f"Super Admin Replied: {ticket.ticket_number}",
            f"Admin responded to your ticket '{ticket.title}': {clean_msg[:120]}...",
            channel="GO_ON_ADMIN",
            data_payload=payload
        )'''

content_lf, n2 = re.subn(old_reply_pattern, new_reply_call, content_lf)
print(f'Replaced reply call: {n2}')

if is_crlf:
    final_content = content_lf.replace('\n', '\r\n')
else:
    final_content = content_lf

with open(path, 'w', encoding='utf-8') as f:
    f.write(final_content)

print('Updated successfully!')
