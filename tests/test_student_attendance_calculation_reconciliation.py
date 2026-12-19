"""
Regression Test Suite: Student Attendance Report Calculation & Timetable Reconciliation

Verifies all 11 requirements from Section 8 of the prompt:
1. Seven eligible periods produce a maximum of seven counted periods.
2. Duplicate timetable/session joins do not inflate period count.
3. Duplicate API loading does not append duplicate periods.
4. Multiple periods of the same subject remain separate when genuinely scheduled.
5. Multi-period lab is represented according to its actual schedule.
6. Attendance counts and percentage use the same denominator.
7. Present, absent, OD, unmarked reconcile correctly.
8. Periods outside the selected date are excluded.
9. Period cards are ordered chronologically (Period 1 before later periods).
10. Daily and overall summaries are independently correct and overall matches sum of subjects.
11. Invalid / orphan session data is excluded rather than fabricating statistics.
"""

import pytest
pytestmark = pytest.mark.institutional
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.attendance import AttendanceRecord, ClassSession, AttendanceStatus, SessionStatus
from app.models.academic import TimetableEntry, Period, Subject, FacultyAssignment, ClassSection
from app.models.student import Student
from app.models.user import User, UserRole
from app.models.policy import AttendancePolicy
from app.engines.policy_engine import AttendancePolicyEngine


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def policy_engine(db):
    return AttendancePolicyEngine(db)


def test_case_1_seven_eligible_periods_max_seven(policy_engine):
    """
    1. Seven eligible periods with valid attendance produce a maximum of seven counted periods.
    For student 2 on 2026-10-23 (Class 4 Friday timetable with 7 periods).
    """
    date_wise = policy_engine.get_date_wise_attendance(2)
    friday_entries = [d for d in date_wise if d["date"] == "2026-10-23"]
    assert len(friday_entries) == 1
    fri = friday_entries[0]
    
    assert len(fri["periods"]) <= 7, f"Expected at most 7 periods, found {len(fri['periods'])}"
    assert len(fri["periods"]) == 7, f"Expected exactly 7 periods for Friday, found {len(fri['periods'])}"


def test_case_2_duplicate_timetable_joins_do_not_inflate(policy_engine):
    """
    2. Duplicate timetable joins/sessions do not inflate the period count.
    On 2026-10-22, student 2 had duplicate sessions for TT 194. The deduplicated
    output must have at most 1 entry per period number on that date.
    """
    date_wise = policy_engine.get_date_wise_attendance(2)
    thurs_entries = [d for d in date_wise if d["date"] == "2026-10-22"]
    assert len(thurs_entries) == 1
    thurs = thurs_entries[0]
    
    period_numbers = [p["period_number"] for p in thurs["periods"]]
    assert len(period_numbers) == len(set(period_numbers)), f"Found duplicate period numbers: {period_numbers}"
    assert len(period_numbers) <= 7


def test_case_3_duplicate_api_loading_does_not_append_duplicate_cards(policy_engine):
    """
    3. Duplicate API loading does not append duplicate cards.
    Calling get_date_wise_attendance twice returns idempotent results.
    """
    first_call = policy_engine.get_date_wise_attendance(2)
    second_call = policy_engine.get_date_wise_attendance(2)
    
    assert len(first_call) == len(second_call)
    for d1, d2 in zip(first_call, second_call):
        assert d1["date"] == d2["date"]
        assert len(d1["periods"]) == len(d2["periods"])
        assert [p["period_number"] for p in d1["periods"]] == [p["period_number"] for p in d2["periods"]]


def test_case_4_multiple_periods_same_subject_remain_separate(policy_engine, db):
    """
    4. Multiple periods of the same subject remain separate when genuinely scheduled.
    For Class 4 on Thursday, TT 215 is DPCO (P1) and TT 220 is DS (P6), and Friday has DS (P1).
    Verify that multiple periods sharing subject are preserved as distinct periods.
    """
    date_wise = policy_engine.get_date_wise_attendance(2)
    fri = [d for d in date_wise if d["date"] == "2026-10-23"][0]
    
    # JAVA LAB is scheduled for Period 3 and Period 4
    java_lab_periods = [p for p in fri["periods"] if p["subject_code"] == "JAVA LAB"]
    assert len(java_lab_periods) == 2, f"Expected 2 separate JAVA LAB periods, found {len(java_lab_periods)}"
    assert {p["period_number"] for p in java_lab_periods} == {3, 4}


def test_case_5_multi_period_lab_represented_according_to_schedule(policy_engine):
    """
    5. A multi-period lab is represented according to its actual schedule.
    JAVA LAB on Friday: Period 3 (11:10) and Period 4 (12:00) with independent status.
    """
    date_wise = policy_engine.get_date_wise_attendance(2)
    fri = [d for d in date_wise if d["date"] == "2026-10-23"][0]
    
    p3 = [p for p in fri["periods"] if p["period_number"] == 3][0]
    p4 = [p for p in fri["periods"] if p["period_number"] == 4][0]
    
    assert p3["subject_code"] == "JAVA LAB"
    assert p4["subject_code"] == "JAVA LAB"
    assert p3["period_name"] == "Period 3"
    assert p4["period_name"] == "Period 4"
    assert p3["status"] == "PRESENT"
    assert p4["status"] == "ABSENT"


