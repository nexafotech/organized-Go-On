import json
import os

faculty_provisioned = {
    "fixture_type": "go-on-faculty-import-provisioned",
    "source": "Provisioned institutional faculty package with official employee IDs, institutional emails, and temporary setup credentials.",
    "department": "Food Technology",
    "academic_year": "II Year",
    "class_name": "Class 1",
    "faculty": [
        {
            "full_name": "Dr. S. Amali Theresa",
            "employee_id": "FAC_FT01",
            "username": "fac_ft_theresa",
            "email": "theresa@college.edu",
            "password": "FacultySecret123!",
            "department": "Food Technology",
            "subjects": ["CFE", "MSL", "CET (C.M)"],
            "verification_required": False
        },
        {
            "full_name": "Dr. M. Kumaresan",
            "employee_id": "FAC_FT02",
            "username": "fac_ft_kumaresan",
            "email": "kumaresan@college.edu",
            "password": "FacultySecret123!",
            "department": "Food Technology",
            "subjects": ["EC", "CSL"],
            "verification_required": False
        },
        {
            "full_name": "Mr. V. Raj Subramaniam",
            "employee_id": "FAC_FT03",
            "username": "fac_ft_rajasubramaniam",
            "email": "rajasubramaniam@college.edu",
            "password": "FacultySecret123!",
            "department": "Food Technology",
            "subjects": ["EG", "U23GE111"],
            "verification_required": False
        },
        {
            "full_name": "Dr. Jikki Jayakumar",
            "employee_id": "FAC_FT04",
            "username": "fac_ft_jayakumar",
            "email": "jayakumar@college.edu",
            "password": "FacultySecret123!",
            "department": "Food Technology",
            "subjects": ["IFS"],
            "verification_required": False
        },
        {
            "full_name": "Mr. A. Prabhakaran",
            "employee_id": "FAC_FT05",
            "username": "fac_ft_prabhakaran",
            "email": "prabhakaran@college.edu",
            "password": "FacultySecret123!",
            "department": "Food Technology",
            "subjects": ["HTT"],
            "verification_required": False
        },
        {
            "full_name": "Dr. Attrait Dovin Fredrick S",
            "employee_id": "FAC_FT06",
            "username": "fac_ft_fredricks",
            "email": "fredricks@college.edu",
            "password": "FacultySecret123!",
            "department": "Food Technology",
            "subjects": ["EEE", "CET (C.M)"],
            "verification_required": False
        },
        {
            "full_name": "Prof. R. N. Malathi",
            "employee_id": "FAC_FT07",
            "username": "fac_ft_malathi",
            "email": "malathi@college.edu",
            "password": "FacultySecret123!",
            "department": "Food Technology",
            "subjects": ["PP"],
            "verification_required": False
        },
        {
            "full_name": "Prof. R. Anantharaj",
            "employee_id": "FAC_FT08",
            "username": "fac_ft_anantharaj",
            "email": "anantharaj@college.edu",
            "password": "FacultySecret123!",
            "department": "Food Technology",
            "subjects": ["TWM"],
            "verification_required": False
        }
    ]
}

target_path = os.path.join("jeson demo", "go_on_faculty_details_provisioned.json")
with open(target_path, "w", encoding="utf-8") as f:
    json.dump(faculty_provisioned, f, indent=2)

print(f"Created {target_path}")
