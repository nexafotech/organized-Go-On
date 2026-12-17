with open("app/static/css/admin_style.css", "r", encoding="utf-8") as f:
    content = f.read()

new_css = """
/* Redesigned Attendance Policy Settings */
.policy-card .policy-section {
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    padding-bottom: 1.25rem;
}

.policy-card .policy-section:last-of-type {
    border-bottom: none;
    padding-bottom: 0;
}

.policy-section-title {
    display: flex;
    align-items: center;
    color: #f1f5f9;
}

.threshold-indicator-bar {
    border-radius: 8px;
    background: rgba(15, 23, 42, 0.7);
}

#policyFormulaPreviewCard {
    box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.4);
    border: 1px solid #334155;
}

#liveFormulaMath {
    letter-spacing: 0.5px;
    text-shadow: 0 0 12px rgba(56, 189, 248, 0.25);
}

@media (max-width: 1024px) {
    .settings-grid {
        grid-template-columns: 1fr;
    }
}
"""

if "/* Redesigned Attendance Policy Settings */" not in content:
    content = content + "\n" + new_css
    with open("app/static/css/admin_style.css", "w", encoding="utf-8") as f:
        f.write(content)
    print("SUCCESS: app/static/css/admin_style.css patched")
else:
    print("ALREADY PATCHED")
