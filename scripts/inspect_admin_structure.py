import re
from bs4 import BeautifulSoup

with open('app/templates/admin_panel.html', 'r', encoding='utf-8') as f:
    html = f.read()

soup = BeautifulSoup(html, 'html.parser')

print("=== SIDEBAR / NAVIGATION ITEMS ===")
nav_links = soup.find_all('a')
sidebar_items = []
for a in nav_links:
    href = a.get('href', '')
    data_tab = a.get('data-tab', '')
    data_section = a.get('data-section', '')
    onclick = a.get('onclick', '')
    classes = ' '.join(a.get('class', []))
    text = ' '.join(a.get_text().split())
    if ('nav' in classes or 'sidebar' in classes or href.startswith('#') or data_tab or data_section):
        sidebar_items.append((text, href, data_tab, data_section, onclick, classes))

for text, href, data_tab, data_section, onclick, classes in sidebar_items:
    print(f"[{text}] -> href: {href}, data-tab: {data_tab}, data-section: {data_section}, onclick: {onclick}")

print(f"\nTotal navigation elements: {len(sidebar_items)}")

print("\n=== MAJOR TAB PANES / SECTIONS ===")
# Find elements that act as tab panes or views
tab_panes = soup.find_all(class_=re.compile(r'tab-pane|tab-content|section-content|page-view|admin-view'))
if not tab_panes:
    # Look for all divs with id containing 'tab' or 'view' or 'section'
    tab_panes = soup.find_all('div', id=re.compile(r'tab|section|view|pane', re.I))

for p in tab_panes:
    pid = p.get('id', '')
    pclass = ' '.join(p.get('class', []))
    print(f"Pane ID: {pid} | Class: {pclass}")

print(f"\nTotal tab panes: {len(tab_panes)}")
