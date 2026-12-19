import re

path = 'app/api/principal.py'
with open(path, 'r', encoding='utf-8') as f:
    code = f.read()

# Helper function
helper = """def _find_principal_ticket(db: Session, ticket_id: Any, current_user_id: int, institution: str) -> Optional[SupportTicket]:
    \"\"\"Helper to resolve a Principal support ticket by numeric ID or ticket_number.\"\"\"
    ticket = None
    if str(ticket_id).isdigit():
        ticket = db.query(SupportTicket).filter(
            SupportTicket.id == int(ticket_id),
            or_(
                SupportTicket.created_by_user_id == current_user_id,
                and_(SupportTicket.institution == institution, SupportTicket.creator_role == "PRINCIPAL")
            )
        ).first()
    if not ticket:
        ticket = db.query(SupportTicket).filter(
            SupportTicket.ticket_number == str(ticket_id).strip(),
            or_(
                SupportTicket.created_by_user_id == current_user_id,
                and_(SupportTicket.institution == institution, SupportTicket.creator_role == "PRINCIPAL")
            )
        ).first()
    return ticket
"""

# Replace get_principal_support_ticket_detail
pattern_detail = re.compile(
    r'@router\.get\("/support-tickets/\{ticket_id\}"\)\s*\n'
    r'def get_principal_support_ticket_detail\(\s*ticket_id:\s*int,.*?\n\):.*?'
    r'ticket = db\.query\(SupportTicket\)\.filter\(.*?\.first\(\)',
    re.DOTALL
)

replacement_detail = helper + """\n@router.get("/support-tickets/{ticket_id}")
def get_principal_support_ticket_detail(
    ticket_id: str,
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    ticket = _find_principal_ticket(db, ticket_id, current_user.id, institution)"""

code, n1 = pattern_detail.subn(replacement_detail, code, count=1)
print(f"Detail replaced: {n1}")

# Replace reply_principal_support_ticket
pattern_reply = re.compile(
    r'@router\.post\("/support-tickets/\{ticket_id\}/reply"\)\s*\n'
    r'def reply_principal_support_ticket\(\s*ticket_id:\s*int,.*?\n\):.*?'
    r'ticket = db\.query\(SupportTicket\)\.filter\(.*?\.first\(\)',
    re.DOTALL
)

replacement_reply = """@router.post("/support-tickets/{ticket_id}/reply")
def reply_principal_support_ticket(
    ticket_id: str,
    data: PrincipalTicketReplyRequest,
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    ticket = _find_principal_ticket(db, ticket_id, current_user.id, institution)"""

code, n2 = pattern_reply.subn(replacement_reply, code, count=1)
print(f"Reply replaced: {n2}")

# Replace close_principal_support_ticket
pattern_close = re.compile(
    r'@router\.post\("/support-tickets/\{ticket_id\}/close"\)\s*\n'
    r'def close_principal_support_ticket\(\s*ticket_id:\s*int,.*?\n\):.*?'
    r'ticket = db\.query\(SupportTicket\)\.filter\(.*?\.first\(\)',
    re.DOTALL
)

replacement_close = """@router.post("/support-tickets/{ticket_id}/close")
def close_principal_support_ticket(
    ticket_id: str,
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    ticket = _find_principal_ticket(db, ticket_id, current_user.id, institution)"""

code, n3 = pattern_close.subn(replacement_close, code, count=1)
print(f"Close replaced: {n3}")

assert n1 == 1 and n2 == 1 and n3 == 1, "Failed to perform all replacements in principal.py"

with open(path, 'w', encoding='utf-8') as f:
    f.write(code)

print("Successfully patched principal.py!")
