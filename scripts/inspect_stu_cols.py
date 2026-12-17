import sys
sys.path.insert(0, '.')
from app.models.student import Student
from sqlalchemy import inspect

print("Student columns:", [c.name for c in inspect(Student).columns])
