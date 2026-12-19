import re

with open('app/templates/admin_panel.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Backup existing html
with open('app/templates/admin_panel.html.bak', 'w', encoding='utf-8') as f:
    f.write(html)

# 1. Update Title
html = re.sub(
    r'<title>.*?</title>',
    '<title>Go-On — Super Admin Management Console</title>',
    html,
    count=1
)

# 2. Update Sidebar Brand
old_brand_pattern = r'<div class="sidebar-brand">.*?</div>\s*<nav class="sidebar-menu">'
new_brand_and_menu = """<div class="sidebar-brand">
                <div class="brand-logo-container">
                    <i class="fa-solid fa-graduation-cap brand-icon"></i>
                </div>
                <div class="brand-text">
                    <h2>Go-On</h2>
                    <span class="brand-sub">Super Admin Console</span>
                </div>
                <button class="sidebar-collapse-btn desktop-only" id="sidebarCollapseToggle" onclick="toggleSidebarCollapse()" title="Toggle Sidebar Width" aria-label="Toggle Sidebar">
                    <i class="fa-solid fa-angles-left" id="sidebarCollapseIcon"></i>
                </button>
                <button class="sidebar-close-btn mobile-only" onclick="toggleMobileSidebar(false)" aria-label="Close Navigation">
                    <i class="fa-solid fa-xmark"></i>
                </button>
            </div>

            <nav class="sidebar-menu" id="sidebarMenuNav">
                <!-- Group 1: Core -->
                <div class="nav-category">
                    <span class="nav-category-title">Core</span>
                    <a href="#dashboard" class="menu-item active" data-tab="dashboard" title="Dashboard">
                        <i class="fa-solid fa-chart-pie"></i>
                        <span>Dashboard</span>
                    </a>
                </div>

                <!-- Group 2: People & Roles -->
                <div class="nav-category">
                    <span class="nav-category-title">People &amp; Roles</span>
                    <a href="#students" class="menu-item" data-tab="students" title="Students">
                        <i class="fa-solid fa-user-graduate"></i>
                        <span>Students</span>
                    </a>
                    <a href="#faculty" class="menu-item" data-tab="faculty" title="Faculty">
                        <i class="fa-solid fa-chalkboard-user"></i>
                        <span>Faculty</span>
                    </a>
                    <a href="#principal-management" class="menu-item" data-tab="principal-management" title="Principal Accounts">
                        <i class="fa-solid fa-graduation-cap"></i>
                        <span>Principal Accounts</span>
                    </a>
                    <a href="#hod-management" class="menu-item" data-tab="hod-management" title="HOD Accounts">
                        <i class="fa-solid fa-user-tie"></i>
                        <span>HOD Accounts</span>
                    </a>
                    <a href="#users" class="menu-item" data-tab="users" title="User Accounts">
                        <i class="fa-solid fa-users-gear"></i>
                        <span>User Accounts</span>
                    </a>
                    <a href="#biometrics" class="menu-item" data-tab="biometrics" title="Biometric Face Profiles">
                        <i class="fa-solid fa-fingerprint"></i>
                        <span>Biometric Face Profiles</span>
                    </a>
                </div>

                <!-- Group 3: Academics & Timetable -->
                <div class="nav-category">
                    <span class="nav-category-title">Academics &amp; Schedule</span>
                    <a href="#academic" class="menu-item" data-tab="academic" title="Classes & Subjects">
                        <i class="fa-solid fa-school"></i>
                        <span>Classes &amp; Subjects</span>
                    </a>
                    <a href="#timetable" class="menu-item" data-tab="timetable" title="Periods & Timetable">
                        <i class="fa-solid fa-calendar-days"></i>
                        <span>Periods &amp; Timetable</span>
                    </a>
                    <a href="#assignments" class="menu-item" data-tab="assignments" title="Faculty Assignments">
                        <i class="fa-solid fa-link"></i>
                        <span>Faculty Assignments</span>
                    </a>
                    <a href="#advisors" class="menu-item" data-tab="advisors" title="Class Advisor Assignment">
                        <i class="fa-solid fa-user-check"></i>
                        <span>Class Advisors</span>
                    </a>
                </div>

                <!-- Group 4: Attendance & Operations -->
                <div class="nav-category">
                    <span class="nav-category-title">Attendance &amp; Ops</span>
                    <a href="#attendance" class="menu-item" data-tab="attendance" title="Attendance Records">
                        <i class="fa-solid fa-clipboard-user"></i>
                        <span>Attendance Records</span>
                    </a>
                    <a href="#sessions" class="menu-item" data-tab="sessions" title="Class Sessions">
                        <i class="fa-solid fa-video"></i>
                        <span>Class Sessions</span>
                    </a>
                    <a href="#faculty-accountability" class="menu-item" data-tab="faculty-accountability" title="Faculty Accountability">
                        <i class="fa-solid fa-clipboard-check"></i>
                        <span>Faculty Accountability</span>
                    </a>
                    <a href="#bulk-import" class="menu-item" data-tab="bulk-import" title="Bulk Import">
                        <i class="fa-solid fa-file-import"></i>
                        <span>Bulk Data Import</span>
                    </a>
                </div>

                <!-- Group 5: Governance & System -->
                <div class="nav-category">
                    <span class="nav-category-title">System &amp; Security</span>
                    <a href="#notifications" class="menu-item" data-tab="notifications" title="Notifications & Center">
                        <i class="fa-solid fa-bell"></i>
                        <span>Notifications</span>
                        <span id="unreadNotificationsBadge" class="badge" style="display:none; margin-left: auto; font-size: 11px; background: #ef4444; color: #fff; padding: 2px 7px; border-radius: 999px; font-weight: 700;">0</span>
                    </a>
                    <a href="#support-tickets" class="menu-item" data-tab="support-tickets" title="Support & Helpdesk Inbox">
                        <i class="fa-solid fa-headset"></i>
                        <span>Support Helpdesk</span>
                        <span id="unreadTicketsBadge" class="badge" style="display:none; margin-left: auto; font-size: 11px; background: #eab308; color: #1e1b4b; padding: 2px 7px; border-radius: 999px; font-weight: 700;">0</span>
                    </a>
                    <a href="#password-control" class="menu-item" data-tab="password-control" title="Password & Support">
                        <i class="fa-solid fa-key"></i>
                        <span>Password &amp; Access</span>
                    </a>
                    <a href="#settings" class="menu-item" data-tab="settings" title="Policy & Settings">
                        <i class="fa-solid fa-sliders"></i>
                        <span>Policy &amp; Settings</span>
                    </a>
                    <a href="#audit" class="menu-item" data-tab="audit" title="Audit Trail">
                        <i class="fa-solid fa-shield-halved"></i>
                        <span>Security Audit Trail</span>
                    </a>
                    <a href="#app-updates" class="menu-item" data-tab="app-updates" title="APK Updates">
                        <i class="fa-solid fa-mobile-screen-button"></i>
                        <span>APK Updates</span>
                    </a>
                </div>"""

# Find full <div class="sidebar-brand">...<nav class="sidebar-menu">...</nav>
sidebar_pattern = r'<div class="sidebar-brand">.*?<\/nav>'
if re.search(sidebar_pattern, html, flags=re.DOTALL):
    html = re.sub(sidebar_pattern, new_brand_and_menu + "\n            </nav>", html, count=1, flags=re.DOTALL)
    print("Sidebar replaced successfully.")
else:
    print("Warning: Sidebar pattern not matched.")

# 3. Update Header
old_header_pattern = r'<header class="admin-header">.*?</header>'
new_header = """<header class="admin-header">
                <div class="header-left">
                    <button id="mobileMenuBtn" class="btn-icon mobile-only mr-3" onclick="toggleMobileSidebar(true)" aria-label="Open Navigation">
                        <i class="fa-solid fa-bars"></i>
                    </button>
                    <div>
                        <div class="header-breadcrumb-trail">
                            <span class="crumb-brand"><i class="fa-solid fa-shield-halved mr-1"></i> Go-On</span>
                            <i class="fa-solid fa-chevron-right crumb-sep"></i>
                            <span id="breadcrumbCategory" class="crumb-cat">Core</span>
                            <i class="fa-solid fa-chevron-right crumb-sep"></i>
                            <span id="breadcrumbCurrent" class="crumb-current">Dashboard</span>
                        </div>
                        <div class="header-title">
                            <h1 id="pageTitle">System Overview &amp; Real-time Metrics</h1>
                            <p id="pageSubtitle" class="text-muted">Real-time institutional attendance analytics and administrative control</p>
                        </div>
                    </div>
                </div>

                <!-- Global Quick Search (Ctrl+K) -->
                <div class="header-search-container desktop-only">
                    <div class="header-search-box">
                        <i class="fa-solid fa-magnifying-glass search-icon"></i>
                        <input type="text" id="globalAdminSearch" placeholder="Quick jump to tab or feature... (Ctrl+K)" autocomplete="off">
                        <kbd class="search-kbd">Ctrl K</kbd>
                    </div>
                    <div id="globalSearchResults" class="global-search-results hidden"></div>
                </div>

                <div class="header-actions flex items-center gap-2" style="position: relative;">
                    <!-- Server Status Indicator -->
                    <div class="server-status-pill" id="headerServerStatus" title="Go-On Administrative API Connected">
                        <span class="status-indicator-dot online"></span>
                        <span class="status-text">Go-On Online</span>
                    </div>

                    <span id="lastUpdatedText" class="header-last-updated text-muted small mr-1"></span>

                    <button type="button" class="notif-bell-btn mr-1" id="headerNotifBellBtn" onclick="toggleHeaderNotifications()" title="Notifications & System Alerts">
                        <i class="fa-solid fa-bell"></i>
                        <span id="headerNotifBadge" class="notif-bell-badge" style="display:none;">0</span>
                    </button>
                    <div id="headerNotifDropdown" class="header-notif-dropdown hidden">
                        <div class="notif-dropdown-header">
                            <h4><i class="fa-solid fa-bell mr-2"></i> Notifications</h4>
                            <span class="badge badge-primary" id="headerNotifCountBadge">0 New</span>
                        </div>
                        <div class="notif-dropdown-body" id="headerNotifList">
                            <div class="text-center text-muted py-3 small">No unread notifications</div>
                        </div>
                        <div class="notif-dropdown-footer">
                            <a href="#notifications" onclick="switchTab('notifications'); scrollToAdminInbox(); closeHeaderNotifications();">View Notification Center <i class="fa-solid fa-arrow-right ml-1"></i></a>
                        </div>
                    </div>

                    <div class="export-btn-group mr-1" id="headerExportGroup">
                        <button type="button" class="btn btn-sm btn-outline-danger btn-export-action" id="btnExportPdf" onclick="exportCurrentAdminPage('pdf')" title="Export current page as PDF">
                            <i class="fa-solid fa-file-pdf"></i> <span class="export-btn-text">PDF</span>
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-success btn-export-action" id="btnExportExcel" onclick="exportCurrentAdminPage('excel')" title="Export current page as Excel (.xlsx)">
                            <i class="fa-solid fa-file-excel"></i> <span class="export-btn-text">Excel</span>
                        </button>
                    </div>

                    <button class="btn btn-primary btn-sm" id="btnRefreshTab" onclick="refreshCurrentTab()">
                        <i class="fa-solid fa-rotate-right mr-1" id="refreshIcon"></i> <span id="refreshBtnText">Refresh</span>
                    </button>
                </div>
            </header>"""

if re.search(old_header_pattern, html, flags=re.DOTALL):
    html = re.sub(old_header_pattern, new_header, html, count=1, flags=re.DOTALL)
    print("Header replaced successfully.")
else:
    print("Warning: Header pattern not matched.")

# 4. Insert Quick Action Launchpad into #tab-dashboard before Metrics Grid
launchpad_html = """<!-- Quick Action Launchpad -->
                <div class="dashboard-launchpad mb-4">
                    <div class="launchpad-header">
                        <span class="launchpad-title"><i class="fa-solid fa-bolt text-warning mr-1"></i> Quick Action Launchpad</span>
                        <span class="text-muted small">Instant shortcuts to frequent administrative tasks</span>
                    </div>
                    <div class="launchpad-grid">
                        <button class="launchpad-btn" onclick="openCreateStudentModal()" title="Enroll a new student">
                            <i class="fa-solid fa-user-plus text-primary"></i>
                            <span>Add Student</span>
                        </button>
                        <button class="launchpad-btn" onclick="openCreateFacultyModal()" title="Add faculty member">
                            <i class="fa-solid fa-chalkboard-user text-info"></i>
                            <span>Add Faculty</span>
                        </button>
                        <button class="launchpad-btn" onclick="openCreateSessionModal()" title="Start/schedule class session">
                            <i class="fa-solid fa-video text-success"></i>
                            <span>Create Session</span>
                        </button>
                        <button class="launchpad-btn" onclick="openCreateClassModal()" title="Add class section">
                            <i class="fa-solid fa-school text-purple"></i>
                            <span>Add Class</span>
                        </button>
                        <button class="launchpad-btn" onclick="switchTab('notifications')" title="Push alert notifications">
                            <i class="fa-solid fa-bullhorn text-warning"></i>
                            <span>Alerts</span>
                        </button>
                        <button class="launchpad-btn" onclick="switchTab('app-updates')" title="Publish APK distribution">
                            <i class="fa-solid fa-mobile-screen-button text-primary"></i>
                            <span>Publish APK</span>
                        </button>
                    </div>
                </div>

                <!-- Master Metrics Grid (8 Cards) -->"""

html = html.replace('<!-- Master Metrics Grid (8 Cards) -->', launchpad_html, 1)

# 5. Upgrade Attendance Performance Card in #tab-dashboard
old_analytics_panel_pattern = r'<div class="panel-card attendance-analytics-panel">.*?</div>\s*</div>\s*</div>\s*<!-- Recent Audit Activity -->'
new_analytics_panel = """<div class="panel-card attendance-analytics-panel">
                        <div class="card-header justify-between flex-wrap gap-2">
                            <div class="header-group">
                                <h3><i class="fa-solid fa-chart-pie text-primary mr-2"></i> Overall Attendance Metrics</h3>
                                <span class="card-subhead text-muted small">Real-time institutional attendance performance</span>
                            </div>
                            <div class="export-btn-group">
                                <button type="button" class="btn btn-sm btn-outline-danger btn-export-action" onclick="exportAdminPage('dashboard', 'pdf')" title="Export Dashboard PDF">
                                    <i class="fa-solid fa-file-pdf"></i> <span class="export-btn-text">PDF</span>
                                </button>
                                <button type="button" class="btn btn-sm btn-outline-success btn-export-action" onclick="exportAdminPage('dashboard', 'excel')" title="Export Dashboard Excel">
                                    <i class="fa-solid fa-file-excel"></i> <span class="export-btn-text">Excel</span>
                                </button>
                            </div>
                        </div>
                        <div class="card-body">
                            <div class="analytics-metrics-flex">
                                <div class="attendance-gauge-container">
                                    <div class="attendance-gauge-circle">
                                        <div class="gauge-value" id="dashboardAttendancePct">--%</div>
                                        <div class="gauge-label">Institutional Rate</div>
                                    </div>
                                    <div class="gauge-bar-track">
                                        <div class="gauge-bar-fill" id="dashboardAttendanceBar" style="width: 0%;"></div>
                                    </div>
                                </div>
                                <div class="attendance-breakdown-grid">
                                    <div class="breakdown-stat-item border-left-primary">
                                        <span class="breakdown-num text-primary" id="statTotalAttendanceRecords">--</span>
                                        <span class="breakdown-label">Total Attendance Records</span>
                                    </div>
                                    <div class="breakdown-stat-item border-left-success">
                                        <span class="breakdown-num text-success" id="statPresentCount">--</span>
                                        <span class="breakdown-label">Present Marks</span>
                                    </div>
                                    <div class="breakdown-stat-item border-left-danger">
                                        <span class="breakdown-num text-danger" id="statAbsentCount">--</span>
                                        <span class="breakdown-label">Absent Marks</span>
                                    </div>
                                    <div class="breakdown-stat-item border-left-warning">
                                        <span class="breakdown-num text-warning" id="statOdCount">--</span>
                                        <span class="breakdown-label">On Duty (OD) Marks</span>
                                    </div>
                                </div>
                            </div>
                            <div class="analytics-overview-actions mt-3">
                                <a href="#attendance" class="btn btn-sm btn-outline-primary" onclick="switchTab('attendance')">
                                    <i class="fa-solid fa-list-check mr-1"></i> Attendance Records
                                </a>
                                <a href="#sessions" class="btn btn-sm btn-outline-secondary" onclick="switchTab('sessions')">
                                    <i class="fa-solid fa-calendar-days mr-1"></i> Class Sessions
                                </a>
                                <a href="#settings" class="btn btn-sm btn-outline-info" onclick="switchTab('settings')">
                                    <i class="fa-solid fa-sliders mr-1"></i> Policy Settings
                                </a>
                            </div>
                        </div>
                    </div>

                    <!-- Recent Audit Activity -->"""

if re.search(old_analytics_panel_pattern, html, flags=re.DOTALL):
    html = re.sub(old_analytics_panel_pattern, new_analytics_panel, html, count=1, flags=re.DOTALL)
    print("Analytics panel replaced successfully.")
else:
    print("Warning: Analytics panel pattern not matched.")

with open('app/templates/admin_panel.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("admin_panel.html updated successfully.")
