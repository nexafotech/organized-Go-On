import os

# 1. Patch principal.py
with open("app/api/principal.py", "r", encoding="utf-8") as f:
    prin_code = f.read()

if "from app.services.sync_bus import sync_bus" not in prin_code:
    prin_code = "from app.services.sync_bus import sync_bus\n" + prin_code

if "sync_bus.publish" not in prin_code:
    target = "_notify_super_admins(\n        db,\n        f\"Principal Replied: {ticket.ticket_number}\",\n        f\"New message from Principal: {clean_msg[:120]}...\"\n    )\n\n    db.commit()"
    replacement = """_notify_super_admins(
        db,
        f"Principal Replied: {ticket.ticket_number}",
        f"New message from Principal: {clean_msg[:120]}..."
    )

    db.commit()

    try:
        sync_bus.publish(
            entity="support_tickets",
            action="REPLY",
            entity_id=ticket.id,
            ticket_id=ticket.id,
            ticket_number=ticket.ticket_number,
            ticket_title=ticket.title,
            sender_name=current_user.faculty_profile.full_name if current_user.faculty_profile else current_user.username,
            sender_role="PRINCIPAL",
            sender_id=current_user.id,
            user_id=None,
            message=clean_msg,
            message_id=msg.id,
        )
    except Exception:
        pass"""
    if target in prin_code:
        prin_code = prin_code.replace(target, replacement, 1)
        print("Patched principal.py reply sync")
    else:
        print("Warning: target not found in principal.py")

with open("app/api/principal.py", "w", encoding="utf-8") as f:
    f.write(prin_code)

# 2. Patch hod.py
with open("app/api/hod.py", "r", encoding="utf-8") as f:
    hod_code = f.read()

if "from app.services.sync_bus import sync_bus" not in hod_code:
    hod_code = "from app.services.sync_bus import sync_bus\n" + hod_code

if "sync_bus.publish" not in hod_code:
    target_hod = 'db.commit()\n\n    return {"message": "Reply sent successfully.", "message_id": msg.id}'
    # Look for the return in reply_support_ticket
    idx = hod_code.find('def reply_support_ticket(')
    if idx != -1:
        end_idx = hod_code.find('return {"message": "Reply sent successfully.", "message_id": msg.id}', idx)
        if end_idx != -1:
            snippet = hod_code[idx:end_idx + 80]
            replacement_hod = """try:
        sync_bus.publish(
            entity="support_tickets",
            action="REPLY",
            entity_id=ticket.id,
            ticket_id=ticket.id,
            ticket_number=ticket.ticket_number,
            ticket_title=ticket.title,
            sender_name=current_user.faculty_profile.full_name if current_user.faculty_profile else current_user.username,
            sender_role="HOD",
            sender_id=current_user.id,
            user_id=None,
            message=clean_msg,
            message_id=msg.id,
        )
    except Exception:
        pass

    return {"message": "Reply sent successfully.", "message_id": msg.id}"""
            hod_code = hod_code[:end_idx] + replacement_hod + hod_code[end_idx + 68:]
            print("Patched hod.py reply sync")

with open("app/api/hod.py", "w", encoding="utf-8") as f:
    f.write(hod_code)

print("Finished patching principal.py and hod.py")
