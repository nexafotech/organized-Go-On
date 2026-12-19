with open('app/api/admin_hod_integration.py', 'r', encoding='utf-8') as f:
    text = f.read()
text = text.replace('"MEDIUM": TicketPriority.MEDIUM', '"MEDIUM": TicketPriority.NORMAL')
with open('app/api/admin_hod_integration.py', 'w', encoding='utf-8') as f:
    f.write(text)
print('Replaced MEDIUM with NORMAL')
