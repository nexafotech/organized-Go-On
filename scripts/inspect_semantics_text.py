import os
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"

def get_text():
    login_resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "mathu", "password": "12345678"})
    token = login_resp.json()["access_token"]
    user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
        page = browser.new_page(viewport={"width": 1340, "height": 900})

        page.goto(WEB_URL, wait_until="domcontentloaded", timeout=20000)
        time.sleep(2)
        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")

        page.reload(wait_until="domcontentloaded", timeout=20000)
        time.sleep(6)

        # 1. Click Students tab
        page.mouse.click(402, 860)
        time.sleep(4)

        # Print all semantic text nodes
        semantics = page.evaluate("""() => {
            const nodes = document.querySelectorAll('flt-semantics, flt-semantics-placeholder, [aria-label]');
            const texts = [];
            nodes.forEach(n => {
                if (n.innerText && n.innerText.trim()) texts.push(n.innerText.trim());
                if (n.getAttribute('aria-label')) texts.push(n.getAttribute('aria-label'));
            });
            return Array.from(new Set(texts));
        }""")
        print("Initial semantics:", semantics)

        # 2. Click Shortage chip (x=1220, y=140)
        page.mouse.click(1220, 140)
        time.sleep(3)
        semantics_short = page.evaluate("""() => {
            const nodes = document.querySelectorAll('flt-semantics, flt-semantics-placeholder, [aria-label]');
            const texts = [];
            nodes.forEach(n => {
                if (n.innerText && n.innerText.trim()) texts.push(n.innerText.trim());
                if (n.getAttribute('aria-label')) texts.push(n.getAttribute('aria-label'));
            });
            return Array.from(new Set(texts));
        }""")
        print("\nAfter Shortage click semantics:", [t for t in semantics_short if any(k in t.lower() for k in ['total', 'abishek', 'shortage', 'class', 'filter', 'no student'])])

        # 3. Click dropdown (x=400, y=140)
        page.mouse.click(400, 140)
        time.sleep(2)
        # Click Class 5 (x=400, y=252)
        page.mouse.click(400, 252)
        time.sleep(3)
        semantics_c5 = page.evaluate("""() => {
            const nodes = document.querySelectorAll('flt-semantics, flt-semantics-placeholder, [aria-label]');
            const texts = [];
            nodes.forEach(n => {
                if (n.innerText && n.innerText.trim()) texts.push(n.innerText.trim());
                if (n.getAttribute('aria-label')) texts.push(n.getAttribute('aria-label'));
            });
            return Array.from(new Set(texts));
        }""")
        print("\nAfter Class 5 click semantics:", [t for t in semantics_c5 if any(k in t.lower() for k in ['total', 'abishek', 'shortage', 'class', 'filter', 'no student'])])

        # 4. Click dropdown again (x=400, y=140)
        page.mouse.click(400, 140)
        time.sleep(2)
        # Click Item 1: All Department Classes (x=400, y=143)
        page.mouse.click(400, 143)
        time.sleep(3)
        semantics_all = page.evaluate("""() => {
            const nodes = document.querySelectorAll('flt-semantics, flt-semantics-placeholder, [aria-label]');
            const texts = [];
            nodes.forEach(n => {
                if (n.innerText && n.innerText.trim()) texts.push(n.innerText.trim());
                if (n.getAttribute('aria-label')) texts.push(n.getAttribute('aria-label'));
            });
            return Array.from(new Set(texts));
        }""")
        print("\nAfter Back to All Classes click semantics:", [t for t in semantics_all if any(k in t.lower() for k in ['total', 'abishek', 'shortage', 'class', 'filter', 'no student'])])

        browser.close()

if __name__ == "__main__":
    get_text()
