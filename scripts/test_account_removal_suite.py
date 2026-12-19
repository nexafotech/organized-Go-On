import os
import sys
import json
import sqlite3
import httpx
from datetime import datetime, timezone

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

sys.path.insert(0, os.path.abspath("."))

from app.core.database import SessionLocal
from app.models.user import User, Faculty, UserRole
from app.models.student import Student
from app.models.academic import ClassSection, Subject, FacultyAssignment, TimetableEntry
from app.models.attendance import ClassSession, AttendanceRecord, FaceEmbedding, SessionStatus, AttendanceStatus
from app.models.hod import SupportTicket, TicketMessage, TicketPriority, TicketStatus
from app.models.principal import CollegeAnnouncement, AnnouncementPriority
from app.core.security import get_password_hash, create_access_token
from sqlalchemy import or_

BASE_URL = "http://127.0.0.1:8000"

def get_admin_token():
    resp = httpx.post(
        f"{BASE_URL}/api/v1/auth/login",
        json={"username_or_email": "admin", "password": "AdminPass123!"},
        timeout=10.0
    )
    if resp.status_code == 200:
        return resp.json()["access_token"]
    raise RuntimeError(f"Admin login failed: {resp.status_code} {resp.text}")

def main():
    print("=================================================================")
    print("   go-On Account Removal & Lifecycle Management Test Suite       ")
    print("=================================================================\n")

    admin_token = get_admin_token()
    auth_headers = {"Authorization": f"Bearer {admin_token}"}
    test_results = {}

    db = SessionLocal()

    # Pre-test cleanup of any previous test run artifacts
    try:
        from app.models.attendance import AttendanceRecord, ClassSession, FaceEmbedding
        from app.models.academic import FacultyAssignment
        from app.models.hod import SupportTicket, TicketMessage
        from app.models.principal import CollegeAnnouncement
        from app.models.notification import NotificationLog, DeviceToken
        from app.models.audit import AuditLog

        old_users = db.query(User).filter(or_(
            User.username.like("test_principal_audit%"),
            User.username.like("test_faculty_audit%"),
            User.username.like("test_fresh_unreferenced_user%"),
            User.username.like("721025149999%")
        )).all()
        for u in old_users:
            db.query(TicketMessage).filter(TicketMessage.sender_user_id == u.id).delete()
            db.query(SupportTicket).filter(SupportTicket.created_by_user_id == u.id).delete()
            db.query(CollegeAnnouncement).filter(CollegeAnnouncement.created_by_user_id == u.id).delete()
            db.query(NotificationLog).filter(NotificationLog.user_id == u.id).delete()
            db.query(DeviceToken).filter(DeviceToken.user_id == u.id).delete()
            db.query(AuditLog).filter(AuditLog.user_id == u.id).delete()
            if u.faculty_profile:
                db.query(ClassSession).filter(ClassSession.faculty_id == u.faculty_profile.id).delete()
                db.query(FacultyAssignment).filter(FacultyAssignment.faculty_id == u.faculty_profile.id).delete()
                db.delete(u.faculty_profile)
            if u.student_profile:
                db.query(AttendanceRecord).filter(AttendanceRecord.student_id == u.student_profile.id).delete()
                db.query(FaceEmbedding).filter(FaceEmbedding.student_id == u.student_profile.id).delete()
                db.delete(u.student_profile)
            db.delete(u)
        
        # Also clean up any lingering faculty / students by test IDs
        db.query(Faculty).filter(Faculty.employee_id.in_(["PRIN_TEST_AUDIT", "FAC_TEST_AUDIT", "FAC_FRESH_TEST"])).delete()
        db.query(Student).filter(Student.roll_number == "721025149999").delete()
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"Warning during pre-test cleanup: {e}")

    try:
        # -------------------------------------------------------------
        # TEST 1: Principal with Historical Records (Tickets & Announcements)
        # -------------------------------------------------------------
        print("--- Test 1: Principal with Historical Records ---")
        # Setup disposable test principal
        p_user = User(
            username="test_principal_audit",
            email="test_principal_audit@college.edu",
            hashed_password=get_password_hash("PrincipalPass123!"),
            role=UserRole.PRINCIPAL,
            is_active=True
        )
        db.add(p_user)
        db.flush()

        p_fac = Faculty(
            user_id=p_user.id,
            employee_id="PRIN_TEST_AUDIT",
            full_name="Dr. Test Principal Audit",
            department="Engineering Campus",
            phone="9876543210"
        )
        db.add(p_fac)
        db.flush()

        # Add support ticket, message, announcement linked to test principal
        ticket = SupportTicket(
            ticket_number="GOON-TEST-PRIN-001",
            title="Campus Infrastructure Review",
            description="Testing ticket preservation during account removal",
            category="Infrastructure",
            priority=TicketPriority.NORMAL,
            status=TicketStatus.NEW,
            department="Engineering Campus",
            creator_role="PRINCIPAL",
            institution="Engineering Campus",
            created_by_user_id=p_user.id
        )
        db.add(ticket)
        db.flush()

        msg = TicketMessage(
            ticket_id=ticket.id,
            sender_user_id=p_user.id,
            sender_role="PRINCIPAL",
            message="Initial diagnostic inspection scheduled."
        )
        db.add(msg)

        ann = CollegeAnnouncement(
            title="Engineering Campus Orientation",
            content="Preserved institutional announcement test.",
            priority=AnnouncementPriority.NORMAL,
            target_audience="ALL",
            institution="Engineering Campus",
            created_by_user_id=p_user.id
        )
        db.add(ann)
        db.commit()

        p_uid = p_user.id
        print(f"Created Test Principal: ID {p_uid}, Username '{p_user.username}', Employee ID '{p_fac.employee_id}'")

        # 1.1 Deletion Check
        resp_chk = httpx.get(f"{BASE_URL}/api/v1/admin/principal-accounts/{p_uid}/deletion-check", headers=auth_headers)
        chk_data = resp_chk.json()
        print(f"Deletion Check: Status={resp_chk.status_code}, can_remove={chk_data.get('can_remove')}, action_type={chk_data.get('action_type')}")
        print(f"Dependencies detected: {chk_data.get('dependencies')}")
        assert resp_chk.status_code == 200
        assert chk_data.get("can_remove") is True
        assert chk_data.get("has_historical_records") is True
        assert len(chk_data.get("dependencies")) >= 3

        # Generate active token before removal
        p_token = create_access_token(subject=p_uid, role="PRINCIPAL")

        # 1.2 Remove Account
        resp_del = httpx.delete(f"{BASE_URL}/api/v1/admin/principal-accounts/{p_uid}", headers=auth_headers)
        del_data = resp_del.json()
        print(f"Account Removal: Status={resp_del.status_code}, action={del_data.get('action')}, msg={del_data.get('message')}")
        assert resp_del.status_code == 200
        assert del_data.get("action") == "REMOVED_WITH_PRESERVATION"

        # 1.3 Verify Account Disappears from Active Listings
        resp_list = httpx.get(f"{BASE_URL}/api/v1/admin/principal-accounts", headers=auth_headers)
        active_prins = resp_list.json()
        found_in_list = any(p["id"] == p_uid or p["employee_id"] == "PRIN_TEST_AUDIT" for p in active_prins)
        print(f"Found in active Principal list: {found_in_list} (Expected: False)")
        assert found_in_list is False

        # 1.4 Verify Account Cannot Log In
        resp_login = httpx.post(f"{BASE_URL}/api/v1/auth/login", json={"username_or_email": "test_principal_audit", "password": "PrincipalPass123!"})
        print(f"Login Attempt after removal: Status={resp_login.status_code} ({resp_login.json().get('detail')})")
        assert resp_login.status_code in [401, 403]

        # 1.5 Verify Existing Token Rejected
        resp_token_use = httpx.get(f"{BASE_URL}/api/v1/principal/dashboard", headers={"Authorization": f"Bearer {p_token}"})
        print(f"Active Token Reuse after removal: Status={resp_token_use.status_code} ({resp_token_use.json().get('detail')})")
        assert resp_token_use.status_code in [401, 403]

        # 1.6 Verify Historical Records Remain Intact
        ticket_db = db.query(SupportTicket).filter(SupportTicket.id == ticket.id).first()
        ann_db = db.query(CollegeAnnouncement).filter(CollegeAnnouncement.id == ann.id).first()
        print(f"Historical Support Ticket preserved: {ticket_db is not None} (ID #{ticket_db.id if ticket_db else None})")
        print(f"Historical Announcement preserved: {ann_db is not None} (ID #{ann_db.id if ann_db else None})")
        assert ticket_db is not None
        assert ann_db is not None

        test_results["test_1_principal_with_historical_records"] = "PASS"
        print(">>> Test 1 PASSED! <<<\n")

        # -------------------------------------------------------------
        # TEST 2: Faculty with Historical Sessions & Course Assignments
        # -------------------------------------------------------------
        print("--- Test 2: Faculty with Historical Sessions ---")
        f_user = User(
            username="test_faculty_audit",
            email="test_faculty_audit@college.edu",
            hashed_password=get_password_hash("FacultyPass123!"),
            role=UserRole.FACULTY,
            is_active=True
        )
        db.add(f_user)
        db.flush()

        f_fac = Faculty(
            user_id=f_user.id,
            employee_id="FAC_TEST_AUDIT",
            full_name="Dr. Test Faculty Audit",
            department="CSE Cyber Security"
        )
        db.add(f_fac)
        db.flush()

        # Add course assignment and session
        c_sec = db.query(ClassSection).first()
        subj = db.query(Subject).first()
        asgn = FacultyAssignment(
            faculty_id=f_fac.id,
            subject_id=subj.id,
            class_id=c_sec.id
        )
        db.add(asgn)
        db.flush()

        sess = ClassSession(
            faculty_id=f_fac.id,
            date="2026-10-20",
            status=SessionStatus.COMPLETED,
            start_timestamp=datetime.now(timezone.utc),
            end_timestamp=datetime.now(timezone.utc)
        )
        db.add(sess)
        db.flush()

        # Add attendance record to session
        stu_sample = db.query(Student).first()
        att_rec = AttendanceRecord(
            session_id=sess.id,
            student_id=stu_sample.id,
            status=AttendanceStatus.PRESENT
        )
        db.add(att_rec)
        db.commit()

        f_uid = f_user.id
        f_fid = f_fac.id
        print(f"Created Test Faculty: ID {f_fid}, User ID {f_uid}, Employee ID '{f_fac.employee_id}'")

        # 2.1 Deletion Check
        resp_f_chk = httpx.get(f"{BASE_URL}/api/v1/admin/faculty/{f_fid}/deletion-check", headers=auth_headers)
        f_chk_data = resp_f_chk.json()
        print(f"Faculty Deletion Check: can_remove={f_chk_data.get('can_remove')}, dependencies={f_chk_data.get('dependencies')}")
        assert f_chk_data.get("can_remove") is True
        assert len(f_chk_data.get("dependencies")) >= 2

        # 2.2 Remove Faculty
        resp_f_del = httpx.delete(f"{BASE_URL}/api/v1/admin/faculty/{f_fid}", headers=auth_headers)
        f_del_data = resp_f_del.json()
        print(f"Faculty Removal: Status={resp_f_del.status_code}, action={f_del_data.get('action')}")
        assert resp_f_del.status_code == 200
        assert f_del_data.get("action") == "REMOVED_WITH_PRESERVATION"

        # 2.3 Verify Disappears from Active Faculty List
        resp_f_list = httpx.get(f"{BASE_URL}/api/v1/admin/faculty", headers=auth_headers)
        active_facs = resp_f_list.json()
        found_fac = any(f["id"] == f_fid or f["employee_id"] == "FAC_TEST_AUDIT" for f in active_facs)
        print(f"Found in active Faculty list: {found_fac} (Expected: False)")
        assert found_fac is False

        # 2.4 Verify Class Session & Attendance Intact
        sess_db = db.query(ClassSession).filter(ClassSession.id == sess.id).first()
        att_db = db.query(AttendanceRecord).filter(AttendanceRecord.id == att_rec.id).first()
        print(f"Session preserved: {sess_db is not None} (ID #{sess.id}), Attendance record preserved: {att_db is not None}")
        assert sess_db is not None
        assert att_db is not None

        test_results["test_2_faculty_with_historical_sessions"] = "PASS"
        print(">>> Test 2 PASSED! <<<\n")

        # -------------------------------------------------------------
        # TEST 3: Student with Attendance and Biometrics
        # -------------------------------------------------------------
        print("--- Test 3: Student with Attendance & Biometrics ---")
        s_user = User(
            username="721025149999",
            login_identifier="721025149999",
            hashed_password=get_password_hash("StudentPass123!"),
            role=UserRole.STUDENT,
            is_active=True
        )
        db.add(s_user)
        db.flush()

        s_stu = Student(
            user_id=s_user.id,
            roll_number="721025149999",
            full_name="Test Student Audit",
            class_id=c_sec.id,
            is_active=True
        )
        db.add(s_stu)
        db.flush()

        # Add attendance and face embedding
        s_att = AttendanceRecord(
            session_id=sess.id,
            student_id=s_stu.id,
            status=AttendanceStatus.PRESENT
        )
        db.add(s_att)
        db.flush()

        s_face = FaceEmbedding(
            student_id=s_stu.id,
            embedding_json=json.dumps([0.1]*128),
            model_name="w600k_r50"
        )
        db.add(s_face)
        db.commit()

        s_sid = s_stu.id
        s_uid = s_user.id
        print(f"Created Test Student: ID {s_sid}, Roll '721025149999'")

        # 3.1 Deletion Check
        resp_s_chk = httpx.get(f"{BASE_URL}/api/v1/admin/students/{s_sid}/deletion-check", headers=auth_headers)
        s_chk_data = resp_s_chk.json()
        print(f"Student Deletion Check: can_remove={s_chk_data.get('can_remove')}, dependencies={s_chk_data.get('dependencies')}")
        assert s_chk_data.get("can_remove") is True

        # 3.2 Remove Student
        resp_s_del = httpx.delete(f"{BASE_URL}/api/v1/admin/students/{s_sid}", headers=auth_headers)
        s_del_data = resp_s_del.json()
        print(f"Student Removal: Status={resp_s_del.status_code}, action={s_del_data.get('action')}")
        assert resp_s_del.status_code == 200

        # 3.3 Verify Disappears from Active Student List
        resp_s_list = httpx.get(f"{BASE_URL}/api/v1/admin/students", headers=auth_headers)
        active_stus = resp_s_list.json()
        found_stu = any(s["id"] == s_sid or s["roll_number"] == "721025149999" for s in active_stus)
        print(f"Found in active Student list: {found_stu} (Expected: False)")
        assert found_stu is False

        # 3.4 Verify Face Embedding Purged
        face_cnt = db.query(FaceEmbedding).filter(FaceEmbedding.student_id == s_sid).count()
        print(f"Face embeddings remaining: {face_cnt} (Expected: 0)")
        assert face_cnt == 0

        # 3.5 Verify Attendance Record Preserved
        att_preserved = db.query(AttendanceRecord).filter(AttendanceRecord.id == s_att.id).first()
        print(f"Student Attendance record preserved: {att_preserved is not None}")
        assert att_preserved is not None

        test_results["test_3_student_with_attendance_biometrics"] = "PASS"
        print(">>> Test 3 PASSED! <<<\n")

        # -------------------------------------------------------------
        # TEST 4: Fresh Account with Zero Historical Dependencies (Permanent Erase)
        # -------------------------------------------------------------
        print("--- Test 4: Fresh Account (Permanent Physical Erase) ---")
        fresh_user = User(
            username="test_fresh_unreferenced_user",
            email="test_fresh@college.edu",
            hashed_password=get_password_hash("Pass123!"),
            role=UserRole.FACULTY,
            is_active=True
        )
        db.add(fresh_user)
        db.flush()

        fresh_fac = Faculty(
            user_id=fresh_user.id,
            employee_id="FAC_FRESH_TEST",
            full_name="Fresh Test Faculty",
            department="CSE Cyber Security"
        )
        db.add(fresh_fac)
        db.commit()

        fresh_uid = fresh_user.id
        print(f"Created Fresh Unreferenced User: ID {fresh_uid}")

        # 4.1 Deletion Check
        resp_fr_chk = httpx.get(f"{BASE_URL}/api/v1/admin/users/{fresh_uid}/deletion-check", headers=auth_headers)
        fr_chk_data = resp_fr_chk.json()
        print(f"Fresh User Deletion Check: can_erase_permanently={fr_chk_data.get('can_erase_permanently')}, action_type={fr_chk_data.get('action_type')}")
        assert fr_chk_data.get("can_erase_permanently") is True
        assert fr_chk_data.get("action_type") == "SAFE_DELETE"

        # 4.2 Delete Account
        resp_fr_del = httpx.delete(f"{BASE_URL}/api/v1/admin/users/{fresh_uid}", headers=auth_headers)
        fr_del_data = resp_fr_del.json()
        print(f"Fresh User Removal: Status={resp_fr_del.status_code}, action={fr_del_data.get('action')}")
        assert resp_fr_del.status_code == 200
        assert fr_del_data.get("action") == "PERMANENT_ERASE"

        # 4.3 Verify Physically Deleted from DB
        db_user_row = db.query(User).filter(User.id == fresh_uid).first()
        db_fac_row = db.query(Faculty).filter(Faculty.user_id == fresh_uid).first()
        print(f"User row physically purged: {db_user_row is None}")
        print(f"Faculty row physically purged: {db_fac_row is None}")
        assert db_user_row is None
        assert db_fac_row is None

        test_results["test_4_fresh_account_permanent_erase"] = "PASS"
        print(">>> Test 4 PASSED! <<<\n")

        # -------------------------------------------------------------
        # TEST 5: Security Enforcements (Self-Deletion, Last Admin, RBAC)
        # -------------------------------------------------------------
        print("--- Test 5: Security Enforcements ---")
        # 5.1 Self-Deletion
        admin_me = db.query(User).filter(User.username == "admin").first()
        resp_self = httpx.delete(f"{BASE_URL}/api/v1/admin/users/{admin_me.id}", headers=auth_headers)
        print(f"Self-Deletion Attempt: Status={resp_self.status_code} ({resp_self.json().get('detail')})")
        assert resp_self.status_code == 400
        assert "Cannot remove or delete your own active administrative account" in resp_self.json().get("detail")

        # 5.2 Anonymous Deletion Attempt
        resp_anon = httpx.delete(f"{BASE_URL}/api/v1/admin/users/1410")
        print(f"Anonymous Deletion Attempt: Status={resp_anon.status_code}")
        assert resp_anon.status_code in [401, 403]

        # 5.3 Student Token Attempt to Delete
        stu_token = create_access_token(subject=13, role="STUDENT")
        resp_stu_del = httpx.delete(f"{BASE_URL}/api/v1/admin/users/1410", headers={"Authorization": f"Bearer {stu_token}"})
        print(f"Student Token Deletion Attempt: Status={resp_stu_del.status_code}")
        assert resp_stu_del.status_code == 403

        # 5.4 Invalid User ID
        resp_inv = httpx.delete(f"{BASE_URL}/api/v1/admin/users/999999", headers=auth_headers)
        print(f"Invalid ID Deletion Attempt: Status={resp_inv.status_code}")
        assert resp_inv.status_code == 404

        test_results["test_5_security_enforcements"] = "PASS"
        print(">>> Test 5 PASSED! <<<\n")

        print("=================================================================")
        print("   ALL 5 ACCOUNT REMOVAL SUITE TESTS PASSED 100%!                ")
        print("=================================================================")

        # Save test output
        with open("reports/account_removal_suite_results.json", "w", encoding="utf-8") as f:
            json.dump(test_results, f, indent=2)

    finally:
        db.close()

if __name__ == '__main__':
    main()
