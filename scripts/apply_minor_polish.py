# Wrap logout text in span
with open('app/templates/admin_panel.html', 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace(
    '<i class="fa-solid fa-right-from-bracket"></i> Logout',
    '<i class="fa-solid fa-right-from-bracket"></i> <span class="logout-btn-label">Logout</span>'
)

with open('app/templates/admin_panel.html', 'w', encoding='utf-8') as f:
    f.write(text)
print("admin_panel.html updated.")

# Update CSS for desktop-only and logout button collapsed state
with open('app/static/css/admin_style.css', 'r', encoding='utf-8') as f:
    css = f.read()

polish_css = """
/* Visual Polish Refinements */
@media (max-width: 1024px) {
    .desktop-only {
        display: none !important;
    }
}

.admin-wrapper.sidebar-collapsed #logoutBtn {
    padding: 0.6rem 0 !important;
    text-align: center;
}

.admin-wrapper.sidebar-collapsed #logoutBtn .logout-btn-label {
    display: none !important;
}

.admin-wrapper.sidebar-collapsed #logoutBtn i {
    margin: 0 !important;
}

@media (max-width: 640px) {
    .admin-header {
        flex-direction: column !important;
        align-items: flex-start !important;
        gap: 0.85rem !important;
    }
    .header-actions {
        width: 100% !important;
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        flex-wrap: wrap !important;
        gap: 0.5rem !important;
    }
    .header-last-updated {
        display: none !important;
    }
}
"""

with open('app/static/css/admin_style.css', 'w', encoding='utf-8') as f:
    f.write(css + "\n" + polish_css)
print("admin_style.css polished.")
