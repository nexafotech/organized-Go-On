import os

script_dir = os.path.dirname(os.path.abspath(__file__))
repo_dir = os.path.dirname(script_dir)
policy_engine_path = os.path.join(repo_dir, 'app', 'engines', 'policy_engine.py')

with open(policy_engine_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Normalize CRLF to LF
content = content.replace('\r\n', '\n')

old_calculate_student = '''    def calculate_student_attendance(self, student_id: int) -> Dict[str, Any]:
        """
        Calculate overall attendance for a student across all sessions.
        """
        records = (
            self.db.query(AttendanceRecord)
            .filter(AttendanceRecord.student_id == student_id)
            .all()
        )'''

new_calculate_student = '''    def _get_valid_student_attendance_records(self, student_id: int) -> List[AttendanceRecord]:
        """
        Retrieves all valid attendance records for a student, strictly filtered to:
        1. Sessions with a valid timetable_entry_id.
        2. Non-cancelled sessions (status != SessionStatus.CANCELLED).
        3. Deduplicated so that for any (date, period_number) slot, at most one authoritative
           record is counted (preferring completed sessions, matching day of week, and latest session).
        """
        raw_records = (
            self.db.query(AttendanceRecord)
            .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
            .join(TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id)
            .join(Period, TimetableEntry.period_id == Period.id)
            .filter(
                AttendanceRecord.student_id == student_id,
                ClassSession.timetable_entry_id.isnot(None),
                ClassSession.status != SessionStatus.CANCELLED,
            )
            .order_by(ClassSession.date.asc(), ClassSession.id.asc())
            .all()
        )

        dedup_map: Dict[Tuple[str, int], Dict[str, Any]] = {}
        for rec in raw_records:
            sess = rec.session
            tt = sess.timetable_entry if sess else None
            period = tt.period if tt else None
            p_num = period.period_number if period else None
            if not p_num or p_num <= 0:
                continue

            date_str = sess.date
            try:
                dt_obj = datetime.strptime(date_str, "%Y-%m-%d")
                actual_dow = dt_obj.strftime("%A")
            except Exception:
                actual_dow = ""

            day_matches = (tt.day_of_week.lower() == actual_dow.lower()) if tt and tt.day_of_week else False
            is_completed = (sess.status == SessionStatus.COMPLETED)
            score = (1 if day_matches else 0, 1 if is_completed else 0, sess.id)

            key = (date_str, p_num)
            if key not in dedup_map or score > dedup_map[key]["score"]:
                dedup_map[key] = {"record": rec, "score": score}

        sorted_items = sorted(
            dedup_map.values(),
            key=lambda item: (
                item["record"].session.date,
                item["record"].session.timetable_entry.period.period_number
            )
        )
        return [item["record"] for item in sorted_items]

    def calculate_student_attendance(self, student_id: int) -> Dict[str, Any]:
        """
        Calculate overall attendance for a student across all sessions.
        """
        records = self._get_valid_student_attendance_records(student_id)'''

assert old_calculate_student in content, 'old_calculate_student not found'
content = content.replace(old_calculate_student, new_calculate_student, 1)

old_calculate_subject = '''    def calculate_subject_attendance(self, student_id: int, subject_id: int) -> Dict[str, Any]:
        """
        Calculate attendance for a specific subject.
        """
        records = (
            self.db.query(AttendanceRecord)
            .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
            .join(TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .filter(
                AttendanceRecord.student_id == student_id,
                FacultyAssignment.subject_id == subject_id,
            )
            .all()
        )'''

new_calculate_subject = '''    def calculate_subject_attendance(self, student_id: int, subject_id: int) -> Dict[str, Any]:
        """
        Calculate attendance for a specific subject.
        """
        all_records = self._get_valid_student_attendance_records(student_id)
        records = [
            r for r in all_records
            if r.session
            and r.session.timetable_entry
            and r.session.timetable_entry.assignment
            and r.session.timetable_entry.assignment.subject_id == subject_id
        ]'''

assert old_calculate_subject in content, 'old_calculate_subject not found'
content = content.replace(old_calculate_subject, new_calculate_subject, 1)

old_calculate_period = '''    def calculate_period_attendance(self, student_id: int) -> List[Dict[str, Any]]:
        """
        Returns period-level attendance summary grouped by period_number across all sessions.
        """
        records = (
            self.db.query(AttendanceRecord)
            .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
            .filter(AttendanceRecord.student_id == student_id)
            .all()
        )'''

new_calculate_period = '''    def calculate_period_attendance(self, student_id: int) -> List[Dict[str, Any]]:
        """
        Returns period-level attendance summary grouped by period_number across all sessions.
        """
        records = self._get_valid_student_attendance_records(student_id)'''

assert old_calculate_period in content, 'old_calculate_period not found'
content = content.replace(old_calculate_period, new_calculate_period, 1)

old_date_wise = '''    def get_date_wise_attendance(self, student_id: int) -> List[Dict[str, Any]]:
        """
        Returns date-wise attendance with period-wise breakdown.
        """
        records = (
            self.db.query(AttendanceRecord)
            .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
            .filter(AttendanceRecord.student_id == student_id)
            .order_by(ClassSession.date.asc())
            .all()
        )

        date_map: Dict[str, Dict] = {}
        for rec in records:
            session = rec.session
            date_str = session.date
            tt = session.timetable_entry
            assign = tt.assignment if tt else None
            period = tt.period if tt else None
            subj = assign.subject if assign else None

            if date_str not in date_map:
                date_map[date_str] = {"date": date_str, "periods": []}

            date_map[date_str]["periods"].append({
                "period_number": period.period_number if period else None,
                "period_name": period.name if period else None,
                "subject_code": subj.code if subj else None,
                "subject_name": subj.name if subj else None,
                "status": rec.status.value,
                "od_reason": rec.od_reason,
                "session_id": session.id,
            })

        result = []
        for date_str in sorted(date_map.keys()):
            entry = date_map[date_str]
            entry["periods"].sort(key=lambda p: (p["period_number"] or 0))'''

new_date_wise = '''    def get_date_wise_attendance(self, student_id: int) -> List[Dict[str, Any]]:
        """
        Returns date-wise attendance with period-wise breakdown.
        """
        records = self._get_valid_student_attendance_records(student_id)

        date_map: Dict[str, Dict] = {}
        for rec in records:
            session = rec.session
            date_str = session.date
            tt = session.timetable_entry
            assign = tt.assignment if tt else None
            period = tt.period if tt else None
            subj = assign.subject if assign else None

            if date_str not in date_map:
                date_map[date_str] = {"date": date_str, "periods": []}

            date_map[date_str]["periods"].append({
                "period_number": period.period_number if period else None,
                "period_name": period.name if period else None,
                "start_time": period.start_time if period else None,
                "end_time": period.end_time if period else None,
                "subject_code": subj.code if subj else None,
                "subject_name": subj.name if subj else None,
                "status": rec.status.value,
                "od_reason": rec.od_reason,
                "session_id": session.id,
            })

        result = []
        for date_str in sorted(date_map.keys()):
            entry = date_map[date_str]
            entry["periods"].sort(key=lambda p: (p["period_number"] or 0, p.get("start_time") or ""))'''

assert old_date_wise in content, 'old_date_wise not found'
content = content.replace(old_date_wise, new_date_wise, 1)

with open(policy_engine_path, 'w', encoding='utf-8') as f:
    f.write(content)

print('Successfully patched app/engines/policy_engine.py!')
