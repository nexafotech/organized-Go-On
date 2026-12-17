with open("app/schemas/faculty_attendance.py", "r", encoding="utf-8") as f:
    c = f.read()

target1 = """    session_id: Optional[int] = None

class AvailablePeriodsResponse(BaseModel):"""

replacement1 = """    session_id: Optional[int] = None
    is_substitute_duty: Optional[bool] = False
    original_faculty_name: Optional[str] = None
    substitute_faculty_name: Optional[str] = None
    is_substituted_out: Optional[bool] = False
    substitution_id: Optional[int] = None

class AvailablePeriodsResponse(BaseModel):"""

target2 = """    already_marked: bool
    roster: List[StudentRosterItem]"""

replacement2 = """    already_marked: bool
    roster: List[StudentRosterItem]
    is_substitute_duty: Optional[bool] = False
    original_faculty_name: Optional[str] = None
    substitute_faculty_name: Optional[str] = None
    substitution_id: Optional[int] = None"""

assert target1 in c, "target1 not found in app/schemas/faculty_attendance.py"
c = c.replace(target1, replacement1, 1)

assert target2 in c, "target2 not found in app/schemas/faculty_attendance.py"
c = c.replace(target2, replacement2, 1)

with open("app/schemas/faculty_attendance.py", "w", encoding="utf-8") as f:
    f.write(c)

print("Updated app/schemas/faculty_attendance.py successfully!")
