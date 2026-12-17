import re

with open("app/api/student.py", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Update StudentMeOut in /me
target1 = 'missable_future_classes=summary["missable_future_classes"],\n    )'
replacement1 = '''missable_future_classes=summary["missable_future_classes"],
        is_face_enrolled=is_enrolled,
        face_templates_count=emb_count,
        biometric_status=bio_status,
    )'''

if target1 not in content:
    # try with \r\n
    target1 = target1.replace('\n', '\r\n')
    replacement1 = replacement1.replace('\n', '\r\n')

assert target1 in content, "target1 not found in app/api/student.py"
content = content.replace(target1, replacement1, 1)

# 2. Update /profile
target2 = '"avatar_id": resolve_avatar(student.avatar_id, student.roll_number or student.id),\n    }'
replacement2 = '''"avatar_id": resolve_avatar(student.avatar_id, student.roll_number or student.id),
        "is_face_enrolled": is_enrolled,
        "face_templates_count": emb_count,
        "biometric_status": "ENROLLED" if is_enrolled else "ENROLLMENT_INCOMPLETE",
    }'''

if target2 not in content:
    target2 = target2.replace('\n', '\r\n')
    replacement2 = replacement2.replace('\n', '\r\n')

# We also need rec_engine in /profile
target2_def = 'def get_student_profile_detail(\n    student: Student = Depends(get_current_student),\n    db: Session = Depends(get_db)\n):\n    """Returns full student profile including resolved avatar."""'
replacement2_def = '''def get_student_profile_detail(
    student: Student = Depends(get_current_student),
    db: Session = Depends(get_db)
):
    """Returns full student profile including resolved avatar and biometric enrollment status."""
    rec_engine = RecognitionEngineFactory.get_engine()
    emb_count = db.query(FaceEmbedding).filter(
        FaceEmbedding.student_id == student.id,
        FaceEmbedding.model_name == rec_engine.model_name,
        FaceEmbedding.dimension == rec_engine.embedding_dimension
    ).count()
    is_enrolled = emb_count >= 3'''

if target2_def not in content:
    target2_def = target2_def.replace('\n', '\r\n')
    replacement2_def = replacement2_def.replace('\n', '\r\n')

assert target2_def in content, "target2_def not found in app/api/student.py"
content = content.replace(target2_def, replacement2_def, 1)

assert target2 in content, "target2 not found in app/api/student.py"
content = content.replace(target2, replacement2, 1)

# 3. Update /enrollment-status to also return is_face_enrolled: count >= 3
target3 = '"has_legacy_templates": legacy_count > 0\n    }'
replacement3 = '''"has_legacy_templates": legacy_count > 0,
        "is_face_enrolled": count >= 3
    }'''

if target3 not in content:
    target3 = target3.replace('\n', '\r\n')
    replacement3 = replacement3.replace('\n', '\r\n')

assert target3 in content, "target3 not found in app/api/student.py"
content = content.replace(target3, replacement3, 1)

with open("app/api/student.py", "w", encoding="utf-8") as f:
    f.write(content)

print("Successfully patched app/api/student.py")
