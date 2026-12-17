with open('app/schemas/student.py', 'r', encoding='utf-8') as f:
    content = f.read()

target = """class StudentCreate(BaseModel):
    roll_number: str"""

replacement = """class StudentCreate(BaseModel):
    roll_number: Optional[str] = None"""

target2 = """class StudentCreateWithAuth(BaseModel):
    \"\"\"Creates a student AND a linked user account for login.\"\"\"
    roll_number: str"""

replacement2 = """class StudentCreateWithAuth(BaseModel):
    \"\"\"Creates a student AND a linked user account for login.\"\"\"
    roll_number: Optional[str] = None"""

content = content.replace(target, replacement).replace(target2, replacement2)

with open('app/schemas/student.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("app/schemas/student.py updated successfully.")