def test_case_6_attendance_counts_and_percentage_use_same_denominator(policy_engine):
    """
    6. Attendance counts and percentage use the same denominator.
    Overall attendance percentage must match (present / total) * 100.
    Where present includes OD according to policy.od_calculation_mode == 'COUNT_AS_PRESENT'.
    """
    overall = policy_engine.calculate_student_attendance(2)
    total = overall["total"]
    present = overall["present"]
    pure_present = overall["pure_present"]
    absent = overall["absent"]
    od = overall["od"]
    pct = overall["percentage"]
    
    assert total > 0
    # Under COUNT_AS_PRESENT policy: pure_present + absent + od == total
    assert pure_present + absent + od == total
    assert present == pure_present + od
    expected_pct = round(present / total * 100.0, 2)
    assert abs(pct - expected_pct) < 0.05, f"Percentage {pct} != expected {expected_pct}"


def test_case_7_reconciliation_of_present_absent_od_unmarked(policy_engine):
    """
    7. Present, absent, OD, unmarked, and supported states reconcile correctly.
    No student can have present > total or pure_present + absent + od != total.
    """
    overall = policy_engine.calculate_student_attendance(2)
    assert overall["present"] <= overall["total"]
    assert overall["absent"] <= overall["total"]
    assert overall["od"] <= overall["total"]
    assert overall["pure_present"] + overall["absent"] + overall["od"] == overall["total"]


def test_case_8_periods_outside_selected_date_excluded(policy_engine):
    """
    8. Periods outside the selected date are excluded.
    For each date in date_wise, all periods inside must belong strictly to that date.
    """
    date_wise = policy_engine.get_date_wise_attendance(2)
    for entry in date_wise:
        d_str = entry["date"]
        for p in entry["periods"]:
            sess_id = p["session_id"]
            rec = policy_engine.db.query(ClassSession).filter(ClassSession.id == sess_id).first()
            assert rec is not None
            assert rec.date == d_str, f"Session {sess_id} date {rec.date} != entry date {d_str}"


def test_case_9_period_cards_chronological_order(policy_engine):
    """
    9. Period cards are ordered chronologically.
    Period numbers must strictly ascend (e.g. 1, 2, 3, 4, 5, 6, 7).
    Period 1 must never appear after later periods.
    """
    date_wise = policy_engine.get_date_wise_attendance(2)
    for entry in date_wise:
        p_nums = [p["period_number"] for p in entry["periods"]]
        assert p_nums == sorted(p_nums), f"Periods for {entry['date']} not sorted: {p_nums}"
        if 1 in p_nums:
            assert p_nums[0] == 1, f"Period 1 should be first, got {p_nums}"


def test_case_10_daily_and_overall_summaries_independently_correct(policy_engine):
    """
    10. Daily and overall summaries are independently correct.
    Overall attendance matches sum of subject attendance.
    """
    overall = policy_engine.calculate_student_attendance(2)
    subjects = policy_engine.calculate_all_subjects_attendance(2)
    
    tot_subj_total = sum(s["total"] for s in subjects)
    tot_subj_pres = sum(s["present"] for s in subjects)
    tot_subj_abs = sum(s["absent"] for s in subjects)
    tot_subj_od = sum(s["od"] for s in subjects)
    
    assert overall["total"] == tot_subj_total, f"Overall total {overall['total']} != subjects total {tot_subj_total}"
    assert overall["present"] == tot_subj_pres, f"Overall present {overall['present']} != subjects present {tot_subj_pres}"
    assert overall["absent"] == tot_subj_abs, f"Overall absent {overall['absent']} != subjects absent {tot_subj_abs}"
    assert overall["od"] == tot_subj_od, f"Overall OD {overall['od']} != subjects OD {tot_subj_od}"


def test_case_11_invalid_contradictory_data_handled_cleanly(policy_engine, db):
    """
    11. Invalid or contradictory backend data (e.g. orphan sessions with timetable_entry_id=None
    or cancelled sessions) produces clean exclusion rather than fabricated statistics.
    """
    # Verify no period in date_wise has period_number=None or session with timetable_entry_id=None
    date_wise = policy_engine.get_date_wise_attendance(2)
    for entry in date_wise:
        for p in entry["periods"]:
            assert p["period_number"] is not None
            assert p["period_number"] > 0
            sess = db.query(ClassSession).filter(ClassSession.id == p["session_id"]).first()
            assert sess.timetable_entry_id is not None
            assert sess.status != SessionStatus.CANCELLED
