import os
import json
import sys
sys.path.insert(0, '.')

DOCS_DIR = os.path.join("docs", "bulk_import_validation")
os.makedirs(DOCS_DIR, exist_ok=True)

# 1. Subjects and Classes
subjects_classes_data = {
    "fixture_type": "go-on-subjects-classes-import",
    "description": "Validated Classes and Subjects for Food Technology II Year",
    "classes": [
        {
            "name": "II Year Food Technology - Class 1",
            "grade_level": "II Year",
            "academic_year": "2026-2027"
        }
    ],
    "subjects": [
        {
            "code": "CFE",
            "subject_code": "U23MA102",
            "name": "Calculus for Engineers",
            "department": "Food Technology"
        },
        {
            "code": "FTPO",
            "subject_code": "U23FT201",
            "name": "Food Process Operations",
            "department": "Food Technology"
        },
        {
            "code": "FBC",
            "subject_code": "U23FT202",
            "name": "Food Biochemistry & Nutrition",
            "department": "Food Technology"
        },
        {
            "code": "FMI",
            "subject_code": "U23FT203",
            "name": "Food Microbiology",
            "department": "Food Technology"
        },
        {
            "code": "PP",
            "subject_code": "U23CS205",
            "name": "Python Programming",
            "department": "Food Technology"
        },
        {
            "code": "PP LAB",
            "subject_code": "U23CS206",
            "name": "Python Programming Lab",
            "department": "Food Technology"
        },
        {
            "code": "FBC LAB",
            "subject_code": "U23FT204",
            "name": "Food Biochemistry Lab",
            "department": "Food Technology"
        },
        {
            "code": "LIB",
            "subject_code": "LIB001",
            "name": "Library / Seminar",
            "department": "Food Technology"
        },
        {
            "code": "MENTOR",
            "subject_code": "MEN001",
            "name": "Mentoring & Counseling",
            "department": "Food Technology"
        }
    ]
}

sub_file = os.path.join(DOCS_DIR, "go_on_subjects_classes_import_valid.json")
with open(sub_file, "w", encoding="utf-8") as f:
    json.dump(subjects_classes_data, f, indent=2)
print("Saved:", sub_file)

# 2. Faculty
faculty_data = [
    {
        "username": "dr_alice",
        "email": "alice@foodtech.college.edu",
        "employee_id": "FAC_FT_101",
        "full_name": "Dr. Alice Henderson",
        "department": "Food Technology",
        "password": "FacultySecret123!"
    },
    {
        "username": "prof_bob",
        "email": "bob@foodtech.college.edu",
        "employee_id": "FAC_FT_102",
        "full_name": "Prof. Bob Jenkins",
        "department": "Food Technology",
        "password": "FacultySecret123!"
    },
    {
        "username": "dr_carol",
        "email": "carol@foodtech.college.edu",
        "employee_id": "FAC_FT_103",
        "full_name": "Dr. Carol Danvers",
        "department": "Food Technology",
        "password": "FacultySecret123!"
    },
    {
        "username": "dr_david",
        "email": "david@foodtech.college.edu",
        "employee_id": "FAC_FT_104",
        "full_name": "Dr. David Miller",
        "department": "Food Technology",
        "password": "FacultySecret123!"
    }
]

fac_file = os.path.join(DOCS_DIR, "go_on_faculty_import_valid.json")
with open(fac_file, "w", encoding="utf-8") as f:
    json.dump(faculty_data, f, indent=2)
print("Saved:", fac_file)

# 3. Students
student_data = [
    {
        "roll_number": "721025149801",
        "full_name": "Kavitha Raman",
        "class_name": "II Year Food Technology - Class 1",
        "email": "kavitha.r@foodtech.college.edu",
        "department": "Food Technology",
        "semester": "3",
        "password": "StudentPass123!"
    },
    {
        "roll_number": "721025149802",
        "full_name": "Suresh Kumar",
        "class_name": "II Year Food Technology - Class 1",
        "email": "suresh.k@foodtech.college.edu",
        "department": "Food Technology",
        "semester": "3",
        "password": "StudentPass123!"
    },
    {
        "roll_number": "721025149803",
        "full_name": "Meena Sundaram",
        "class_name": "II Year Food Technology - Class 1",
        "email": "meena.s@foodtech.college.edu",
        "department": "Food Technology",
        "semester": "3",
        "password": "StudentPass123!"
    },
    {
        "roll_number": "721025149804",
        "full_name": "Dinesh Karthik",
        "class_name": "II Year Food Technology - Class 1",
        "email": "dinesh.k@foodtech.college.edu",
        "department": "Food Technology",
        "semester": "3",
        "password": "StudentPass123!"
    }
]

stu_file = os.path.join(DOCS_DIR, "go_on_student_import_valid.json")
with open(stu_file, "w", encoding="utf-8") as f:
    json.dump(student_data, f, indent=2)
print("Saved:", stu_file)

# 4. Timetable
# 42 periods (Mon-Sat, P1-P7)
days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
c_name = "II Year Food Technology - Class 1"

