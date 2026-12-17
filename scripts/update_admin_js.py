with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    js = f.read()

# Backup existing js
with open('app/static/js/admin_app.js.bak', 'w', encoding='utf-8') as f:
    f.write(js)

# 1. Add toggleSidebarCollapse and initGlobalAdminSearch at the top
top_additions = """
// Sidebar Collapse Management & Persistence
function toggleSidebarCollapse() {
    const wrapper = document.querySelector('.admin-wrapper');
    if (!wrapper) return;
    const isCollapsed = wrapper.classList.toggle('sidebar-collapsed');
    try {
        localStorage.setItem('admin_sidebar_collapsed', isCollapsed ? 'true' : 'false');
    } catch (e) {}
}

function initSidebarCollapseState() {
    try {
        if (localStorage.getItem('admin_sidebar_collapsed') === 'true') {
            const wrapper = document.querySelector('.admin-wrapper');
            if (wrapper) wrapper.classList.add('sidebar-collapsed');
        }
    } catch (e) {}
}

// Debounce Utility
function debounce(func, wait) {
    let timeout;
    return function(...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), wait);
    };
}

// Global Quick Search (Ctrl+K)
function initGlobalAdminSearch() {
    const searchInput = document.getElementById('globalAdminSearch');
    const resultsBox = document.getElementById('globalSearchResults');
    if (!searchInput || !resultsBox) return;

    const navTabs = [
        { id: 'dashboard', title: 'Dashboard & Overview', category: 'Core', icon: 'fa-chart-pie' },
        { id: 'students', title: 'Students Management', category: 'People & Roles', icon: 'fa-user-graduate' },
        { id: 'faculty', title: 'Faculty Management', category: 'People & Roles', icon: 'fa-chalkboard-user' },
        { id: 'principal-management', title: 'Principal Accounts', category: 'People & Roles', icon: 'fa-graduation-cap' },
        { id: 'hod-management', title: 'HOD Accounts', category: 'People & Roles', icon: 'fa-user-tie' },
        { id: 'users', title: 'User Accounts & Roles', category: 'People & Roles', icon: 'fa-users-gear' },
        { id: 'biometrics', title: 'Biometric Face Profiles', category: 'People & Roles', icon: 'fa-fingerprint' },
        { id: 'academic', title: 'Classes & Subjects', category: 'Academics & Schedule', icon: 'fa-school' },
        { id: 'timetable', title: 'Periods & Timetable', category: 'Academics & Schedule', icon: 'fa-calendar-days' },
        { id: 'assignments', title: 'Faculty Assignments', category: 'Academics & Schedule', icon: 'fa-link' },
        { id: 'advisors', title: 'Class Advisors', category: 'Academics & Schedule', icon: 'fa-user-check' },
        { id: 'attendance', title: 'Attendance Records', category: 'Attendance & Ops', icon: 'fa-clipboard-user' },
        { id: 'sessions', title: 'Class Sessions', category: 'Attendance & Ops', icon: 'fa-video' },
        { id: 'faculty-accountability', title: 'Faculty Accountability', category: 'Attendance & Ops', icon: 'fa-clipboard-check' },
        { id: 'bulk-import', title: 'Bulk Data Import', category: 'Attendance & Ops', icon: 'fa-file-import' },
        { id: 'notifications', title: 'Notifications Center', category: 'System & Security', icon: 'fa-bell' },
        { id: 'support-tickets', title: 'Support & Helpdesk', category: 'System & Security', icon: 'fa-headset' },
        { id: 'password-control', title: 'Password & Support Mode', category: 'System & Security', icon: 'fa-key' },
        { id: 'settings', title: 'Policy & Settings', category: 'System & Security', icon: 'fa-sliders' },
        { id: 'audit', title: 'Security Audit Trail', category: 'System & Security', icon: 'fa-shield-halved' },
        { id: 'app-updates', title: 'Mobile APK Updates', category: 'System & Security', icon: 'fa-mobile-screen-button' }
    ];

    document.addEventListener('keydown', (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
            e.preventDefault();
            searchInput.focus();
            searchInput.select();
        } else if (e.key === 'Escape' && !resultsBox.classList.contains('hidden')) {
            resultsBox.classList.add('hidden');
        }
    });

    searchInput.addEventListener('input', () => {
        const query = searchInput.value.trim().toLowerCase();
        if (!query) {
            resultsBox.classList.add('hidden');
            resultsBox.innerHTML = '';
            return;
        }

        const matches = navTabs.filter(t =>
            t.title.toLowerCase().includes(query) ||
            t.category.toLowerCase().includes(query) ||
            t.id.toLowerCase().includes(query)
        );

        if (matches.length === 0) {
            resultsBox.innerHTML = '<div class="p-3 text-muted text-center small">No matching features found</div>';
        } else {
            resultsBox.innerHTML = matches.map(m => `
                <div class="global-search-item" onclick="switchTab('${m.id}'); document.getElementById('globalSearchResults').classList.add('hidden'); document.getElementById('globalAdminSearch').value = '';">
                    <i class="fa-solid ${m.icon}"></i>
                    <span class="search-item-title">${m.title}</span>
                    <span class="search-item-cat">${m.category}</span>
                </div>
            `).join('');
        }
        resultsBox.classList.remove('hidden');
    });

    document.addEventListener('click', (e) => {
        if (!searchInput.contains(e.target) && !resultsBox.contains(e.target)) {
            resultsBox.classList.add('hidden');
        }
    });
}
"""

