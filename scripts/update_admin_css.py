import re

with open('app/static/css/admin_style.css', 'r', encoding='utf-8') as f:
    css = f.read()

# Backup existing CSS first
with open('app/static/css/admin_style.css.bak', 'w', encoding='utf-8') as f:
    f.write(css)

# Prepare modern addition
modern_header = """/* ==========================================================================
   Go-On Super Admin Design System Tokens & Modern UI Theme
   ========================================================================== */
:root {
    --bg-dark: #090d16;
    --bg-darker: #050811;
    --bg-card: #0f172a;
    --bg-card-hover: #1e293b;
    --bg-surface-elevated: #151f32;
    --bg-input: #0c1322;
    
    --primary: #3b82f6;
    --primary-hover: #2563eb;
    --primary-glow: rgba(59, 130, 246, 0.22);
    
    --success: #10b981;
    --success-hover: #059669;
    --success-glow: rgba(16, 185, 129, 0.22);
    
    --danger: #ef4444;
    --danger-hover: #dc2626;
    --danger-glow: rgba(239, 68, 68, 0.22);
    
    --warning: #f59e0b;
    --warning-hover: #d97706;
    --warning-glow: rgba(245, 158, 11, 0.22);
    
    --info: #06b6d4;
    --purple: #8b5cf6;
    
    --text-main: #f8fafc;
    --text-muted: #94a3b8;
    --text-dim: #64748b;
    
    --border-color: #1e293b;
    --border-subtle: rgba(255, 255, 255, 0.07);
    --border-focus: #3b82f6;
    
    --sidebar-width: 260px;
    --sidebar-collapsed-width: 72px;
    --radius-sm: 6px;
    --radius-md: 10px;
    --radius-lg: 14px;
    --radius-xl: 18px;
    
    --shadow-sm: 0 2px 4px rgba(0, 0, 0, 0.3);
    --shadow-main: 0 10px 25px -5px rgba(0, 0, 0, 0.5), 0 8px 10px -6px rgba(0, 0, 0, 0.4);
    --shadow-glow: 0 0 20px rgba(59, 130, 246, 0.15);
    
    --transition-fast: 0.15s ease;
    --transition-normal: 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}
"""

# Replace existing :root { ... } with modern_header
css_mod = re.sub(r':root\s*\{[^}]*\}', modern_header, css, count=1)

