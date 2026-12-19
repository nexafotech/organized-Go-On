import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from datetime import datetime, timezone
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.user import User, UserRole, Faculty
from app.models.hod import SupportTicket, TicketMessage, TicketPriority, TicketStatus

def seed_official():
    db = SessionLocal()
    try:
        # 1. Official Super Admin
        admin = db.query(User).filter(User.username == "admin").first()
        if not admin:
            admin = User(
                username="admin",
                email="admin@college.edu",
                hashed_password=get_password_hash("AdminPass123!"),
                role=UserRole.ADMIN,
                is_active=True,
                login_identifier="ADMIN001"
            )
            db.add(admin)
            db.commit()
            db.refresh(admin)
        else:
            # Preserve existing credentials - DO NOT overwrite hashed_password
            admin.is_active = True
            db.commit()
        print(f"Super Admin ready: ID={admin.id}, username='{admin.username}'")

        # 2. Official Principal
        prin_user = db.query(User).filter(User.username == "principal").first()
        if not prin_user:
            prin_user = User(
                username="principal",
                email="principal@college.edu",
                hashed_password=get_password_hash("PrincipalPass123!"),
                role=UserRole.PRINCIPAL,
                is_active=True,
                login_identifier="PRIN001",
                avatar_id="avatar_admin"
            )
            db.add(prin_user)
            db.commit()
            db.refresh(prin_user)
        else:
            # Preserve existing credentials - DO NOT overwrite hashed_password
            prin_user.role = UserRole.PRINCIPAL
            prin_user.is_active = True
            db.commit()

        prin_fac = db.query(Faculty).filter(Faculty.employee_id == "PRIN001").first()
        if not prin_fac:
            prin_fac = Faculty(
                user_id=prin_user.id,
                employee_id="PRIN001",
                full_name="Dr. K. S. Ramanathan",
                department="Main Campus",
                phone="+91 9876543201",
                avatar_id="avatar_admin"
            )
            db.add(prin_fac)
        else:
            prin_fac.user_id = prin_user.id
            prin_fac.full_name = "Dr. K. S. Ramanathan"
            prin_fac.department = "Main Campus"
            prin_fac.phone = "+91 9876543201"
        db.commit()
        print(f"Principal ready: ID={prin_user.id}, emp_id='PRIN001', name='Dr. K. S. Ramanathan'")

        # 3. Official HOD
        hod_user = db.query(User).filter(User.username == "hod_cse").first()
        if not hod_user:
            hod_user = User(
                username="hod_cse",
                email="hod_cse@college.edu",
                hashed_password=get_password_hash("HodPass123!"),
                role=UserRole.HOD,
                is_active=True,
                login_identifier="HOD_CSE01",
                avatar_id="avatar_admin"
            )
            db.add(hod_user)
            db.commit()
            db.refresh(hod_user)
        else:
            # Preserve existing credentials - DO NOT overwrite hashed_password
            hod_user.role = UserRole.HOD
            hod_user.is_active = True
            db.commit()

        hod_fac = db.query(Faculty).filter(Faculty.employee_id == "HOD_CSE01").first()
        if not hod_fac:
            hod_fac = Faculty(
                user_id=hod_user.id,
                employee_id="HOD_CSE01",
                full_name="Dr. A. Meenakshi",
                department="CSE Cyber Security",
                phone="+91 9876543202",
                avatar_id="avatar_admin"
            )
            db.add(hod_fac)
        else:
            hod_fac.user_id = hod_user.id
            hod_fac.full_name = "Dr. A. Meenakshi"
            hod_fac.department = "CSE Cyber Security"
            hod_fac.phone = "+91 9876543202"
        db.commit()
        print(f"HOD ready: ID={hod_user.id}, emp_id='HOD_CSE01', name='Dr. A. Meenakshi'")

        # 3b. Official HOD Mathu
        mathu_user = db.query(User).filter(User.username == "mathu").first()
        if not mathu_user:
            mathu_user = User(
                username="mathu",
                email="mathu@college.edu",
                hashed_password=get_password_hash("12345678"),
                role=UserRole.HOD,
                is_active=True,
                login_identifier="HOD_MATHU",
                avatar_id="faculty_female_01"
            )
            db.add(mathu_user)
            db.commit()
            db.refresh(mathu_user)
        else:
            # Preserve existing credentials - DO NOT overwrite hashed_password
            mathu_user.role = UserRole.HOD
            mathu_user.is_active = True
            db.commit()

        mathu_fac = db.query(Faculty).filter(Faculty.employee_id == "HOD_MATHU").first()
        if not mathu_fac:
            mathu_fac = Faculty(
                user_id=mathu_user.id,
                employee_id="HOD_MATHU",
                full_name="Dr. Mathu",
                department="CSE Cyber Security",
                phone="+91 9876543202",
                avatar_id="faculty_female_01"
            )
            db.add(mathu_fac)
        else:
            mathu_fac.user_id = mathu_user.id
            mathu_fac.full_name = "Dr. Mathu"
            mathu_fac.department = "CSE Cyber Security"
            mathu_fac.phone = "+91 9876543202"
        db.commit()
        print(f"HOD Mathu ready: ID={mathu_user.id}, emp_id='HOD_MATHU', name='Dr. Mathu'")

        # 4. Seed Support Ticket PRIN-2026-00011
        ticket = db.query(SupportTicket).filter(SupportTicket.ticket_number == "PRIN-2026-00011").first()
        if not ticket:
            ticket = SupportTicket(
                ticket_number="PRIN-2026-00011",
                title="Semester Examination Hall Scheduling Issue",
                description="Requesting allocation adjustment for CS301 examination halls in Block B.",
                category="Examination",
                priority=TicketPriority.HIGH,
                status=TicketStatus.WAITING_FOR_PRINCIPAL,
                department="Main Campus",
                institution="Main Campus",
                creator_role="PRINCIPAL",
                created_by_user_id=prin_user.id,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            db.add(ticket)
            db.commit()
            db.refresh(ticket)

            # Initial message from Principal
            msg1 = TicketMessage(
                ticket_id=ticket.id,
                sender_user_id=prin_user.id,
                sender_role="PRINCIPAL",
                message="We have a scheduling overlap for Semester Exams CS301 in Block B hall. Could you please check available classrooms?",
                is_read=True,
                created_at=datetime.now(timezone.utc)
            )
            db.add(msg1)

            # Response from Super Admin that places ticket into WAITING_FOR_PRINCIPAL
            msg2 = TicketMessage(
                ticket_id=ticket.id,
                sender_user_id=admin.id,
                sender_role="ADMIN",
                message="Please confirm if Block B Rooms 201-205 are suitable, or if you prefer Auditorium A.",
                is_read=False,
                created_at=datetime.now(timezone.utc)
            )
            db.add(msg2)
            db.commit()
            print(f"Ticket PRIN-2026-00011 created: ID={ticket.id}, status={ticket.status.value}")
        else:
            ticket.status = TicketStatus.WAITING_FOR_PRINCIPAL
            ticket.created_by_user_id = prin_user.id
            ticket.institution = "Main Campus"
            ticket.creator_role = "PRINCIPAL"
            db.commit()
            print(f"Ticket PRIN-2026-00011 updated: ID={ticket.id}, status={ticket.status.value}")

    finally:
        db.close()

if __name__ == "__main__":
    seed_official()
