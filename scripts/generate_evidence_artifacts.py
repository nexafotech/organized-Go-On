import os
import sqlite3
import subprocess
import urllib.request

evidence_dir = "E:/originalam/security-audit-report/evidence"
os.makedirs(evidence_dir, exist_ok=True)

# 1. Security Headers Evidence
try:
    req = urllib.request.urlopen("http://localhost:8000/api/v1/health")
    lines = [f"HTTP Status: {req.status}"]
    for h in ["X-Content-Type-Options", "X-Frame-Options", "X-XSS-Protection", "Referrer-Policy", "Content-Type"]:
        lines.append(f"{h}: {req.headers.get(h)}")
    with open(f"{evidence_dir}/security_headers_verification.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("1. Security headers evidence written")
except Exception as e:
    print(f"Error 1: {e}")

# 2. Security Pytest Output
try:
    proc = subprocess.run(["python", "-m", "pytest", "tests/test_security_audit_remediation.py", "-v"], capture_output=True, text=True)
    with open(f"{evidence_dir}/security_pytest_output.txt", "w", encoding="utf-8") as f:
        f.write(proc.stdout)
    print("2. Security pytest evidence written")
except Exception as e:
    print(f"Error 2: {e}")

# 3. Database Invariants Evidence
try:
    conn = sqlite3.connect("attendance_system.db")
    c = conn.cursor()
    db_lines = [
        "=== DATABASE GROUND TRUTH & INTEGRITY VERIFICATION ===",
        f"PRAGMA integrity_check: {c.execute('PRAGMA integrity_check').fetchone()[0]}",
        f"PRAGMA foreign_key_check violations: {len(c.execute('PRAGMA foreign_key_check').fetchall())}",
        f"Total Students: {c.execute('SELECT COUNT(*) FROM students').fetchone()[0]}",
        f"Class 1 Students: {c.execute('SELECT COUNT(*) FROM students WHERE class_id=1').fetchone()[0]}",
        f"Class 2 Students: {c.execute('SELECT COUNT(*) FROM students WHERE class_id=2').fetchone()[0]}",
        f"Total Faculty: {c.execute('SELECT COUNT(*) FROM faculty').fetchone()[0]}",
        f"Total Class Sections: {c.execute('SELECT COUNT(*) FROM class_sections').fetchone()[0]}",
        f"Total Periods: {c.execute('SELECT COUNT(*) FROM periods').fetchone()[0]}",
        f"Total Timetable Entries: {c.execute('SELECT COUNT(*) FROM timetable_entries').fetchone()[0]}",
    ]
    with open(f"{evidence_dir}/database_invariants_evidence.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(db_lines))
    print("3. Database invariants evidence written")
except Exception as e:
    print(f"Error 3: {e}")

# 4. Flutter Analyze Evidence
try:
    proc = subprocess.run(["flutter", "analyze"], cwd="mobile", capture_output=True, text=True, shell=True)
    with open(f"{evidence_dir}/flutter_analyze_output.txt", "w", encoding="utf-8") as f:
        f.write(proc.stdout)
    print("4. Flutter analyze evidence written")
except Exception as e:
    print(f"Error 4: {e}")
