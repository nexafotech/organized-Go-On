import sys
sys.path.insert(0, '.')
from app.models.academic import ClassSection
from sqlalchemy import inspect

print("ClassSection columns:", [c.name for c in inspect(ClassSection).columns])
