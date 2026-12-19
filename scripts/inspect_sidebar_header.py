from bs4 import BeautifulSoup

with open('app/templates/admin_panel.html', 'r', encoding='utf-8') as f:
    html = f.read()

soup = BeautifulSoup(html, 'html.parser')

sidebar = soup.find('aside') or soup.find(class_=lambda c: c and 'sidebar' in c)
if sidebar:
    print("=== SIDEBAR HTML SNIPPET ===")
    print(str(sidebar)[:2000])

header = soup.find('header') or soup.find(class_=lambda c: c and 'header' in c) or soup.find('nav', class_=lambda c: c and 'navbar' in c)
if header:
    print("\n=== HEADER HTML SNIPPET ===")
    print(str(header)[:2000])
