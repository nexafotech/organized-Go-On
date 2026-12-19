import asyncio
import os
import sys
import json
import sqlite3
import httpx
from playwright.async_api import async_playwright

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d\visual_audit"
os.makedirs(ARTIFACT_DIR, exist_ok=True)

TABS = [
    "dashboard",
    "students",
    "faculty",
    "attendance",
    "sessions",
    "faculty-accountability",
    "biometrics",
    "academic",
    "timetable",
    "assignments",
    "advisors",
    "users",
    "principal-management",
    "hod-management",
    "support-tickets",
    "settings",
    "bulk-import",
    "password-control",
    "audit",
    "notifications",
    "app-updates"
]

def get_admin_token():
    resp = httpx.post(
        "http://127.0.0.1:8000/api/v1/auth/login",
        json={"username_or_email": "admin", "password": "AdminPass123!"}
    )
    if resp.status_code == 200:
        data = resp.json()
        return data.get("access_token")
    raise RuntimeError(f"Login failed: {resp.status_code} {resp.text}")

async def main():
    con = sqlite3.connect('attendance_system.db')
    cur = con.cursor()

    db_counts = {
        "students_total": cur.execute("SELECT COUNT(*) FROM students").fetchone()[0],
        "students_active": cur.execute("SELECT COUNT(*) FROM students WHERE is_active=1").fetchone()[0],
        "faculty_total": cur.execute("SELECT COUNT(*) FROM faculty").fetchone()[0],
        "users_total": cur.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "sessions_total": cur.execute("SELECT COUNT(*) FROM class_sessions").fetchone()[0],
        "classes_total": cur.execute("SELECT COUNT(*) FROM class_sections").fetchone()[0],
        "subjects_total": cur.execute("SELECT COUNT(*) FROM subjects").fetchone()[0],
        "timetable_total": cur.execute("SELECT COUNT(*) FROM timetable_entries").fetchone()[0],
        "face_embeddings_total": cur.execute("SELECT COUNT(*) FROM face_embeddings").fetchone()[0],
    }
    print("=== DATABASE SOURCE OF TRUTH COUNTS ===")
    print(json.dumps(db_counts, indent=2))

    token = get_admin_token()
    print("Obtained admin access token successfully!")

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        context = await browser.new_context(viewport={"width": 1440, "height": 900})

        # Inject auth token into storage and cookie
        await context.add_cookies([
            {"name": "am_token", "value": token, "domain": "127.0.0.1", "path": "/"},
            {"name": "attendance_session", "value": token, "domain": "127.0.0.1", "path": "/"},
            {"name": "am_token", "value": token, "domain": "localhost", "path": "/"},
            {"name": "attendance_session", "value": token, "domain": "localhost", "path": "/"}
        ])
        await context.add_init_script(f"""
            localStorage.setItem('access_token', '{token}');
            localStorage.setItem('token', '{token}');
            sessionStorage.setItem('token', '{token}');
        """)

        page = await context.new_page()

        console_errors = []
        page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type in ["error", "warning"] else None)
        page.on("pageerror", lambda exc: console_errors.append(f"[UNCAUGHT] {exc}"))

        print("\nNavigating to Super Admin at http://127.0.0.1:8000/admin...")
        await page.goto("http://127.0.0.1:8000/admin", wait_until="networkidle")
        await page.wait_for_timeout(2000)

        # Check if auth passed
        user_info = await page.evaluate("() => document.getElementById('sidebarAdminName')?.innerText || 'Not Found'")
        print(f"Logged in user rendered in sidebar: '{user_info}'")

        audit_results = {}

        for tab in TABS:
            print(f"\n--- Auditing Tab: #{tab} ---")
            # Navigate to hash
            await page.evaluate(f"window.location.hash = '{tab}'")
            await page.wait_for_timeout(1800)

            # Check section visibility
            is_vis = await page.evaluate(f"""() => {{
                const sec = document.querySelector('#tab-{tab}');
                return sec ? (sec.classList.contains('active') || sec.style.display !== 'none') : false;
            }}""")

            # Capture screenshot
            ss_path = os.path.join(ARTIFACT_DIR, f"{tab}.png")
            await page.screenshot(path=ss_path, full_page=False)

            # Extract any visible stat cards, summary badges, table row counts
            card_texts = await page.evaluate(f"""() => {{
                const sec = document.querySelector('#tab-{tab}');
                if (!sec) return [];
                const cards = sec.querySelectorAll('.stat-card, .metric-card, .kpi-card, .summary-card, .badge, .stat-value, .stat-label');
                return Array.from(cards).map(c => c.innerText.replace(/\\n/g, ' ').trim()).filter(t => t.length > 0);
            }}""")

            table_rows_count = await page.evaluate(f"""() => {{
                const sec = document.querySelector('#tab-{tab}');
                if (!sec) return 0;
                const tbody = sec.querySelector('tbody');
                return tbody ? tbody.querySelectorAll('tr').length : 0;
            }}""")

            has_error = await page.evaluate(f"""() => {{
                const sec = document.querySelector('#tab-{tab}');
                if (!sec) return false;
                const err = sec.querySelector('.error, .alert-danger:not(.hidden), .error-message');
                return (err && !err.classList.contains('hidden') && err.offsetParent !== null) ? err.innerText.replace(/\\n/g, ' ').trim() : false;
            }}""")

            # Check for stuck loading spinner
            is_loading = await page.evaluate(f"""() => {{
                const sec = document.querySelector('#tab-{tab}');
                if (!sec) return false;
                const spin = sec.querySelector('.spinner, .loading-spinner, .fa-spin');
                return spin && spin.offsetParent !== null;
            }}""")

            audit_results[tab] = {
                "visible": is_vis,
                "screenshot": ss_path,
                "table_rows": table_rows_count,
                "is_loading_spinner_active": is_loading,
                "card_metrics": card_texts[:8],
                "error": has_error
            }
            print(f"  Visible: {is_vis} | Table Rows: {table_rows_count} | Spinner: {is_loading} | Error: {has_error}")
            if card_texts:
                print(f"  Metrics sample: {card_texts[:4]}")

        # Summary of audit
        print("\n=== COMPLETE UI AUDIT SUMMARY ===")
        print(json.dumps(audit_results, indent=2))

        # Write results to JSON
        with open("reports/super_admin_visual_audit_initial.json", "w") as f:
            json.dump({"db_counts": db_counts, "audit_results": audit_results, "console_errors": console_errors[:30]}, f, indent=2)
        print("\nSaved reports/super_admin_visual_audit_initial.json successfully!")

        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
