import os, sys, time, json
sys.path.insert(0, os.path.abspath("."))
import httpx
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"

from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

db = SessionLocal()
student_user = db.query(User).filter(User.username == "721025149003").first()
token = create_access_token(str(student_user.id), student_user.role.value)
resp_me = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
user_json_str = json.dumps(resp_me.json())
db.close()

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None, headless=True)
    context = browser.new_context(viewport={"width": 430, "height": 932})
    page = context.new_page()
    page.goto(BASE_URL, wait_until="networkidle")
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
    }}""")
    page.reload(wait_until="networkidle")
    time.sleep(6)
    
    # Enable accessibility
    page.evaluate("""() => {
        const ph = document.querySelector('flt-semantics-placeholder');
        if (ph) { ph.click(); ph.dispatchEvent(new Event('focus')); }
    }""")
    time.sleep(1)
    
    # Click notification bell
    page.mouse.click(336, 49)
    time.sleep(3)
    
    # Take screenshot of notification list
    page.screenshot(path="reports/screenshots_announcements/04_student_notifications_list.png")
    print("Saved 04_student_notifications_list.png")
    
    sem = page.evaluate("""() => {
        const nodes = Array.from(document.querySelectorAll('flt-semantics, [aria-label]'));
        return nodes.map(n => ({
            tag: n.tagName,
            label: n.getAttribute('aria-label') || n.innerText || '',
            rect: n.getBoundingClientRect()
        })).filter(x => x.label.trim().length > 0);
    }""")
    
    matched_cards = []
    for idx, s in enumerate(sem):
        clean_lbl = s['label'].encode('ascii', 'replace').decode('ascii').replace('\n', ' | ')
        r = s['rect']
        if any(k in clean_lbl.lower() for k in ['holiday', 'announcement', 'notice']):
            print(f"Match [{idx}]: {clean_lbl[:120]} | rect: x={r['x']}, y={r['y']}, w={r['width']}, h={r['height']}")
            matched_cards.append((s, clean_lbl, r))
            
    # Click on the first matching announcement card
    if matched_cards:
        target = matched_cards[0]
        tx = target[2]['x'] + target[2]['width'] / 2
        ty = target[2]['y'] + target[2]['height'] / 2
        print(f"Clicking matched announcement card at x={tx}, y={ty}...")
        page.mouse.click(tx, ty)
        time.sleep(3)
        page.screenshot(path="reports/screenshots_announcements/05_student_notification_detail_modal.png")
        print("Saved 05_student_notification_detail_modal.png")
    else:
        print("No matching cards found via semantics, trying tap on first notification item at y=160...")
        page.mouse.click(215, 160)
        time.sleep(3)
        page.screenshot(path="reports/screenshots_announcements/05_student_notification_detail_modal.png")
        print("Saved 05_student_notification_detail_modal.png")
        
    browser.close()
print("Complete!")
