with open('app/api/hod.py', 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace('@router.post("/support/tickets")', '@router.post("/support/tickets")\n@router.post("/support-tickets")')
text = text.replace('@router.get("/support/tickets")', '@router.get("/support/tickets")\n@router.get("/support-tickets")')
text = text.replace('@router.get("/support/tickets/{ticket_id}")', '@router.get("/support/tickets/{ticket_id}")\n@router.get("/support-tickets/{ticket_id}")')
text = text.replace('@router.post("/support/tickets/{ticket_id}/reply")', '@router.post("/support/tickets/{ticket_id}/reply")\n@router.post("/support-tickets/{ticket_id}/reply")')

with open('app/api/hod.py', 'w', encoding='utf-8') as f:
    f.write(text)

print('Added support aliases to hod.py')
