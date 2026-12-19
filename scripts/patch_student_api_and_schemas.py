import os

repo_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 1. Update app/schemas/student_auth.py
auth_schema_path = os.path.join(repo_dir, 'app', 'schemas', 'student_auth.py')
with open(auth_schema_path, 'r', encoding='utf-8') as f:
    c = f.read()

target = '''class PeriodEntry(BaseModel):
    period_number: Optional[int] = None
    period_name: Optional[str] = None
    subject_code: Optional[str] = None
    subject_name: Optional[str] = None
    status: str
    od_reason: Optional[str] = None
    session_id: Optional[int] = None'''

replacement = '''class PeriodEntry(BaseModel):
    period_number: Optional[int] = None
    period_name: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    subject_code: Optional[str] = None
    subject_name: Optional[str] = None
    status: str
    od_reason: Optional[str] = None
    session_id: Optional[int] = None'''

if target in c:
    c = c.replace(target, replacement, 1)
    with open(auth_schema_path, 'w', encoding='utf-8') as f:
        f.write(c)
    print('Updated student_auth.py')
else:
    print('Target not found in student_auth.py')

# 2. Update app/api/student.py
student_api_path = os.path.join(repo_dir, 'app', 'api', 'student.py')
with open(student_api_path, 'r', encoding='utf-8') as f:
    c = f.read()

api_target = '''            periods=[
                PeriodEntry(
                    period_number=p.get("period_number"),
                    period_name=p.get("period_name"),
                    subject_code=p.get("subject_code"),
                    subject_name=p.get("subject_name"),
                    status=p["status"],
                    od_reason=p.get("od_reason"),
                    session_id=p.get("session_id"),
                )
                for p in d["periods"]
            ]'''

api_replacement = '''            periods=[
                PeriodEntry(
                    period_number=p.get("period_number"),
                    period_name=p.get("period_name"),
                    start_time=p.get("start_time"),
                    end_time=p.get("end_time"),
                    subject_code=p.get("subject_code"),
                    subject_name=p.get("subject_name"),
                    status=p["status"],
                    od_reason=p.get("od_reason"),
                    session_id=p.get("session_id"),
                )
                for p in d["periods"]
            ]'''

if api_target in c:
    c = c.replace(api_target, api_replacement, 1)
    with open(student_api_path, 'w', encoding='utf-8') as f:
        f.write(c)
    print('Updated app/api/student.py')
else:
    print('Target not found in app/api/student.py')