js = top_additions + "\n" + js

# 2. Update switchTab to set breadcrumbs and page title
import re
# Find document.getElementById('pageTitle').innerText = titleMap[tabName] || 'Admin Panel';
old_title_stmt = "document.getElementById('pageTitle').innerText = titleMap[tabName] || 'Admin Panel';"
new_title_stmt = """const categoryMap = {
        'dashboard': 'Core',
        'students': 'People & Roles',
        'faculty': 'People & Roles',
        'principal-management': 'People & Roles',
        'hod-management': 'People & Roles',
        'users': 'People & Roles',
        'biometrics': 'People & Roles',
        'academic': 'Academics & Schedule',
        'timetable': 'Academics & Schedule',
        'assignments': 'Academics & Schedule',
        'advisors': 'Academics & Schedule',
        'attendance': 'Attendance & Ops',
        'sessions': 'Attendance & Ops',
        'faculty-accountability': 'Attendance & Ops',
        'bulk-import': 'Attendance & Ops',
        'notifications': 'System & Security',
        'support-tickets': 'System & Security',
        'password-control': 'System & Security',
        'settings': 'System & Security',
        'audit': 'System & Security',
        'app-updates': 'System & Security'
    };

    const titleText = titleMap[tabName] || 'Admin Panel';
    const pageTitleEl = document.getElementById('pageTitle');
    if (pageTitleEl) pageTitleEl.innerText = titleText;

    const catEl = document.getElementById('breadcrumbCategory');
    const curEl = document.getElementById('breadcrumbCurrent');
    if (catEl) catEl.innerText = categoryMap[tabName] || 'Core';
    if (curEl) curEl.innerText = (titleText.split('&')[0] || tabName).trim();
    document.title = `Go-On — ${titleText}`;"""

if old_title_stmt in js:
    js = js.replace(old_title_stmt, new_title_stmt, 1)
    print("switchTab breadcrumb and title updated.")
else:
    print("Warning: old_title_stmt not found in js.")

# Also add 'advisors' to titleMap if missing
if "'advisors':" not in js:
    js = js.replace("'assignments': 'Faculty Subject Assignments',", "'assignments': 'Faculty Subject Assignments',\n        'advisors': 'Class Advisor Assignments & Oversight',", 1)
    print("advisors added to titleMap.")

# 3. Update loadDashboard to populate attendance_stats
dashboard_stat_hook = "renderRecentAuditLog(stats.recent_audit);"
dashboard_stat_addition = """renderRecentAuditLog(stats.recent_audit);

        // Populate Institutional Attendance Performance Card
        if (stats.attendance_stats) {
            const pct = stats.attendance_stats.overall_percentage !== undefined ? stats.attendance_stats.overall_percentage : 0;
            const pctEl = document.getElementById('dashboardAttendancePct');
            const barEl = document.getElementById('dashboardAttendanceBar');
            if (pctEl) pctEl.innerText = pct + '%';
            if (barEl) barEl.style.width = Math.min(100, Math.max(0, pct)) + '%';

            updateStat('statTotalAttendanceRecords', stats.attendance_stats.total_records || 0);
            updateStat('statPresentCount', stats.attendance_stats.present_count || 0);
            updateStat('statAbsentCount', stats.attendance_stats.absent_count || 0);
            updateStat('statOdCount', stats.attendance_stats.od_count || 0);
        }

        // Calculate and display biometric enrollment percentage
        if (stats.total_students && stats.total_students > 0 && stats.biometric_enrolled !== undefined) {
            const bioPct = Math.round((stats.biometric_enrolled / stats.total_students) * 100);
            const bioHint = document.querySelector('#cardBiometricEnrolled .card-hint');
            if (bioHint) {
                bioHint.innerHTML = `${bioPct}% enrolled (&ge;3 face templates)`;
            }
        }"""

if dashboard_stat_hook in js:
    js = js.replace(dashboard_stat_hook, dashboard_stat_addition, 1)
    print("loadDashboard attendance_stats hooks inserted.")
else:
    print("Warning: dashboard_stat_hook not found.")

# 4. Debounce student and faculty search
js = js.replace("studentSearch) studentSearch.addEventListener('input', renderStudentsTable);", "studentSearch) studentSearch.addEventListener('input', debounce(renderStudentsTable, 250));")
js = js.replace("facultySearch) facultySearch.addEventListener('input', renderFacultyTable);", "facultySearch) facultySearch.addEventListener('input', debounce(renderFacultyTable, 250));")

# 5. Call initSidebarCollapseState() and initGlobalAdminSearch() on DOMContentLoaded
init_hook = "document.addEventListener('DOMContentLoaded', () => {"
if init_hook in js:
    js = js.replace(init_hook, init_hook + "\n    initSidebarCollapseState();\n    initGlobalAdminSearch();", 1)
    print("init functions hooked to DOMContentLoaded.")
else:
    # Try alternate DOMContentLoaded hook
    m = re.search(r'document\.addEventListener\([\'"]DOMContentLoaded[\'"].*?\{', js)
    if m:
        start = m.end()
        js = js[:start] + "\n    initSidebarCollapseState();\n    initGlobalAdminSearch();" + js[start:]
        print("init functions hooked via regex.")

with open('app/static/js/admin_app.js', 'w', encoding='utf-8') as f:
    f.write(js)

print("admin_app.js updated successfully.")
