import sys
sys.path.insert(0, '.')
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.database import Base
from scripts.test_id_generators import generate_next_faculty_id, generate_next_student_registration

mem_engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(bind=mem_engine)
MemSession = sessionmaker(bind=mem_engine)
mem_db = MemSession()

fac1 = generate_next_faculty_id(mem_db)
print("Empty DB Faculty ID 1:", fac1)
stu1 = generate_next_student_registration(mem_db)
print("Empty DB Student Reg 1:", stu1)