schedule_matrix = {
    "Monday": [
        (1, "PP", "FAC_FT_101"),
        (2, "PP", "FAC_FT_101"),
        (3, "CFE", "FAC_FT_102"),
        (4, "FTPO", "FAC_FT_103"),
        (5, "FBC", "FAC_FT_104"),
        (6, "FMI", "FAC_FT_103"),
        (7, "LIB", "FAC_FT_101")
    ],
    "Tuesday": [
        (1, "FTPO", "FAC_FT_103"),
        (2, "FTPO", "FAC_FT_103"),
        (3, "PP", "FAC_FT_101"),
        (4, "CFE", "FAC_FT_102"),
        (5, "FBC", "FAC_FT_104"),
        (6, "FMI", "FAC_FT_103"),
        (7, "MENTOR", "FAC_FT_102")
    ],
    "Wednesday": [
        (1, "CFE", "FAC_FT_102"),
        (2, "CFE", "FAC_FT_102"),
        (3, "FTPO", "FAC_FT_103"),
        (4, "PP", "FAC_FT_101"),
        (5, "FBC LAB", "FAC_FT_104"),
        (6, "FBC LAB", "FAC_FT_104"),
        (7, "FBC LAB", "FAC_FT_104")
    ],
    "Thursday": [
        (1, "FBC", "FAC_FT_104"),
        (2, "FBC", "FAC_FT_104"),
        (3, "CFE", "FAC_FT_102"),
        (4, "FTPO", "FAC_FT_103"),
        (5, "PP", "FAC_FT_101"),
        (6, "FMI", "FAC_FT_103"),
        (7, "LIB", "FAC_FT_101")
    ],
    "Friday": [
        (1, "FMI", "FAC_FT_103"),
        (2, "FMI", "FAC_FT_103"),
        (3, "CFE", "FAC_FT_102"),
        (4, "FTPO", "FAC_FT_103"),
        (5, "PP LAB", "FAC_FT_101"),
        (6, "PP LAB", "FAC_FT_101"),
        (7, "PP LAB", "FAC_FT_101")
    ],
    "Saturday": [
        (1, "PP", "FAC_FT_101"),
        (2, "CFE", "FAC_FT_102"),
        (3, "FTPO", "FAC_FT_103"),
        (4, "FBC", "FAC_FT_104"),
        (5, "FMI", "FAC_FT_103"),
        (6, "LIB", "FAC_FT_101"),
        (7, "MENTOR", "FAC_FT_102")
    ]
}

timetable_items = []
for day, slots in schedule_matrix.items():
    for p_num, sub_code, emp_id in slots:
        timetable_items.append({
            "class_name": c_name,
            "day_of_week": day,
            "period_number": p_num,
            "subject_code": sub_code,
            "faculty_employee_id": emp_id
        })

timetable_payload = {
    "fixture_type": "go-on-timetable-import-valid",
    "description": "Validated 42-period Weekly Timetable for II Year Food Technology",
    "class_name": c_name,
    "department": "Food Technology",
    "academic_year": "2026-2027",
    "items": timetable_items
}

tt_file = os.path.join(DOCS_DIR, "go_on_timetable_import_valid.json")
with open(tt_file, "w", encoding="utf-8") as f:
    json.dump(timetable_payload, f, indent=2)
print("Saved:", tt_file)

# 5. College Seed Bundle
standard_periods = [
    {"period_number": 1, "name": "Period 1", "start_time": "09:10", "end_time": "10:00"},
    {"period_number": 2, "name": "Period 2", "start_time": "10:00", "end_time": "10:50"},
    {"period_number": 3, "name": "Period 3", "start_time": "11:10", "end_time": "12:00"},
    {"period_number": 4, "name": "Period 4", "start_time": "12:00", "end_time": "12:50"},
    {"period_number": 5, "name": "Period 5", "start_time": "13:40", "end_time": "14:30"},
    {"period_number": 6, "name": "Period 6", "start_time": "14:30", "end_time": "15:20"},
    {"period_number": 7, "name": "Period 7", "start_time": "15:20", "end_time": "16:10"}
]

faculty_assignments = [
    {"class_name": c_name, "subject_code": "CFE", "faculty_username": "dr_alice"},
    {"class_name": c_name, "subject_code": "FTPO", "faculty_username": "prof_bob"},
    {"class_name": c_name, "subject_code": "FBC", "faculty_username": "dr_carol"},
    {"class_name": c_name, "subject_code": "FMI", "faculty_username": "dr_david"},
    {"class_name": c_name, "subject_code": "PP", "faculty_username": "dr_alice"},
    {"class_name": c_name, "subject_code": "PP LAB", "faculty_username": "dr_alice"},
    {"class_name": c_name, "subject_code": "FBC LAB", "faculty_username": "dr_carol"}
]

seed_bundle_data = {
    "bundle_name": "Official College Seed Bundle - Food Technology",
    "academic_year": "2026-2027",
    "department": "Food Technology",
    "class_sections": subjects_classes_data["classes"],
    "periods": standard_periods,
    "subjects": subjects_classes_data["subjects"],
    "faculty": faculty_data,
    "faculty_assignments": faculty_assignments,
    "timetable": timetable_items
}

bundle_file = os.path.join(DOCS_DIR, "go_on_college_seed_bundle_valid.json")
with open(bundle_file, "w", encoding="utf-8") as f:
    json.dump(seed_bundle_data, f, indent=2)
print("Saved:", bundle_file)

print("All 5 valid fixture JSON files generated successfully.")