# Add sidebar, header, launchpad, breadcrumb, gauge, and collapse styling at the end of the file
css_additions = """
/* ==========================================================================
   Go-On Super Admin Redesign - Categorized Sidebar, Header, Breadcrumbs & Launchpad
   ========================================================================== */

/* Categorized Navigation */
.nav-category {
    margin-bottom: 0.75rem;
}

.nav-category-title {
    display: block;
    font-size: 0.65rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--text-dim);
    padding: 0.4rem 0.85rem 0.35rem;
    user-select: none;
    transition: opacity var(--transition-normal);
}

.admin-sidebar {
    transition: width var(--transition-normal);
    box-shadow: 4px 0 24px rgba(0, 0, 0, 0.35);
    background-color: var(--bg-card);
    border-right: 1px solid var(--border-color);
}

.sidebar-brand {
    position: relative;
    padding: 1.15rem 1rem;
    display: flex;
    align-items: center;
    gap: 0.75rem;
    border-bottom: 1px solid var(--border-color);
    background: linear-gradient(180deg, rgba(15, 23, 42, 0.95) 0%, rgba(15, 23, 42, 0.6) 100%);
}

.brand-logo-container {
    width: 38px;
    height: 38px;
    border-radius: var(--radius-md);
    background: linear-gradient(135deg, rgba(59, 130, 246, 0.25) 0%, rgba(139, 92, 246, 0.3) 100%);
    border: 1px solid rgba(59, 130, 246, 0.35);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.brand-icon {
    font-size: 1.25rem;
    color: var(--primary);
}

.brand-text {
    flex: 1;
    min-width: 0;
    white-space: nowrap;
    overflow: hidden;
}

.brand-text h2 {
    font-size: 1.15rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: #ffffff;
    margin: 0;
    line-height: 1.2;
}

.brand-sub {
    font-size: 0.7rem;
    color: var(--text-muted);
    font-weight: 500;
}

.sidebar-collapse-btn {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid var(--border-subtle);
    color: var(--text-muted);
    width: 28px;
    height: 28px;
    border-radius: 6px;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    font-size: 0.75rem;
    transition: all var(--transition-fast);
}

.sidebar-collapse-btn:hover {
    background: rgba(59, 130, 246, 0.15);
    color: var(--text-main);
    border-color: rgba(59, 130, 246, 0.4);
}

/* Sidebar Collapsed Mode for Desktop */
.admin-wrapper.sidebar-collapsed {
    --sidebar-width: var(--sidebar-collapsed-width);
}

.admin-wrapper.sidebar-collapsed .brand-text,
.admin-wrapper.sidebar-collapsed .nav-category-title,
.admin-wrapper.sidebar-collapsed .menu-item span,
.admin-wrapper.sidebar-collapsed .menu-item .badge,
.admin-wrapper.sidebar-collapsed .user-info,
.admin-wrapper.sidebar-collapsed #logoutBtn span {
    display: none !important;
}

.admin-wrapper.sidebar-collapsed .menu-item {
    justify-content: center;
    padding: 0.75rem 0;
    position: relative;
}

.admin-wrapper.sidebar-collapsed .menu-item i {
    font-size: 1.2rem;
    margin: 0;
    width: auto;
}

.admin-wrapper.sidebar-collapsed .sidebar-brand {
    justify-content: center;
    padding: 1.15rem 0.5rem;
}

.admin-wrapper.sidebar-collapsed .sidebar-collapse-btn {
    position: absolute;
    right: -13px;
    top: 20px;
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.5);
    z-index: 120;
}

.admin-wrapper.sidebar-collapsed .sidebar-collapse-btn i {
    transform: rotate(180deg);
}

.admin-wrapper.sidebar-collapsed .user-badge {
    justify-content: center;
}

.admin-wrapper.sidebar-collapsed #logoutBtn {
    padding: 0.6rem 0;
    font-size: 1rem;
}

/* Header Upgrades */
.admin-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 1.75rem;
    padding-bottom: 0.75rem;
    border-bottom: 1px solid var(--border-subtle);
}

.header-breadcrumb-trail {
    display: flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.78rem;
    color: var(--text-dim);
    margin-bottom: 0.35rem;
}

.crumb-brand {
    color: var(--primary);
    font-weight: 700;
}

.crumb-cat {
    color: var(--text-muted);
    font-weight: 500;
}

.crumb-current {
    color: var(--text-main);
    font-weight: 600;
}

.crumb-sep {
    font-size: 0.65rem;
    color: var(--text-dim);
    opacity: 0.6;
}

/* Header Global Quick Search */
.header-search-container {
    position: relative;
    max-width: 360px;
    width: 100%;
    margin: 0 1.25rem;
}

.header-search-box {
    display: flex;
    align-items: center;
    background: var(--bg-surface-elevated);
    border: 1px solid var(--border-color);
    border-radius: var(--radius-md);
    padding: 0.45rem 0.85rem;
    transition: all var(--transition-fast);
}

.header-search-box:focus-within {
    border-color: var(--primary);
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.18);
    background: var(--bg-card);
}

.header-search-box input {
    background: transparent;
    border: none;
    outline: none;
    color: var(--text-main);
    font-size: 0.82rem;
    width: 100%;
    padding: 0 0.5rem;
}

.header-search-box .search-icon {
    color: var(--text-dim);
    font-size: 0.82rem;
}

.header-search-box .search-kbd {
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid var(--border-subtle);
    border-radius: 4px;
    padding: 2px 6px;
    font-size: 0.68rem;
    color: var(--text-dim);
    font-family: inherit;
    white-space: nowrap;
}

.global-search-results {
    position: absolute;
    top: calc(100% + 6px);
    left: 0;
    right: 0;
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: var(--radius-md);
    box-shadow: 0 12px 30px rgba(0, 0, 0, 0.6);
    max-height: 320px;
    overflow-y: auto;
    z-index: 200;
}

.global-search-item {
    padding: 0.65rem 0.85rem;
    display: flex;
    align-items: center;
    gap: 0.75rem;
    cursor: pointer;
    border-bottom: 1px solid var(--border-subtle);
    transition: background var(--transition-fast);
}

.global-search-item:hover, .global-search-item.selected {
    background: rgba(59, 130, 246, 0.12);
}

.global-search-item i {
    width: 20px;
    text-align: center;
    color: var(--primary);
}

.global-search-item .search-item-title {
    font-size: 0.82rem;
    font-weight: 600;
    color: var(--text-main);
}

.global-search-item .search-item-cat {
    font-size: 0.7rem;
    color: var(--text-dim);
    margin-left: auto;
}

/* Server Status Pill */
.server-status-pill {
    display: flex;
    align-items: center;
    gap: 0.45rem;
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(16, 185, 129, 0.3);
    padding: 0.3rem 0.75rem;
    border-radius: 9999px;
    font-size: 0.75rem;
    font-weight: 600;
    color: var(--success);
}

.status-indicator-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background-color: var(--success);
    position: relative;
}

.status-indicator-dot.online::after {
    content: '';
    position: absolute;
    top: -2px;
    left: -2px;
    right: -2px;
    bottom: -2px;
    border-radius: 50%;
    background: rgba(16, 185, 129, 0.5);
    animation: pulseDot 2s infinite;
}

@keyframes pulseDot {
    0% { transform: scale(1); opacity: 0.8; }
    50% { transform: scale(2); opacity: 0; }
    100% { transform: scale(1); opacity: 0; }
}

/* Quick Action Launchpad */
.dashboard-launchpad {
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: var(--radius-lg);
    padding: 1.15rem 1.35rem;
    box-shadow: var(--shadow-sm);
}

.launchpad-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.85rem;
}

.launchpad-title {
    font-size: 0.88rem;
    font-weight: 700;
    color: var(--text-main);
}

.launchpad-grid {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 0.85rem;
}

@media (max-width: 1200px) {
    .launchpad-grid {
        grid-template-columns: repeat(3, 1fr);
    }
}

@media (max-width: 640px) {
    .launchpad-grid {
        grid-template-columns: repeat(2, 1fr);
    }
}

.launchpad-btn {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 0.55rem;
    padding: 0.85rem 0.5rem;
    background: var(--bg-surface-elevated);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-md);
    color: var(--text-main);
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    transition: all var(--transition-fast);
}

.launchpad-btn i {
    font-size: 1.25rem;
}

.launchpad-btn:hover {
    background: rgba(59, 130, 246, 0.15);
    border-color: rgba(59, 130, 246, 0.4);
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
}

/* Institutional Attendance Analytics Card */
.analytics-metrics-flex {
    display: flex;
    align-items: center;
    gap: 2rem;
    padding: 0.5rem 0;
}

@media (max-width: 900px) {
    .analytics-metrics-flex {
        flex-direction: column;
        align-items: stretch;
    }
}

.attendance-gauge-container {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    min-width: 170px;
    padding: 1rem;
    background: var(--bg-surface-elevated);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-md);
}

.attendance-gauge-circle {
    text-align: center;
    margin-bottom: 0.65rem;
}

.gauge-value {
    font-size: 2.2rem;
    font-weight: 800;
    color: var(--primary);
    line-height: 1;
    letter-spacing: -0.02em;
}

.gauge-label {
    font-size: 0.72rem;
    font-weight: 600;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-top: 0.35rem;
}

.gauge-bar-track {
    width: 100%;
    height: 8px;
    background: rgba(255, 255, 255, 0.08);
    border-radius: 9999px;
    overflow: hidden;
}

.gauge-bar-fill {
    height: 100%;
    background: linear-gradient(90deg, #3b82f6 0%, #10b981 100%);
    border-radius: 9999px;
    transition: width 0.8s cubic-bezier(0.4, 0, 0.2, 1);
}

.attendance-breakdown-grid {
    flex: 1;
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 0.85rem;
}

@media (max-width: 500px) {
    .attendance-breakdown-grid {
        grid-template-columns: 1fr;
    }
}

.breakdown-stat-item {
    background: var(--bg-surface-elevated);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-md);
    padding: 0.85rem 1rem;
    display: flex;
    flex-direction: column;
}

.breakdown-stat-item.border-left-primary { border-left: 3px solid var(--primary); }
.breakdown-stat-item.border-left-success { border-left: 3px solid var(--success); }
.breakdown-stat-item.border-left-danger { border-left: 3px solid var(--danger); }
.breakdown-stat-item.border-left-warning { border-left: 3px solid var(--warning); }

.breakdown-num {
    font-size: 1.45rem;
    font-weight: 800;
    line-height: 1.2;
}

.breakdown-label {
    font-size: 0.72rem;
    color: var(--text-muted);
    font-weight: 500;
}

/* Metric Cards Modern Styling */
.metric-card {
    transition: all var(--transition-fast) !important;
    position: relative;
    overflow: hidden;
}

.metric-card::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 3px;
    background: transparent;
    transition: background var(--transition-fast);
}

.metric-card:hover {
    transform: translateY(-2px);
    border-color: rgba(59, 130, 246, 0.4) !important;
    box-shadow: 0 10px 24px -6px rgba(0, 0, 0, 0.5), 0 0 16px rgba(59, 130, 246, 0.12) !important;
}

.metric-card:hover::before {
    background: linear-gradient(90deg, var(--primary), var(--purple));
}

/* Data Table Modern Sticky Headers & Row Hover */
.data-table th {
    background: var(--bg-surface-elevated) !important;
    color: var(--text-muted) !important;
    font-weight: 600 !important;
    font-size: 0.72rem !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
    border-bottom: 1px solid var(--border-color) !important;
}

.data-table tbody tr:hover td {
    background: rgba(59, 130, 246, 0.06) !important;
}
"""

with open('app/static/css/admin_style.css', 'w', encoding='utf-8') as f:
    f.write(css_mod + "\n" + css_additions)

print("admin_style.css successfully upgraded and written.")
