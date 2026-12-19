with open('app/schemas/user.py', 'r', encoding='utf-8') as f:
    content = f.read()

target = """class FacultyCreate(BaseModel):
    username: str
    email: EmailStr
    employee_id: str"""

replacement = """class FacultyCreate(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    employee_id: Optional[str] = None"""

if target in content:
    content = content.replace(target, replacement, 1)
    with open('app/schemas/user.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("app/schemas/user.py updated successfully.")
else:
    # Try with CRLF
    target_crlf = target.replace('\n', '\r\n')
    replacement_crlf = replacement.replace('\n', '\r\n')
    if target_crlf in content:
        content = content.replace(target_crlf, replacement_crlf, 1)
        with open('app/schemas/user.py', 'w', encoding='utf-8') as f:
            f.write(content)
        print("app/schemas/user.py updated with CRLF.")
    else:
        print("Target not found in app/schemas/user.py")
