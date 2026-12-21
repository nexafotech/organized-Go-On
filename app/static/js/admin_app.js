
// Admin Theme Management & Persistence
function applyAdminTheme(mode) {
    const isLight = mode === 'light';
    document.body.classList.toggle('dark-theme', !isLight);
    document.body.classList.toggle('light-theme', isLight);
    const icon = document.getElementById('adminThemeToggleIcon');
    const label = document.getElementById('adminThemeToggleLabel');
    if (icon) icon.className = isLight ? 'fa-solid fa-moon' : 'fa-solid fa-sun';
    if (label) label.textContent = isLight ? 'Dark' : 'Light';
}

function toggleAdminTheme() {
    const currentlyLight = document.body.classList.contains('light-theme');
    const nextMode = currentlyLight ? 'dark' : 'light';
    applyAdminTheme(nextMode);
    try {
        localStorage.setItem('goon_admin_theme', nextMode);
    } catch (e) {}
}

function initAdminTheme() {
    let saved = 'dark';
    try {
        saved = localStorage.getItem('goon_admin_theme') || 'dark';
    } catch (e) {}
    applyAdminTheme(saved);
}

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



// Mobile Sidebar Responsive Toggle

function toggleMobileSidebar(open) {

    const sidebar = document.getElementById('adminSidebar');

    const backdrop = document.getElementById('sidebarBackdrop');

    if (!sidebar) return;

    if (open === undefined) {

        open = !sidebar.classList.contains('sidebar-open');

    }

    if (open) {

        sidebar.classList.add('sidebar-open');

        if (backdrop) backdrop.classList.add('active');

    } else {

        sidebar.classList.remove('sidebar-open');

        if (backdrop) backdrop.classList.remove('active');

    }

}



function formatTime12(timeStr) {

    if (!timeStr) return '';

    const trimmed = String(timeStr).trim();

    if (/am|pm/i.test(trimmed)) return trimmed;



    const parts = trimmed.split(':');

    if (parts.length >= 2) {

        let hour = parseInt(parts[0], 10);

        const minute = parts[1].padStart(2, '0');

        if (isNaN(hour)) return trimmed;

        const ampm = hour >= 12 ? 'PM' : 'AM';

        hour = hour % 12;

        if (hour === 0) hour = 12;

        const hourStr = String(hour).padStart(2, '0');

        return `${hourStr}:${minute} ${ampm}`;

    }

    return trimmed;

}



function formatPeriodRange(startTime, endTime) {

    if (!startTime && !endTime) return '—';

    const s = formatTime12(startTime);

    const e = formatTime12(endTime);

    if (s && e) return `${s} – ${e}`;

    return s || e || '—';

}



function getIstTodayString() {

    return new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' });

}




// Centralized Super Admin Real-Time Synchronization Manager
class AdminSyncManager {
    constructor() {
        this.lastVersion = 0;
        this.bootId = null;
        this.eventSource = null;
        this.pollInterval = null;
        this._boundVisibilityHandler = null;
        this.tabEntityMap = {
            'dashboard': ['students', 'faculty', 'attendance', 'substitutions', 'support_tickets', 'biometrics', 'holidays', 'announcements', 'app_updates', 'classes', 'departments'],
            'students': ['students', 'biometrics'],
            'faculty': ['faculty', 'departments'],
            'biometrics': ['biometrics', 'students'],
            'faculty-accountability': ['attendance', 'substitutions', 'faculty', 'holidays'],
            'attendance': ['attendance', 'holidays'],
            'sessions': ['attendance', 'timetable', 'holidays'],
            'timetable': ['timetable', 'faculty', 'periods', 'classes'],
            'assignments': ['faculty', 'academic', 'subjects', 'classes'],
            'advisors': ['class_advisors', 'faculty', 'classes'],
            'academic': ['classes', 'academic', 'subjects', 'periods'],
            'users': ['students', 'faculty', 'principal', 'hod'],
            'password-control': ['students', 'faculty', 'principal', 'hod'],
            'settings': ['policies', 'attendance_policy'],
            'notifications': ['notifications', 'announcements', 'holidays'],
            'app-updates': ['app_updates'],
            'audit': ['students', 'faculty', 'attendance', 'biometrics', 'timetable', 'substitutions', 'support_tickets', 'holidays', 'app_updates', 'policies'],
            'support-tickets': ['support_tickets'],
            'principal-management': ['principal'],
            'hod-management': ['hod', 'departments']
        };
    }

    start() {
        this.connectSSE();
        if (!this.pollInterval) {
            this.pollInterval = setInterval(() => {
                if (typeof document !== 'undefined' && document.hidden) return;
                this.pollSync();
            }, 3000);
        }
        if (typeof document !== 'undefined' && !this._boundVisibilityHandler) {
            this._boundVisibilityHandler = () => {
                if (!document.hidden) {
                    this.pollSync();
                }
            };
            document.addEventListener('visibilitychange', this._boundVisibilityHandler);
        }
    }

    connectSSE() {
        if (typeof EventSource === 'undefined') return;
        try {
            if (this.eventSource) {
                this.eventSource.close();
            }
            this.eventSource = new EventSource(`/api/v1/sync/stream?last_version=${this.lastVersion}`);

            this.eventSource.addEventListener('init', (e) => {
                try {
                    const data = JSON.parse(e.data);
                    if (data) {
                        if (data.boot_id && this.bootId && data.boot_id !== this.bootId) {
                            this.lastVersion = data.global_version || 0;
                            if (typeof refreshCurrentTab === 'function') refreshCurrentTab();
                        } else if (data.global_version) {
                            this.lastVersion = Math.max(this.lastVersion, data.global_version);
                        }
                        if (data.boot_id) this.bootId = data.boot_id;
                    }
                } catch (err) {}
            });

            this.eventSource.addEventListener('sync', (e) => {
                try {
                    const evt = JSON.parse(e.data);
                    this.handleSyncEvent(evt);
                } catch (err) {}
            });

            this.eventSource.onerror = () => {
                if (this.eventSource) {
                    this.eventSource.close();
                    this.eventSource = null;
                }
                setTimeout(() => this.connectSSE(), 6000);
            };
        } catch (e) {
            console.warn('[SyncManager] SSE init error:', e);
        }
    }

    async pollSync() {
        try {
            const resp = await fetch(`/api/v1/sync/status?last_version=${this.lastVersion}`);
            if (!resp.ok) return;
            const data = await resp.json();

            const remoteBootId = data.boot_id || null;
            const remoteVer = typeof data.global_version === 'number' ? data.global_version : 0;
            const bootChanged = Boolean(remoteBootId && this.bootId && remoteBootId !== this.bootId);
            const versionRegressed = remoteVer > 0 && remoteVer < this.lastVersion;

            if (remoteBootId) this.bootId = remoteBootId;

            if (bootChanged || versionRegressed) {
                this.lastVersion = remoteVer;
                if (typeof refreshCurrentTab === 'function') {
                    refreshCurrentTab();
                }
                if (typeof loadSupportTicketBadge === 'function') {
                    loadSupportTicketBadge();
                }
                return;
            }

            if (data.events && data.events.length > 0) {
                for (const evt of data.events) {
                    this.handleSyncEvent(evt);
                }
            }
            if (remoteVer) {
                this.lastVersion = Math.max(this.lastVersion, remoteVer);
            }
        } catch (e) {}
    }

    handleSyncEvent(evt) {
        if (!evt || !evt.id) return;
        if (evt.id <= this.lastVersion) return;
        this.lastVersion = evt.id;

        const entity = (evt.entity || '').toLowerCase();
        const activeTabEl = document.querySelector('.tab-content.active');
        const activeTab = activeTabEl ? activeTabEl.id.replace('tab-', '') : null;

        const affectedEntities = this.tabEntityMap[activeTab] || [];
        if (activeTab && (affectedEntities.includes(entity) || entity === 'all')) {
            console.log(`[AdminSyncManager] Live sync update on tab '${activeTab}' from '${entity}' mutation`);
            if (typeof refreshTabContent === 'function') {
                refreshTabContent(activeTab);
            }
        }
        if (entity === 'support_tickets') {
            if (typeof showSupportMessagePopup === 'function') {
                showSupportMessagePopup(evt);
            }
            if (typeof loadSupportTicketBadge === 'function') {
                loadSupportTicketBadge();
            }
            if (typeof reloadOpenTicketModalIfMatches === 'function') {
                reloadOpenTicketModalIfMatches(evt.ticket_id || evt.entity_id);
            }
        }
        if (entity === 'notifications') {
            if (typeof loadSupportTicketBadge === 'function') {
                loadSupportTicketBadge();
            }
        }
    }
}

const adminSyncManager = new AdminSyncManager();

// Production Admin Panel JS App

document.addEventListener('DOMContentLoaded', () => {
    initAdminTheme();
    initSidebarCollapseState();
    initGlobalAdminSearch();

    initNavigation();

    initLogout();

    initAdminAuthModal();

    checkAdminAuth().then((isAuthed) => {
        if (isAuthed) {
            adminSyncManager.start();
        }
    });



    // Event delegation for search inputs

    const studentSearch = document.getElementById('studentSearch');

    if (studentSearch) studentSearch.addEventListener('input', debounce(renderStudentsTable, 250));



    const studentFilter = document.getElementById('studentClassFilter');

    if (studentFilter) studentFilter.addEventListener('change', renderStudentsTable);



    const studentStatusFilter = document.getElementById('studentStatusFilter');

    if (studentStatusFilter) studentStatusFilter.addEventListener('change', renderStudentsTable);



    const facultySearch = document.getElementById('facultySearch');

    if (facultySearch) facultySearch.addEventListener('input', debounce(renderFacultyTable, 250));



    const facultyDeptFilter = document.getElementById('facultyDeptFilter');

    if (facultyDeptFilter) facultyDeptFilter.addEventListener('change', renderFacultyTable);



    const facultyStatusFilter = document.getElementById('facultyStatusFilter');

    if (facultyStatusFilter) facultyStatusFilter.addEventListener('change', renderFacultyTable);



    // Attendance filters

    const attSearch = document.getElementById('attendanceSearch');

    if (attSearch) attSearch.addEventListener('input', renderAttendanceTable);

    const attClassFilter = document.getElementById('attendanceClassFilter');

    if (attClassFilter) attClassFilter.addEventListener('change', loadAttendanceTab);

    const attSubFilter = document.getElementById('attendanceSubjectFilter');

    if (attSubFilter) attSubFilter.addEventListener('change', loadAttendanceTab);

    const attStatusFilter = document.getElementById('attendanceStatusFilter');

    if (attStatusFilter) attStatusFilter.addEventListener('change', loadAttendanceTab);

    const attDateFilter = document.getElementById('attendanceDateFilter');

    if (attDateFilter) attDateFilter.addEventListener('change', loadAttendanceTab);



    // Session filters

    const sessDateFilter = document.getElementById('sessionDateFilter');

    if (sessDateFilter) sessDateFilter.addEventListener('change', loadSessionsTab);

    const sessClassFilter = document.getElementById('sessionClassFilter');

    if (sessClassFilter) sessClassFilter.addEventListener('change', loadSessionsTab);

    const sessStatusFilter = document.getElementById('sessionStatusFilter');

    if (sessStatusFilter) sessStatusFilter.addEventListener('change', loadSessionsTab);



    // Biometrics filters

    const bioSearch = document.getElementById('bioSearch');

    if (bioSearch) bioSearch.addEventListener('input', renderBiometricsTable);

    const bioStatusFilter = document.getElementById('bioStatusFilter');

    if (bioStatusFilter) bioStatusFilter.addEventListener('change', loadBiometricsTab);

    const bioClassFilter = document.getElementById('bioClassFilter');

    if (bioClassFilter) bioClassFilter.addEventListener('change', loadBiometricsTab);



    // User accounts filters

    const userSearch = document.getElementById('userSearch');

    if (userSearch) userSearch.addEventListener('input', renderUsersTable);

    const userRoleFilter = document.getElementById('userRoleFilter');

    if (userRoleFilter) userRoleFilter.addEventListener('change', loadUsersTab);

    const userStatusFilter = document.getElementById('userStatusFilter');

    if (userStatusFilter) userStatusFilter.addEventListener('change', loadUsersTab);



    const timetableClassSelect = document.getElementById('timetableClassSelect');

    if (timetableClassSelect) timetableClassSelect.addEventListener('change', renderTimetableGrid);



    const policyForm = document.getElementById('policyForm');

    if (policyForm) policyForm.addEventListener('submit', handleSavePolicy);



    const systemForm = document.getElementById('systemSettingsForm');

    if (systemForm) systemForm.addEventListener('submit', handleSaveSystemSettings);



    const notifSettingsForm = document.getElementById('notificationSettingsForm');

    if (notifSettingsForm) notifSettingsForm.addEventListener('submit', handleSaveNotificationSettings);



    const customNotifForm = document.getElementById('customNotificationForm');

    if (customNotifForm) customNotifForm.addEventListener('submit', handleSendCustomNotification);



    // Restore active support session if present, validating strictly with the server
    const savedSupport = sessionStorage.getItem('activeSupportSession');
    if (savedSupport) {
        try {
            const sess = JSON.parse(savedSupport);
            const exp = parseIsoDateUtc(sess.expires_at);
            if (exp > Date.now() && sess.session_id) {
                apiFetch(`/api/v1/admin/support/${encodeURIComponent(sess.session_id)}`)
                    .then(serverSess => {
                        if (serverSess && serverSess.is_active && serverSess.seconds_remaining > 0) {
                            startSupportClientSession(serverSess);
                        } else {
                            exitSupportMode(true);
                        }
                    })
                    .catch(() => {
                        exitSupportMode(true);
                    });
            } else {
                sessionStorage.removeItem('activeSupportSession');
            }
        } catch (e) {
            sessionStorage.removeItem('activeSupportSession');
        }
    }

});



// Admin In-Place Auth Management

function showAdminLoginModal(msg = '') {

    const modal = document.getElementById('adminLoginModal');

    if (modal) {
        const wrapper = document.querySelector('.admin-wrapper');
        if (wrapper) wrapper.inert = true;
        modal.classList.remove('hidden');
        if (!modal.contains(document.activeElement)) {
            document.getElementById('adminUsername')?.focus({ preventScroll: true });
        }
    }

    const alertBox = document.getElementById('adminLoginAlert');

    if (alertBox) {

        if (msg) {

            alertBox.textContent = msg;

            alertBox.classList.remove('hidden');

        } else {

            alertBox.classList.add('hidden');

        }

    }

}



function hideAdminLoginModal() {

    const modal = document.getElementById('adminLoginModal');
    const wrapper = document.querySelector('.admin-wrapper');
    if (wrapper) wrapper.inert = false;
    if (modal) modal.classList.add('hidden');

}



// Pre-fill credentials removed for production security hardening



function initAdminAuthModal() {

    const form = document.getElementById('adminLoginForm');

    if (!form) return;

    form.addEventListener('submit', async (e) => {

        e.preventDefault();

        const username = document.getElementById('adminUsername').value.trim();

        const password = document.getElementById('adminPassword').value;

        const btn = document.getElementById('adminLoginSubmitBtn');

        const alertBox = document.getElementById('adminLoginAlert');



        btn.disabled = true;

        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-2"></i> Signing In...';

        alertBox.classList.add('hidden');



        try {

            const res = await fetch('/api/v1/auth/login', {

                method: 'POST',

                headers: {

                    'Content-Type': 'application/json',

                    'Accept': 'application/json'

                },

                body: JSON.stringify({

                    username_or_email: username,

                    password: password

                })

            });



            const data = await res.json();

            if (!res.ok) {

                throw new Error(data.detail || 'Login failed');

            }



            // SEC-007: Keep JWT in memory only; rely on server-issued HttpOnly cookie for persistence
            window.__goonAccessToken = data.access_token;
            try {
                localStorage.removeItem('access_token');
                localStorage.removeItem('token');
                sessionStorage.removeItem('token');
                sessionStorage.removeItem('access_token');
            } catch (e) {}

            // Verify user role

            const meRes = await fetch('/api/v1/auth/me', {

                credentials: 'include',
                headers: {

                    'Authorization': `Bearer ${data.access_token}`,

                    'Accept': 'application/json'

                }

            });

            const me = await meRes.json();

            if (!meRes.ok || me.role !== 'ADMIN') {

                window.__goonAccessToken = '';
                throw new Error('Access denied: Account is not an Administrator.');

            }



            updateSidebarAdminInfo(me);

            hideAdminLoginModal();

            showToast("Welcome to Administrator Console", "success");

            navigateOnAuth();
            adminSyncManager.start();

        } catch (err) {

            alertBox.textContent = err.message || "Invalid administrative credentials";

            alertBox.classList.remove('hidden');

        } finally {

            btn.disabled = false;

            btn.innerHTML = '<i class="fa-solid fa-right-to-bracket mr-2"></i> Sign In as Administrator';

        }

    });

}



function navigateOnAuth() {

    const rawHash = (window.location.hash || '').replace('#', '').trim();

    if (rawHash && document.getElementById(`tab-${rawHash}`)) {

        switchTab(rawHash);

    } else {

        switchTab('dashboard');

    }

}



function updateSidebarAdminInfo(user) {

    if (!user) return;
    window.currentAdminUser = user;

    const nameEl = document.getElementById('adminUserFullName');

    const statusEl = document.getElementById('adminUserStatus');

    if (nameEl) {

        nameEl.innerText = user.full_name || user.username || "Administrator";

    }

    if (statusEl) {

        statusEl.innerHTML = `<i class="fa-solid fa-circle text-success"></i> ${escapeHtml(user.username || 'admin')} (Active)`;

    }

    if (typeof loadSupportTicketBadge === 'function') {
        loadSupportTicketBadge();
    }
}



async function checkAdminAuth() {
    // Always verify session via server-issued HttpOnly cookie (credentials: 'include') or in-memory token
    try {

        const user = await apiFetch('/api/v1/auth/me', { silentAuthCheck: true });

        if (user && user.role === 'ADMIN') {

            updateSidebarAdminInfo(user);

            hideAdminLoginModal();

            navigateOnAuth();

            return true;

        } else {

            showAdminLoginModal("Access restricted to Administrator role.");

            return false;

        }

    } catch (err) {
        showAdminLoginModal("");
        return false;
    }

}



// Cache for loaded datasets

let cachedStudents = [];

let cachedFaculty = [];

let cachedClasses = [];

let cachedSubjects = [];

let cachedPeriods = [];

let cachedAssignments = [];

let cachedTimetable = [];

let cachedAttendance = [];

let cachedSessions = [];

let cachedBiometrics = [];

let cachedUsers = [];



// Helper for reading cookies
function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return decodeURIComponent(parts.pop().split(';').shift().trim());
    return null;
}

// SEC-007: Prefer in-memory token + server-issued HttpOnly cookie (never persist JWT in localStorage)
function getAuthToken() {
    return window.__goonAccessToken || '';
}

// Helper API Fetcher reusing HttpOnly session cookie (credentials: 'include')
async function apiFetch(url, options = {}) {
    const defaultHeaders = {
        'Accept': 'application/json',
        'Content-Type': 'application/json'
    };

    if (options.body instanceof FormData) {
        delete defaultHeaders['Content-Type'];
    }

    // Include in-memory bearer token if present (HttpOnly cookie is always sent via credentials: 'include')
    const token = getAuthToken();
    if (token) {
        defaultHeaders['Authorization'] = `Bearer ${token}`;
    }

    // Include active support session header if in support mode
    if (typeof activeSupportSession !== 'undefined' && activeSupportSession && activeSupportSession.session_id) {
        defaultHeaders['X-Support-Session-Id'] = activeSupportSession.session_id;
    }



    const config = {

        ...options,

        headers: {

            ...defaultHeaders,

            ...options.headers

        },

        credentials: 'include'

    };



    const timeoutMs = options.timeoutMs || 30000;

    const controller = new AbortController();

    const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

    if (!config.signal) {

        config.signal = controller.signal;

    }



    try {

        const response = await fetch(url, config);

        clearTimeout(timeoutId);

        if (response.status === 401 || response.status === 403) {

            const data = await response.json().catch(() => ({}));

            showAdminLoginModal(data.detail || "Administrative session expired. Please sign in.");

            throw new Error(data.detail || "Unauthorized");

        }

        if (!response.ok) {
            const errData = await response.json().catch(() => ({ detail: response.statusText }));
            const errMsg = typeof errData.detail === 'string' ? errData.detail : (typeof errData.detail === 'object' ? (errData.detail.message || JSON.stringify(errData.detail)) : (errData.message || 'API Error'));
            const customErr = new Error(errMsg);
            customErr.data = (errData && errData.detail && typeof errData.detail === 'object') ? errData.detail : errData;
            customErr.status = response.status;
            throw customErr;
        }

        return await response.json();

    } catch (err) {

        clearTimeout(timeoutId);

        if (err.name === 'AbortError') {

            throw new Error(`Request timed out after ${Math.round(timeoutMs / 1000)}s`);

        }

        if (!options || !options.silentAuthCheck) {
            console.error("API Fetch Error:", err);
        }

        throw err;

    }

}



// Navigation & Tab Controller

function initNavigation() {

    const menuItems = document.querySelectorAll('.sidebar-menu .menu-item');

    menuItems.forEach(item => {

        item.addEventListener('click', (e) => {

            e.preventDefault();

            const tabName = item.getAttribute('data-tab');

            if (tabName) {

                switchTab(tabName);

            }

        });

    });



    // Support browser back/forward and direct hash navigation

    window.addEventListener('hashchange', () => {

        const hash = (window.location.hash || '').replace('#', '').trim();

        if (hash && document.getElementById(`tab-${hash}`)) {

            switchTab(hash);

        }

    });

}



function switchTab(tabName) {

    if (!tabName) return;

    document.querySelectorAll('.sidebar-menu .menu-item').forEach(el => el.classList.remove('active'));

    document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));



    const menuItem = document.querySelector(`.menu-item[data-tab="${tabName}"]`);

    const tabContent = document.getElementById(`tab-${tabName}`);



    if (menuItem) menuItem.classList.add('active');

    if (tabContent) tabContent.classList.add('active');



    if (window.location.hash !== `#${tabName}`) {

        history.replaceState(null, '', `#${tabName}`);

    }



    // Title update

    const titleMap = {

        'dashboard': 'System Overview & Real-time Metrics',

        'students': 'Student Management & Account Security',

        'faculty': 'Faculty Management & Identity Control',

        'attendance': 'Attendance Records & Live Corrections',

        'sessions': 'Class Sessions & Timetable Linkage',

        'biometrics': 'Biometric Face Profiles & Recognition Control',

        'academic': 'Classes, Departments & Subjects',

        'timetable': 'Configurable Periods & Timetable Matrix',

        'assignments': 'Faculty Subject Assignments',

        'advisors': 'Class Advisors & Faculty Advisor Assignment',

        'users': 'Central User Accounts & Access Control',

        'settings': 'Attendance Policy & System Engine Configuration',

        'bulk-import': 'College Data Bulk Seed & Import Center',

        'password-control': 'Password Change Policy & Admin Support Mode',

        'notifications': 'Push Notifications & Class Reminders Center',

        'audit': 'Security & Action Audit Trail',

        'app-updates': 'Mobile APK Update Management & In-App Distribution',

        'faculty-accountability': 'Attendance Tracking & Faculty Accountability',

        'principal-management': 'Principal Accounts & Institutional Provisioning',

        'hod-management': 'Head of Department (HOD) Accounts & Department Scoping',

        'support-tickets': 'HOD Support Tickets & Helpdesk Inbox'

    };

    const categoryMap = {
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
    document.title = `Go-On — ${titleText}`;



    // Trigger tab loader

    refreshTabContent(tabName);

    toggleMobileSidebar(false);

}



function refreshCurrentTab() {

    const activeTab = document.querySelector('.tab-content.active');

    if (activeTab) {

        const tabName = activeTab.id.replace('tab-', '');

        refreshTabContent(tabName);

    }

}



function refreshTabContent(tabName) {

    switch (tabName) {

        case 'dashboard': loadDashboard(); break;

        case 'students': loadStudentsTab(); break;

        case 'faculty': loadFacultyTab(); break;

        case 'attendance': loadAttendanceTab(); break;

        case 'sessions': loadSessionsTab(); break;

        case 'biometrics': loadBiometricsTab(); break;

        case 'academic': loadAcademicTab(); break;

        case 'timetable': loadTimetableTab(); break;

        case 'assignments': loadAssignmentsTab(); break;

        case 'advisors': loadAdvisorsTab(); break;

        case 'users': loadUsersTab(); break;

        case 'settings': loadSettingsTab(); break;

        case 'password-control': loadPasswordControlTab(); break;

        case 'notifications': loadNotificationsTab(); break;

        case 'audit': loadAuditLogs(); break;

        case 'app-updates': loadAppUpdatesTab(); break;

        case 'faculty-accountability': loadAccountabilityTab(); break;

        case 'principal-management': loadPrincipalManagementTab(); break;

        case 'hod-management': loadHodManagementTab(); break;

        case 'support-tickets': loadSupportTicketsTab(); break;

    }

}



// Logout

function initLogout() {

    const btn = document.getElementById('logoutBtn');

    if (!btn) return;

    btn.addEventListener('click', async () => {

        if (typeof activeSupportSession !== 'undefined' && activeSupportSession) {
            try {
                await apiFetch(`/api/v1/admin/support/${encodeURIComponent(activeSupportSession.session_id)}/end`, { method: 'POST' });
            } catch (e) {}
            activeSupportSession = null;
            sessionStorage.removeItem('activeSupportSession');
            const banner = document.getElementById('supportBanner');
            if (banner) banner.classList.add('hidden');
            if (supportTimerInterval) clearInterval(supportTimerInterval);
        }

        try {

            await apiFetch('/api/v1/auth/logout', { method: 'POST' });

        } catch (e) { }

        window.__goonAccessToken = '';
        try {
            localStorage.removeItem('access_token');
            localStorage.removeItem('token');
            sessionStorage.removeItem('token');
            sessionStorage.removeItem('access_token');
        } catch (e) {}

        document.cookie = "am_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 UTC;";
        window.currentAdminUser = null;
        if (typeof resetAdminNotificationState === 'function') {
            resetAdminNotificationState(true);
        }

        showToast("Logged out successfully", "success");

        showAdminLoginModal("You have been logged out.");

    });

}



// Toast Notifications

function showToast(message, type = 'success') {

    const container = document.getElementById('toastContainer');

    if (!container) return;



    const trimmedMsg = String(message || '').trim();

    if (!trimmedMsg) return;



    // Deduplicate: avoid spawning identical toast if one is already visible

    const existingToasts = container.querySelectorAll('.toast');

    for (const t of existingToasts) {

        const span = t.querySelector('span');

        if (span && span.innerText.trim() === trimmedMsg) {

            return;

        }

    }



    const toast = document.createElement('div');

    toast.className = `toast toast-${type}`;

    const icon = type === 'success' ? 'fa-circle-check text-success' : 'fa-circle-xmark text-danger';

    toast.innerHTML = `<i class="fa-solid ${icon}"></i> <span>${escapeHtml(trimmedMsg)}</span>`;

    container.appendChild(toast);

    setTimeout(() => { toast.remove(); }, 3500);

}



// Generic alert/toast compatibility dispatcher

function showAlert(message, type = 'info') {

    const toastType = (type === 'danger' || type === 'error') ? 'error' : (type === 'warning' ? 'warning' : 'success');

    showToast(message, toastType);

}



// ----------------------------------------------------

// TAB 1: DASHBOARD

// ----------------------------------------------------

let isDashboardLoading = false;



function setDashboardLoadingState(loading) {

    const statIds = [

        'statStudents', 'statFaculty', 'statClasses', 'statSubjects',

        'statTimetable', 'statTodaySessions', 'statTodayAttendance', 'statBiometricEnrolled'

    ];

    statIds.forEach(id => {

        const el = document.getElementById(id);

        if (el) {

            if (loading) {

                el.classList.add('skeleton');

            } else {

                el.classList.remove('skeleton');

            }

        }

    });



    const auditList = document.getElementById('recentAuditList');

    if (auditList && loading) {

        auditList.innerHTML = `

            <li class="audit-loading-placeholder text-muted">

                <i class="fa-solid fa-circle-notch fa-spin mr-2"></i> Loading recent audit trail...

            </li>

        `;

    }

}



function updateStat(id, val, fallback = '0') {

    const el = document.getElementById(id);

    if (!el) return;

    el.classList.remove('skeleton');

    if (val === null || val === undefined) {

        el.innerText = fallback;

    } else {

        el.innerText = val;

    }

}



async function loadDashboard() {

    if (isDashboardLoading) return;

    isDashboardLoading = true;



    const refreshBtn = document.getElementById('btnRefreshTab');

    const refreshIcon = document.getElementById('refreshIcon');

    const lastUpdatedEl = document.getElementById('lastUpdatedText');

    const errorBanner = document.getElementById('dashboardErrorBanner');



    if (refreshIcon) refreshIcon.classList.add('fa-spin');

    if (refreshBtn) refreshBtn.disabled = true;

    if (errorBanner) errorBanner.classList.add('hidden');



    setDashboardLoadingState(true);



    try {

        const stats = await apiFetch('/api/v1/admin/dashboard-stats');



        // Master 8 metric cards

        updateStat('statStudents', stats.total_students);

        updateStat('statFaculty', stats.total_faculty);

        updateStat('statClasses', stats.total_classes);

        updateStat('statSubjects', stats.total_subjects);

        updateStat('statTimetable', stats.total_timetable_entries);

        updateStat('statTodaySessions', stats.today_sessions);

        updateStat('statTodayAttendance', stats.today_attendance);

        updateStat('statBiometricEnrolled', stats.biometric_enrolled);



        // Render Recent Audit List

        renderRecentAuditLog(stats.recent_audit);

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
        }



        // Update last updated timestamp in IST

        if (lastUpdatedEl) {

            const now = new Date();

            const timeStr = now.toLocaleTimeString('en-IN', {

                timeZone: 'Asia/Kolkata',

                hour: '2-digit',

                minute: '2-digit',

                second: '2-digit',

                hour12: true

            });

            lastUpdatedEl.innerHTML = `<i class="fa-regular fa-clock mr-1"></i> Updated at ${timeStr} (IST)`;

        }



    } catch (e) {

        console.error("Dashboard metrics fetch failure:", e);

        if (errorBanner) {

            errorBanner.classList.remove('hidden');

            const detailsEl = document.getElementById('dashboardErrorDetails');

            if (detailsEl) {

                detailsEl.innerText = e.message || "Failed to communicate with the administrative API backend service.";

            }

        }

        renderRecentAuditError(e);

        showToast("Failed to load dashboard metrics: " + (e.message || "Network error"), "danger");

    } finally {

        setDashboardLoadingState(false);

        if (refreshIcon) refreshIcon.classList.remove('fa-spin');

        if (refreshBtn) refreshBtn.disabled = false;

        isDashboardLoading = false;

    }

}



function renderRecentAuditLog(logs) {

    const auditList = document.getElementById('recentAuditList');

    if (!auditList) return;



    if (!logs || logs.length === 0) {

        auditList.innerHTML = `

            <li class="audit-empty-state">

                <i class="fa-solid fa-clipboard-check text-muted"></i>

                <p class="font-weight-medium">No recent audit events recorded</p>

                <p class="small text-muted">Administrative actions across students, faculty, attendance, and biometrics will appear here.</p>

            </li>

        `;

        return;

    }



    try {

        auditList.innerHTML = logs.map(l => {

            const actionBadge = getAuditActionBadge(l.action);

            let formattedTime = '-';

            try {

                formattedTime = l.timestamp ? formatDate(l.timestamp, { includeSeconds: true }) : '-';

            } catch (_) {

                formattedTime = l.timestamp || '-';

            }

            const actor = escapeHtml(l.actor || (l.user_id ? `User #${l.user_id}` : 'System'));

        const targetHtml = l.target ? `<span class="badge audit-target" title="Target Resource"><i class="fa-solid fa-bullseye mr-1"></i>${escapeHtml(l.target)}</span>` : '';

        const detailsHtml = l.details ? `<div class="audit-details">${escapeHtml(l.details)}</div>` : '';



        return `

            <li class="audit-item">

                <div class="audit-item-header">

                    <div class="audit-action-group">

                        ${actionBadge}

                        <span class="audit-actor"><i class="fa-solid fa-user-gear mr-1 text-muted"></i>${actor}</span>

                        ${targetHtml}

                    </div>

                    <div class="audit-time"><i class="fa-regular fa-clock mr-1"></i>${formattedTime}</div>

                </div>

                ${detailsHtml}

            </li>

        `;

    }).join('');

    } catch (renderErr) {

        console.error('Error rendering audit log events:', renderErr);

        renderRecentAuditError(renderErr);

    }

}



function getAuditActionBadge(action) {

    const act = (action || '').toUpperCase();

    let badgeClass = 'badge-primary';

    let icon = 'fa-bolt';



    if (act.includes('CREATE') || act.includes('ENROLL') || act.includes('IMPORT') || act.includes('ADD')) {

        badgeClass = 'badge-success';

        icon = 'fa-circle-plus';

    } else if (act.includes('DELETE') || act.includes('REMOVE') || act.includes('RESET') || act.includes('DISABLE')) {

        badgeClass = 'badge-danger';

        icon = 'fa-trash-can';

    } else if (act.includes('UPDATE') || act.includes('EDIT') || act.includes('CHANGE')) {

        badgeClass = 'badge-info';

        icon = 'fa-pen-to-square';

    } else if (act.includes('EXPORT') || act.includes('REPORT') || act.includes('DOWNLOAD')) {

        badgeClass = 'badge-purple';

        icon = 'fa-file-arrow-down';

    } else if (act.includes('AUTH') || act.includes('LOGIN') || act.includes('PASSWORD') || act.includes('LOCK')) {

        badgeClass = 'badge-warning';

        icon = 'fa-shield-halved';

    }



    return `<span class="badge ${badgeClass} audit-action-badge"><i class="fa-solid ${icon} mr-1"></i>${escapeHtml(action)}</span>`;

}



function renderRecentAuditError(err) {

    const auditList = document.getElementById('recentAuditList');

    if (!auditList) return;

    auditList.innerHTML = `

        <li class="audit-error-state">

            <i class="fa-solid fa-triangle-exclamation text-danger mb-2"></i>

            <p class="text-danger font-weight-medium">Failed to retrieve audit events</p>

            <p class="small text-muted mb-3">${escapeHtml(err.message || 'Server request timed out or was rejected')}</p>

            <button class="btn btn-sm btn-outline-danger" onclick="loadDashboard()">

                <i class="fa-solid fa-rotate-right mr-1"></i> Retry

            </button>

        </li>

    `;

}



// ----------------------------------------------------

// CAPACITY & STATS HELPERS

// ----------------------------------------------------

async function updateCapacityBadges() {

    try {

        const stats = await apiFetch('/api/v1/admin/capacity-stats');

        

        // Students Badge

        const stCountEl = document.getElementById('studentCapCurrent');

        const stMaxEl = document.getElementById('studentCapMax');

        const stRemEl = document.getElementById('studentCapRemaining');

        const stBadge = document.getElementById('studentCapacityBadge');

        const btnAddStudent = document.getElementById('btnAddStudent');



        if (stCountEl && stats.students) {

            stCountEl.innerText = stats.students.current;

            if (stMaxEl) stMaxEl.innerText = stats.students.max;

            stRemEl.innerText = `Remaining: ${stats.students.remaining}`;

            stBadge.classList.remove('cap-warning', 'cap-full');

            if (stats.students.remaining === 0) {

                stBadge.classList.add('cap-full');

                stRemEl.className = 'badge badge-danger';

                if (btnAddStudent) {

                    btnAddStudent.disabled = true;

                    btnAddStudent.title = `Student capacity reached (${stats.students.max}/${stats.students.max})`;

                }

            } else if (stats.students.remaining <= 5) {

                stBadge.classList.add('cap-warning');

                stRemEl.className = 'badge badge-warning';

                if (btnAddStudent) btnAddStudent.disabled = false;

            } else {

                stRemEl.className = 'badge badge-info';

                if (btnAddStudent) btnAddStudent.disabled = false;

            }

        }



        // Faculty Badge

        const facCountEl = document.getElementById('facultyCapCurrent');

        const facMaxEl = document.getElementById('facultyCapMax');

        const facRemEl = document.getElementById('facultyCapRemaining');

        const facBadge = document.getElementById('facultyCapacityBadge');

        const btnAddFaculty = document.getElementById('btnAddFaculty');



        if (facCountEl && stats.faculty) {

            facCountEl.innerText = stats.faculty.current;

            if (facMaxEl) facMaxEl.innerText = stats.faculty.max;

            facRemEl.innerText = `Remaining: ${stats.faculty.remaining}`;

            facBadge.classList.remove('cap-warning', 'cap-full');

            if (stats.faculty.remaining === 0) {

                facBadge.classList.add('cap-full');

                facRemEl.className = 'badge badge-danger';

                if (btnAddFaculty) {

                    btnAddFaculty.disabled = true;

                    btnAddFaculty.title = `Faculty capacity reached (${stats.faculty.max}/${stats.faculty.max})`;

                }

            } else if (stats.faculty.remaining <= 3) {

                facBadge.classList.add('cap-warning');

                facRemEl.className = 'badge badge-warning';

                if (btnAddFaculty) btnAddFaculty.disabled = false;

            } else {

                facRemEl.className = 'badge badge-info';

                if (btnAddFaculty) btnAddFaculty.disabled = false;

            }

        }

    } catch (e) {

        console.warn("Could not refresh capacity badges:", e);

    }

}





// ----------------------------------------------------

// TAB 2: STUDENTS

// ----------------------------------------------------

async function loadStudentsTab() {
    try {
        const classes = await apiFetch('/api/v1/admin/classes');
        cachedClasses = classes;

        // Populate class filter dropdown
        const filterSelect = document.getElementById('studentClassFilter');
        if (filterSelect) {
            filterSelect.innerHTML = '<option value="">All Class Sections</option>' +
                classes.map(c => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join('');
        }

        await renderStudentsTable(true);
        updateCapacityBadges();
    } catch (e) {
        showToast("Failed to load students list", "danger");
    }
}

let studentCurrentPage = 1;
const studentPageSize = 50;
let _studentListAbortController = null;

function changeStudentPage(newPage) {
    studentCurrentPage = newPage;
    renderStudentsTable(false);
}

async function renderStudentsTable(resetPage = true) {
    if (resetPage) studentCurrentPage = 1;
    const searchVal = (document.getElementById('studentSearch')?.value || '').trim();
    const classVal = document.getElementById('studentClassFilter')?.value || '';
    const statusVal = document.getElementById('studentStatusFilter')?.value ?? '';

    const tbody = document.querySelector('#studentsTable tbody');
    const pageInfo = document.getElementById('studentsPageInfo');
    const pageControls = document.getElementById('studentsPageControls');
    if (!tbody) return;

    if (_studentListAbortController) {
        try { _studentListAbortController.abort(); } catch (_) {}
    }
    _studentListAbortController = new AbortController();

    const params = new URLSearchParams();
    params.set('skip', String((studentCurrentPage - 1) * studentPageSize));
    params.set('limit', String(studentPageSize));
    if (searchVal) params.set('search', searchVal);
    if (classVal) params.set('class_id', classVal);
    if (statusVal !== '') params.set('is_active', statusVal);

    const headers = { 'Accept': 'application/json' };
    const token = getAuthToken();
    if (token) headers['Authorization'] = `Bearer ${token}`;
    if (typeof activeSupportSession !== 'undefined' && activeSupportSession && activeSupportSession.session_id) {
        headers['X-Support-Session-Id'] = activeSupportSession.session_id;
    }

    let pageItems = [];
    let totalRecords = 0;
    try {
        const resp = await fetch(`/api/v1/admin/students?${params.toString()}`, {
            method: 'GET',
            headers,
            credentials: 'include',
            signal: _studentListAbortController.signal,
        });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        pageItems = await resp.json();
        const headerTotal = parseInt(resp.headers.get('X-Total-Count') || '', 10);
        totalRecords = Number.isFinite(headerTotal) ? headerTotal : pageItems.length;
    } catch (err) {
        if (err && err.name === 'AbortError') return;
        showToast("Failed to load students list", "danger");
        return;
    }

    const totalPages = Math.ceil(totalRecords / studentPageSize) || 1;
    if (studentCurrentPage > totalPages) {
        studentCurrentPage = totalPages;
        return renderStudentsTable(false);
    }
    if (studentCurrentPage < 1) studentCurrentPage = 1;

    cachedStudents = pageItems;

    if (totalRecords === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted">No matching student records found.</td></tr>';
        if (pageInfo) pageInfo.innerText = 'Showing 0 of 0 students';
        if (pageControls) pageControls.innerHTML = '';
        return;
    }

    const startIdx = (studentCurrentPage - 1) * studentPageSize;



    if (pageInfo) {

        pageInfo.innerText = `Showing ${startIdx + 1}–${Math.min(startIdx + studentPageSize, totalRecords)} of ${totalRecords.toLocaleString()} students (Page ${studentCurrentPage} of ${totalPages})`;

    }

    if (pageControls) {

        pageControls.innerHTML = `

            <button class="btn btn-sm btn-outline-secondary" ${studentCurrentPage <= 1 ? 'disabled' : ''} onclick="changeStudentPage(1)" title="First Page">«</button>

            <button class="btn btn-sm btn-outline-secondary" ${studentCurrentPage <= 1 ? 'disabled' : ''} onclick="changeStudentPage(${studentCurrentPage - 1})" title="Previous Page">‹ Prev</button>

            <span class="btn btn-sm btn-outline-secondary active" style="pointer-events:none; font-weight:600;">${studentCurrentPage} / ${totalPages}</span>

            <button class="btn btn-sm btn-outline-secondary" ${studentCurrentPage >= totalPages ? 'disabled' : ''} onclick="changeStudentPage(${studentCurrentPage + 1})" title="Next Page">Next ›</button>

            <button class="btn btn-sm btn-outline-secondary" ${studentCurrentPage >= totalPages ? 'disabled' : ''} onclick="changeStudentPage(${totalPages})" title="Last Page">»</button>

        `;

    }



    tbody.innerHTML = pageItems.map(s => {

        const classObj = cachedClasses.find(c => c.id === s.class_id);

        const className = classObj ? classObj.name : (s.class_name || '<span class="text-muted">Unassigned</span>');

        const deptSem = [s.department || '', s.semester ? `Sem ${s.semester}` : ''].filter(Boolean).join(' • ') || '<span class="text-muted">—</span>';

        const activeBadge = s.is_active

            ? '<span class="badge badge-success"><i class="fa-solid fa-circle-check"></i> Active</span>'

            : '<span class="badge badge-danger"><i class="fa-solid fa-ban"></i> Disabled</span>';



        const phoneVal = s.phone && s.phone.trim() ? escapeHtml(s.phone.trim()) : '—';

        const phoneCell = phoneVal !== '—'

            ? `<span class="student-phone" style="white-space: nowrap; font-variant-numeric: tabular-nums;">${phoneVal}</span>`

            : '<span class="text-muted">—</span>';



        return `

            <tr>

                <td><strong>${escapeHtml(s.roll_number)}</strong></td>

                <td>${escapeHtml(s.full_name)}</td>

                <td>${escapeHtml(s.email || '—')}</td>

                <td>${phoneCell}</td>

                <td>${className}</td>

                <td><small class="text-muted">${deptSem}</small></td>

                <td>${activeBadge}</td>

                <td>

                    <div class="btn-group gap-1">

                        <button class="btn btn-sm btn-outline-secondary" onclick="openEditStudentModal(${s.id})" title="Edit Student">

                            <i class="fa-solid fa-pen"></i>

                        </button>

                        <button class="btn btn-sm ${s.is_active ? 'btn-outline-danger' : 'btn-outline-success'}" onclick="${s.is_active ? `confirmDisableStudent(${s.id}, '${escapeHtml(s.full_name)}')` : `enableStudent(${s.id})`}" title="${s.is_active ? 'Disable Account' : 'Enable Account'}">

                            <i class="fa-solid ${s.is_active ? 'fa-user-slash' : 'fa-user-check'}"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-warning" onclick="openResetPasswordModal('student', ${s.id}, '${escapeHtml(s.full_name)}', '${escapeHtml(s.roll_number)}')" title="Reset Password">

                            <i class="fa-solid fa-key"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-info" onclick="forceStudentPasswordChange(${s.id}, '${escapeHtml(s.full_name)}')" title="Force Password Update">

                            <i class="fa-solid fa-shield-halved"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-primary" onclick="promptStartSupportMode('student', ${s.id}, '${escapeHtml(s.full_name)}')" title="Admin Support Mode">

                            <i class="fa-solid fa-user-secret"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-danger" onclick="confirmDeleteStudent(${s.id}, '${escapeHtml(s.full_name)}', '${escapeHtml(s.roll_number)}')" title="Delete Student">

                            <i class="fa-solid fa-trash"></i>

                        </button>

                    </div>

                </td>

            </tr>

        `;

    }).join('');

}



function openCreateStudentModal() {

    const classOpts = cachedClasses.map(c => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join('');

    const body = `

        <form id="createStudentForm">

            <div class="grid-2-col gap-3">

                <div class="form-group">

                    <label>Roll / Register Number *</label>

                    <input type="text" id="newRoll" class="form-control" required placeholder="e.g. 23CY001">

                </div>

                <div class="form-group">

                    <label>Full Name *</label>

                    <input type="text" id="newName" class="form-control" required placeholder="Full legal name">

                </div>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>College Email</label>

                    <input type="email" id="newEmail" class="form-control" placeholder="student@college.edu">

                </div>

                <div class="form-group">

                    <label>Mobile Number</label>

                    <input type="tel" id="newPhone" class="form-control" placeholder="e.g. +91 98765 43210">

                </div>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>Class Section</label>

                    <select id="newClassId" class="form-control">

                        <option value="">Select Class Section</option>

                        ${classOpts}

                    </select>

                </div>

                <div class="form-group">

                    <label>Department</label>

                    <input type="text" id="newDept" class="form-control" placeholder="e.g. Cyber Security">

                </div>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>Semester</label>

                    <input type="text" id="newSem" class="form-control" placeholder="e.g. 3">

                </div>

                <div></div>

            </div>



            <div class="form-group mt-3">

                <label>Password Options</label>

                <div class="flex flex-col gap-2 mt-1">

                    <label class="d-flex align-center gap-2 font-normal">

                        <input type="checkbox" id="newGenerateTemp" checked onchange="toggleCustomPasswordInput(this, 'newCustomPwBox')">

                        <span>Generate Cryptographically Secure Temporary Password <em>(Recommended)</em></span>

                    </label>

                    <div id="newCustomPwBox" style="display: none;" class="mt-1">

                        <input type="password" id="newPassword" class="form-control" placeholder="Enter custom temporary password">

                    </div>

                    <label class="d-flex align-center gap-2 font-normal text-muted small">

                        <input type="checkbox" id="newForcePw" checked>

                        <span>Require password change on next mobile login</span>

                    </label>

                </div>

            </div>



            <div class="modal-actions mt-4">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-success"><i class="fa-solid fa-plus"></i> Create Student</button>

            </div>

        </form>

    `;

    openAdminModal("Create New Student Account", body);



    document.getElementById('createStudentForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const generateTemp = document.getElementById('newGenerateTemp').checked;

        const customPw = document.getElementById('newPassword').value;

        const rollNum = document.getElementById('newRoll').value.trim();

        const fullName = document.getElementById('newName').value.trim();



        const payload = {

            roll_number: rollNum,

            full_name: fullName,

            email: document.getElementById('newEmail').value.trim() || null,

            phone: document.getElementById('newPhone')?.value.trim() || null,

            class_id: document.getElementById('newClassId').value ? parseInt(document.getElementById('newClassId').value) : null,

            department: document.getElementById('newDept').value.trim() || null,

            semester: document.getElementById('newSem').value.trim() || null,

            generate_temporary: generateTemp,

            password: generateTemp ? null : customPw,

            force_password_change: document.getElementById('newForcePw').checked,

            is_active: true

        };



        try {

            const res = await apiFetch('/api/v1/admin/students', {

                method: 'POST',

                body: JSON.stringify(payload)

            });

            showToast("Student created successfully", "success");

            closeAdminModal();

            loadStudentsTab();

            showAccountProvisioningSummaryModal('Student', res, payload);

        } catch (err) {

            showToast(err.message || "Failed to create student", "danger");

        }

    });

}



function openEditStudentModal(studentId) {

    const student = cachedStudents.find(s => s.id === studentId);

    if (!student) return;



    const classOpts = cachedClasses.map(c => `<option value="${c.id}" ${c.id === student.class_id ? 'selected' : ''}>${escapeHtml(c.name)}</option>`).join('');

    const body = `

        <form id="editStudentForm">

            <div class="grid-2-col gap-3">

                <div class="form-group">

                    <label>Roll / Register Number *</label>

                    <input type="text" id="editRoll" class="form-control" required value="${escapeHtml(student.roll_number)}">

                </div>

                <div class="form-group">

                    <label>Username / Login ID</label>

                    <input type="text" id="editUsername" class="form-control" value="${escapeHtml(student.username || student.login_identifier || '')}">

                </div>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>Full Name *</label>

                    <input type="text" id="editName" class="form-control" required value="${escapeHtml(student.full_name)}">

                </div>

                <div class="form-group">

                    <label>College Email</label>

                    <input type="email" id="editEmail" class="form-control" value="${escapeHtml(student.email || '')}">

                </div>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>Class Section</label>

                    <select id="editClassId" class="form-control">

                        <option value="">Select Class Section</option>

                        ${classOpts}

                    </select>

                </div>

                <div class="form-group">

                    <label>Mobile Number</label>

                    <input type="tel" id="editPhone" class="form-control" placeholder="e.g. +91 98765 43210" value="${escapeHtml(student.phone || '')}">

                </div>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>Department</label>

                    <input type="text" id="editDept" class="form-control" value="${escapeHtml(student.department || '')}">

                </div>

                <div class="form-group">

                    <label>Semester</label>

                    <input type="text" id="editSem" class="form-control" value="${escapeHtml(student.semester || '')}">

                </div>

            </div>



            <div class="form-group mt-3">

                <label>Security & Account Status</label>

                <div class="flex flex-col gap-2 mt-1">

                    <label class="d-flex align-center gap-2 font-normal">

                        <input type="checkbox" id="editActive" ${student.is_active ? 'checked' : ''}>

                        <span>Account Active (Uncheck to disable student login)</span>

                    </label>

                    <label class="d-flex align-center gap-2 font-normal text-muted small">

                        <input type="checkbox" id="editForcePw" ${student.force_password_change ? 'checked' : ''}>

                        <span>Require password change on next mobile login</span>

                    </label>

                    <div class="mt-2">

                        <label class="small text-muted">Set New Password (optional, leave blank to keep unchanged):</label>

                        <input type="password" id="editNewPw" class="form-control" placeholder="Enter new password">

                    </div>

                </div>

            </div>



            <div class="modal-actions mt-4">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-primary"><i class="fa-solid fa-save"></i> Save Changes</button>

            </div>

        </form>

    `;

    openAdminModal(`Edit Student — ${student.full_name}`, body);



    document.getElementById('editStudentForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const payload = {

            roll_number: document.getElementById('editRoll').value.trim(),

            username: document.getElementById('editUsername').value.trim() || null,

            full_name: document.getElementById('editName').value.trim(),

            email: document.getElementById('editEmail').value.trim() || null,

            phone: document.getElementById('editPhone').value.trim() || null,

            class_id: document.getElementById('editClassId').value ? parseInt(document.getElementById('editClassId').value) : null,

            department: document.getElementById('editDept').value.trim() || null,

            semester: document.getElementById('editSem').value.trim() || null,

            is_active: document.getElementById('editActive').checked,

            force_password_change: document.getElementById('editForcePw').checked

        };

        const newPw = document.getElementById('editNewPw').value;

        if (newPw) {

            payload.new_password = newPw;

        }



        try {

            await apiFetch(`/api/v1/admin/students/${studentId}`, {

                method: 'PUT',

                body: JSON.stringify(payload)

            });

            showToast("Student updated successfully", "success");

            closeAdminModal();

            loadStudentsTab();

        } catch (err) {

            showToast(err.message || "Failed to update student", "danger");

        }

    });

}



function confirmDeleteStudent(studentId, fullName, rollNumber) {
    openAccountDeletionDialog({ targetType: 'student', id: studentId, fullName: fullName, identifier: rollNumber, role: 'STUDENT' });

    openAdminModal(`Delete Student — ${fullName}`, body);

}



async function executeDeleteStudent(studentId) {

    try {

        const res = await apiFetch(`/api/v1/admin/students/${studentId}`, { method: 'DELETE' });

        showToast(res.message || "Student deleted successfully", "success");

        closeAdminModal();

        loadStudentsTab();

    } catch (e) {

        showToast(e.message || "Failed to delete student", "danger");

    }

}



function confirmDisableStudent(studentId, fullName) {

    const body = `

        <p>Are you sure you want to <strong>disable</strong> account access for <strong>${escapeHtml(fullName)}</strong>?</p>

        <p class="text-muted small mt-2">The student will be blocked from logging into the mobile app and active sessions will be revoked. Their attendance history will remain intact.</p>

        <div class="modal-actions mt-4">

            <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

            <button type="button" class="btn btn-danger" onclick="executeDisableStudent(${studentId})"><i class="fa-solid fa-ban"></i> Disable Student</button>

        </div>

    `;

    openAdminModal("Confirm Disable Student", body);

}



async function executeDisableStudent(studentId) {

    try {

        const res = await apiFetch(`/api/v1/admin/students/${studentId}/disable`, { method: 'POST' });

        showToast(res.message, "success");

        closeAdminModal();

        loadStudentsTab();

    } catch (e) {

        showToast(e.message || "Failed to disable student", "danger");

    }

}



async function enableStudent(studentId) {

    try {

        const res = await apiFetch(`/api/v1/admin/students/${studentId}/enable`, { method: 'POST' });

        showToast(res.message, "success");

        loadStudentsTab();

    } catch (e) {

        showToast(e.message || "Failed to enable student", "danger");

    }

}



async function forceStudentPasswordChange(studentId, fullName) {

    try {

        const res = await apiFetch(`/api/v1/admin/students/${studentId}/force-password-change`, { method: 'POST' });

        showToast(`Mandatory password change flagged for ${fullName}`, "info");

        loadStudentsTab();

    } catch (e) {

        showToast(e.message || "Failed to flag password change", "danger");

    }

}





// ----------------------------------------------------

// TAB 3: FACULTY

// ----------------------------------------------------

async function loadFacultyTab() {

    try {

        const faculty = await apiFetch('/api/v1/admin/faculty');

        cachedFaculty = faculty;



        // Populate department filter

        const deptFilter = document.getElementById('facultyDeptFilter');

        if (deptFilter) {

            const depts = Array.from(new Set(faculty.map(f => f.department).filter(Boolean))).sort();

            deptFilter.innerHTML = '<option value="">All Departments</option>' +

                depts.map(d => `<option value="${escapeHtml(d)}">${escapeHtml(d)}</option>`).join('');

        }



        renderFacultyTable();

        updateCapacityBadges();

    } catch (e) {

        showToast("Failed to load faculty members", "danger");

    }

}



let facultyCurrentPage = 1;

const facultyPageSize = 25;



function changeFacultyPage(newPage) {

    facultyCurrentPage = newPage;

    renderFacultyTable(false);

}



function renderFacultyTable(resetPage = true) {

    if (resetPage) facultyCurrentPage = 1;

    const searchVal = (document.getElementById('facultySearch')?.value || '').toLowerCase().trim();

    const deptVal = document.getElementById('facultyDeptFilter')?.value;

    const statusVal = document.getElementById('facultyStatusFilter')?.value;



    const filtered = cachedFaculty.filter(f => {

        const matchText = (f.full_name || '').toLowerCase().includes(searchVal) ||

            (f.employee_id || '').toLowerCase().includes(searchVal) ||

            (f.username || '').toLowerCase().includes(searchVal) ||

            (f.email || '').toLowerCase().includes(searchVal) ||

            (f.phone || '').toLowerCase().includes(searchVal);

        const matchDept = !deptVal || f.department === deptVal;

        const matchStatus = statusVal === "" || (statusVal === "true" ? f.is_active : !f.is_active);

        return matchText && matchDept && matchStatus;

    });



    const tbody = document.querySelector('#facultyTable tbody');

    const pageInfo = document.getElementById('facultyPageInfo');

    const pageControls = document.getElementById('facultyPageControls');

    if (!tbody) return;



    const totalRecords = filtered.length;

    const totalPages = Math.ceil(totalRecords / facultyPageSize) || 1;

    if (facultyCurrentPage > totalPages) facultyCurrentPage = totalPages;

    if (facultyCurrentPage < 1) facultyCurrentPage = 1;



    if (totalRecords === 0) {

        tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted">No faculty members found.</td></tr>';

        if (pageInfo) pageInfo.innerText = 'Showing 0 of 0 faculty';

        if (pageControls) pageControls.innerHTML = '';

        return;

    }



    const startIdx = (facultyCurrentPage - 1) * facultyPageSize;

    const pageItems = filtered.slice(startIdx, startIdx + facultyPageSize);



    if (pageInfo) {

        pageInfo.innerText = `Showing ${startIdx + 1}–${Math.min(startIdx + facultyPageSize, totalRecords)} of ${totalRecords.toLocaleString()} faculty (Page ${facultyCurrentPage} of ${totalPages})`;

    }

    if (pageControls) {

        pageControls.innerHTML = `

            <button class="btn btn-sm btn-outline-secondary" ${facultyCurrentPage <= 1 ? 'disabled' : ''} onclick="changeFacultyPage(1)" title="First Page">«</button>

            <button class="btn btn-sm btn-outline-secondary" ${facultyCurrentPage <= 1 ? 'disabled' : ''} onclick="changeFacultyPage(${facultyCurrentPage - 1})" title="Previous Page">‹ Prev</button>

            <span class="btn btn-sm btn-outline-secondary active" style="pointer-events:none; font-weight:600;">${facultyCurrentPage} / ${totalPages}</span>

            <button class="btn btn-sm btn-outline-secondary" ${facultyCurrentPage >= totalPages ? 'disabled' : ''} onclick="changeFacultyPage(${facultyCurrentPage + 1})" title="Next Page">Next ›</button>

            <button class="btn btn-sm btn-outline-secondary" ${facultyCurrentPage >= totalPages ? 'disabled' : ''} onclick="changeFacultyPage(${totalPages})" title="Last Page">»</button>

        `;

    }



    tbody.innerHTML = pageItems.map(f => {

        const activeBadge = f.is_active

            ? '<span class="badge badge-success"><i class="fa-solid fa-circle-check"></i> Active</span>'

            : '<span class="badge badge-danger"><i class="fa-solid fa-ban"></i> Disabled</span>';



        const typeBadge = f.is_dev_account

            ? '<span class="badge-dev-account" title="Temporary Development Faculty"><i class="fa-solid fa-flask"></i> Development</span>'

            : '<span class="badge badge-success" title="Official College Faculty"><i class="fa-solid fa-building-columns"></i> Official</span>';



        const phoneVal = f.phone && f.phone.trim() ? escapeHtml(f.phone.trim()) : '—';
        const phoneCell = phoneVal !== '—'
            ? `<span class="faculty-phone" style="white-space: nowrap; font-variant-numeric: tabular-nums;"><i class="fa-solid fa-phone text-muted mr-1" style="font-size: 0.75rem;"></i>${phoneVal}</span>`
            : '<span class="text-muted">—</span>';

        return `

            <tr>

                <td><strong>${escapeHtml(f.employee_id)}</strong></td>

                <td>${escapeHtml(f.full_name)}</td>

                <td>${escapeHtml(f.department || 'General')}</td>

                <td>${escapeHtml(f.email || f.username)}</td>

                <td>${phoneCell}</td>

                <td>${typeBadge}</td>

                <td>${activeBadge}</td>

                <td>

                    <div class="btn-group gap-1">

                        <button class="btn btn-sm btn-outline-secondary" onclick="openEditFacultyModal(${f.id})" title="Edit Faculty">

                            <i class="fa-solid fa-pen"></i>

                        </button>

                        <button class="btn btn-sm ${f.is_active ? 'btn-outline-danger' : 'btn-outline-success'}" onclick="${f.is_active ? `confirmDisableFaculty(${f.id}, '${escapeHtml(f.full_name)}')` : `enableFaculty(${f.id})`}" title="${f.is_active ? 'Disable Account' : 'Enable Account'}">

                            <i class="fa-solid ${f.is_active ? 'fa-user-slash' : 'fa-user-check'}"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-warning" onclick="openResetPasswordModal('faculty', ${f.id}, '${escapeHtml(f.full_name)}', '${escapeHtml(f.employee_id)}')" title="Reset Password">

                            <i class="fa-solid fa-key"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-info" onclick="forceFacultyPasswordChange(${f.id}, '${escapeHtml(f.full_name)}')" title="Force Password Update">

                            <i class="fa-solid fa-shield-halved"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-primary" onclick="promptStartSupportMode('faculty', ${f.id}, '${escapeHtml(f.full_name)}')" title="Admin Support Mode">

                            <i class="fa-solid fa-user-secret"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-danger" onclick="confirmDeleteFaculty(${f.id}, '${escapeHtml(f.full_name)}', '${escapeHtml(f.employee_id)}')" title="Delete Faculty">

                            <i class="fa-solid fa-trash"></i>

                        </button>

                    </div>

                </td>

            </tr>

        `;

    }).join('');

}



function openCreateFacultyModal() {

    const body = `

        <form id="createFacultyForm">

            <div class="grid-2-col gap-3">

                <div class="form-group">

                    <label>Employee ID *</label>

                    <input type="text" id="facEmpId" class="form-control" required placeholder="e.g. EMP101">

                </div>

                <div class="form-group">

                    <label>Full Name *</label>

                    <input type="text" id="facName" class="form-control" required placeholder="Dr. Jane Doe">

                </div>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>Username / Login ID *</label>

                    <input type="text" id="facUser" class="form-control" required placeholder="jane_doe">

                </div>

                <div class="form-group">

                    <label>College Email *</label>

                    <input type="email" id="facEmail" class="form-control" required placeholder="jane@college.edu">

                </div>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>Department</label>

                    <input type="text" id="facDept" class="form-control" placeholder="Computer Science">

                </div>

                <div class="form-group">

                    <label>Mobile Number / Phone</label>

                    <input type="text" id="facPhone" class="form-control" placeholder="+91 98765 43210">

                </div>

            </div>



            <div class="form-group mt-3">

                <label>Password Options</label>

                <div class="flex flex-col gap-2 mt-1">

                    <label class="d-flex align-center gap-2 font-normal">

                        <input type="checkbox" id="facGenerateTemp" checked onchange="toggleCustomPasswordInput(this, 'facCustomPwBox')">

                        <span>Generate Cryptographically Secure Temporary Password <em>(Recommended)</em></span>

                    </label>

                    <div id="facCustomPwBox" style="display: none;" class="mt-1">

                        <input type="password" id="facPassword" class="form-control" placeholder="Enter custom temporary password">

                    </div>

                    <label class="d-flex align-center gap-2 font-normal text-muted small">

                        <input type="checkbox" id="facForcePw" checked>

                        <span>Require password change on next mobile login</span>

                    </label>

                </div>

            </div>



            <div class="modal-actions mt-4">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-success"><i class="fa-solid fa-plus"></i> Create Faculty</button>

            </div>

        </form>

    `;

    openAdminModal("Create Faculty Member Account", body);



    document.getElementById('createFacultyForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const generateTemp = document.getElementById('facGenerateTemp').checked;

        const customPw = document.getElementById('facPassword').value;

        const fullName = document.getElementById('facName').value.trim();



        const payload = {

            employee_id: document.getElementById('facEmpId').value.trim(),

            full_name: fullName,

            department: document.getElementById('facDept').value.trim() || null,

            username: document.getElementById('facUser').value.trim(),

            email: document.getElementById('facEmail').value.trim(),

            phone: document.getElementById('facPhone').value.trim() || null,

            generate_temporary: generateTemp,

            password: generateTemp ? null : customPw,

            force_password_change: document.getElementById('facForcePw').checked,

            is_active: true

        };



        try {

            const res = await apiFetch('/api/v1/admin/faculty', {

                method: 'POST',

                body: JSON.stringify(payload)

            });

            showToast("Faculty member created successfully", "success");

            closeAdminModal();

            loadFacultyTab();

            showAccountProvisioningSummaryModal('Faculty', res, payload);

        } catch (err) {

            showToast(err.message || "Failed to create faculty", "danger");

        }

    });

}



function openEditFacultyModal(facultyId) {

    const faculty = cachedFaculty.find(f => f.id === facultyId);

    if (!faculty) return;



    const body = `

        <form id="editFacultyForm">

            <div class="grid-2-col gap-3">

                <div class="form-group">

                    <label>Employee ID *</label>

                    <input type="text" id="editFacEmpId" class="form-control" required value="${escapeHtml(faculty.employee_id)}">

                </div>

                <div class="form-group">

                    <label>Username / Login ID *</label>

                    <input type="text" id="editFacUsername" class="form-control" required value="${escapeHtml(faculty.username)}">

                </div>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>Full Name *</label>

                    <input type="text" id="editFacName" class="form-control" required value="${escapeHtml(faculty.full_name)}">

                </div>

                <div class="form-group">

                    <label>College Email *</label>

                    <input type="email" id="editFacEmail" class="form-control" required value="${escapeHtml(faculty.email || '')}">

                </div>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>Department</label>

                    <input type="text" id="editFacDept" class="form-control" value="${escapeHtml(faculty.department || '')}">

                </div>

                <div class="form-group">

                    <label>Mobile Number / Phone</label>

                    <input type="text" id="editFacPhone" class="form-control" value="${escapeHtml(faculty.phone || '')}" placeholder="+91 98765 43210">

                </div>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>System Role</label>

                    <select id="editFacRole" class="form-control">

                        <option value="FACULTY">FACULTY</option>

                        <option value="ADMIN">ADMIN</option>

                    </select>

                </div>

            </div>



            <div class="form-group mt-3">

                <label>Security & Account Status</label>

                <div class="flex flex-col gap-2 mt-1">

                    <label class="d-flex align-center gap-2 font-normal">

                        <input type="checkbox" id="editFacActive" ${faculty.is_active ? 'checked' : ''}>

                        <span>Account Active (Uncheck to disable faculty login)</span>

                    </label>

                    <label class="d-flex align-center gap-2 font-normal text-muted small">

                        <input type="checkbox" id="editFacForcePw" ${faculty.force_password_change ? 'checked' : ''}>

                        <span>Require password change on next mobile login</span>

                    </label>

                    <div class="mt-2">

                        <label class="small text-muted">Set New Password (optional, leave blank to keep unchanged):</label>

                        <input type="password" id="editFacNewPw" class="form-control" placeholder="Enter new password">

                    </div>

                </div>

            </div>



            <div class="modal-actions mt-4">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-primary"><i class="fa-solid fa-save"></i> Save Changes</button>

            </div>

        </form>

    `;

    openAdminModal(`Edit Faculty — ${faculty.full_name}`, body);



    document.getElementById('editFacultyForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const payload = {

            employee_id: document.getElementById('editFacEmpId').value.trim(),

            username: document.getElementById('editFacUsername').value.trim(),

            full_name: document.getElementById('editFacName').value.trim(),

            email: document.getElementById('editFacEmail').value.trim(),

            department: document.getElementById('editFacDept').value.trim() || null,

            phone: document.getElementById('editFacPhone').value.trim() || null,

            role: document.getElementById('editFacRole').value,

            is_active: document.getElementById('editFacActive').checked,

            force_password_change: document.getElementById('editFacForcePw').checked

        };

        const newPw = document.getElementById('editFacNewPw').value;

        if (newPw) {

            payload.new_password = newPw;

        }



        try {

            await apiFetch(`/api/v1/admin/faculty/${facultyId}`, {

                method: 'PUT',

                body: JSON.stringify(payload)

            });

            showToast("Faculty updated successfully", "success");

            closeAdminModal();

            loadFacultyTab();

        } catch (err) {

            showToast(err.message || "Failed to update faculty", "danger");

        }

    });

}



function confirmDeleteFaculty(facultyId, fullName, employeeId) {
    openAccountDeletionDialog({ targetType: 'faculty', id: facultyId, fullName: fullName, identifier: employeeId, role: 'FACULTY' });

}



async function executeDeleteFaculty(facultyId) {

    try {

        const res = await apiFetch(`/api/v1/admin/faculty/${facultyId}`, { method: 'DELETE' });

        showToast(res.message || "Faculty deleted successfully", "success");

        closeAdminModal();

        loadFacultyTab();

    } catch (e) {

        showToast(e.message || "Failed to delete faculty", "danger");

    }

}



function confirmDisableFaculty(facultyId, fullName) {

    const body = `

        <p>Are you sure you want to <strong>disable</strong> account access for <strong>${escapeHtml(fullName)}</strong>?</p>

        <p class="text-muted small mt-2">The faculty member will be blocked from logging into the mobile app and active sessions will be revoked. Assigned timetable slots will remain in the database.</p>

        <div class="modal-actions mt-4">

            <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

            <button type="button" class="btn btn-danger" onclick="executeDisableFaculty(${facultyId})"><i class="fa-solid fa-ban"></i> Disable Faculty</button>

        </div>

    `;

    openAdminModal("Confirm Disable Faculty", body);

}



async function executeDisableFaculty(facultyId) {

    try {

        const res = await apiFetch(`/api/v1/admin/faculty/${facultyId}/disable`, { method: 'POST' });

        showToast(res.message, "success");

        closeAdminModal();

        loadFacultyTab();

    } catch (e) {

        showToast(e.message || "Failed to disable faculty", "danger");

    }

}



async function enableFaculty(facultyId) {

    try {

        const res = await apiFetch(`/api/v1/admin/faculty/${facultyId}/enable`, { method: 'POST' });

        showToast(res.message, "success");

        loadFacultyTab();

    } catch (e) {

        showToast(e.message || "Failed to enable faculty", "danger");

    }

}



async function forceFacultyPasswordChange(facultyId, fullName) {

    try {

        const res = await apiFetch(`/api/v1/admin/faculty/${facultyId}/force-password-change`, { method: 'POST' });

        showToast(`Mandatory password change flagged for ${fullName}`, "info");

        loadFacultyTab();

    } catch (e) {

        showToast(e.message || "Failed to flag password change", "danger");

    }

}





// ----------------------------------------------------

// PASSWORD LIFECYCLE & ONE-TIME REVEAL MODAL

// ----------------------------------------------------

function toggleCustomPasswordInput(checkbox, targetBoxId) {

    const targetBox = document.getElementById(targetBoxId);

    if (targetBox) {

        targetBox.style.display = checkbox.checked ? 'none' : 'block';

        const input = targetBox.querySelector('input');

        if (input) {

            input.required = !checkbox.checked;

            if (checkbox.checked) input.value = '';

        }

    }

}



function openResetPasswordModal(role, id, name, identifier = '') {

    const identSub = identifier ? ` — Identifier: <code>${escapeHtml(identifier)}</code>` : '';

    const body = `

        <form id="resetPasswordForm">

            <p class="text-muted">Reset credentials for <strong>${escapeHtml(name)}</strong> (${role})${identSub}:</p>

            

            <div class="form-group mt-3">

                <label>Reset Options</label>

                <div class="flex flex-col gap-2 mt-1">

                    <label class="d-flex align-center gap-2 font-normal">

                        <input type="checkbox" id="resetGenerateTemp" checked onchange="toggleCustomPasswordInput(this, 'resetCustomPwBox')">

                        <span>Generate Cryptographically Secure Temporary Password <em>(Recommended)</em></span>

                    </label>

                    <div id="resetCustomPwBox" style="display: none;" class="mt-1">

                        <input type="password" id="resetNewPw" class="form-control" placeholder="Enter custom new password">

                    </div>

                    <label class="d-flex align-center gap-2 font-normal text-muted small">

                        <input type="checkbox" id="resetForcePw" checked>

                        <span>Require password change on next mobile login</span>

                    </label>

                </div>

            </div>



            <div class="modal-actions mt-4">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-warning"><i class="fa-solid fa-key"></i> Reset Password</button>

            </div>

        </form>

    `;

    openAdminModal(`Reset Password — ${name}`, body);



    document.getElementById('resetPasswordForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const generateTemp = document.getElementById('resetGenerateTemp').checked;

        const customPw = document.getElementById('resetNewPw').value;

        const endpoint = role === 'faculty' ? `/api/v1/admin/faculty/${id}/reset-password` : `/api/v1/admin/students/${id}/reset-password`;



        const payload = {

            generate_temporary: generateTemp,

            new_password: generateTemp ? null : customPw,

            force_password_change: document.getElementById('resetForcePw').checked

        };



        try {

            const res = await apiFetch(endpoint, {

                method: 'POST',

                body: JSON.stringify(payload)

            });

            showToast("Password reset successfully", "success");

            closeAdminModal();



            if (res.temporary_password) {
                const canonId = res.register_number || res.login_identifier || res.employee_id || res.username || identifier;
                showTemporaryPasswordModal(role === 'faculty' ? 'Faculty' : 'Student', res.full_name || name, res.temporary_password, canonId);
            }

        } catch (err) {

            showToast(err.message || "Failed to reset password", "danger");

        }

    });

}



function showTemporaryPasswordModal(role, name, tempPassword, identifier = '') {
    const cleanId = String(identifier || '').trim();
    const cleanPw = String(tempPassword || '').trim();

    const identSection = cleanId ? `
        <div style="background: rgba(56, 189, 248, 0.08); border: 1px solid rgba(56, 189, 248, 0.25); border-radius: 8px; padding: 12px 16px; margin-bottom: 14px; text-align: left;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
                <span style="font-size: 11px; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.5px;">Login ID / Register Number</span>
                <span style="background: rgba(56, 189, 248, 0.15); color: #38bdf8; font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 4px;">${escapeHtml(role)}</span>
            </div>
            <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px;">
                <span id="revealedLoginId" style="font-family: 'Consolas', 'Courier New', monospace; font-size: 18px; font-weight: 700; color: #38bdf8; letter-spacing: 1.5px; user-select: all;">${escapeHtml(cleanId)}</span>
                <button type="button" class="btn btn-sm btn-outline-info" style="padding: 3px 10px; font-size: 12px; white-space: nowrap;" onclick="copyTemporaryCredentialText('${escapeHtml(cleanId)}', 'Login ID')">
                    <i class="fa-solid fa-copy"></i> Copy ID
                </button>
            </div>
        </div>
    ` : '';

    const body = `
        <div class="text-center" style="max-width: 480px; margin: 0 auto;">
            <p class="mb-3 text-muted" style="font-size: 14px;">
                A new temporary credential has been generated for <strong>${escapeHtml(name)}</strong> (${role}):
            </p>

            ${identSection}

            <div style="background: #090d16; border: 1px solid rgba(245, 158, 11, 0.35); border-radius: 8px; padding: 14px 16px; margin-bottom: 14px; text-align: left;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
                    <span style="font-size: 11px; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.5px;">Temporary Password</span>
                    <span style="background: rgba(245, 158, 11, 0.15); color: #fbbf24; font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 4px;">One-Time Credential</span>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px;">
                    <span id="revealedTempPassword" style="font-family: 'Consolas', 'Courier New', monospace; font-size: 20px; font-weight: 700; color: #fbbf24; letter-spacing: 2px; user-select: all;">${escapeHtml(cleanPw)}</span>
                    <button type="button" class="btn btn-sm btn-warning" style="padding: 3px 10px; font-size: 12px; white-space: nowrap;" onclick="copyTemporaryCredentialText('${escapeHtml(cleanPw)}', 'Password')">
                        <i class="fa-solid fa-copy"></i> Copy Password
                    </button>
                </div>
            </div>

            <div class="mb-3">
                <button type="button" class="btn btn-primary btn-block" style="font-weight: 600;" onclick="copyAllTemporaryCredentials('${escapeHtml(cleanId)}', '${escapeHtml(cleanPw)}', '${escapeHtml(role)}', '${escapeHtml(name)}')">
                    <i class="fa-solid fa-clipboard-check"></i> Copy All Credentials (ID & Password)
                </button>
            </div>

            <div class="credential-warning-banner" style="background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.3); border-left: 3px solid #ef4444; border-radius: 6px; padding: 10px 14px; text-align: left; display: flex; gap: 10px; font-size: 12px; margin-bottom: 16px;">
                <i class="fa-solid fa-triangle-exclamation" style="color: #ef4444; margin-top: 2px;"></i>
                <div>
                    <strong style="color: #f87171;">IMPORTANT NOTICE:</strong>
                    <p class="m-0 mt-1" style="color: #cbd5e1;">Copy these credentials now. The temporary password is stored as a secure one-way bcrypt hash and will <strong>NOT</strong> be displayed again.</p>
                </div>
            </div>

            <div class="modal-actions">
                <button type="button" class="btn btn-success btn-block" style="font-weight: 600;" onclick="closeAdminModal()">Done</button>
            </div>
        </div>
    `;

    openAdminModal("Temporary Credential Generated", body);
}

function copyTemporaryCredentialText(text, label) {
    const clean = String(text || '').trim();
    if (!clean) return;
    navigator.clipboard.writeText(clean).then(() => {
        showToast(`${label} copied to clipboard!`, "success");
    }).catch(() => {
        showToast(`Please copy the ${label} manually.`, "info");
    });
}

function copyAllTemporaryCredentials(id, pw, role, name) {
    const formatted = `Name: ${name} (${role})\nLogin ID / Register Number: ${id}\nTemporary Password: ${pw}`;
    navigator.clipboard.writeText(formatted).then(() => {
        showToast("All credentials copied to clipboard!", "success");
    }).catch(() => {
        showToast("Please copy credentials manually.", "info");
    });
}

function copyTemporaryPassword(password) {
    copyTemporaryCredentialText(password, "Temporary password");
}




// ----------------------------------------------------

// TAB 4: ACADEMIC (Classes & Subjects)

// ----------------------------------------------------

async function loadAcademicTab() {

    try {

        const [classes, subjects, facultyList] = await Promise.all([

            apiFetch('/api/v1/admin/classes'),

            apiFetch('/api/v1/admin/subjects'),

            apiFetch('/api/v1/admin/faculty').catch(() => [])

        ]);

        cachedClasses = classes;

        cachedSubjects = subjects;

        cachedFaculty = facultyList;



        // Render Classes

        const classesBody = document.querySelector('#classesTable tbody');

        if (classes.length === 0) {

            classesBody.innerHTML = '<tr><td colspan="6" class="text-center text-muted">No class sections configured.</td></tr>';

        } else {

            classesBody.innerHTML = classes.map(c => {
                const advisorDisplay = c.class_advisor_name
                    ? `<div><strong class="text-primary"><i class="fa-solid fa-user-tie mr-1"></i>${escapeHtml(c.class_advisor_name)}</strong><br><small class="text-muted">${escapeHtml(c.class_advisor_employee_id || '')}</small></div>`
                    : `<span class="text-muted" style="font-size: 0.85rem; font-weight: 500;">Unassigned</span>`;
                const escapedName = escapeHtml(c.name).replace(/'/g, "\\'");
                const currentAdvName = c.class_advisor_name ? escapeHtml(c.class_advisor_name).replace(/'/g, "\\'") : '';
                const currentAdvEmpId = c.class_advisor_employee_id ? escapeHtml(c.class_advisor_employee_id).replace(/'/g, "\\'") : '';

                return `
                <tr>
                    <td><strong>${escapeHtml(c.name)}</strong></td>
                    <td>${escapeHtml(c.grade_level || 'Default')}</td>
                    <td>${escapeHtml(c.academic_year || '2026-2027')}</td>
                    <td><span class="badge badge-info">${c.student_count ?? 0} Students</span></td>
                    <td>${advisorDisplay}</td>
                    <td>
                        <div class="btn-group gap-1">
                            <button class="btn btn-sm btn-outline-primary" onclick="openAssignAdvisorModal(${c.id}, '${escapedName}', ${c.class_advisor_id || 'null'}, '${currentAdvName}', '${currentAdvEmpId}')" title="${c.class_advisor_id ? 'Change Advisor' : 'Assign Advisor'}">
                                <i class="fa-solid fa-user-tie"></i> ${c.class_advisor_id ? 'Change' : 'Assign'}
                            </button>
                            ${c.class_advisor_id ? `
                            <button class="btn btn-sm btn-outline-warning" onclick="removeAdvisor(${c.id}, '${escapedName}')" title="Remove Advisor">
                                <i class="fa-solid fa-user-xmark"></i>
                            </button>` : ''}
                            <button class="btn btn-sm btn-outline-secondary" onclick="openEditClassModal(${c.id})" title="Edit Class">

                                <i class="fa-solid fa-pen"></i>

                            </button>

                            <button class="btn btn-sm btn-outline-danger" onclick="deleteClass(${c.id})" title="Delete Class">

                                <i class="fa-solid fa-trash"></i>

                            </button>

                        </div>

                    </td>

                </tr>

            `}).join('');

        }



        // Render Subjects

        const subjectsBody = document.querySelector('#subjectsTable tbody');

        if (subjects.length === 0) {

            subjectsBody.innerHTML = '<tr><td colspan="4" class="text-center text-muted">No subjects configured.</td></tr>';

        } else {

            subjectsBody.innerHTML = subjects.map(s => `

                <tr>

                    <td><strong>${escapeHtml(s.code)}</strong></td>

                    <td>${escapeHtml(s.name)}</td>

                    <td>${escapeHtml(s.description || '—')}</td>

                    <td>

                        <div class="btn-group gap-1">

                            <button class="btn btn-sm btn-outline-secondary" onclick="openEditSubjectModal(${s.id})" title="Edit Subject">

                                <i class="fa-solid fa-pen"></i>

                            </button>

                            <button class="btn btn-sm btn-outline-danger" onclick="deleteSubject(${s.id})" title="Delete Subject">

                                <i class="fa-solid fa-trash"></i>

                            </button>

                        </div>

                    </td>

                </tr>

            `).join('');

        }

    } catch (e) {

        showToast("Failed to load academic configuration", "danger");

    }

}



function openCreateClassModal() {

    const body = `

        <form id="createClassForm">

            <div class="form-group">

                <label>Class Name *</label>

                <input type="text" id="clsName" class="form-control" required placeholder="e.g. II Year CSE Cyber Security - Class 1">

            </div>

            <div class="form-group">

                <label>Grade / Year Level</label>

                <input type="text" id="clsGrade" class="form-control" placeholder="e.g. II Year">

            </div>

            <div class="form-group">

                <label>Academic Year</label>

                <input type="text" id="clsYear" class="form-control" value="2026-2027">

            </div>

            <button type="submit" class="btn btn-primary btn-block mt-3">Add Class Section</button>

        </form>

    `;

    openAdminModal("Add Class Section", body);



    document.getElementById('createClassForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const payload = {

            name: document.getElementById('clsName').value.trim(),

            grade_level: document.getElementById('clsGrade').value.trim(),

            academic_year: document.getElementById('clsYear').value.trim()

        };



        try {

            await apiFetch('/api/v1/admin/classes', { method: 'POST', body: JSON.stringify(payload) });

            showToast("Class section added", "success");

            closeAdminModal();

            loadAcademicTab();

            if (typeof loadAdvisorsTab === 'function') loadAdvisorsTab();

        } catch (err) {

            showToast(err.message || "Failed to create class section", "danger");

        }

    });

}



function openEditClassModal(classId) {

    const cls = cachedClasses.find(c => c.id === classId);

    if (!cls) return;



    const body = `

        <form id="editClassForm">

            <div class="form-group">

                <label>Class Name *</label>

                <input type="text" id="editClsName" class="form-control" required value="${escapeHtml(cls.name)}">

            </div>

            <div class="form-group">

                <label>Grade / Year Level</label>

                <input type="text" id="editClsGrade" class="form-control" value="${escapeHtml(cls.grade_level || '')}">

            </div>

            <div class="form-group">

                <label>Academic Year</label>

                <input type="text" id="editClsYear" class="form-control" value="${escapeHtml(cls.academic_year || '2026-2027')}">

            </div>

            <div class="modal-actions mt-3">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-primary"><i class="fa-solid fa-save"></i> Save Changes</button>

            </div>

        </form>

    `;

    openAdminModal(`Edit Class Section — ${cls.name}`, body);



    document.getElementById('editClassForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const payload = {

            name: document.getElementById('editClsName').value.trim(),

            grade_level: document.getElementById('editClsGrade').value.trim(),

            academic_year: document.getElementById('editClsYear').value.trim()

        };



        try {

            await apiFetch(`/api/v1/admin/classes/${classId}`, { method: 'PUT', body: JSON.stringify(payload) });

            showToast("Class section updated", "success");

            closeAdminModal();

            loadAcademicTab();

        } catch (err) {

            showToast(err.message || "Failed to update class", "danger");

        }

    });

}



async function openAssignAdvisorModal(classId, className, currentAdvisorId, currentAdvisorName, currentAdvisorEmployeeId) {
    let faculty = cachedFaculty;
    if (!faculty || faculty.length === 0) {
        try {
            faculty = await apiFetch('/api/v1/admin/faculty');
            cachedFaculty = faculty;
        } catch (e) {
            faculty = [];
        }
    }

    const renderAdvisorOptions = (selectedAdvisorId) => {
        return faculty.map(f => {
            const isSelected = selectedAdvisorId && Number(selectedAdvisorId) === Number(f.id) ? 'selected' : '';
            const otherClasses = (cachedAdvisorClassesList || []).filter(c => c.class_advisor_id === f.id && c.id !== classId);
            const advisingTag = otherClasses.length > 0 ? ` [Already Advising: ${otherClasses.map(c => c.name).join(', ')}]` : '';
            return `<option value="${f.id}" ${isSelected}>${escapeHtml(f.full_name)} (${escapeHtml(f.employee_id)}) - ${escapeHtml(f.department || 'Academic')}${escapeHtml(advisingTag)}</option>`;
        }).join('');
    };

    // Initial neutral display for Currently Assigned Advisor
    let initialAdvisorHtml = `<span class="text-muted" style="color: #94a3b8; font-size: 0.9rem;"><i class="fa-solid fa-circle-notch fa-spin mr-2"></i>Loading advisor details...</span>`;
    if (currentAdvisorName && currentAdvisorName.trim() && currentAdvisorId && currentAdvisorId !== 'null') {
        const empIdSuffix = currentAdvisorEmployeeId ? ` (${escapeHtml(currentAdvisorEmployeeId)})` : '';
        initialAdvisorHtml = `<span style="color: #f8fafc; font-size: 0.95rem; font-weight: 600;"><i class="fa-solid fa-user-tie mr-2" style="color: #3b82f6;"></i>${escapeHtml(currentAdvisorName)}${empIdSuffix}</span>`;
    } else if (currentAdvisorId === null || currentAdvisorId === 'null') {
        initialAdvisorHtml = `<span style="color: #94a3b8; font-size: 0.95rem; font-weight: 500;">Unassigned</span>`;
    }

    const body = `
        <form id="assignAdvisorForm">
            <div class="form-group mb-3">
                <label>Target Class</label>
                <input type="text" class="form-control" value="${escapeHtml(className)}" readonly disabled style="background: #0b1120; color: #94a3b8;">
            </div>
            <div class="form-group mb-3">
                <label>Currently Assigned Advisor</label>
                <div id="currentlyAssignedAdvisorBox" class="p-2 rounded" style="background: rgba(15, 23, 42, 0.6); border: 1px solid rgba(148, 163, 184, 0.2); min-height: 42px; display: flex; align-items: center;">
                    ${initialAdvisorHtml}
                </div>
            </div>
            <div class="form-group mb-3">
                <label>Select Faculty Member *</label>
                <select id="advisorFacultySelect" class="form-control" required style="background: #0b1120; color: #f8fafc;">
                    <option value="">-- Choose Faculty --</option>
                    ${renderAdvisorOptions(currentAdvisorId)}
                </select>
            </div>
            <div class="alert alert-info mt-2" style="font-size: 0.82rem; padding: 10px; border-radius: 6px; background: rgba(59, 130, 246, 0.1); border: 1px solid rgba(59, 130, 246, 0.2); color: #93c5fd;">
                <i class="fa-solid fa-circle-info mr-1"></i> The assigned Class Advisor has full period-by-period attendance management authority (P1–P7) for every student in this class, subject to optimistic concurrency conflict protection.
            </div>
            <div class="flex justify-end gap-2 mt-4">
                <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                <button type="submit" id="saveAdvisorBtn" class="btn btn-primary"><i class="fa-solid fa-check mr-1"></i> Save Advisor Assignment</button>
            </div>
        </form>
    `;

    openAdminModal(`Assign Class Advisor: ${className}`, body);

    let activeAdvisorId = (currentAdvisorId && currentAdvisorId !== 'null') ? Number(currentAdvisorId) : null;

    // Load fresh, authoritative assignment data from backend for this specific class
    const advContainer = document.getElementById('currentlyAssignedAdvisorBox');
    const facultySelect = document.getElementById('advisorFacultySelect');

    try {
        const classData = await apiFetch(`/api/v1/admin/classes/${classId}`);
        if (classData) {
            if (classData.class_advisor_id) {
                activeAdvisorId = Number(classData.class_advisor_id);
                const advName = classData.class_advisor_name || 'Assigned Faculty';
                const advEmp = classData.class_advisor_employee_id ? ` (${escapeHtml(classData.class_advisor_employee_id)})` : '';
                if (advContainer) {
                    advContainer.innerHTML = `<span style="color: #f8fafc; font-size: 0.95rem; font-weight: 600;"><i class="fa-solid fa-user-tie mr-2" style="color: #3b82f6;"></i>${escapeHtml(advName)}${advEmp}</span>`;
                }
                if (facultySelect) {
                    facultySelect.innerHTML = `<option value="">-- Choose Faculty --</option>${renderAdvisorOptions(activeAdvisorId)}`;
                    facultySelect.value = String(activeAdvisorId);
                }
            } else {
                activeAdvisorId = null;
                if (advContainer) {
                    advContainer.innerHTML = `<span style="color: #94a3b8; font-size: 0.95rem; font-weight: 500;">Unassigned</span>`;
                }
                if (facultySelect) {
                    facultySelect.value = '';
                }
            }
        }
    } catch (fetchErr) {
        console.error("Failed to fetch fresh advisor details for class " + classId, fetchErr);
        if (advContainer) {
            advContainer.innerHTML = `<span style="color: #ef4444; font-size: 0.9rem; font-weight: 500;"><i class="fa-solid fa-circle-exclamation mr-2"></i>Failed to load advisor details</span>`;
        }
    }

    document.getElementById('assignAdvisorForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const selId = facultySelect ? facultySelect.value : '';
        if (!selId) {
            showToast("Please choose a faculty member", "danger");
            return;
        }

        if (activeAdvisorId && Number(activeAdvisorId) !== Number(selId)) {
            if (!confirm(`Are you sure you want to replace the current Class Advisor with the selected faculty member for "${className}"?`)) {
                return;
            }
        }

        const saveBtn = document.getElementById('saveAdvisorBtn');
        if (saveBtn) {
            saveBtn.disabled = true;
            saveBtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin mr-1"></i> Saving...`;
        }

        try {
            await apiFetch(`/api/v1/admin/classes/${classId}/advisor`, {
                method: 'POST',
                body: JSON.stringify({ faculty_id: Number(selId) })
            });

            showToast(`Class Advisor assigned to "${className}" successfully`, "success");
            closeAdminModal();
            loadAcademicTab();
            if (typeof loadAdvisorsTab === 'function') loadAdvisorsTab();
        } catch (err) {
            showToast(err.message || "Failed to assign Class Advisor", "danger");
            if (saveBtn) {
                saveBtn.disabled = false;
                saveBtn.innerHTML = `<i class="fa-solid fa-check mr-1"></i> Save Advisor Assignment`;
            }
        }
    });
}

async function removeAdvisor(classId, className) {

    if (!confirm(`Are you sure you want to remove the Class Advisor from "${className}"?`)) {

        return;

    }

    try {

        await apiFetch(`/api/v1/admin/classes/${classId}/advisor`, {

            method: 'DELETE'

        });

        showToast(`Class Advisor removed from "${className}"`, "success");

        loadAcademicTab();

        if (typeof loadAdvisorsTab === 'function') loadAdvisorsTab();

    } catch (err) {

        showToast(err.message || "Failed to remove Class Advisor", "danger");

    }

}



async function deleteClass(id) {

    if (!confirm("Are you sure you want to delete this class section?")) return;

    try {

        await apiFetch(`/api/v1/admin/classes/${id}`, { method: 'DELETE' });

        showToast("Class section deleted", "success");

        loadAcademicTab();

    } catch (err) {

        showToast(err.message || "Failed to delete class", "danger");

    }

}



function openCreateSubjectModal() {

    const body = `

        <form id="createSubjectForm">

            <div class="form-group">

                <label>Subject Code *</label>

                <input type="text" id="subCode" class="form-control" required placeholder="e.g. IKS" maxlength="20">

            </div>

            <div class="form-group">

                <label>Subject Name *</label>

                <input type="text" id="subName" class="form-control" required placeholder="e.g. Indian Knowledge System" maxlength="100">

            </div>

            <div class="form-group">

                <label>Description</label>

                <input type="text" id="subDesc" class="form-control" placeholder="Theory / Lab syllabus" maxlength="255">

            </div>

            <button type="submit" class="btn btn-primary btn-block mt-3"><i class="fa-solid fa-plus"></i> Create Subject</button>

        </form>

    `;

    openAdminModal("Create Subject", body);



    document.getElementById('createSubjectForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const code = document.getElementById('subCode').value.trim();

        const name = document.getElementById('subName').value.trim();

        const desc = document.getElementById('subDesc').value.trim();



        if (!code) {

            showToast("Subject code cannot be empty", "warning");

            return;

        }

        if (!name) {

            showToast("Subject name cannot be empty", "warning");

            return;

        }



        const payload = {

            code: code,

            name: name,

            description: desc || null

        };



        try {

            await apiFetch('/api/v1/admin/subjects', { method: 'POST', body: JSON.stringify(payload) });

            showToast(`Subject '${code}' created successfully`, "success");

            closeAdminModal();

            loadAcademicTab();

        } catch (err) {

            showToast(err.message || "Failed to create subject", "danger");

        }

    });

}



function openEditSubjectModal(subjectId) {

    const sub = cachedSubjects.find(s => s.id === subjectId);

    if (!sub) return;



    const body = `

        <form id="editSubjectForm">

            <div class="form-group">

                <label>Subject Code *</label>

                <input type="text" id="editSubCode" class="form-control" required value="${escapeHtml(sub.code)}" maxlength="20">

            </div>

            <div class="form-group">

                <label>Subject Name *</label>

                <input type="text" id="editSubName" class="form-control" required value="${escapeHtml(sub.name)}" maxlength="100">

            </div>

            <div class="form-group">

                <label>Description</label>

                <input type="text" id="editSubDesc" class="form-control" value="${escapeHtml(sub.description || '')}" maxlength="255">

            </div>

            <div class="modal-actions mt-3">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-primary"><i class="fa-solid fa-save"></i> Save Changes</button>

            </div>

        </form>

    `;

    openAdminModal(`Edit Subject — ${sub.code}`, body);



    document.getElementById('editSubjectForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const code = document.getElementById('editSubCode').value.trim();

        const name = document.getElementById('editSubName').value.trim();

        const desc = document.getElementById('editSubDesc').value.trim();



        if (!code || !name) {

            showToast("Code and Name are required", "warning");

            return;

        }



        const payload = {

            code,

            name,

            description: desc || null

        };



        try {

            await apiFetch(`/api/v1/admin/subjects/${subjectId}`, { method: 'PUT', body: JSON.stringify(payload) });

            showToast(`Subject '${code}' updated successfully`, "success");

            closeAdminModal();

            loadAcademicTab();

        } catch (err) {

            showToast(err.message || "Failed to update subject", "danger");

        }

    });

}



async function deleteSubject(id) {

    if (!confirm("Are you sure you want to delete this subject?")) return;

    try {

        await apiFetch(`/api/v1/admin/subjects/${id}`, { method: 'DELETE' });

        showToast("Subject deleted", "success");

        loadAcademicTab();

    } catch (err) {

        showToast(err.message || "Failed to delete subject", "danger");

    }

}



// ----------------------------------------------------

// ----------------------------------------------------

// TAB 5: TIMETABLE & PERIODS

// ----------------------------------------------------

const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];



async function loadTimetableTab() {

    try {

        const [periods, classes, subjects, faculty] = await Promise.all([

            apiFetch('/api/v1/admin/periods'),

            apiFetch('/api/v1/admin/classes'),

            apiFetch('/api/v1/admin/subjects'),

            apiFetch('/api/v1/admin/faculty')

        ]);

        cachedPeriods = periods.sort((a, b) => a.period_number - b.period_number);

        cachedClasses = classes;

        cachedSubjects = subjects;

        cachedFaculty = faculty;



        // Periods Table

        const pBody = document.querySelector('#periodsTable tbody');

        if (periods.length === 0) {

            pBody.innerHTML = '<tr><td colspan="4" class="text-center text-muted">No periods configured.</td></tr>';

        } else {

            pBody.innerHTML = cachedPeriods.map(p => `

                <tr>

                    <td><strong>P${p.period_number}</strong></td>

                    <td>${escapeHtml(p.name)}</td>

                    <td>${formatPeriodRange(p.start_time, p.end_time)}</td>

                    <td>

                        <button class="btn btn-sm btn-outline-danger" onclick="deletePeriod(${p.id})"><i class="fa-solid fa-trash"></i></button>

                    </td>

                </tr>

            `).join('');

        }



        // Timetable Class Dropdown

        const select = document.getElementById('timetableClassSelect');

        const prevSelected = select ? select.value : '';

        if (classes.length === 0) {

            select.innerHTML = '<option value="">No classes found</option>';

        } else {

            select.innerHTML = classes.map(c => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join('');

            if (prevSelected && classes.some(c => c.id == prevSelected)) {

                select.value = prevSelected;

            } else {

                select.value = classes[0].id;

            }

        }



        await renderTimetableGrid();

    } catch (e) {

        showToast("Failed to load timetable configuration", "danger");

    }

}



function togglePeriodsCollapse() {

    const p = document.getElementById('periodsConfigPanel');

    if (p) p.classList.toggle('hidden');

}



async function renderTimetableGrid() {

    const select = document.getElementById('timetableClassSelect');

    const classId = select ? select.value : null;

    const container = document.getElementById('timetableGridContainer');

    if (!classId || !container) {

        if (container) container.innerHTML = '<p class="text-center text-muted p-4">Select a class section to view and edit its timetable.</p>';

        return;

    }



    try {

        const [entries, periods] = await Promise.all([

            apiFetch(`/api/v1/admin/timetable?class_id=${classId}`),

            cachedPeriods && cachedPeriods.length ? Promise.resolve(cachedPeriods) : apiFetch('/api/v1/admin/periods')

        ]);

        cachedTimetable = entries;

        cachedPeriods = periods.sort((a, b) => a.period_number - b.period_number);



        if (cachedPeriods.length === 0) {

            container.innerHTML = '<p class="text-center text-muted p-4">No periods configured. Please add period timings first.</p>';

            return;

        }



        // Build Map: day -> period_id -> entry

        const entryMap = {};

        entries.forEach(e => {

            const dayKey = e.day_of_week;

            if (!entryMap[dayKey]) entryMap[dayKey] = {};

            entryMap[dayKey][e.period_id] = e;

        });



        let html = '<table class="timetable-grid-table"><thead><tr><th>Day</th>';

        cachedPeriods.forEach(p => {

            html += `

                <th>

                    <span class="th-pnum">P${p.period_number} (${escapeHtml(p.name)})</span>

                    <span class="th-timing">${formatPeriodRange(p.start_time, p.end_time)}</span>

                </th>

            `;

        });

        html += '</tr></thead><tbody>';



        WEEKDAYS.forEach(day => {

            html += `<tr><td class="day-col">${day.toUpperCase().substring(0, 3)}<br><small class="text-muted">${day}</small></td>`;

            cachedPeriods.forEach(p => {

                const entry = entryMap[day] ? entryMap[day][p.id] : null;

                if (entry) {

                    const isPending = !entry.faculty_name || entry.faculty_name === 'Faculty assignment pending' || entry.faculty_name.toLowerCase().includes('pending');

                    const facDisplay = isPending

                        ? '<span class="slot-faculty pending"><i class="fa-solid fa-clock-rotate-left"></i> Faculty pending</span>'

                        : `<span class="slot-faculty"><i class="fa-solid fa-user-check"></i> ${escapeHtml(entry.faculty_name)}</span>`;



                    const roomDisplay = entry.room ? `<div class="slot-room"><i class="fa-solid fa-location-dot"></i> ${escapeHtml(entry.room)}</div>` : '';



                    html += `

                        <td class="slot-cell" id="slot_${entry.id}">

                            <div class="slot-card-inner">

                                <div class="slot-header">

                                    <span class="slot-code">${escapeHtml(entry.subject_code || '-')}</span>

                                    <small class="slot-time text-muted">${formatTime12(p.start_time)}</small>

                                </div>

                                <div class="slot-name" title="${escapeHtml(entry.subject_name || '')}">${escapeHtml(entry.subject_name || '')}</div>

                                ${facDisplay}

                                ${roomDisplay}

                                <div class="slot-actions">

                                    <button class="btn-slot-action" title="Edit Slot" onclick="openEditTimetableModal(${entry.id})"><i class="fa-solid fa-pen"></i></button>

                                    <button class="btn-slot-action" title="Move Slot" onclick="openMoveTimetableModal(${entry.id})"><i class="fa-solid fa-arrows-up-down-left-right"></i></button>

                                    <button class="btn-slot-action" title="Duplicate Slot" onclick="openDuplicateTimetableModal(${entry.id})"><i class="fa-solid fa-copy"></i></button>

                                    <button class="btn-slot-action act-delete" title="Clear Slot" onclick="confirmDeleteTimetableEntry(${entry.id})"><i class="fa-solid fa-trash"></i></button>

                                </div>

                            </div>

                        </td>

                    `;

                } else {

                    html += `

                        <td class="slot-cell">

                            <div class="slot-empty" onclick="openCreateTimetableModalFor('${day}', ${p.id})">

                                <button class="btn-add-empty"><i class="fa-solid fa-plus"></i> Add</button>

                            </div>

                        </td>

                    `;

                }

            });

            html += '</tr>';

        });



        html += '</tbody></table>';

        container.innerHTML = html;



    } catch (e) {

        container.innerHTML = `<p class="text-center text-danger p-4">Error loading timetable: ${escapeHtml(e.message || '')}</p>`;

    }

}



function openCreateTimetableModalFor(day, periodId) {

    openCreateTimetableModal(day, periodId);

}




async function checkTimetableConflictLive(classId, dayOfWeek, periodId, facultyId, excludeEntryId, alertBoxId, submitBtnId) {
    const alertBox = document.getElementById(alertBoxId);
    const submitBtn = document.getElementById(submitBtnId);
    if (!alertBox) return;

    if (!classId || !dayOfWeek || !periodId) {
        alertBox.style.display = 'none';
        alertBox.innerHTML = '';
        if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.title = '';
        }
        return;
    }

    try {
        let url = `/api/v1/admin/timetable/check-conflict?class_id=${classId}&day_of_week=${encodeURIComponent(dayOfWeek)}&period_id=${periodId}`;
        if (facultyId && parseInt(facultyId) > 0) {
            url += `&faculty_id=${parseInt(facultyId)}`;
        }
        if (excludeEntryId) {
            url += `&exclude_entry_id=${excludeEntryId}`;
        }

        const res = await apiFetch(url);
        if (res && res.has_conflict) {
            alertBox.style.display = 'block';
            alertBox.innerHTML = `
                <div style="display: flex; align-items: flex-start; gap: 10px;">
                    <i class="fa-solid fa-triangle-exclamation" style="font-size: 1.4rem; color: #dc3545; margin-top: 2px;"></i>
                    <div style="flex: 1;">
                        <div style="font-weight: 700; color: #dc3545; font-size: 0.95rem;">⚠ ${escapeHtml(res.warning_title || 'Scheduling Conflict Alert')}</div>
                        <div style="margin-top: 4px; color: #212529; font-size: 0.88rem; line-height: 1.4;">
                            ${escapeHtml(res.warning_message || 'This assignment conflicts with an existing schedule.')}
                        </div>
                        <div style="margin-top: 6px; font-size: 0.8rem; color: #6c757d;">
                            <strong>Conflict Type:</strong> ${escapeHtml(res.conflict_type || 'Double Booking')} &bull;
                            <strong>Day:</strong> ${escapeHtml(dayOfWeek)} &bull;
                            <strong>Slot:</strong> ${escapeHtml(res.period_name || '')} (${escapeHtml(res.start_time || '')} - ${escapeHtml(res.end_time || '')})
                        </div>
                    </div>
                </div>
            `;
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.title = "Cannot save while a scheduling conflict exists.";
            }
        } else {
            alertBox.style.display = 'none';
            alertBox.innerHTML = '';
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.title = '';
            }
        }
    } catch (err) {
        console.warn("Live conflict check warning:", err);
    }
}

async function openCreateTimetableModal(prefilledDay = '', prefilledPeriodId = null) {

    try {

        const [classes, subjects, faculty, periods] = await Promise.all([

            cachedClasses && cachedClasses.length ? Promise.resolve(cachedClasses) : apiFetch('/api/v1/admin/classes'),

            cachedSubjects && cachedSubjects.length ? Promise.resolve(cachedSubjects) : apiFetch('/api/v1/admin/subjects'),

            cachedFaculty && cachedFaculty.length ? Promise.resolve(cachedFaculty) : apiFetch('/api/v1/admin/faculty'),

            cachedPeriods && cachedPeriods.length ? Promise.resolve(cachedPeriods) : apiFetch('/api/v1/admin/periods')

        ]);



        const selectedClassId = document.getElementById('timetableClassSelect') ? document.getElementById('timetableClassSelect').value : (classes[0] ? classes[0].id : '');



        const classOptions = classes.map(c => `<option value="${c.id}" ${c.id == selectedClassId ? 'selected' : ''}>${escapeHtml(c.name)}</option>`).join('');

        const dayOptions = WEEKDAYS.map(d => `<option value="${d}" ${d === prefilledDay ? 'selected' : ''}>${d}</option>`).join('');

        const periodOptions = periods.sort((a, b) => a.period_number - b.period_number).map(p => `

            <option value="${p.id}" ${p.id == prefilledPeriodId ? 'selected' : ''}>P${p.period_number}: ${escapeHtml(p.name)} (${formatPeriodRange(p.start_time, p.end_time)})</option>

        `).join('');

        const subjectOptions = subjects.map(s => `<option value="${s.id}">${escapeHtml(s.code)} – ${escapeHtml(s.name)}</option>`).join('');

        const activeFaculty = faculty.filter(f => f.is_active !== false);

        const facultyOptions = `<option value="">-- Faculty assignment pending (Unassigned) --</option>` +

            activeFaculty.map(f => `<option value="${f.id}">${escapeHtml(f.full_name)} (${escapeHtml(f.employee_id)})</option>`).join('');



        const body = `

            <form id="createTimetableForm">
                <div id="ttConflictAlertBox" class="tt-conflict-alert" style="display:none;" role="alert"></div>

                <div class="form-group">

                    <label>Class Section *</label>

                    <select id="ttClassId" class="form-control" required>

                        ${classOptions}

                    </select>

                </div>

                <div class="form-row-2">

                    <div class="form-group">

                        <label>Day of Week *</label>

                        <select id="ttDay" class="form-control" required>

                            ${dayOptions}

                        </select>

                    </div>

                    <div class="form-group">

                        <label>Period Slot *</label>

                        <select id="ttPeriodId" class="form-control" required>

                            ${periodOptions}

                        </select>

                    </div>

                </div>

                <div class="form-group">

                    <label>Subject *</label>

                    <select id="ttSubjectId" class="form-control" required>

                        ${subjectOptions}

                    </select>

                </div>

                <div class="form-group">

                    <label>Assigned Faculty</label>

                    <select id="ttFacultyId" class="form-control">

                        ${facultyOptions}

                    </select>

                    <small class="text-muted">Select active faculty or leave as pending assignment.</small>

                </div>

                <div class="form-group">

                    <label>Room / Hall (Optional)</label>

                    <input type="text" id="ttRoom" class="form-control" placeholder="e.g. Lab 3, Hall 204">

                </div>

                <button type="submit" id="ttSubmitBtn" class="btn btn-success btn-block mt-3"><i class="fa-solid fa-plus"></i> Add Timetable Slot</button>

            </form>

        `;



        openAdminModal("Add Timetable Slot", body);

        const checkCreateConflict = () => {
            const cId = document.getElementById('ttClassId') ? document.getElementById('ttClassId').value : null;
            const d = document.getElementById('ttDay') ? document.getElementById('ttDay').value : null;
            const pId = document.getElementById('ttPeriodId') ? document.getElementById('ttPeriodId').value : null;
            const fVal = document.getElementById('ttFacultyId') ? document.getElementById('ttFacultyId').value : null;
            checkTimetableConflictLive(cId, d, pId, fVal, null, 'ttConflictAlertBox', 'ttSubmitBtn');
        };

        ['ttClassId', 'ttDay', 'ttPeriodId', 'ttFacultyId'].forEach(id => {
            const el = document.getElementById(id);
            if (el) el.addEventListener('change', checkCreateConflict);
        });
        checkCreateConflict();



        document.getElementById('createTimetableForm').addEventListener('submit', async (e) => {

            e.preventDefault();

            const facVal = document.getElementById('ttFacultyId').value;

            const payload = {

                class_id: parseInt(document.getElementById('ttClassId').value),

                day_of_week: document.getElementById('ttDay').value,

                period_id: parseInt(document.getElementById('ttPeriodId').value),

                subject_id: parseInt(document.getElementById('ttSubjectId').value),

                faculty_id: facVal ? parseInt(facVal) : null,

                room: document.getElementById('ttRoom').value.trim() || null

            };



            try {

                await apiFetch('/api/v1/admin/timetable', { method: 'POST', body: JSON.stringify(payload) });

                showToast("Timetable slot created successfully", "success");

                closeAdminModal();

                renderTimetableGrid();

            } catch (err) {

                showToast(err.message || "Failed to create timetable slot", "danger");

            }

        });



    } catch (e) {

        showToast("Failed to prepare timetable creation modal", "danger");

    }

}



async function openEditTimetableModal(entryId) {

    const entry = cachedTimetable.find(t => t.id === entryId);

    if (!entry) {

        showToast("Entry not found in cache. Refreshing...", "warning");

        renderTimetableGrid();

        return;

    }



    try {

        const [classes, subjects, faculty, periods] = await Promise.all([

            cachedClasses && cachedClasses.length ? Promise.resolve(cachedClasses) : apiFetch('/api/v1/admin/classes'),

            cachedSubjects && cachedSubjects.length ? Promise.resolve(cachedSubjects) : apiFetch('/api/v1/admin/subjects'),

            cachedFaculty && cachedFaculty.length ? Promise.resolve(cachedFaculty) : apiFetch('/api/v1/admin/faculty'),

            cachedPeriods && cachedPeriods.length ? Promise.resolve(cachedPeriods) : apiFetch('/api/v1/admin/periods')

        ]);



        const classOptions = classes.map(c => `<option value="${c.id}" ${c.id == entry.class_id ? 'selected' : ''}>${escapeHtml(c.name)}</option>`).join('');

        const dayOptions = WEEKDAYS.map(d => `<option value="${d}" ${d.toLowerCase() === entry.day_of_week.toLowerCase() ? 'selected' : ''}>${d}</option>`).join('');

        const periodOptions = periods.sort((a, b) => a.period_number - b.period_number).map(p => `

            <option value="${p.id}" ${p.id == entry.period_id ? 'selected' : ''}>P${p.period_number}: ${escapeHtml(p.name)} (${formatPeriodRange(p.start_time, p.end_time)})</option>

        `).join('');

        const subjectOptions = subjects.map(s => `<option value="${s.id}" ${s.id == entry.subject_id ? 'selected' : ''}>${escapeHtml(s.code)} – ${escapeHtml(s.name)}</option>`).join('');

        const activeFaculty = faculty.filter(f => f.is_active !== false);

        const facultyOptions = `<option value="">-- Faculty assignment pending (Unassigned) --</option>` +

            activeFaculty.map(f => `<option value="${f.id}" ${f.id == entry.faculty_id ? 'selected' : ''}>${escapeHtml(f.full_name)} (${escapeHtml(f.employee_id)})</option>`).join('');



        const body = `

            <form id="editTimetableForm">
                <div id="editTtConflictAlertBox" class="tt-conflict-alert" style="display:none;" role="alert"></div>

                <div class="form-group">

                    <label>Class Section</label>

                    <select id="editTtClassId" class="form-control" required>

                        ${classOptions}

                    </select>

                </div>

                <div class="form-row-2">

                    <div class="form-group">

                        <label>Day of Week *</label>

                        <select id="editTtDay" class="form-control" required>

                            ${dayOptions}

                        </select>

                    </div>

                    <div class="form-group">

                        <label>Period Slot *</label>

                        <select id="editTtPeriodId" class="form-control" required>

                            ${periodOptions}

                        </select>

                    </div>

                </div>

                <div class="form-group">

                    <label>Subject *</label>

                    <select id="editTtSubjectId" class="form-control" required>

                        ${subjectOptions}

                    </select>

                </div>

                <div class="form-group">

                    <label>Assigned Faculty</label>

                    <select id="editTtFacultyId" class="form-control">

                        ${facultyOptions}

                    </select>

                </div>

                <div class="form-group">

                    <label>Room / Hall (Optional)</label>

                    <input type="text" id="editTtRoom" class="form-control" value="${escapeHtml(entry.room || '')}" placeholder="e.g. Lab 3">

                </div>

                <button type="submit" id="editTtSubmitBtn" class="btn btn-primary btn-block mt-3"><i class="fa-solid fa-floppy-disk"></i> Save Timetable Changes</button>

            </form>

        `;



        openAdminModal(`Edit Timetable Slot #${entry.id}`, body);

        const checkEditConflict = () => {
            const cId = document.getElementById('editTtClassId') ? document.getElementById('editTtClassId').value : null;
            const d = document.getElementById('editTtDay') ? document.getElementById('editTtDay').value : null;
            const pId = document.getElementById('editTtPeriodId') ? document.getElementById('editTtPeriodId').value : null;
            const fVal = document.getElementById('editTtFacultyId') ? document.getElementById('editTtFacultyId').value : null;
            checkTimetableConflictLive(cId, d, pId, fVal, entry.id, 'editTtConflictAlertBox', 'editTtSubmitBtn');
        };

        ['editTtClassId', 'editTtDay', 'editTtPeriodId', 'editTtFacultyId'].forEach(id => {
            const el = document.getElementById(id);
            if (el) el.addEventListener('change', checkEditConflict);
        });
        checkEditConflict();



        document.getElementById('editTimetableForm').addEventListener('submit', async (e) => {

            e.preventDefault();

            const facVal = document.getElementById('editTtFacultyId').value;

            const payload = {

                class_id: parseInt(document.getElementById('editTtClassId').value),

                day_of_week: document.getElementById('editTtDay').value,

                period_id: parseInt(document.getElementById('editTtPeriodId').value),

                subject_id: parseInt(document.getElementById('editTtSubjectId').value),

                faculty_id: facVal ? parseInt(facVal) : 0,

                room: document.getElementById('editTtRoom').value.trim() || null

            };



            try {

                await apiFetch(`/api/v1/admin/timetable/${entryId}`, { method: 'PUT', body: JSON.stringify(payload) });

                showToast("Timetable slot updated successfully", "success");

                closeAdminModal();

                renderTimetableGrid();

            } catch (err) {

                showToast(err.message || "Failed to update timetable slot", "danger");

            }

        });



    } catch (e) {

        showToast("Failed to prepare edit modal", "danger");

    }

}



async function openMoveTimetableModal(entryId) {

    const entry = cachedTimetable.find(t => t.id === entryId);

    if (!entry) return;



    const periods = cachedPeriods || [];

    const dayOptions = WEEKDAYS.map(d => `<option value="${d}" ${d.toLowerCase() === entry.day_of_week.toLowerCase() ? 'selected' : ''}>${d}</option>`).join('');

    const periodOptions = periods.sort((a, b) => a.period_number - b.period_number).map(p => `

        <option value="${p.id}" ${p.id == entry.period_id ? 'selected' : ''}>P${p.period_number}: ${escapeHtml(p.name)} (${formatPeriodRange(p.start_time, p.end_time)})</option>

    `).join('');



    const body = `

        <form id="moveTimetableForm">

            <p class="text-muted mb-3">Move <strong>${escapeHtml(entry.subject_code || '')}</strong> slot to a different day and period.</p>

            <div class="form-group">

                <label>Target Day of Week *</label>

                <select id="moveTargetDay" class="form-control" required>

                    ${dayOptions}

                </select>

            </div>

            <div class="form-group">

                <label>Target Period Slot *</label>

                <select id="moveTargetPeriod" class="form-control" required>

                    ${periodOptions}

                </select>

            </div>

            <button type="submit" class="btn btn-primary btn-block mt-3"><i class="fa-solid fa-arrows-up-down-left-right"></i> Move Slot</button>

        </form>

    `;



    openAdminModal("Move Timetable Slot", body);



    document.getElementById('moveTimetableForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const payload = {

            target_day_of_week: document.getElementById('moveTargetDay').value,

            target_period_id: parseInt(document.getElementById('moveTargetPeriod').value)

        };



        try {

            await apiFetch(`/api/v1/admin/timetable/${entryId}/move`, { method: 'POST', body: JSON.stringify(payload) });

            showToast("Timetable slot moved successfully", "success");

            closeAdminModal();

            renderTimetableGrid();

        } catch (err) {

            showToast(err.message || "Failed to move slot. Slot may already be occupied.", "danger");

        }

    });

}



async function openDuplicateTimetableModal(entryId) {

    const entry = cachedTimetable.find(t => t.id === entryId);

    if (!entry) return;



    const periods = cachedPeriods || [];

    const dayOptions = WEEKDAYS.map(d => `<option value="${d}">${d}</option>`).join('');

    const periodOptions = periods.sort((a, b) => a.period_number - b.period_number).map(p => `

        <option value="${p.id}">P${p.period_number}: ${escapeHtml(p.name)} (${formatPeriodRange(p.start_time, p.end_time)})</option>

    `).join('');



    const body = `

        <form id="dupTimetableForm">

            <p class="text-muted mb-3">Copy <strong>${escapeHtml(entry.subject_code || '')}</strong> (Faculty: ${escapeHtml(entry.faculty_name || 'Pending')}) into an additional day & period slot.</p>

            <div class="form-group">

                <label>Target Day of Week *</label>

                <select id="dupTargetDay" class="form-control" required>

                    ${dayOptions}

                </select>

            </div>

            <div class="form-group">

                <label>Target Period Slot *</label>

                <select id="dupTargetPeriod" class="form-control" required>

                    ${periodOptions}

                </select>

            </div>

            <button type="submit" class="btn btn-success btn-block mt-3"><i class="fa-solid fa-copy"></i> Duplicate Slot</button>

        </form>

    `;



    openAdminModal("Duplicate Timetable Slot", body);



    document.getElementById('dupTimetableForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const payload = {

            target_day_of_week: document.getElementById('dupTargetDay').value,

            target_period_id: parseInt(document.getElementById('dupTargetPeriod').value)

        };



        try {

            await apiFetch(`/api/v1/admin/timetable/${entryId}/duplicate`, { method: 'POST', body: JSON.stringify(payload) });

            showToast("Timetable slot duplicated successfully", "success");

            closeAdminModal();

            renderTimetableGrid();

        } catch (err) {

            showToast(err.message || "Failed to duplicate slot. Target slot may already be occupied.", "danger");

        }

    });

}



async function confirmDeleteTimetableEntry(id) {

    if (!confirm("Are you sure you want to remove/clear this timetable slot?")) return;

    try {

        await apiFetch(`/api/v1/admin/timetable/${id}`, { method: 'DELETE' });

        showToast("Timetable slot removed", "success");

        renderTimetableGrid();

    } catch (err) {

        showToast(err.message || "Failed to delete timetable entry", "danger");

    }

}



async function confirmResetDevTimetable() {

    const select = document.getElementById('timetableClassSelect');

    const selectedClassId = select ? select.value : '';

    const selectedClassName = select && select.options[select.selectedIndex] ? select.options[select.selectedIndex].text : 'the selected class';



    const confirmed = confirm(

        `RESET DEVELOPMENT TIMETABLE:\n\n` +

        `Are you sure you want to reset the timetable for ${selectedClassName} to the temporary development schedule (42 periods Monday–Saturday)?\n\n` +

        `This will restore temporary faculty assignments and slots. Existing attendance records will remain preserved.`

    );

    if (!confirmed) return;



    try {

        const url = selectedClassId ? `/api/v1/admin/timetable/reset-dev?class_id=${selectedClassId}` : '/api/v1/admin/timetable/reset-dev';

        const res = await apiFetch(url, { method: 'POST' });

        showToast(res.message || "Development timetable reset complete", "success");

        loadTimetableTab();

    } catch (err) {

        showToast(err.message || "Failed to reset development timetable", "danger");

    }

}





function openCreatePeriodModal() {

    const body = `

        <form id="createPeriodForm">

            <div class="form-group">

                <label>Period Number *</label>

                <input type="number" id="pNum" class="form-control" required min="1" max="20" placeholder="1">

            </div>

            <div class="form-group">

                <label>Period Name *</label>

                <input type="text" id="pName" class="form-control" required placeholder="Period 1">

            </div>

            <div class="form-row-2">

                <div class="form-group">

                    <label>Start Time (HH:MM) *</label>

                    <input type="text" id="pStart" class="form-control" required placeholder="09:10">

                </div>

                <div class="form-group">

                    <label>End Time (HH:MM) *</label>

                    <input type="text" id="pEnd" class="form-control" required placeholder="10:00">

                </div>

            </div>

            <button type="submit" class="btn btn-primary btn-block mt-3">Add Period</button>

        </form>

    `;

    openAdminModal("Add Period Timing", body);



    document.getElementById('createPeriodForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const payload = {

            period_number: parseInt(document.getElementById('pNum').value),

            name: document.getElementById('pName').value.trim(),

            start_time: document.getElementById('pStart').value.trim(),

            end_time: document.getElementById('pEnd').value.trim()

        };



        try {

            await apiFetch('/api/v1/admin/periods', { method: 'POST', body: JSON.stringify(payload) });

            showToast("Period added successfully", "success");

            closeAdminModal();

            loadTimetableTab();

        } catch (err) {

            showToast(err.message || "Period timing overlaps with existing period", "danger");

        }

    });

}



async function deletePeriod(id) {

    if (!confirm("Are you sure you want to delete this period?")) return;

    try {

        await apiFetch(`/api/v1/admin/periods/${id}`, { method: 'DELETE' });

        showToast("Period deleted", "success");

        loadTimetableTab();

    } catch (err) {

        showToast(err.message || "Failed to delete period", "danger");

    }

}



// ----------------------------------------------------

// TAB 6: FACULTY ASSIGNMENTS

// ----------------------------------------------------

let cachedAssignmentsList = [];

let assignmentFiltersInitialized = false;



async function loadAssignmentsTab() {

    try {

        const tbody = document.querySelector('#assignmentsTable tbody');

        tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted"><i class="fa-solid fa-spinner fa-spin me-2"></i> Loading assignments...</td></tr>';



        // Load assignments and filter options in parallel

        const [assignments, classes, subjects, faculty] = await Promise.all([

            apiFetch('/api/v1/admin/assignments'),

            apiFetch('/api/v1/admin/classes'),

            apiFetch('/api/v1/admin/subjects'),

            apiFetch('/api/v1/admin/faculty')

        ]);



        cachedAssignmentsList = assignments || [];



        // Initialize filter dropdowns

        populateAssignmentFilterDropdowns(classes, subjects, faculty);



        if (!assignmentFiltersInitialized) {

            setupAssignmentFilterListeners();

            assignmentFiltersInitialized = true;

        }



        renderAssignmentsTable();

    } catch (e) {

        showToast("Failed to load faculty assignments: " + (e.message || e), "danger");

        const tbody = document.querySelector('#assignmentsTable tbody');

        if (tbody) {

            tbody.innerHTML = '<tr><td colspan="5" class="text-center text-danger">Failed to load assignments. Please click Refresh.</td></tr>';

        }

    }

}



function populateAssignmentFilterDropdowns(classes, subjects, faculty) {

    const classSel = document.getElementById('assignmentClassFilter');

    const subSel = document.getElementById('assignmentSubjectFilter');

    const facSel = document.getElementById('assignmentFacultyFilter');



    if (classSel && classSel.options.length <= 1) {

        classes.forEach(c => {

            const opt = document.createElement('option');

            opt.value = c.id;

            opt.textContent = c.name;

            classSel.appendChild(opt);

        });

    }



    if (subSel && subSel.options.length <= 1) {

        subjects.forEach(s => {

            const opt = document.createElement('option');

            opt.value = s.id;

            opt.textContent = `${s.code} - ${s.name}`;

            subSel.appendChild(opt);

        });

    }



    if (facSel && facSel.options.length <= 1) {

        faculty.forEach(f => {

            const opt = document.createElement('option');

            opt.value = f.id;

            opt.textContent = `${f.full_name} (${f.employee_id})`;

            facSel.appendChild(opt);

        });

    }

}



function setupAssignmentFilterListeners() {

    const searchInput = document.getElementById('assignmentSearch');

    const classSel = document.getElementById('assignmentClassFilter');

    const subSel = document.getElementById('assignmentSubjectFilter');

    const facSel = document.getElementById('assignmentFacultyFilter');

    const statusSel = document.getElementById('assignmentStatusFilter');



    if (searchInput) searchInput.addEventListener('input', () => renderAssignmentsTable());

    if (classSel) classSel.addEventListener('change', () => renderAssignmentsTable());

    if (subSel) subSel.addEventListener('change', () => renderAssignmentsTable());

    if (facSel) facSel.addEventListener('change', () => renderAssignmentsTable());

    if (statusSel) statusSel.addEventListener('change', () => renderAssignmentsTable());

}



function renderAssignmentsTable() {

    const tbody = document.querySelector('#assignmentsTable tbody');

    if (!tbody) return;



    const searchTerm = (document.getElementById('assignmentSearch')?.value || '').trim().toLowerCase();

    const classFilter = document.getElementById('assignmentClassFilter')?.value;

    const subFilter = document.getElementById('assignmentSubjectFilter')?.value;

    const facFilter = document.getElementById('assignmentFacultyFilter')?.value;

    const statusFilter = document.getElementById('assignmentStatusFilter')?.value;



    let filtered = cachedAssignmentsList.filter(a => {

        if (classFilter && String(a.class_id) !== String(classFilter)) return false;

        if (subFilter && String(a.subject_id) !== String(subFilter)) return false;

        if (facFilter) {

            const facIdInt = parseInt(facFilter);

            const isPrimary = a.faculty_id === facIdInt;

            const isSecondary = a.authorized_faculty_ids && a.authorized_faculty_ids.includes(facIdInt);

            if (!isPrimary && !isSecondary) return false;

        }

        if (statusFilter !== '') {

            const isAssn = !!(a.faculty_id || (a.authorized_faculty_ids && a.authorized_faculty_ids.length > 0));

            if (statusFilter === 'true' && !isAssn) return false;

            if (statusFilter === 'false' && isAssn) return false;

        }

        if (searchTerm) {

            const corpus = [

                a.class_name,

                a.subject_code,

                a.subject_name,

                a.faculty_name,

                a.primary_faculty_name,

                ...(a.authorized_faculty_names || [])

            ].filter(Boolean).join(' ').toLowerCase();

            if (!corpus.includes(searchTerm)) return false;

        }

        return true;

    });



    if (filtered.length === 0) {

        tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">No matching faculty assignments found.</td></tr>';

        return;

    }



    let html = '';

    filtered.forEach(a => {

        const clsName = a.class_name || `Class #${a.class_id}`;

        const subCode = a.subject_code || `Sub #${a.subject_id}`;

        const subName = a.subject_name || '-';

        const isAssigned = !!(a.faculty_id || (a.authorized_faculty_ids && a.authorized_faculty_ids.length > 0));



        let facBadgeHtml = '';

        if (isAssigned) {

            const primaryName = a.primary_faculty_name || a.faculty_name || 'Assigned';

            facBadgeHtml = `<span class="badge badge-success"><i class="fa-solid fa-user-check me-1"></i> ${escapeHtml(primaryName)}</span>`;



            // Display co-faculty badges if present

            if (a.authorized_faculty_names && a.authorized_faculty_names.length > 0) {

                a.authorized_faculty_names.forEach((coName, idx) => {

                    const coId = a.authorized_faculty_ids[idx];

                    if (coId !== a.faculty_id) {

                        facBadgeHtml += ` <span class="badge badge-info ms-1" title="Co-Faculty"><i class="fa-solid fa-users me-1"></i> ${escapeHtml(coName)}</span>`;

                    }

                });

            }

        } else {

            facBadgeHtml = `<span class="badge badge-warning"><i class="fa-solid fa-triangle-exclamation me-1"></i> Unassigned</span>`;

        }



        let actionButtons = '';

        if (!isAssigned) {

            actionButtons = `

                <button class="btn btn-sm btn-success me-1" title="Assign Faculty" onclick="openAssignFacultyModalFor(${a.class_id}, ${a.subject_id}, ${a.id})">

                    <i class="fa-solid fa-user-plus me-1"></i> Assign Faculty

                </button>

                <button class="btn btn-sm btn-outline-primary me-1" title="Edit Assignment" onclick="openEditAssignmentModal(${a.id})">

                    <i class="fa-solid fa-pen"></i>

                </button>

                <button class="btn btn-sm btn-outline-danger" title="Remove Assignment" onclick="openDeleteAssignmentModal(${a.id})">

                    <i class="fa-solid fa-trash"></i>

                </button>

            `;

        } else {

            actionButtons = `

                <button class="btn btn-sm btn-outline-primary me-1" title="Edit / Reassign Faculty" onclick="openEditAssignmentModal(${a.id})">

                    <i class="fa-solid fa-pen me-1"></i> Edit

                </button>

                <button class="btn btn-sm btn-outline-danger" title="Remove Assignment" onclick="openDeleteAssignmentModal(${a.id})">

                    <i class="fa-solid fa-trash"></i>

                </button>

            `;

        }



        html += `

            <tr>

                <td><strong>${escapeHtml(clsName)}</strong></td>

                <td><span class="badge badge-primary">${escapeHtml(subCode)}</span></td>

                <td>${escapeHtml(subName)}</td>

                <td>${facBadgeHtml}</td>

                <td>${actionButtons}</td>

            </tr>

        `;

    });



    tbody.innerHTML = html;

}



function openAssignFacultyModalFor(classId, subjectId, assignmentId) {

    openAssignFacultyModal(classId, subjectId, assignmentId);

}



async function openAssignFacultyModal(preClassId = null, preSubjectId = null, preAssignmentId = null) {

    try {

        const [classes, subjects, faculty] = await Promise.all([

            apiFetch('/api/v1/admin/classes'),

            apiFetch('/api/v1/admin/subjects'),

            apiFetch('/api/v1/admin/faculty')

        ]);



        const classOpts = classes.map(c => `

            <option value="${c.id}" ${preClassId && String(preClassId) === String(c.id) ? 'selected' : ''}>

                ${escapeHtml(c.name)}

            </option>

        `).join('');



        const subOpts = subjects.map(s => `

            <option value="${s.id}" ${preSubjectId && String(preSubjectId) === String(s.id) ? 'selected' : ''}>

                ${escapeHtml(s.code)} - ${escapeHtml(s.name)}

            </option>

        `).join('');



        const activeFaculty = faculty.filter(f => f.is_active !== false);

        const facOpts = activeFaculty.map(f => `

            <option value="${f.id}">${escapeHtml(f.full_name)} (${escapeHtml(f.employee_id)})</option>

        `).join('');



        const coFacBoxes = activeFaculty.map(f => `

            <label class="form-check-label me-3 mb-2" style="display: inline-block;">

                <input type="checkbox" class="form-check-input co-fac-check" value="${f.id}">

                ${escapeHtml(f.full_name)}

            </label>

        `).join('');



        const body = `

            <form id="assignFacForm">

                <div class="form-group mb-3">

                    <label class="form-label"><strong>Class Section *</strong></label>

                    <select id="asClass" class="form-control" required ${preClassId ? 'disabled' : ''}>

                        <option value="">Select Class Section</option>

                        ${classOpts}

                    </select>

                    ${preClassId ? `<input type="hidden" id="asClassHidden" value="${preClassId}">` : ''}

                </div>

                <div class="form-group mb-3">

                    <label class="form-label"><strong>Subject *</strong></label>

                    <select id="asSub" class="form-control" required ${preSubjectId ? 'disabled' : ''}>

                        <option value="">Select Subject</option>

                        ${subOpts}

                    </select>

                    ${preSubjectId ? `<input type="hidden" id="asSubHidden" value="${preSubjectId}">` : ''}

                </div>

                <div class="form-group mb-3">

                    <label class="form-label"><strong>Primary Assigned Faculty *</strong></label>

                    <select id="asFac" class="form-control" required>

                        <option value="">Select Faculty Member</option>

                        ${facOpts}

                    </select>

                </div>

                <div class="form-group mb-3">

                    <label class="form-label"><strong>Additional Co-Faculty (Optional)</strong></label>

                    <div class="border rounded p-2" style="max-height: 120px; overflow-y: auto; background: rgba(0,0,0,0.15);">

                        ${coFacBoxes}

                    </div>

                    <small class="text-muted">Select multiple faculty members for shared or laboratory subjects.</small>

                </div>

                <div class="d-flex justify-content-end gap-2 mt-4">

                    <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>

                    <button type="submit" class="btn btn-success"><i class="fa-solid fa-check me-1"></i> Assign Faculty</button>

                </div>

            </form>

        `;



        openAdminModal(preAssignmentId ? "Assign Faculty to Subject" : "New Faculty Assignment", body);



        document.getElementById('assignFacForm').addEventListener('submit', async (e) => {

            e.preventDefault();

            const facId = parseInt(document.getElementById('asFac').value);

            if (!facId) {

                showToast("Please select a primary faculty member", "danger");

                return;

            }



            const classIdVal = preClassId || document.getElementById('asClass').value;

            const subIdVal = preSubjectId || document.getElementById('asSub').value;



            if (!classIdVal || !subIdVal) {

                showToast("Please select both class and subject", "danger");

                return;

            }



            // Gather selected co-faculty

            const coFacIds = [];

            document.querySelectorAll('.co-fac-check:checked').forEach(cb => {

                const idVal = parseInt(cb.value);

                if (idVal && !coFacIds.includes(idVal)) coFacIds.push(idVal);

            });

            // Ensure primary faculty is included in authorized list

            if (!coFacIds.includes(facId)) coFacIds.push(facId);



            const payload = {

                class_id: parseInt(classIdVal),

                subject_id: parseInt(subIdVal),

                faculty_id: facId,

                authorized_faculty_ids: coFacIds

            };



            try {

                if (preAssignmentId) {

                    await apiFetch(`/api/v1/admin/assignments/${preAssignmentId}`, {

                        method: 'PUT',

                        body: JSON.stringify(payload)

                    });

                    showToast("Faculty assigned successfully", "success");

                } else {

                    await apiFetch('/api/v1/admin/assignments', {

                        method: 'POST',

                        body: JSON.stringify(payload)

                    });

                    showToast("Faculty assignment created successfully", "success");

                }

                closeAdminModal();

                loadAssignmentsTab();

            } catch (err) {

                showToast(err.message || "Failed to assign faculty", "danger");

            }

        });

    } catch (e) {

        showToast("Failed to load options for assignment: " + (e.message || e), "danger");

    }

}



async function openEditAssignmentModal(assignmentId) {

    try {

        const assignment = cachedAssignmentsList.find(a => a.id === assignmentId);

        if (!assignment) {

            showToast("Assignment not found", "danger");

            return;

        }



        const [classes, subjects, faculty] = await Promise.all([

            apiFetch('/api/v1/admin/classes'),

            apiFetch('/api/v1/admin/subjects'),

            apiFetch('/api/v1/admin/faculty')

        ]);



        const classOpts = classes.map(c => `

            <option value="${c.id}" ${assignment.class_id === c.id ? 'selected' : ''}>${escapeHtml(c.name)}</option>

        `).join('');



        const subOpts = subjects.map(s => `

            <option value="${s.id}" ${assignment.subject_id === s.id ? 'selected' : ''}>${escapeHtml(s.code)} - ${escapeHtml(s.name)}</option>

        `).join('');



        const activeFaculty = faculty.filter(f => f.is_active !== false);

        const facOpts = activeFaculty.map(f => `

            <option value="${f.id}" ${assignment.faculty_id === f.id ? 'selected' : ''}>${escapeHtml(f.full_name)} (${escapeHtml(f.employee_id)})</option>

        `).join('');



        const currentAuthIds = assignment.authorized_faculty_ids || [];

        const coFacBoxes = activeFaculty.map(f => `

            <label class="form-check-label me-3 mb-2" style="display: inline-block;">

                <input type="checkbox" class="form-check-input edit-co-fac-check" value="${f.id}" ${currentAuthIds.includes(f.id) ? 'checked' : ''}>

                ${escapeHtml(f.full_name)}

            </label>

        `).join('');



        const body = `

            <form id="editFacForm">

                <div class="form-group mb-3">

                    <label class="form-label"><strong>Class Section *</strong></label>

                    <select id="editAsClass" class="form-control" required>

                        ${classOpts}

                    </select>

                </div>

                <div class="form-group mb-3">

                    <label class="form-label"><strong>Subject *</strong></label>

                    <select id="editAsSub" class="form-control" required>

                        ${subOpts}

                    </select>

                </div>

                <div class="form-group mb-3">

                    <label class="form-label"><strong>Primary Assigned Faculty</strong></label>

                    <select id="editAsFac" class="form-control">

                        <option value="">-- Unassigned (Pending) --</option>

                        ${facOpts}

                    </select>

                    <small class="text-muted">Select a faculty member or leave as Unassigned.</small>

                </div>

                <div class="form-group mb-3">

                    <label class="form-label"><strong>Additional Co-Faculty</strong></label>

                    <div class="border rounded p-2" style="max-height: 120px; overflow-y: auto; background: rgba(0,0,0,0.15);">

                        ${coFacBoxes}

                    </div>

                </div>

                ${assignment.timetable_count > 0 ? `

                    <div class="alert alert-info py-2 small mb-3">

                        <i class="fa-solid fa-calendar-days me-1"></i>

                        This assignment is referenced by <strong>${assignment.timetable_count} timetable slot(s)</strong>. Timetable entries will automatically reflect the updated faculty.

                    </div>

                ` : ''}

                <div class="d-flex justify-content-end gap-2 mt-4">

                    <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>

                    <button type="submit" class="btn btn-primary"><i class="fa-solid fa-floppy-disk me-1"></i> Save Changes</button>

                </div>

            </form>

        `;



        openAdminModal(`Edit Faculty Assignment — ${escapeHtml(assignment.subject_code || '')}`, body);



        document.getElementById('editFacForm').addEventListener('submit', async (e) => {

            e.preventDefault();

            const facVal = document.getElementById('editAsFac').value;

            const facId = facVal ? parseInt(facVal) : null;



            const coFacIds = [];

            document.querySelectorAll('.edit-co-fac-check:checked').forEach(cb => {

                const idVal = parseInt(cb.value);

                if (idVal && !coFacIds.includes(idVal)) coFacIds.push(idVal);

            });

            if (facId && !coFacIds.includes(facId)) coFacIds.push(facId);



            const payload = {

                class_id: parseInt(document.getElementById('editAsClass').value),

                subject_id: parseInt(document.getElementById('editAsSub').value),

                faculty_id: facId,

                authorized_faculty_ids: coFacIds

            };



            try {

                await apiFetch(`/api/v1/admin/assignments/${assignmentId}`, {

                    method: 'PUT',

                    body: JSON.stringify(payload)

                });

                showToast("Assignment updated successfully", "success");

                closeAdminModal();

                loadAssignmentsTab();

            } catch (err) {

                showToast(err.message || "Failed to update assignment", "danger");

            }

        });

    } catch (e) {

        showToast("Failed to load assignment details: " + (e.message || e), "danger");

    }

}



function openDeleteAssignmentModal(assignmentId) {

    const assignment = cachedAssignmentsList.find(a => a.id === assignmentId);

    if (!assignment) {

        showToast("Assignment not found", "danger");

        return;

    }



    const clsName = assignment.class_name || `Class #${assignment.class_id}`;

    const subCode = assignment.subject_code || `Sub #${assignment.subject_id}`;

    const subName = assignment.subject_name || '-';

    const facName = assignment.faculty_name || 'Unassigned';

    const ttCount = assignment.timetable_count || 0;



    const body = `

        <div class="mb-3">

            <p>Are you sure you want to remove this faculty-subject assignment?</p>

            <div class="panel-card p-3 my-3" style="background: rgba(0,0,0,0.25);">

                <div class="mb-2"><strong>Class:</strong> ${escapeHtml(clsName)}</div>

                <div class="mb-2"><strong>Subject:</strong> <span class="badge badge-primary">${escapeHtml(subCode)}</span> ${escapeHtml(subName)}</div>

                <div class="mb-2"><strong>Assigned Faculty:</strong> ${escapeHtml(facName)}</div>

                <div><strong>Timetable Slots:</strong> <span class="badge ${ttCount > 0 ? 'badge-warning' : 'badge-secondary'}">${ttCount} slot(s)</span></div>

            </div>

            ${ttCount > 0 ? `

                <div class="alert alert-warning small py-2 mb-3">

                    <i class="fa-solid fa-triangle-exclamation me-1"></i>

                    <strong>Referential Safety Rule:</strong> Deleting an assignment with active timetable slots or class sessions is guarded by referential integrity. If historical attendance records exist, deletion is safely blocked.

                </div>

            ` : ''}

        </div>

        <div class="d-flex justify-content-end gap-2">

            <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>

            <button type="button" class="btn btn-danger" onclick="executeDeleteAssignment(${assignmentId})">

                <i class="fa-solid fa-trash me-1"></i> Remove Assignment

            </button>

        </div>

    `;



    openAdminModal("Remove Faculty Assignment", body);

}



async function executeDeleteAssignment(assignmentId) {

    try {

        await apiFetch(`/api/v1/admin/assignments/${assignmentId}`, { method: 'DELETE' });

        showToast("Faculty assignment removed successfully", "success");

        closeAdminModal();

        loadAssignmentsTab();

    } catch (err) {

        showToast(err.message || "Failed to delete assignment", "danger");

    }

}



// ----------------------------------------------------

// TAB 7: POLICY & SYSTEM SETTINGS

// ----------------------------------------------------
// Attendance Policy & System Settings
// ----------------------------------------------------
let activePolicyData = null;

async function loadSettingsTab() {
    try {
        const [policy, authSys, aiSys] = await Promise.all([
            apiFetch('/api/v1/admin/settings/attendance-policy'),
            apiFetch('/api/v1/admin/settings/auth'),
            apiFetch('/api/v1/admin/settings/ai')
        ]);

        activePolicyData = policy;

        // Populate simplified percentage settings
        if (document.getElementById('policyDayPresentGain')) {
            document.getElementById('policyDayPresentGain').value = policy.day_present_gain != null ? policy.day_present_gain : 10.0;
        }
        if (document.getElementById('policyDayAbsentLoss')) {
            document.getElementById('policyDayAbsentLoss').value = policy.day_absent_loss != null ? policy.day_absent_loss : 10.0;
        }
        if (document.getElementById('policyMinPct')) {
            document.getElementById('policyMinPct').value = policy.minimum_percentage != null ? policy.minimum_percentage : 75.0;
        }

        // Advanced Settings (inside collapsed details)
        if (document.getElementById('policyCalcMode')) {
            document.getElementById('policyCalcMode').value = (policy.calculation_mode === 'IMPACT_BASED') ? 'IMPACT_BASED' : 'RECORD_BASED';
        }
        if (document.getElementById('policyODCalcMode')) {
            document.getElementById('policyODCalcMode').value = policy.od_calculation_mode || 'COUNT_AS_PRESENT';
        }
        if (document.getElementById('policyUnmarkedBehavior')) {
            document.getElementById('policyUnmarkedBehavior').value = policy.unmarked_behavior || 'NOT_ENTERED';
        }
        if (document.getElementById('policyLeaveCalcMode')) {
            document.getElementById('policyLeaveCalcMode').value = policy.leave_calculation_mode || 'ABSENT';
        }
        if (document.getElementById('policyExcludeNoClass')) {
            document.getElementById('policyExcludeNoClass').checked = policy.exclude_no_class !== false;
        }
        if (document.getElementById('policyExcludeSuspended')) {
            document.getElementById('policyExcludeSuspended').checked = policy.exclude_suspended !== false;
        }

        handleMinPctInput();
        handleCalcModeChange();

        // System Auth
        if (document.getElementById('settingFacultyAuth')) {
            document.getElementById('settingFacultyAuth').value = authSys['auth.faculty_login_method'] || 'USERNAME';
        }
        if (document.getElementById('settingStudentAuth')) {
            document.getElementById('settingStudentAuth').value = authSys['auth.student_login_method'] || 'REGISTER_NUMBER';
        }
        if (document.getElementById('settingMaxFailed')) {
            document.getElementById('settingMaxFailed').value = authSys['auth.max_failed_attempts'] != null ? authSys['auth.max_failed_attempts'] : 5;
        }
        if (document.getElementById('settingLockMins')) {
            document.getElementById('settingLockMins').value = authSys['auth.lock_duration_minutes'] != null ? authSys['auth.lock_duration_minutes'] : 30;
        }

        // System AI
        if (document.getElementById('settingAIThreshold')) {
            document.getElementById('settingAIThreshold').value = aiSys['ai.recognition_threshold'] != null ? aiSys['ai.recognition_threshold'] : 0.45;
        }
        const validPerfModes = ['BALANCED', 'ACCURACY', 'SPEED'];
        const perfMode = validPerfModes.includes(aiSys['ai.performance_mode']) ? aiSys['ai.performance_mode'] : 'BALANCED';
        if (document.getElementById('settingAIPerf')) {
            document.getElementById('settingAIPerf').value = perfMode;
        }

    } catch (e) {
        showToast("Failed to load system settings", "danger");
    }
}

function handleMinPctInput() {
    const minInput = document.getElementById('policyMinPct');
    const val = minInput ? (parseFloat(minInput.value) || 75.0) : 75.0;
    const d1 = document.getElementById('lblMinDisplay');
    const d2 = document.getElementById('lblMinDisplay2');
    if (d1) d1.textContent = val;
    if (d2) d2.textContent = val;
}

function handleCalcModeChange() {
    const modeSel = document.getElementById('policyCalcMode');
    const mode = modeSel ? modeSel.value : 'RECORD_BASED';
    const badge = document.getElementById('lblCurrentCalcMode');
    const desc = document.getElementById('policyRuleSummaryDesc');

    if (mode === 'IMPACT_BASED') {
        if (badge) {
            badge.textContent = 'Daily Gain / Loss Policy';
            badge.className = 'badge bg-warning text-dark';
        }
        if (desc) {
            const gain = document.getElementById('policyDayPresentGain') ? (parseFloat(document.getElementById('policyDayPresentGain').value) || 10.0) : 10.0;
            const loss = document.getElementById('policyDayAbsentLoss') ? (parseFloat(document.getElementById('policyDayAbsentLoss').value) || 10.0) : 10.0;
            desc.innerHTML = `<strong>Daily Gain / Loss Policy</strong>: Evaluated chronologically from a baseline of <strong>100.0%</strong>. Each qualified present day adds <strong>+${gain}%</strong>; each absent day deducts <strong>-${loss}%</strong>. Attendance is clamped strictly between <strong>0.0%</strong> and <strong>100.0%</strong>.`;
        }
    } else {
        if (badge) {
            badge.textContent = 'Standard Attendance Ratio';
            badge.className = 'badge bg-secondary';
        }
        if (desc) {
            desc.innerHTML = `<strong>Standard Attendance Percentage</strong> = (Eligible Units Attended ÷ Total Scheduled Eligible Units) &times; 100%. Attendance percentages are mathematically constrained between <strong>0.0%</strong> and <strong>100.0%</strong>. Cancelled classes, suspended periods, and unmarked sessions are never counted as absences.`;
        }
    }
}

// Backward compatibility alias
function updatePolicyLivePreview() {
    handleMinPctInput();
    handleCalcModeChange();
}

let isSavingPolicy = false;

async function handleSavePolicy(e) {
    if (e && e.preventDefault) e.preventDefault();
    if (isSavingPolicy) return;

    const gainInput = document.getElementById('policyDayPresentGain');
    const lossInput = document.getElementById('policyDayAbsentLoss');
    const minInput = document.getElementById('policyMinPct');

    const dayGain = parseFloat(gainInput ? gainInput.value : 10.0);
    const dayLoss = parseFloat(lossInput ? lossInput.value : 10.0);
    const minPct = parseFloat(minInput ? minInput.value : 75.0);

    // Validation
    if (isNaN(dayGain) || dayGain < 0 || dayGain > 100) {
        showToast("Attendance gained per present day must be a percentage between 0% and 100%", "danger");
        if (gainInput) gainInput.focus();
        return;
    }
    if (isNaN(dayLoss) || dayLoss < 0 || dayLoss > 100) {
        showToast("Attendance lost per absent day must be a percentage between 0% and 100%", "danger");
        if (lossInput) lossInput.focus();
        return;
    }
    if (isNaN(minPct) || minPct < 0 || minPct > 100) {
        showToast("Minimum required attendance must be a percentage between 0% and 100%", "danger");
        if (minInput) minInput.focus();
        return;
    }

    isSavingPolicy = true;
    const submitBtn = document.getElementById('btnSavePolicy');
    const origHtml = submitBtn ? submitBtn.innerHTML : '';
    if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-2"></i> Saving Settings...';
    }

    const feedbackEl = document.getElementById('policySaveFeedback');
    if (feedbackEl) {
        feedbackEl.style.display = 'none';
    }

    try {
        const payload = {
            day_present_gain: dayGain,
            day_absent_loss: dayLoss,
            period_present_gain: Math.round((dayGain / 7.0) * 100) / 100,
            period_absent_loss: Math.round((dayLoss / 7.0) * 100) / 100,
            minimum_percentage: minPct,
            warning_threshold: minPct,
            critical_threshold: Math.max(0.0, minPct - 10.0),
            calculation_mode: document.getElementById('policyCalcMode') ? document.getElementById('policyCalcMode').value : 'RECORD_BASED',
            calculation_unit: 'PERIOD',
            od_calculation_mode: document.getElementById('policyODCalcMode') ? document.getElementById('policyODCalcMode').value : 'COUNT_AS_PRESENT',
            unmarked_behavior: document.getElementById('policyUnmarkedBehavior') ? document.getElementById('policyUnmarkedBehavior').value : 'NOT_ENTERED',
            leave_calculation_mode: document.getElementById('policyLeaveCalcMode') ? document.getElementById('policyLeaveCalcMode').value : 'ABSENT',
            exclude_no_class: document.getElementById('policyExcludeNoClass') ? document.getElementById('policyExcludeNoClass').checked : true,
            exclude_suspended: document.getElementById('policyExcludeSuspended') ? document.getElementById('policyExcludeSuspended').checked : true,
            od_enabled: true,
            od_faculty_can_mark: true,
        };

        const updated = await apiFetch('/api/v1/admin/settings/attendance-policy', {
            method: 'PUT',
            body: JSON.stringify(payload)
        });

        activePolicyData = updated;
        showToast("Attendance settings saved successfully and enforced across all portals.", "success");

        if (feedbackEl) {
            feedbackEl.className = "text-sm text-success font-weight-bold";
            feedbackEl.innerHTML = '<i class="fa-solid fa-circle-check mr-1"></i> Attendance settings saved & active across all portals';
            feedbackEl.style.display = 'block';
            setTimeout(() => { if (feedbackEl) feedbackEl.style.display = 'none'; }, 5000);
        }

        handleMinPctInput();
        handleCalcModeChange();

    } catch (err) {
        showToast(err.message || "Failed to save attendance settings", "danger");
        if (feedbackEl) {
            feedbackEl.className = "text-sm text-danger font-weight-bold";
            feedbackEl.innerHTML = `<i class="fa-solid fa-triangle-exclamation mr-1"></i> ${err.message || "Save failed"}`;
            feedbackEl.style.display = 'block';
        }
    } finally {
        isSavingPolicy = false;
        if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = origHtml;
        }
    }
}

function resetPolicyDefaults() {
    if (!confirm("Reset attendance settings to standard institutional defaults?\n\n• Attendance gained per present day: +10%\n• Attendance lost per absent day: -10%\n• Minimum attendance required: 75%\n• Calculation Method: Standard Attendance Ratio")) {
        return;
    }
    if (document.getElementById('policyDayPresentGain')) document.getElementById('policyDayPresentGain').value = 10.0;
    if (document.getElementById('policyDayAbsentLoss')) document.getElementById('policyDayAbsentLoss').value = 10.0;
    if (document.getElementById('policyMinPct')) document.getElementById('policyMinPct').value = 75.0;

    if (document.getElementById('policyCalcMode')) document.getElementById('policyCalcMode').value = 'RECORD_BASED';
    if (document.getElementById('policyODCalcMode')) document.getElementById('policyODCalcMode').value = 'COUNT_AS_PRESENT';
    if (document.getElementById('policyUnmarkedBehavior')) document.getElementById('policyUnmarkedBehavior').value = 'NOT_ENTERED';
    if (document.getElementById('policyLeaveCalcMode')) document.getElementById('policyLeaveCalcMode').value = 'ABSENT';
    if (document.getElementById('policyExcludeNoClass')) document.getElementById('policyExcludeNoClass').checked = true;
    if (document.getElementById('policyExcludeSuspended')) document.getElementById('policyExcludeSuspended').checked = true;

    handleMinPctInput();
    handleCalcModeChange();
    showToast("Restored recommended institutional defaults. Click Save Attendance Settings to apply.", "info");
}

async function openPolicyHistoryModal() {
    const modal = document.getElementById('policyHistoryModal');
    if (!modal) return;
    modal.classList.remove('hidden');

    const tbody = document.getElementById('policyHistoryTbody');
    if (!tbody) return;
    tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading audit history...</td></tr>';

    try {
        const history = await apiFetch('/api/v1/admin/settings/attendance-policy/history?limit=50');
        if (!history || history.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted py-4">No policy modifications recorded yet.</td></tr>';
            return;
        }

        tbody.innerHTML = history.map(item => `
            <tr>
                <td style="white-space: nowrap; font-family: monospace; font-size: 0.82rem; color: #94a3b8;">${item.timestamp || '—'}</td>
                <td><span class="badge bg-secondary"><i class="fa-solid fa-user-shield mr-1"></i> ${item.user_name || 'Admin'}</span></td>
                <td><span class="badge bg-primary-soft text-primary font-weight-bold">${item.action}</span></td>
                <td style="font-size: 0.84rem; color: #e2e8f0; max-width: 380px; word-break: break-word;">${item.details || '—'}</td>
            </tr>
        `).join('');

    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="4" class="text-center text-danger py-4"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Failed to load history: ${err.message}</td></tr>`;
    }
}

function closePolicyHistoryModal() {
    const modal = document.getElementById('policyHistoryModal');
    if (modal) modal.classList.add('hidden');
}



let isSavingSystem = false;

async function handleSaveSystemSettings(e) {

    e.preventDefault();

    if (isSavingSystem) return;

    isSavingSystem = true;



    const submitBtn = e.target.querySelector('button[type="submit"]');

    const origHtml = submitBtn ? submitBtn.innerHTML : '';

    if (submitBtn) {

        submitBtn.disabled = true;

        submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Saving...';

    }



    try {

        const authPayload = {

            "auth.faculty_login_method": document.getElementById('settingFacultyAuth').value.trim(),

            "auth.student_login_method": document.getElementById('settingStudentAuth').value.trim(),

            "auth.max_failed_attempts": parseInt(document.getElementById('settingMaxFailed').value) || 5,

            "auth.lock_duration_minutes": parseInt(document.getElementById('settingLockMins').value) || 30

        };



        const perfSelect = document.getElementById('settingAIPerf');

        const perfVal = perfSelect ? perfSelect.value : 'BALANCED';

        const performance_mode = ['BALANCED', 'ACCURACY', 'SPEED'].includes(perfVal) ? perfVal : 'BALANCED';



        const aiPayload = {

            "ai.recognition_threshold": parseFloat(document.getElementById('settingAIThreshold').value) || 0.45,

            "ai.performance_mode": performance_mode

        };



        await Promise.all([

            apiFetch('/api/v1/admin/settings/auth', { method: 'PUT', body: JSON.stringify(authPayload) }),

            apiFetch('/api/v1/admin/settings/ai', { method: 'PUT', body: JSON.stringify(aiPayload) })

        ]);

        showToast("System & AI settings saved successfully", "success");

    } catch (err) {

        showToast(err.message || "Failed to save system settings", "danger");

    } finally {

        isSavingSystem = false;

        if (submitBtn) {

            submitBtn.disabled = false;

            submitBtn.innerHTML = origHtml;

        }

    }

}



// ----------------------------------------------------

// TAB 8: BULK IMPORT

// ----------------------------------------------------

async function triggerSeedImport() {

    if (!confirm("Import official II Year CSE Cyber Security college seed bundle from college_seed/?")) return;

    try {

        const res = await apiFetch('/api/v1/admin/import/college-seed', { method: 'POST' });

        showToast("Official college seed imported!", "success");

        displayImportResults(res);

    } catch (err) {

        showToast(err.message || "Failed to import college seed", "danger");

    }

}



function handleImportFileSelected(type, inputEl) {

    if (!inputEl || !inputEl.files || inputEl.files.length === 0) return;

    const file = inputEl.files[0];

    const nameEl = document.getElementById(`${type}FileName`);

    if (nameEl) nameEl.innerText = file.name;



    const reader = new FileReader();

    reader.onload = (e) => {

        const text = e.target.result;

        const textareaId = type === 'students' ? 'importStudentsJSON' :

                           type === 'faculty' ? 'importFacultyJSON' :

                           type === 'timetable' ? 'importTimetableJSON' :

                           'importSubjectsJSON';

        const ta = document.getElementById(textareaId);

        if (ta) {

            ta.value = text;

            showToast(`Loaded ${file.name} into ${type} import box`, "info");

            // Automatically run preview

            submitImport(type, true);

        }

    };

    reader.onerror = () => {

        showToast("Failed to read file", "danger");

    };

    reader.readAsText(file);

}



function clearImportBox(type) {
    const textareaId = type === 'students' ? 'importStudentsJSON' :
                       type === 'faculty' ? 'importFacultyJSON' :
                       type === 'timetable' ? 'importTimetableJSON' :
                       'importSubjectsJSON';
    const ta = document.getElementById(textareaId);
    if (ta) ta.value = '';
    const nameEl = document.getElementById(`${type}FileName`);
    if (nameEl) nameEl.innerText = 'No file chosen';
    const fileInput = document.getElementById(`${type}FileInput`);
    if (fileInput) fileInput.value = '';
    
    const confirmBtnId = type === 'students' ? 'btnConfirmStudents' :
                         type === 'faculty' ? 'btnConfirmFaculty' :
                         type === 'timetable' ? 'btnConfirmTimetable' :
                         'btnConfirmSubjects';
    const btn = document.getElementById(confirmBtnId);
    if (btn) {
        btn.disabled = false;
        btn.title = '';
    }
    const box = document.getElementById('importResultsBox');
    if (box) box.classList.add('hidden');
    showToast(`Cleared ${type} import input`, 'info');
}

let currentImportDisplayData = null;
let currentImportFilter = 'all';

function filterImportResults(filterType) {
    currentImportFilter = filterType;
    // Update active filter button
    document.querySelectorAll('.import-filter-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.filter === filterType);
    });
    if (currentImportDisplayData) {
        renderImportRecordsTable(currentImportDisplayData);
    }
}

async function submitImport(type, dryRun = false) {
    let inputId = '';
    let url = '';
    let confirmBtnId = '';
    let previewBtnId = '';

    if (type === 'students') {
        inputId = 'importStudentsJSON';
        url = '/api/v1/admin/import/students';
        confirmBtnId = 'btnConfirmStudents';
        previewBtnId = 'btnPreviewStudents';
    } else if (type === 'faculty') {
        inputId = 'importFacultyJSON';
        url = '/api/v1/admin/import/faculty';
        confirmBtnId = 'btnConfirmFaculty';
        previewBtnId = 'btnPreviewFaculty';
    } else if (type === 'timetable') {
        inputId = 'importTimetableJSON';
        url = '/api/v1/admin/import/timetable';
        confirmBtnId = 'btnConfirmTimetable';
        previewBtnId = 'btnPreviewTimetable';
    } else if (type === 'subjects') {
        inputId = 'importSubjectsJSON';
        url = '/api/v1/admin/import/subjects';
        confirmBtnId = 'btnConfirmSubjects';
        previewBtnId = 'btnPreviewSubjects';
    }

    const inputEl = document.getElementById(inputId);
    const raw = inputEl ? inputEl.value.trim() : '';
    if (!raw) {
        showToast("Please paste JSON or upload a file first", "danger");
        return;
    }

    let parsed;
    try {
        parsed = JSON.parse(raw);
    } catch (parseErr) {
        showToast(`Invalid JSON syntax: ${parseErr.message}`, "danger");
        return;
    }

    const confirmBtn = document.getElementById(confirmBtnId);
    const previewBtn = document.getElementById(previewBtnId);
    const targetBtn = dryRun ? previewBtn : confirmBtn;
    const origHtml = targetBtn ? targetBtn.innerHTML : '';

    if (targetBtn) {
        targetBtn.disabled = true;
        targetBtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> ${dryRun ? 'Validating...' : 'Importing...'}`;
    }

    try {
        const fullUrl = `${url}?dry_run=${dryRun}`;
        const res = await apiFetch(fullUrl, { method: 'POST', body: JSON.stringify(parsed) });

        if (dryRun) {
            const hasBlocking = res.can_import === false || (res.error_count && res.error_count > 0);
            if (hasBlocking) {
                if (confirmBtn) {
                    confirmBtn.disabled = true;
                    confirmBtn.title = "Import blocked: resolve validation errors shown below before confirming.";
                }
                showToast(`Validation: ${res.error_count || 0} blocking errors found. Import blocked.`, "warning");
            } else {
                if (confirmBtn) {
                    confirmBtn.disabled = false;
                    confirmBtn.title = "All checks passed. Click to import into production.";
                }
                showToast(`Validation passed: ${res.valid_count || res.total_records || 0} valid records ready to commit.`, "success");
            }
        } else {
            showToast(`Import completed: ${res.imported || 0} created, ${res.skipped_existing || 0} skipped`, "success");
            if (confirmBtn) {
                confirmBtn.disabled = true;
                confirmBtn.title = "Data already imported.";
            }
            if (type === 'students') loadStudentsTab();
            if (type === 'faculty') loadFacultyTab();
            if (type === 'timetable') loadAcademicTab();
        }

        displayImportResults(res, type, dryRun);
    } catch (err) {
        const errPayload = err.data || err.detail;
        if (errPayload && typeof errPayload === 'object' && (errPayload.records || errPayload.errors || errPayload.categories)) {
            if (confirmBtn) {
                confirmBtn.disabled = true;
                confirmBtn.title = "Import blocked due to validation errors.";
            }
            showToast(err.message || "Validation failed with blocking discrepancies", "warning");
            displayImportResults(errPayload, type, dryRun);
        } else {
            showToast(err.message || "Import operation failed", "danger");
        }
    } finally {
        if (targetBtn) {
            targetBtn.disabled = false;
            targetBtn.innerHTML = origHtml;
        }
    }
}

function renderImportRecordsTable(data) {
    const tableContainer = document.getElementById('importResultTableContainer');
    if (!tableContainer) return;

    if (!data.records || data.records.length === 0) {
        tableContainer.innerHTML = '<div class="text-muted p-3 text-center">No individual record discrepancies to display.</div>';
        return;
    }

    let records = data.records;
    if (currentImportFilter === 'errors') {
        records = records.filter(r => r.status === 'ERROR' || r.status === 'CONFLICT' || (r.blocking === true && r.status !== 'VERIFICATION_REQUIRED'));
    } else if (currentImportFilter === 'warnings') {
        records = records.filter(r => r.status === 'WARNING' || r.status === 'VERIFICATION_REQUIRED');
    } else if (currentImportFilter === 'valid') {
        records = records.filter(r => r.status === 'VALID' || r.status === 'CREATED');
    }

    tableContainer.innerHTML = `
        <table class="data-table">
            <thead>
                <tr>
                    <th style="width: 55px;">Row</th>
                    <th style="width: 110px;">Status</th>
                    <th>Category</th>
                    <th>Entity / Slot</th>
                    <th>Problematic Field & Submitted</th>
                    <th>Diagnostic Reason</th>
                    <th>Action Needed</th>
                </tr>
            </thead>
            <tbody>
                ${records.map(r => {
                    let badgeClass = 'badge-secondary';
                    let statusLabel = r.status || 'INFO';
                    if (r.status === 'VALID' || r.status === 'CREATED') {
                        badgeClass = 'badge-success';
                        statusLabel = 'VALID';
                    } else if (r.status === 'SKIPPED') {
                        badgeClass = 'badge-secondary';
                        statusLabel = 'SKIPPED';
                    } else if (r.status === 'VERIFICATION_REQUIRED' || r.verification_required) {
                        badgeClass = 'badge-warning';
                        statusLabel = 'UNVERIFIED';
                    } else if (r.status === 'CONFLICT') {
                        badgeClass = 'badge-danger';
                        statusLabel = 'CONFLICT';
                    } else if (r.status === 'ERROR' || r.blocking) {
                        badgeClass = 'badge-danger';
                        statusLabel = 'BLOCKING ERROR';
                    }

                    const slotDesc = r.day_of_week
                        ? `${r.day_of_week} P${r.period_number} (${r.subject_code || ''})`
                        : (r.full_name || r.name || r.code || r.identifier || '—');

                    const fieldVal = r.field
                        ? `<code>${escapeHtml(r.field)}</code>: <span class="text-muted">${escapeHtml(String(r.submitted_value || 'None'))}</span>`
                        : (r.class_name ? `Class: ${escapeHtml(r.class_name)}` : '—');

                    const categoryBadge = r.category
                        ? `<span class="badge ${r.blocking ? 'badge-danger' : 'badge-info'}">${escapeHtml(r.category)}</span>`
                        : '—';

                    const actionText = r.action_needed
                        ? `<span class="text-info font-weight-bold"><i class="fa-solid fa-wrench mr-1"></i> ${escapeHtml(r.action_needed)}</span>`
                        : '—';

                    return `
                        <tr>
                            <td><strong>#${r.row}</strong></td>
                            <td><span class="badge ${badgeClass}">${escapeHtml(statusLabel)}</span></td>
                            <td>${categoryBadge}</td>
                            <td><strong>${escapeHtml(slotDesc)}</strong></td>
                            <td><small>${fieldVal}</small></td>
                            <td><small class="text-danger">${escapeHtml(r.reason || r.details || '—')}</small></td>
                            <td><small>${actionText}</small></td>
                        </tr>
                    `;
                }).join('')}
            </tbody>
        </table>
    `;
}

function displayImportResults(data, type, dryRun) {
    const box = document.getElementById('importResultsBox');
    const headerTitle = document.getElementById('importResultHeaderTitle');
    const badgesContainer = document.getElementById('importSummaryBadges');
    const bannerContainer = document.getElementById('importDiagnosticsBanner');
    const tableContainer = document.getElementById('importResultTableContainer');
    const jsonDisplay = document.getElementById('importResultJSON');

    if (!box) return;
    box.classList.remove('hidden');
    currentImportDisplayData = data;

    // Title
    const modeLabel = dryRun ? 'Preview & Validation Results' : 'Import Execution Summary';
    if (headerTitle) {
        headerTitle.innerHTML = `<i class="fa-solid fa-square-poll-vertical"></i> ${escapeHtml((type || 'Data').toUpperCase())} — ${modeLabel}`;
    }

    // Summary Badges & Gate
    const total = data.total_records || (data.records ? data.records.length : 0);
    const valid = data.valid_count || data.imported || 0;
    const skipped = data.skipped_existing || 0;
    const errors = data.error_count || (data.errors ? data.errors.length : 0);
    const warnings = data.warning_count || (data.warnings ? data.warnings.length : 0);
    const conflicts = data.conflicts || 0;
    const canImport = data.can_import !== undefined ? data.can_import : (errors === 0);

    if (badgesContainer) {
        badgesContainer.innerHTML = `
            <span class="badge badge-info"><i class="fa-solid fa-list-ol mr-1"></i> Total: ${total}</span>
            <span class="badge badge-success"><i class="fa-solid fa-circle-check mr-1"></i> ${dryRun ? 'Valid' : 'Created'}: ${valid}</span>
            ${skipped > 0 ? `<span class="badge badge-warning"><i class="fa-solid fa-forward mr-1"></i> Skipped: ${skipped}</span>` : ''}
            ${conflicts > 0 ? `<span class="badge badge-danger"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Conflicts: ${conflicts}</span>` : ''}
            ${errors > 0 ? `<span class="badge badge-danger"><i class="fa-solid fa-circle-xmark mr-1"></i> Errors: ${errors}</span>` : ''}
            ${warnings > 0 ? `<span class="badge badge-warning"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Warnings: ${warnings}</span>` : ''}
            <span class="badge ${canImport ? 'badge-success' : 'badge-danger'}">
                <i class="fa-solid ${canImport ? 'fa-check' : 'fa-ban'} mr-1"></i> ${canImport ? 'Ready to Commit' : 'Import Blocked'}
            </span>
        `;
    }

    // Category summary chips & Diagnostics Banner
    if (bannerContainer) {
        let bannerHtml = '';

        if (data.fixture_diagnostics) {
            const diag = data.fixture_diagnostics;
            bannerHtml += `
                <div class="alert alert-warning mb-3" style="border-left: 4px solid #f59e0b; background: rgba(245, 158, 11, 0.08);">
                    <h5 class="mb-2"><i class="fa-solid fa-shield-halved text-warning mr-1"></i> Unverified Photographic Fixture: ${escapeHtml(diag.institution?.name || 'Academic Fixture')}</h5>
                    <p class="mb-2 small"><strong>Administrative Notice:</strong> This file contains raw transcribed college metadata without provisioned user accounts or credentials. Validation safely prevents unverified data from committing into production.</p>
                    <div class="grid-2-col gap-2 small">
                        <div>
                            <strong>Blocking Discrepancies (${diag.errors?.length || 0}):</strong>
                            <ul class="pl-3 mt-1 mb-2 text-danger">
                                ${(diag.errors || []).map(e => `<li>${escapeHtml(e)}</li>`).join('')}
                            </ul>
                        </div>
                        <div>
                            <strong>Action Required:</strong>
                            <ul class="pl-3 mt-1 mb-2 text-info">
                                ${(diag.recommendations || []).map(r => `<li>${escapeHtml(r)}</li>`).join('')}
                            </ul>
                        </div>
                    </div>
                </div>
            `;
        }

        if (data.categories && Object.keys(data.categories).length > 0) {
            bannerHtml += `
                <div class="card p-2 mb-3" style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08);">
                    <div class="small text-muted mb-1 font-weight-bold"><i class="fa-solid fa-tags mr-1"></i> Issues Grouped by Root Cause:</div>
                    <div class="d-flex flex-wrap gap-2">
                        ${Object.entries(data.categories).map(([cat, cnt]) => `
                            <span class="badge badge-dark p-1 px-2" style="border: 1px solid #dc3545; color: #ff6b6b;">
                                <i class="fa-solid fa-triangle-exclamation mr-1"></i> ${escapeHtml(cat)}: <strong>${cnt}</strong>
                            </span>
                        `).join('')}
                    </div>
                </div>
            `;
        } else if (data.errors && data.errors.length > 0 && (!data.records || data.records.length === 0)) {
            bannerHtml += `
                <div class="alert alert-danger mb-3">
                    <strong><i class="fa-solid fa-circle-exclamation mr-1"></i> Validation Errors:</strong>
                    <ul class="pl-3 mt-1 mb-0">
                        ${data.errors.map(e => `<li>${escapeHtml(typeof e === 'string' ? e : e.message || JSON.stringify(e))}</li>`).join('')}
                    </ul>
                </div>
            `;
        } else if (dryRun && canImport) {
            bannerHtml += `
                <div class="alert alert-success mb-3">
                    <i class="fa-solid fa-circle-check mr-1"></i> <strong>Validation Passed!</strong> All ${valid} records conform to institutional database requirements and are ready to import.
                </div>
            `;
        }

        bannerContainer.innerHTML = bannerHtml;
        bannerContainer.classList.toggle('hidden', bannerHtml.trim().length === 0);
    }

    // Filter controls above table
    if (data.records && data.records.length > 0) {
        let filterBar = document.getElementById('importTableFilterBar');
        if (!filterBar) {
            filterBar = document.createElement('div');
            filterBar.id = 'importTableFilterBar';
            filterBar.className = 'd-flex align-items-center justify-between flex-wrap gap-2 mb-2';
            tableContainer.parentNode.insertBefore(filterBar, tableContainer);
        }
        const errCount = data.records.filter(r => r.status === 'ERROR' || r.status === 'CONFLICT' || (r.blocking === true && r.status !== 'VERIFICATION_REQUIRED')).length;
        const warnCount = data.records.filter(r => r.status === 'WARNING' || r.status === 'VERIFICATION_REQUIRED').length;
        const validCount = data.records.filter(r => r.status === 'VALID' || r.status === 'CREATED').length;

        filterBar.innerHTML = `
            <div class="btn-group btn-group-sm">
                <button type="button" class="btn btn-sm btn-outline-secondary import-filter-btn ${currentImportFilter === 'all' ? 'active' : ''}" data-filter="all" onclick="filterImportResults('all')">
                    All (${data.records.length})
                </button>
                <button type="button" class="btn btn-sm btn-outline-danger import-filter-btn ${currentImportFilter === 'errors' ? 'active' : ''}" data-filter="errors" onclick="filterImportResults('errors')">
                    Errors (${errCount})
                </button>
                <button type="button" class="btn btn-sm btn-outline-warning import-filter-btn ${currentImportFilter === 'warnings' ? 'active' : ''}" data-filter="warnings" onclick="filterImportResults('warnings')">
                    Unverified / Warnings (${warnCount})
                </button>
                <button type="button" class="btn btn-sm btn-outline-success import-filter-btn ${currentImportFilter === 'valid' ? 'active' : ''}" data-filter="valid" onclick="filterImportResults('valid')">
                    Valid (${validCount})
                </button>
            </div>
            <span class="small text-muted">Showing ${currentImportFilter.toUpperCase()} records</span>
        `;
    }

    renderImportRecordsTable(data);

    // Raw JSON details
    if (jsonDisplay) {
        jsonDisplay.innerText = JSON.stringify(data, null, 2);
    }
}


async function loadProvisionedFacultyDemo() {
    try {
        const fallback = {
            "fixture_type": "go-on-faculty-import-provisioned",
            "source": "Provisioned institutional faculty package with official employee IDs, institutional emails, and temporary setup credentials.",
            "department": "Food Technology",
            "academic_year": "II Year",
            "class_name": "Class 1",
            "faculty": [
                { "full_name": "Dr. S. Amali Theresa", "employee_id": "FAC_FT01", "username": "fac_ft_theresa", "email": "theresa@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["CFE", "MSL", "CET (C.M)"], "verification_required": false },
                { "full_name": "Dr. M. Kumaresan", "employee_id": "FAC_FT02", "username": "fac_ft_kumaresan", "email": "kumaresan@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["EC", "CSL"], "verification_required": false },
                { "full_name": "Mr. V. Raj Subramaniam", "employee_id": "FAC_FT03", "username": "fac_ft_rajasubramaniam", "email": "rajasubramaniam@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["EG", "U23GE111"], "verification_required": false },
                { "full_name": "Dr. Jikki Jayakumar", "employee_id": "FAC_FT04", "username": "fac_ft_jayakumar", "email": "jayakumar@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["IFS"], "verification_required": false },
                { "full_name": "Mr. A. Prabhakaran", "employee_id": "FAC_FT05", "username": "fac_ft_prabhakaran", "email": "prabhakaran@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["HTT"], "verification_required": false },
                { "full_name": "Dr. Attrait Dovin Fredrick S", "employee_id": "FAC_FT06", "username": "fac_ft_fredricks", "email": "fredricks@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["EEE", "CET (C.M)"], "verification_required": false },
                { "full_name": "Prof. R. N. Malathi", "employee_id": "FAC_FT07", "username": "fac_ft_malathi", "email": "malathi@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["PP"], "verification_required": false },
                { "full_name": "Prof. R. Anantharaj", "employee_id": "FAC_FT08", "username": "fac_ft_anantharaj", "email": "anantharaj@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["TWM"], "verification_required": false }
            ]
        };
        const ta = document.getElementById('importFacultyJSON');
        if (ta) {
            ta.value = JSON.stringify(fallback, null, 2);
            const nameEl = document.getElementById('facultyFileName');
            if (nameEl) nameEl.innerText = 'go_on_faculty_details_provisioned.json';
            showToast("Loaded provisioned faculty demo package", "info");
            submitImport('faculty', true);
        }
    } catch (err) {
        showToast("Failed to load demo: " + err.message, "danger");
    }
}

async function loadAdaptedTimetableDemo() {
    try {
        const ta = document.getElementById('importTimetableJSON');
        if (!ta) return;
        // Fetch or load adapted fixture
        const res = await apiFetch('/api/v1/admin/timetable').catch(() => null);
        // Predefined 42-slot valid timetable sample for Food Tech
        const adaptedSample = {
            "fixture_type": "go-on_timetable_adapted_test",
            "class_name": "II Year Food Technology - Class 1",
            "department": "Food Technology",
            "academic_year": "2026-2027",
            "items": [
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 1, "subject_code": "CFE", "faculty_name": "Dr. Samali Theresa" },
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 2, "subject_code": "EC", "faculty_name": "Dr. M. Kumaresan" },
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 3, "subject_code": "PP", "faculty_name": "Prof. R. M. Lalith" },
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 4, "subject_code": "PP", "faculty_name": "Prof. R. M. Lalith" },
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 5, "subject_code": "IFS", "faculty_name": "Dr. Ukkya Lakumar" },
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 6, "subject_code": "EEE", "faculty_name": "Dr. Attrait Dovin Fredricks" },
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 7, "subject_code": "CET", "faculty_name": "Dr. Samali Theresa" }
            ]
        };
        ta.value = JSON.stringify(adaptedSample, null, 2);
        const nameEl = document.getElementById('timetableFileName');
        if (nameEl) nameEl.innerText = 'adapted_timetable_sample.json';
        showToast("Loaded adapted valid timetable sample", "info");
        submitImport('timetable', true);
    } catch (err) {
        showToast("Failed to load sample: " + err.message, "danger");
    }
}

// TAB 9: AUDIT LOGS

// ----------------------------------------------------

async function loadAuditLogs() {

    try {

        const logs = await apiFetch('/api/v1/admin/audit?limit=50');

        const tbody = document.querySelector('#auditTable tbody');

        if (!logs || logs.length === 0) {

            tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">No audit events found.</td></tr>';

            return;

        }



        tbody.innerHTML = logs.map(l => {

            const actionBadge = getAuditActionBadge(l.action);

            const targetBadge = l.target ? `<span class="badge badge-secondary ml-1"><i class="fa-solid fa-bullseye mr-1"></i>${escapeHtml(l.target)}</span>` : '';

            return `

                <tr>

                    <td><strong>#${l.id}</strong></td>

                    <td class="text-nowrap"><small><i class="fa-regular fa-clock mr-1 text-muted"></i>${formatDate(l.timestamp, { includeSeconds: true })}</small></td>

                    <td><i class="fa-solid fa-user-gear mr-1 text-muted"></i><strong>${escapeHtml(l.actor || `User #${l.user_id || '?'}`)}</strong></td>

                    <td>${actionBadge} ${targetBadge}</td>

                    <td class="small">${escapeHtml(l.details || '—')}</td>

                </tr>

            `;

        }).join('');

    } catch (e) {

        showToast("Failed to load audit trail", "danger");

    }

}



// Modal Helpers

function openAdminModal(title, bodyHtml) {

    document.getElementById('modalTitle').innerHTML = title;

    document.getElementById('modalBody').innerHTML = bodyHtml;

    document.getElementById('adminModal').classList.remove('hidden');

}



function closeAdminModal() {
    window.currentlyOpenSupportTicketId = null;
    document.getElementById('adminModal').classList.add('hidden');
}



// Utilities

function escapeHtml(str) {

    if (!str) return '';

    return String(str).replace(/[&<>"']/g, function(m) {

        return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' }[m];

    });

}



function parseIsoUtc(isoStr) {

    if (!isoStr) return null;

    let s = String(isoStr).trim();

    if (!s.endsWith('Z') && !s.includes('+') && !s.slice(10).includes('-')) {

        s += 'Z';

    }

    return new Date(s);

}



function formatDate(isoStr, options = {}) {

    if (!isoStr) return '-';

    try {

        const d = parseIsoUtc(isoStr);

        return d.toLocaleString('en-IN', {

            timeZone: 'Asia/Kolkata',

            day: '2-digit',

            month: 'short',

            year: 'numeric',

            hour: '2-digit',

            minute: '2-digit',

            second: options.includeSeconds ? '2-digit' : undefined,

            hour12: true,

            ...options

        });

    } catch (e) { return isoStr; }

}



function formatTime(isoStr) {

    if (!isoStr) return '-';

    try {

        const d = parseIsoUtc(isoStr);

        return d.toLocaleTimeString('en-IN', {

            timeZone: 'Asia/Kolkata',

            hour: '2-digit',

            minute: '2-digit',

            hour12: true

        });

    } catch (e) { return isoStr; }

}





// ----------------------------------------------------

// TAB 10: PASSWORD CONTROL & WINDOWS

// ----------------------------------------------------

let cachedPasswordWindows = [];



async function loadPasswordControlTab() {

    try {

        const [stats, windows] = await Promise.all([

            apiFetch('/api/v1/admin/password-control/stats'),

            apiFetch('/api/v1/admin/password-change-window')

        ]);



        document.getElementById('statStudentsPwChange').innerText = stats.students_requiring_change ?? 0;

        document.getElementById('statFacultyPwChange').innerText = stats.faculty_requiring_change ?? 0;

        document.getElementById('statActivePwWindows').innerText = stats.active_windows_count ?? 0;

        document.getElementById('statTotalPwWindows').innerText = stats.total_windows_count ?? 0;



        cachedPasswordWindows = windows || [];

        renderPasswordWindowsTable();

    } catch (e) {

        showToast("Failed to load password control data", "danger");

    }

}



function renderPasswordWindowsTable() {

    const tbody = document.querySelector('#passwordWindowsTable tbody');

    if (!tbody) return;



    if (cachedPasswordWindows.length === 0) {

        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted">No password change windows configured.</td></tr>';

        return;

    }



    tbody.innerHTML = cachedPasswordWindows.map(w => {

        const scopeBadgeMap = {

            'ALL_STUDENTS': '<span class="badge badge-info"><i class="fa-solid fa-graduation-cap"></i> All Students</span>',

            'ALL_FACULTY': '<span class="badge badge-primary"><i class="fa-solid fa-chalkboard-user"></i> All Faculty</span>',

            'ALL_USERS': '<span class="badge badge-warning"><i class="fa-solid fa-users"></i> All Users</span>',

            'SELECTED_STUDENTS': '<span class="badge badge-secondary">Selected Students</span>',

            'SELECTED_FACULTY': '<span class="badge badge-secondary">Selected Faculty</span>',

            'SELECTED_ACCOUNTS': '<span class="badge badge-secondary">Selected Accounts</span>'

        };

        const scopeBadge = scopeBadgeMap[w.scope] || `<span class="badge badge-secondary">${w.scope}</span>`;

        const activeBadge = w.is_active

            ? '<span class="badge badge-success"><i class="fa-solid fa-circle-check"></i> Active</span>'

            : '<span class="badge badge-danger"><i class="fa-solid fa-circle-xmark"></i> Inactive</span>';



        const scheduleText = (w.start_at || w.end_at)

            ? `${w.start_at ? formatDate(w.start_at) : 'Immediate'} → ${w.end_at ? formatDate(w.end_at) : 'Indefinite'}`

            : '<span class="text-muted">Always Active</span>';



        const detailsText = w.target_ids ? `<code class="small">${escapeHtml(w.target_ids)}</code>` : '<span class="text-muted">Global Scope</span>';



        return `

            <tr>

                <td><strong>${escapeHtml(w.title)}</strong></td>

                <td>${scopeBadge}</td>

                <td>${detailsText}</td>

                <td class="small">${scheduleText}</td>

                <td>${activeBadge}</td>

                <td><span class="badge badge-secondary">${w.affected_users_count ?? 0}</span></td>

                <td>

                    <div class="btn-group gap-1">

                        <button class="btn btn-sm ${w.is_active ? 'btn-outline-warning' : 'btn-outline-success'}" onclick="togglePasswordWindow(${w.id}, ${!w.is_active})" title="${w.is_active ? 'Deactivate Window' : 'Activate Window'}">

                            <i class="fa-solid ${w.is_active ? 'fa-pause' : 'fa-play'}"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-danger" onclick="deletePasswordWindow(${w.id}, '${escapeHtml(w.title)}')" title="Delete Window">

                            <i class="fa-solid fa-trash"></i>

                        </button>

                    </div>

                </td>

            </tr>

        `;

    }).join('');

}



function openCreatePasswordWindowModal() {

    const body = `

        <form id="createWindowForm">

            <div class="form-group">

                <label>Window Title *</label>

                <input type="text" id="winTitle" class="form-control" required placeholder="e.g. Semester Start Mandatory Password Reset">

            </div>



            <div class="form-group mt-2">

                <label>Target Scope *</label>

                <select id="winScope" class="form-control" onchange="toggleScopeInputs()">

                    <option value="ALL_STUDENTS">All Students</option>

                    <option value="ALL_FACULTY">All Faculty</option>

                    <option value="ALL_USERS">All Users (Students + Faculty)</option>

                    <option value="SELECTED_STUDENTS">Selected Students (by ID / Roll)</option>

                    <option value="SELECTED_FACULTY">Selected Faculty (by ID / Emp ID)</option>

                    <option value="SELECTED_ACCOUNTS">Selected User Accounts (by User ID)</option>

                </select>

            </div>



            <div id="targetIdsGroup" class="form-group mt-2 hidden">

                <label>Target IDs (comma-separated or JSON array) *</label>

                <input type="text" id="winTargetIds" class="form-control" placeholder="e.g. 1, 2, 3 or [1, 2, 3]">

                <small class="text-muted">Specify the IDs for the selected scope</small>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>Start At (Optional)</label>

                    <input type="datetime-local" id="winStartAt" class="form-control">

                </div>

                <div class="form-group">

                    <label>End At (Optional)</label>

                    <input type="datetime-local" id="winEndAt" class="form-control">

                </div>

            </div>



            <div class="form-check mt-3">

                <label>

                    <input type="checkbox" id="winIsActive" checked>

                    <strong>Activate Immediately & Enforce Flag</strong>

                </label>

                <p class="text-muted small">When active, all accounts matching the scope will be marked as requiring a password change immediately.</p>

            </div>



            <div class="modal-footer mt-4">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-primary"><i class="fa-solid fa-save"></i> Create & Apply Window</button>

            </div>

        </form>

    `;

    openAdminModal("Create Password Change Window", body);



    document.getElementById('createWindowForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const title = document.getElementById('winTitle').value.trim();

        const scope = document.getElementById('winScope').value;

        const targetIdsRaw = document.getElementById('winTargetIds').value.trim();

        const startAt = document.getElementById('winStartAt').value || null;

        const endAt = document.getElementById('winEndAt').value || null;

        const isActive = document.getElementById('winIsActive').checked;



        let target_ids = null;

        if (targetIdsRaw) {

            try {

                target_ids = JSON.parse(targetIdsRaw);

            } catch (err) {

                target_ids = targetIdsRaw.split(',').map(s => s.trim()).filter(Boolean);

            }

        }



        try {

            await apiFetch('/api/v1/admin/password-change-window', {

                method: 'POST',

                body: JSON.stringify({

                    title,

                    scope,

                    target_ids,

                    start_at: startAt ? new Date(startAt).toISOString() : null,

                    end_at: endAt ? new Date(endAt).toISOString() : null,

                    is_active: isActive

                })

            });

            closeAdminModal();

            showToast("Password change window created and applied successfully!", "success");

            loadPasswordControlTab();

        } catch (err) {

            showToast(err.message || "Failed to create password change window", "danger");

        }

    });

}



function toggleScopeInputs() {

    const scope = document.getElementById('winScope')?.value;

    const group = document.getElementById('targetIdsGroup');

    if (!group) return;

    if (scope && scope.startsWith('SELECTED_')) {

        group.classList.remove('hidden');

    } else {

        group.classList.add('hidden');

    }

}



async function togglePasswordWindow(id, newActiveState) {

    try {

        await apiFetch(`/api/v1/admin/password-change-window/${id}`, {

            method: 'PUT',

            body: JSON.stringify({ is_active: newActiveState })

        });

        showToast(`Window ${newActiveState ? 'activated' : 'deactivated'} successfully`, "success");

        loadPasswordControlTab();

    } catch (e) {

        showToast(e.message || "Failed to update window", "danger");

    }

}



async function deletePasswordWindow(id, title) {

    if (!confirm(`Are you sure you want to delete password change window "${title}"?`)) return;

    try {

        await apiFetch(`/api/v1/admin/password-change-window/${id}`, { method: 'DELETE' });

        showToast("Password change window deleted successfully", "success");

        loadPasswordControlTab();

    } catch (e) {

        showToast(e.message || "Failed to delete window", "danger");

    }

}





// ----------------------------------------------------

// ADMIN SUPPORT-ACCESS / IMPERSONATION MODE

// ----------------------------------------------------

let activeSupportSession = null;
let supportTimerInterval = null;

function parseIsoDateUtc(isoStr) {
    if (!isoStr) return 0;
    if (typeof isoStr !== 'string') return new Date(isoStr).getTime();
    let str = isoStr.trim();
    if (!str.endsWith('Z') && !str.includes('+')) {
        str = str + 'Z';
    }
    const parsed = new Date(str).getTime();
    return isNaN(parsed) ? 0 : parsed;
}

function togglePasswordVisibility(inputId, btn) {
    const input = document.getElementById(inputId);
    if (!input) return;
    if (input.type === 'password') {
        input.type = 'text';
        if (btn) btn.innerHTML = '<i class="fa-solid fa-eye-slash"></i>';
    } else {
        input.type = 'password';
        if (btn) btn.innerHTML = '<i class="fa-solid fa-eye"></i>';
    }
}

function promptStartSupportMode(targetType, targetId, targetName) {
    const body = `
        <form id="supportAuthForm" novalidate>
            <div class="alert alert-info">
                <i class="fa-solid fa-shield-halved"></i>
                <strong>Security Re-Authentication Required:</strong>
                Entering Support Mode creates an audited, short-lived (15 min) read-only inspection session for <strong>${escapeHtml(targetName)}</strong>.
            </div>

            <div id="supportModalAlert" class="alert alert-danger hidden mt-2"></div>

            <div class="form-group mt-3">
                <label for="adminReauthPassword">Admin Password Confirmation <span class="text-danger">*</span></label>
                <div class="input-group" style="position: relative; display: flex; align-items: center;">
                    <input type="password" id="adminReauthPassword" class="form-control" required placeholder="Enter your current Admin password" autocomplete="current-password" style="padding-right: 42px;">
                    <button type="button" class="btn btn-outline-secondary" style="position: absolute; right: 2px; top: 2px; bottom: 2px; width: 38px; border: none; background: transparent; display: flex; align-items: center; justify-content: center; z-index: 10;" onclick="togglePasswordVisibility('adminReauthPassword', this)" title="Toggle password visibility">
                        <i class="fa-solid fa-eye"></i>
                    </button>
                </div>
                <small class="text-muted">Re-authentication confirms your administrative identity before entering support mode.</small>
            </div>

            <div class="form-group mt-3">
                <label for="supportReason">Support Reason / Ticket ID (Optional)</label>
                <input type="text" id="supportReason" class="form-control" placeholder="e.g. Inspecting timetable conflict, Support ticket #1042">
            </div>

            <div class="modal-footer mt-4" style="display: flex; justify-content: flex-end; gap: 8px;">
                <button type="button" id="btnCancelSupport" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>
                <button type="submit" id="btnSubmitSupport" class="btn btn-primary"><i class="fa-solid fa-user-secret"></i> Start Support Mode</button>
            </div>
        </form>
    `;
    openAdminModal(`Enter Support Mode: ${targetName}`, body);

    const form = document.getElementById('supportAuthForm');
    const pwdInput = document.getElementById('adminReauthPassword');
    const reasonInput = document.getElementById('supportReason');
    const submitBtn = document.getElementById('btnSubmitSupport');
    const cancelBtn = document.getElementById('btnCancelSupport');
    const alertBox = document.getElementById('supportModalAlert');

    if (pwdInput) setTimeout(() => pwdInput.focus(), 150);

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (alertBox) {
            alertBox.classList.add('hidden');
            alertBox.innerText = '';
        }

        const admin_password = pwdInput ? pwdInput.value : '';
        if (!admin_password || !admin_password.trim()) {
            if (alertBox) {
                alertBox.innerText = 'Admin password confirmation is required.';
                alertBox.classList.remove('hidden');
            }
            if (pwdInput) pwdInput.focus();
            return;
        }

        const reason = reasonInput ? (reasonInput.value.trim() || undefined) : undefined;

        // Prevent duplicate submissions and show loading state
        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Starting Support Mode...';
        }
        if (cancelBtn) cancelBtn.disabled = true;

        const payload = {
            admin_password: admin_password.trim(),
            reason,
            duration_minutes: 15,
            read_only: true
        };

        if (targetType === 'student') {
            payload.target_student_id = targetId;
        } else if (targetType === 'faculty') {
            payload.target_faculty_id = targetId;
        } else {
            payload.target_user_id = targetId;
        }

        try {
            const sess = await apiFetch('/api/v1/admin/support/start', {
                method: 'POST',
                body: JSON.stringify(payload)
            });
            closeAdminModal();
            startSupportClientSession(sess);
            showToast(`Support Mode active for ${sess.target_name} (${sess.target_role})`, "success");
        } catch (err) {
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="fa-solid fa-user-secret"></i> Start Support Mode';
            }
            if (cancelBtn) cancelBtn.disabled = false;
            const errMsg = err.message || "Failed to start support session. Check admin password.";
            if (alertBox) {
                alertBox.innerText = errMsg;
                alertBox.classList.remove('hidden');
            }
            showToast(errMsg, "danger");
            if (pwdInput) {
                pwdInput.select();
                pwdInput.focus();
            }
        }
    });
}

function startSupportClientSession(sessionData) {
    activeSupportSession = sessionData;
    sessionStorage.setItem('activeSupportSession', JSON.stringify(sessionData));

    const banner = document.getElementById('supportBanner');
    const desc = document.getElementById('supportTargetDesc');
    if (banner && desc) {
        desc.innerText = `${sessionData.target_name} (${sessionData.target_role} • ${sessionData.target_identifier})`;
        banner.classList.remove('hidden');
    }

    if (supportTimerInterval) clearInterval(supportTimerInterval);
    updateSupportCountdownDisplay();
    supportTimerInterval = setInterval(updateSupportCountdownDisplay, 1000);
}

function updateSupportCountdownDisplay() {
    if (!activeSupportSession) return;
    const expiresAt = parseIsoDateUtc(activeSupportSession.expires_at);
    const now = Date.now();
    const remainingMs = expiresAt - now;

    if (remainingMs <= 0) {
        clearInterval(supportTimerInterval);
        exitSupportMode(true);
        return;
    }

    const totalSecs = Math.floor(remainingMs / 1000);
    const mins = Math.floor(totalSecs / 60);
    const secs = totalSecs % 60;
    const timeStr = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;

    const timerEl = document.getElementById('supportCountdown');
    if (timerEl) timerEl.innerText = timeStr;
}

async function exitSupportMode(wasExpired = false) {
    if (supportTimerInterval) clearInterval(supportTimerInterval);
    const sess = activeSupportSession;
    activeSupportSession = null;
    sessionStorage.removeItem('activeSupportSession');

    const banner = document.getElementById('supportBanner');
    if (banner) banner.classList.add('hidden');

    if (sess && !wasExpired) {
        try {
            await apiFetch(`/api/v1/admin/support/${sess.session_id}/end`, { method: 'POST' });
        } catch (e) {}
    }

    if (wasExpired) {
        showToast("Support session has expired", "warning");
    } else {
        showToast("Exited Admin Support Mode successfully", "success");
    }
}

async function inspectSupportCurrentTarget() {
    if (!activeSupportSession) return;
    try {
        const data = await apiFetch(`/api/v1/admin/support/${activeSupportSession.session_id}/inspect`);

        let contentHtml = '';
        if (data.role === 'STUDENT') {
            const ttRows = (data.timetable || []).map(t => `
                <tr>
                    <td>Day ${t.day_of_week} (Period ${t.period_id})</td>
                    <td><strong>${escapeHtml(t.subject)}</strong></td>
                    <td>${escapeHtml(t.faculty)}</td>
                </tr>
            `).join('') || '<tr><td colspan="3" class="text-center text-muted">No timetable entries found</td></tr>';

            let attSummaryHtml = '';
            if (data.attendance) {
                const pct = data.attendance.percentage !== undefined ? data.attendance.percentage : 0;
                attSummaryHtml = `
                    <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 16px;">
                        <div style="background: rgba(99, 102, 241, 0.08); border: 1px solid rgba(99, 102, 241, 0.2); border-radius: 8px; padding: 10px; text-align: center;">
                            <div style="font-size: 0.75rem; color: #64748b; text-transform: uppercase; font-weight: 600;">Total Classes</div>
                            <div style="font-size: 1.25rem; font-weight: 700; color: #1e1b4b; margin-top: 2px;">${data.attendance.total || 0}</div>
                        </div>
                        <div style="background: rgba(34, 197, 94, 0.08); border: 1px solid rgba(34, 197, 94, 0.2); border-radius: 8px; padding: 10px; text-align: center;">
                            <div style="font-size: 0.75rem; color: #64748b; text-transform: uppercase; font-weight: 600;">Attended</div>
                            <div style="font-size: 1.25rem; font-weight: 700; color: #16a34a; margin-top: 2px;">${data.attendance.present || 0}</div>
                        </div>
                        <div style="background: rgba(59, 130, 246, 0.08); border: 1px solid rgba(59, 130, 246, 0.2); border-radius: 8px; padding: 10px; text-align: center;">
                            <div style="font-size: 0.75rem; color: #64748b; text-transform: uppercase; font-weight: 600;">Attendance Rate</div>
                            <div style="font-size: 1.25rem; font-weight: 700; color: #2563eb; margin-top: 2px;">${pct}%</div>
                        </div>
                    </div>
                `;
            }

            contentHtml = `
                <div class="alert alert-warning mb-3" style="display: flex; align-items: center; gap: 8px; font-size: 0.88rem;">
                    <i class="fa-solid fa-lock"></i>
                    <span><strong>Read-Only Inspection Mode:</strong> You are viewing target student records under an audited 15-minute administrative support session. All modifications are blocked.</span>
                </div>
                <div class="profile-card mb-3">
                    <h4><i class="fa-solid fa-user-graduate"></i> Student Profile (Read-Only)</h4>
                    <p><strong>Roll Number:</strong> ${escapeHtml(data.roll_number)}</p>
                    <p><strong>Name:</strong> ${escapeHtml(data.full_name)}</p>
                    <p><strong>Class Section:</strong> ${escapeHtml(data.class_name || 'Unassigned')}</p>
                    <p><strong>Email:</strong> ${escapeHtml(data.email || '—')}</p>
                    <p><strong>Phone:</strong> ${escapeHtml(data.phone || '—')}</p>
                </div>
                <h5><i class="fa-solid fa-chart-pie"></i> Attendance Overview</h5>
                ${attSummaryHtml}
                <h5><i class="fa-solid fa-calendar-days"></i> Enrolled Timetable Slots (${data.timetable_count})</h5>
                <table class="data-table mt-2">
                    <thead><tr><th>Slot</th><th>Subject</th><th>Faculty</th></tr></thead>
                    <tbody>${ttRows}</tbody>
                </table>
            `;
        } else if (data.role === 'FACULTY') {
            const ttRows = (data.timetable || []).map(t => `
                <tr>
                    <td>Day ${t.day_of_week} (Period ${t.period_id})</td>
                    <td><strong>${escapeHtml(t.subject)}</strong></td>
                    <td>${escapeHtml(t.class_name)}</td>
                </tr>
            `).join('') || '<tr><td colspan="3" class="text-center text-muted">No teaching slots assigned</td></tr>';

            contentHtml = `
                <div class="alert alert-warning mb-3" style="display: flex; align-items: center; gap: 8px; font-size: 0.88rem;">
                    <i class="fa-solid fa-lock"></i>
                    <span><strong>Read-Only Inspection Mode:</strong> You are viewing target faculty records under an audited 15-minute administrative support session. All modifications are blocked.</span>
                </div>
                <div class="profile-card mb-3">
                    <h4><i class="fa-solid fa-chalkboard-user"></i> Faculty Profile (Read-Only)</h4>
                    <p><strong>Employee ID:</strong> ${escapeHtml(data.employee_id)}</p>
                    <p><strong>Name:</strong> ${escapeHtml(data.full_name)}</p>
                    <p><strong>Department:</strong> ${escapeHtml(data.department || 'General')}</p>
                    <p><strong>Email:</strong> ${escapeHtml(data.email || '—')}</p>
                    <p><strong>Phone:</strong> ${escapeHtml(data.phone || '—')}</p>
                </div>
                <h5><i class="fa-solid fa-calendar-days"></i> Assigned Teaching Slots (${data.timetable_count})</h5>
                <table class="data-table mt-2">
                    <thead><tr><th>Slot</th><th>Subject</th><th>Class Section</th></tr></thead>
                    <tbody>${ttRows}</tbody>
                </table>
            `;
        }

        openAdminModal(`Support Mode Inspection: ${activeSupportSession.target_name}`, contentHtml);
    } catch (e) {
        const errMsg = e.message || "Failed to inspect target account";
        showToast(errMsg, "danger");
        if (errMsg.toLowerCase().includes("expired or inactive") || (e.status && (e.status === 400 || e.status === 404))) {
            exitSupportMode(true);
        }
    }
}



async function loadAttendanceTab() {

    const tbody = document.querySelector('#attendanceTable tbody');

    if (tbody) {

        tbody.innerHTML = '<tr><td colspan="11" class="text-center text-muted py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading attendance records...</td></tr>';

    }



    try {

        if (cachedClasses.length === 0 || cachedSubjects.length === 0) {

            const [classes, subjects] = await Promise.all([

                apiFetch('/api/v1/admin/classes'),

                apiFetch('/api/v1/admin/subjects')

            ]);

            cachedClasses = classes;

            cachedSubjects = subjects;

        }



        const classFilter = document.getElementById('attendanceClassFilter');

        if (classFilter && classFilter.children.length <= 1) {

            classFilter.innerHTML = '<option value="">All Classes</option>' +

                cachedClasses.map(c => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join('');

        }



        const subFilter = document.getElementById('attendanceSubjectFilter');

        if (subFilter && subFilter.children.length <= 1) {

            subFilter.innerHTML = '<option value="">All Subjects</option>' +

                cachedSubjects.map(s => `<option value="${s.id}">${escapeHtml(s.code)} - ${escapeHtml(s.name)}</option>`).join('');

        }



        const classVal = document.getElementById('attendanceClassFilter')?.value;

        const subVal = document.getElementById('attendanceSubjectFilter')?.value;

        const statusVal = document.getElementById('attendanceStatusFilter')?.value;

        const dateVal = document.getElementById('attendanceDateFilter')?.value;



        const params = new URLSearchParams();

        params.append('limit', '300');

        if (classVal) params.append('class_id', classVal);

        if (subVal) params.append('subject_id', subVal);

        if (statusVal) params.append('status', statusVal);

        if (dateVal) params.append('date', dateVal);



        const records = await apiFetch(`/api/v1/admin/attendance?${params.toString()}`);

        cachedAttendance = records;

        renderAttendanceTable();

    } catch (e) {

        console.error("Failed to load attendance records:", e);

        showToast("Failed to load attendance records", "danger");

        if (tbody) {

            tbody.innerHTML = `<tr><td colspan="11" class="text-center text-danger py-4"><i class="fa-solid fa-triangle-exclamation mr-2"></i> Failed to load attendance records: ${escapeHtml(e.message || 'Network or server error')} <br><button class="btn btn-sm btn-outline-secondary mt-2" onclick="loadAttendanceTab()"><i class="fa-solid fa-rotate-right"></i> Retry</button></td></tr>`;

        }

    }

}



function renderAttendanceTable() {

    const searchVal = (document.getElementById('attendanceSearch')?.value || '').toLowerCase().trim();

    const tbody = document.querySelector('#attendanceTable tbody');

    if (!tbody) return;



    const filtered = cachedAttendance.filter(r => {

        const text = `${r.student_name || ''} ${r.student_roll || ''} ${r.subject_code || ''} ${r.class_name || ''}`.toLowerCase();

        return text.includes(searchVal);

    });



    if (filtered.length === 0) {

        tbody.innerHTML = '<tr><td colspan="11" class="text-center text-muted py-4"><i class="fa-solid fa-inbox mr-2"></i> No attendance records yet.</td></tr>';

        return;

    }

    const todayStr = new Date().toISOString().slice(0, 10);

    // Sort: Today's attendance and newest records strictly at the top!
    filtered.sort((a, b) => {
        const dateA = a.session_date || '';
        const dateB = b.session_date || '';
        if (dateA !== dateB) {
            return dateB.localeCompare(dateA);
        }
        if ((b.session_id || 0) !== (a.session_id || 0)) {
            return (b.session_id || 0) - (a.session_id || 0);
        }
        return (b.id || 0) - (a.id || 0);
    });

    tbody.innerHTML = filtered.map(r => {
        const isToday = (r.session_date === todayStr);
        let badgeClass = 'badge-secondary';
        if (r.status === 'PRESENT') badgeClass = 'badge-success';
        else if (r.status === 'ABSENT') badgeClass = 'badge-danger';
        else if (r.status === 'OD') badgeClass = 'badge-info';
        else if (r.status === 'UNCERTAIN') badgeClass = 'badge-warning';

        return `
            <tr ${isToday ? 'style="background: rgba(16, 185, 129, 0.05);"' : ''}>
                <td>
                    ${isToday ? `<span class="badge badge-success" style="border: 1px solid rgba(16, 185, 129, 0.4); font-size: 0.7rem; padding: 2px 6px; margin-right: 6px;"><i class="fa-solid fa-clock mr-1"></i>Today</span>` : ''}
                    <strong>${escapeHtml(r.session_date || '?')}</strong>
                </td>

                <td><strong>${escapeHtml(r.student_roll || '—')}</strong></td>

                <td>${escapeHtml(r.student_name || '—')}</td>

                <td>${escapeHtml(r.class_name || '—')}</td>

                <td><small>${escapeHtml(r.subject_code || '—')}</small></td>

                <td><span class="badge ${badgeClass}">${r.status}</span></td>

                <td><span class="badge badge-secondary small">${r.recognized_via || 'MANUAL'}</span></td>

                <td>${escapeHtml(r.od_reason || '—')}</td>

                <td>

                    <small class="text-muted"><strong>${escapeHtml(r.marked_by_name || 'Unknown historical marker')}</strong></small>

                    ${r.last_modified_by_name && r.last_modified_by_name !== r.marked_by_name ? `

                        <br><small class="text-xs text-muted" title="Edited by ${escapeHtml(r.last_modified_by_name)} on ${r.last_modified_at || ''}"><i class="fa-solid fa-pen mr-1"></i>Edited by ${escapeHtml(r.last_modified_by_name)}</small>

                    ` : ''}

                </td>

                <td>

                    <div class="btn-group gap-1">

                        <button class="btn btn-sm btn-outline-secondary" onclick="openEditAttendanceModal(${r.id})" title="Correct Attendance">

                            <i class="fa-solid fa-pen"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-danger" onclick="confirmDeleteAttendance(${r.id})" title="Delete Record">

                            <i class="fa-solid fa-trash"></i>

                        </button>

                    </div>

                </td>

            </tr>

        `;

    }).join('');

}



function openManualAttendanceModal() {

    const body = `

        <form id="manualAttendanceForm">

            <div class="alert alert-info">

                <i class="fa-solid fa-circle-info"></i>

                Manually record or override attendance for a student in a class session.

            </div>



            <div class="grid-2-col gap-3 mt-3">

                <div class="form-group">

                    <label>Session ID *</label>

                    <input type="number" id="manSessionId" class="form-control" required placeholder="e.g. 1" min="1">

                </div>

                <div class="form-group">

                    <label>Student ID *</label>

                    <input type="number" id="manStudentId" class="form-control" required placeholder="e.g. 1" min="1">

                </div>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>Attendance Status *</label>

                    <select id="manStatus" class="form-control" required onchange="toggleManualOdReason(this.value)">

                        <option value="PRESENT">PRESENT</option>

                        <option value="ABSENT">ABSENT</option>

                        <option value="OD">ON DUTY (OD)</option>

                        <option value="UNCERTAIN">UNCERTAIN</option>

                    </select>

                </div>

                <div class="form-group" id="manOdReasonGroup" style="display: none;">

                    <label>OD Reason</label>

                    <input type="text" id="manOdReason" class="form-control" placeholder="e.g. Sports meet, Symposium">

                </div>

            </div>



            <div class="modal-actions mt-4">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-success"><i class="fa-solid fa-plus"></i> Save Attendance</button>

            </div>

        </form>

    `;

    openAdminModal("Record Manual Attendance", body);



    document.getElementById('manualAttendanceForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const payload = {

            session_id: parseInt(document.getElementById('manSessionId').value),

            student_id: parseInt(document.getElementById('manStudentId').value),

            status: document.getElementById('manStatus').value,

            od_reason: document.getElementById('manStatus').value === 'OD' ? document.getElementById('manOdReason').value.trim() : null

        };



        try {

            await apiFetch('/api/v1/admin/attendance/manual', {

                method: 'POST',

                body: JSON.stringify(payload)

            });

            showToast("Manual attendance recorded successfully", "success");

            closeAdminModal();

            loadAttendanceTab();

        } catch (err) {

            showToast(err.message || "Failed to record manual attendance", "danger");

        }

    });

}



function toggleManualOdReason(statusVal) {

    const group = document.getElementById('manOdReasonGroup');

    if (group) {

        group.style.display = statusVal === 'OD' ? 'block' : 'none';

    }

}



function openEditAttendanceModal(recordId) {

    const rec = cachedAttendance.find(r => r.id === recordId);

    if (!rec) return;



    const body = `

        <form id="editAttendanceForm">

            <div class="profile-card mb-3">

                <p><strong>Student:</strong> ${escapeHtml(rec.student_name)} (${escapeHtml(rec.student_roll)})</p>

                <p><strong>Session:</strong> #${rec.session_id} • ${escapeHtml(rec.subject_code || '')} - ${escapeHtml(rec.subject_name || '')} (${escapeHtml(rec.session_date || '')})</p>

                <p><strong>Current Status:</strong> <span class="badge badge-info">${rec.status}</span></p>

            </div>



            <div class="grid-2-col gap-3 mt-3">

                <div class="form-group">

                    <label>Corrected Status *</label>

                    <select id="editAttStatus" class="form-control" required onchange="toggleEditOdReason(this.value)">

                        <option value="PRESENT" ${rec.status === 'PRESENT' ? 'selected' : ''}>PRESENT</option>

                        <option value="ABSENT" ${rec.status === 'ABSENT' ? 'selected' : ''}>ABSENT</option>

                        <option value="OD" ${rec.status === 'OD' ? 'selected' : ''}>ON DUTY (OD)</option>

                        <option value="UNCERTAIN" ${rec.status === 'UNCERTAIN' ? 'selected' : ''}>UNCERTAIN</option>

                    </select>

                </div>

                <div class="form-group">

                    <label>Review Status</label>

                    <select id="editAttReview" class="form-control">

                        <option value="APPROVED" ${rec.review_status === 'APPROVED' ? 'selected' : ''}>APPROVED</option>

                        <option value="PENDING" ${rec.review_status === 'PENDING' ? 'selected' : ''}>PENDING</option>

                        <option value="REJECTED" ${rec.review_status === 'REJECTED' ? 'selected' : ''}>REJECTED</option>

                    </select>

                </div>

            </div>



            <div class="form-group mt-2" id="editOdReasonGroup" style="${rec.status === 'OD' ? 'display: block;' : 'display: none;'}">

                <label>OD Reason</label>

                <input type="text" id="editAttOdReason" class="form-control" value="${escapeHtml(rec.od_reason || '')}" placeholder="Reason for On Duty status">

            </div>



            <div class="modal-actions mt-4">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-primary"><i class="fa-solid fa-save"></i> Save Correction</button>

            </div>

        </form>

    `;

    openAdminModal(`Correct Attendance #${recordId}`, body);



    document.getElementById('editAttendanceForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const newStatus = document.getElementById('editAttStatus').value;

        const payload = {

            status: newStatus,

            review_status: document.getElementById('editAttReview').value,

            od_reason: newStatus === 'OD' ? document.getElementById('editAttOdReason').value.trim() : null

        };



        try {

            await apiFetch(`/api/v1/admin/attendance/${recordId}`, {

                method: 'PUT',

                body: JSON.stringify(payload)

            });

            showToast("Attendance corrected successfully", "success");

            closeAdminModal();

            loadAttendanceTab();

        } catch (err) {

            showToast(err.message || "Failed to correct attendance", "danger");

        }

    });

}



function toggleEditOdReason(statusVal) {

    const group = document.getElementById('editOdReasonGroup');

    if (group) {

        group.style.display = statusVal === 'OD' ? 'block' : 'none';

    }

}



async function confirmDeleteAttendance(recordId) {

    if (!confirm(`Are you sure you want to permanently delete attendance record #${recordId}?`)) return;

    try {

        await apiFetch(`/api/v1/admin/attendance/${recordId}`, { method: 'DELETE' });

        showToast("Attendance record deleted", "success");

        loadAttendanceTab();

    } catch (err) {

        showToast(err.message || "Failed to delete attendance record", "danger");

    }

}





// ====================================================

// TAB: CLASS SESSIONS MANAGEMENT

// ====================================================

async function loadSessionsTab() {

    const tbody = document.querySelector('#sessionsTable tbody');

    if (tbody) {

        tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading class sessions...</td></tr>';

    }



    try {

        if (cachedClasses.length === 0) {

            cachedClasses = await apiFetch('/api/v1/admin/classes');

        }

        const clsFilter = document.getElementById('sessionClassFilter');

        if (clsFilter && clsFilter.children.length <= 1) {

            clsFilter.innerHTML = '<option value="">All Classes</option>' +

                cachedClasses.map(c => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join('');

        }



        const dateVal = document.getElementById('sessionDateFilter')?.value;

        const classVal = document.getElementById('sessionClassFilter')?.value;

        const statusVal = document.getElementById('sessionStatusFilter')?.value;



        const params = new URLSearchParams();

        if (dateVal) params.append('date', dateVal);

        if (classVal) params.append('class_id', classVal);

        if (statusVal) params.append('status', statusVal);



        const sessions = await apiFetch(`/api/v1/admin/sessions?${params.toString()}`);

        cachedSessions = sessions;

        renderSessionsTable();

    } catch (e) {

        console.error("Failed to load class sessions:", e);

        showToast("Failed to load class sessions", "danger");

        if (tbody) {

            tbody.innerHTML = `<tr><td colspan="8" class="text-center text-danger py-4"><i class="fa-solid fa-triangle-exclamation mr-2"></i> Failed to load class sessions: ${escapeHtml(e.message || 'Network or server error')} <br><button class="btn btn-sm btn-outline-secondary mt-2" onclick="loadSessionsTab()"><i class="fa-solid fa-rotate-right"></i> Retry</button></td></tr>`;

        }

    }

}



function renderSessionsTable() {

    const tbody = document.querySelector('#sessionsTable tbody');

    if (!tbody) return;



    if (cachedSessions.length === 0) {

        tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4"><i class="fa-solid fa-inbox mr-2"></i> No class sessions yet.</td></tr>';

        return;

    }

    const todayStr = new Date().toISOString().slice(0, 10);

    // Sort: Today's sessions and newest dates strictly at the top!
    const sortedSessions = cachedSessions.slice().sort((a, b) => {
        const dateA = a.date || '';
        const dateB = b.date || '';
        if (dateA !== dateB) {
            return dateB.localeCompare(dateA);
        }
        return (b.id || 0) - (a.id || 0);
    });

    tbody.innerHTML = sortedSessions.map(s => {
        const isToday = (s.date === todayStr);
        let badgeClass = 'badge-secondary';
        if (s.status === 'ACTIVE') badgeClass = 'badge-success';
        else if (s.status === 'SCHEDULED') badgeClass = 'badge-info';
        else if (s.status === 'CANCELLED') badgeClass = 'badge-danger';

        return `
            <tr ${isToday ? 'style="background: rgba(16, 185, 129, 0.05);"' : ''}>
                <td><strong>#${s.id}</strong></td>
                <td>
                    ${isToday ? `<span class="badge badge-success" style="border: 1px solid rgba(16, 185, 129, 0.4); font-size: 0.7rem; padding: 2px 6px; margin-right: 6px;"><i class="fa-solid fa-clock mr-1"></i>Today</span>` : ''}
                    <strong>${escapeHtml(s.date || '?')}</strong>
                </td>

                <td>${escapeHtml(s.class_name || '—')}</td>

                <td><strong>${escapeHtml(s.subject_code || '—')}</strong> <small class="text-muted">${escapeHtml(s.subject_name || '')}</small></td>

                <td>${escapeHtml(s.faculty_name || '—')}</td>

                <td><span class="badge ${badgeClass}">${s.status}</span></td>

                <td><span class="badge badge-info">${s.attendance_count ?? 0} Records</span></td>

                <td>

                    <div class="btn-group gap-1">

                        <button class="btn btn-sm btn-outline-info" onclick="viewSessionRoster(${s.id})" title="Inspect Roster">

                            <i class="fa-solid fa-list-check"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-secondary" onclick="openEditSessionModal(${s.id})" title="Edit Session">

                            <i class="fa-solid fa-pen"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-danger" onclick="confirmDeleteSession(${s.id}, ${s.attendance_count ?? 0})" title="Delete Session">

                            <i class="fa-solid fa-trash"></i>

                        </button>

                    </div>

                </td>

            </tr>

        `;

    }).join('');

}



function openCreateSessionModal() {

    const today = new Date().toISOString().split('T')[0];

    const facOpts = cachedFaculty.map(f => `<option value="${f.id}">${escapeHtml(f.full_name)} (${escapeHtml(f.employee_id)})</option>`).join('');



    const body = `

        <form id="createSessionForm">

            <div class="grid-2-col gap-3">

                <div class="form-group">

                    <label>Session Date *</label>

                    <input type="date" id="newSessDate" class="form-control" required value="${today}">

                </div>

                <div class="form-group">

                    <label>Faculty Member *</label>

                    <select id="newSessFaculty" class="form-control" required>

                        <option value="">Select Faculty</option>

                        ${facOpts}

                    </select>

                </div>

            </div>



            <div class="grid-2-col gap-3 mt-2">

                <div class="form-group">

                    <label>Timetable Entry ID (Optional)</label>

                    <input type="number" id="newSessTimetableId" class="form-control" placeholder="e.g. 1" min="1">

                </div>

                <div class="form-group">

                    <label>Initial Status</label>

                    <select id="newSessStatus" class="form-control">

                        <option value="SCHEDULED">SCHEDULED</option>

                        <option value="ACTIVE">ACTIVE</option>

                    </select>

                </div>

            </div>



            <div class="modal-actions mt-4">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-success"><i class="fa-solid fa-plus"></i> Create Session</button>

            </div>

        </form>

    `;

    openAdminModal("Create Class Session", body);



    document.getElementById('createSessionForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const ttId = document.getElementById('newSessTimetableId').value;

        const payload = {

            date: document.getElementById('newSessDate').value,

            faculty_id: parseInt(document.getElementById('newSessFaculty').value),

            timetable_entry_id: ttId ? parseInt(ttId) : null,

            status: document.getElementById('newSessStatus').value

        };



        try {

            await apiFetch('/api/v1/admin/sessions', {

                method: 'POST',

                body: JSON.stringify(payload)

            });

            showToast("Session created successfully", "success");

            closeAdminModal();

            loadSessionsTab();

        } catch (err) {

            showToast(err.message || "Failed to create session", "danger");

        }

    });

}



function openEditSessionModal(sessionId) {

    const sess = cachedSessions.find(s => s.id === sessionId);

    if (!sess) return;



    const facOpts = cachedFaculty.map(f => `<option value="${f.id}" ${f.id === sess.faculty_id ? 'selected' : ''}>${escapeHtml(f.full_name)} (${escapeHtml(f.employee_id)})</option>`).join('');



    const body = `

        <form id="editSessionForm">

            <div class="grid-2-col gap-3">

                <div class="form-group">

                    <label>Session Date</label>

                    <input type="date" id="editSessDate" class="form-control" value="${sess.date}">

                </div>

                <div class="form-group">

                    <label>Faculty Member</label>

                    <select id="editSessFaculty" class="form-control">

                        ${facOpts}

                    </select>

                </div>

            </div>



            <div class="form-group mt-2">

                <label>Session Status</label>

                <select id="editSessStatus" class="form-control">

                    <option value="SCHEDULED" ${sess.status === 'SCHEDULED' ? 'selected' : ''}>SCHEDULED</option>

                    <option value="ACTIVE" ${sess.status === 'ACTIVE' ? 'selected' : ''}>ACTIVE</option>

                    <option value="COMPLETED" ${sess.status === 'COMPLETED' ? 'selected' : ''}>COMPLETED</option>

                    <option value="CANCELLED" ${sess.status === 'CANCELLED' ? 'selected' : ''}>CANCELLED</option>

                </select>

            </div>



            <div class="modal-actions mt-4">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-primary"><i class="fa-solid fa-save"></i> Save Changes</button>

            </div>

        </form>

    `;

    openAdminModal(`Edit Session #${sessionId}`, body);



    document.getElementById('editSessionForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const payload = {

            date: document.getElementById('editSessDate').value || undefined,

            faculty_id: parseInt(document.getElementById('editSessFaculty').value),

            status: document.getElementById('editSessStatus').value

        };



        try {

            await apiFetch(`/api/v1/admin/sessions/${sessionId}`, {

                method: 'PUT',

                body: JSON.stringify(payload)

            });

            showToast("Session updated successfully", "success");

            closeAdminModal();

            loadSessionsTab();

        } catch (err) {

            showToast(err.message || "Failed to update session", "danger");

        }

    });

}



function confirmDeleteSession(sessionId, recordCount) {

    let warningText = `Are you sure you want to delete session #${sessionId}?`;

    let cascadeOption = '';



    if (recordCount > 0) {

        warningText = `This session contains <strong>${recordCount}</strong> attendance record(s).`;

        cascadeOption = `

            <div class="form-check mt-3 alert alert-danger">

                <label class="d-flex align-center gap-2">

                    <input type="checkbox" id="cascadeDeleteCheck">

                    <span><strong>Confirm Cascading Deletion:</strong> Permanently delete this session and all ${recordCount} associated attendance records.</span>

                </label>

            </div>

        `;

    }



    const body = `

        <p>${warningText}</p>

        ${cascadeOption}

        <div class="modal-actions mt-4">

            <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

            <button type="button" class="btn btn-danger" onclick="executeDeleteSession(${sessionId}, ${recordCount > 0})">

                <i class="fa-solid fa-trash"></i> Delete Session

            </button>

        </div>

    `;

    openAdminModal(`Delete Session #${sessionId}`, body);

}



async function executeDeleteSession(sessionId, requiresCascade) {

    let cascade = false;

    if (requiresCascade) {

        const chk = document.getElementById('cascadeDeleteCheck');

        if (!chk || !chk.checked) {

            showToast("Please check the confirmation box to delete the session and its records", "warning");

            return;

        }

        cascade = true;

    }



    try {

        await apiFetch(`/api/v1/admin/sessions/${sessionId}?cascade=${cascade}`, { method: 'DELETE' });

        showToast("Session deleted successfully", "success");

        closeAdminModal();

        loadSessionsTab();

    } catch (err) {

        showToast(err.message || "Failed to delete session", "danger");

    }

}



async function viewSessionRoster(sessionId) {

    try {

        const details = await apiFetch(`/api/v1/admin/sessions/${sessionId}`);

        const roster = details.roster || details.students || [];

        const summary = details.summary || {};

        const totalStudents = summary.total_students ?? details.total_students ?? roster.length;

        const presentCount = summary.present_count ?? details.present_count ?? 0;

        const absentCount = summary.absent_count ?? details.absent_count ?? 0;

        const odCount = summary.od_count ?? details.od_count ?? 0;



        const rows = roster.map(st => {

            const stStatus = st.attendance_status || st.status || 'UNMARKED';

            const stName = st.full_name || st.student_name || '—';

            let badgeClass = 'badge-secondary';

            if (stStatus === 'PRESENT') badgeClass = 'badge-success';

            else if (stStatus === 'ABSENT') badgeClass = 'badge-danger';

            else if (stStatus === 'OD') badgeClass = 'badge-info';

            else if (stStatus === 'UNCERTAIN') badgeClass = 'badge-warning';



            return `

                <tr>

                    <td><strong>${escapeHtml(st.roll_number || '—')}</strong></td>

                    <td>${escapeHtml(stName)}</td>

                    <td><span class="badge ${badgeClass}">${stStatus}</span></td>

                    <td>${st.confidence ? `${st.confidence.toFixed(1)}%` : '—'}</td>

                    <td><small class="text-muted">${st.recognized_via || '—'}</small></td>

                    <td><small class="text-muted">${st.marked_at ? formatDate(st.marked_at) : '—'}</small></td>

                </tr>

            `;

        }).join('') || '<tr><td colspan="6" class="text-center text-muted">No students in session roster.</td></tr>';



        const body = `

            <div class="profile-card mb-3">

                <div class="grid-2-col gap-2">

                    <div>

                        <p><strong>Session ID:</strong> #${details.session_id || details.id}</p>

                        <p><strong>Subject:</strong> ${escapeHtml(details.subject_name || '')} (${escapeHtml(details.subject_code || '')})</p>

                        <p><strong>Class Section:</strong> ${escapeHtml(details.class_name || '')}</p>

                    </div>

                    <div>

                        <p><strong>Faculty:</strong> ${escapeHtml(details.faculty_name || '')}</p>

                        <p><strong>Date:</strong> ${details.date}</p>

                        <p><strong>Status:</strong> <span class="badge badge-info">${details.status}</span></p>

                    </div>

                </div>

            </div>

            <div class="metrics-grid mb-3">

                <div class="metric-card" style="padding: 10px;">

                    <span class="small text-muted">Total Enrolled</span>

                    <h4>${totalStudents}</h4>

                </div>

                <div class="metric-card" style="padding: 10px;">

                    <span class="small text-muted">Present</span>

                    <h4 class="text-success">${presentCount}</h4>

                </div>

                <div class="metric-card" style="padding: 10px;">

                    <span class="small text-muted">Absent</span>

                    <h4 class="text-danger">${absentCount}</h4>

                </div>

                <div class="metric-card" style="padding: 10px;">

                    <span class="small text-muted">On Duty</span>

                    <h4 class="text-info">${odCount}</h4>

                </div>

            </div>

            <div class="table-responsive" style="max-height: 350px; overflow-y: auto;">

                <table class="data-table">

                    <thead>

                        <tr>

                            <th>Roll Number</th>

                            <th>Student Name</th>

                            <th>Status</th>

                            <th>Confidence</th>

                            <th>Source</th>

                            <th>Marked At</th>

                        </tr>

                    </thead>

                    <tbody>${rows}</tbody>

                </table>

            </div>

            <div class="modal-actions mt-4">

                <button type="button" class="btn btn-secondary btn-block" onclick="closeAdminModal()">Close</button>

            </div>

        `;

        openAdminModal(`Session #${sessionId} — Roster Inspection`, body);

    } catch (err) {

        showToast(err.message || "Failed to load session roster", "danger");

    }

}





// ====================================================

// TAB: BIOMETRIC FACE PROFILES & RECOGNITION CONTROL

// ====================================================

async function loadBiometricsTab() {

    try {

        if (cachedClasses.length === 0) {

            cachedClasses = await apiFetch('/api/v1/admin/classes');

        }

        const clsFilter = document.getElementById('bioClassFilter');

        if (clsFilter && clsFilter.children.length <= 1) {

            clsFilter.innerHTML = '<option value="">All Classes</option>' +

                cachedClasses.map(c => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join('');

        }



        const [summary, students] = await Promise.all([

            apiFetch('/api/v1/admin/biometrics/summary'),

            (async () => {

                const searchVal = document.getElementById('bioSearch')?.value || '';

                const statusVal = document.getElementById('bioStatusFilter')?.value;

                const classVal = document.getElementById('bioClassFilter')?.value;



                const params = new URLSearchParams();

                if (searchVal) params.append('search', searchVal);

                if (statusVal !== "" && statusVal !== undefined) params.append('enrolled_only', statusVal);

                if (classVal) params.append('class_id', classVal);



                return await apiFetch(`/api/v1/admin/biometrics/students?${params.toString()}`);

            })()

        ]);



        if (document.getElementById('bioEngineName')) {

            document.getElementById('bioEngineName').innerText = `${summary.model_name} ${summary.model_version}`;

        }

        if (document.getElementById('bioDimension')) {

            document.getElementById('bioDimension').innerText = `${summary.dimension}D (${summary.distance_metric})`;

        }

        if (document.getElementById('bioEnrolledCount')) {

            document.getElementById('bioEnrolledCount').innerText = summary.enrolled_count ?? 0;

        }

        if (document.getElementById('bioPendingCount')) {

            document.getElementById('bioPendingCount').innerText = summary.pending_count ?? 0;

        }



        cachedBiometrics = students;

        renderBiometricsTable();

    } catch (e) {

        showToast("Failed to load biometric data", "danger");

    }

}



function renderBiometricsTable() {

    const searchVal = (document.getElementById('bioSearch')?.value || '').toLowerCase().trim();

    const tbody = document.querySelector('#biometricsTable tbody');

    if (!tbody) return;



    const filtered = cachedBiometrics.filter(b => {

        const text = `${b.full_name || ''} ${b.roll_number || ''} ${b.class_name || ''}`.toLowerCase();

        return text.includes(searchVal);

    });



    if (filtered.length === 0) {

        tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted">No biometric records match the filter.</td></tr>';

        return;

    }



    tbody.innerHTML = filtered.map(b => {

        const isEnrolled = b.enrolled || b.template_count >= 1;

        const statusBadge = isEnrolled

            ? '<span class="badge badge-success"><i class="fa-solid fa-check"></i> Enrolled</span>'

            : `<span class="badge badge-warning"><i class="fa-solid fa-clock"></i> Not Enrolled</span>`;



        const datasetBtn = `<button class="btn btn-sm btn-outline-info" onclick="openStudentDatasetModal(${b.student_id}, '${escapeHtml(b.full_name)}', '${escapeHtml(b.roll_number)}')" title="View Face Dataset & Photos">

            <i class="fa-solid fa-images"></i> Dataset

        </button>`;



        const enrollBtn = isEnrolled

            ? `<button class="btn btn-sm btn-outline-warning" onclick="openAdminEnrollModal(${b.student_id}, '${escapeHtml(b.full_name)}', '${escapeHtml(b.roll_number)}', true)" title="Replace Face Enrollment">

                   <i class="fa-solid fa-arrows-rotate"></i> Replace

               </button>`

            : `<button class="btn btn-sm btn-success" onclick="openAdminEnrollModal(${b.student_id}, '${escapeHtml(b.full_name)}', '${escapeHtml(b.roll_number)}', false)" title="Add Face Enrollment">

                   <i class="fa-solid fa-camera"></i> Add Face

               </button>`;



        const addPhotosBtn = `<button class="btn btn-sm btn-outline-primary" onclick="openAdminMultiEnrollModal(${b.student_id}, '${escapeHtml(b.full_name)}', '${escapeHtml(b.roll_number)}', false)" title="Upload Multiple Face Photos">

            <i class="fa-solid fa-cloud-arrow-up"></i> Upload

        </button>`;



        const resetBtn = b.template_count > 0

            ? `<button class="btn btn-sm btn-outline-danger" onclick="confirmResetBiometrics(${b.student_id}, '${escapeHtml(b.full_name)}', ${b.template_count})" title="Revoke & Reset Templates">

                   <i class="fa-solid fa-trash-arrow-up"></i>

               </button>`

            : '';



        return `

            <tr>

                <td><strong>${escapeHtml(b.roll_number)}</strong></td>

                <td>${escapeHtml(b.full_name)}</td>

                <td>${escapeHtml(b.class_name || '—')}</td>

                <td>${statusBadge}</td>

                <td><span class="badge badge-primary">${b.template_count} template(s)</span></td>

                <td><small class="text-muted">${escapeHtml(b.model_name)} / ${escapeHtml(b.detector_name)}</small></td>

                <td><small class="text-muted">${b.last_enrollment_at ? formatDate(b.last_enrollment_at) : 'Never'}</small></td>

                <td>

                    <div class="btn-group gap-1">

                        ${datasetBtn}

                        ${enrollBtn}

                        ${addPhotosBtn}

                        ${resetBtn}

                    </div>

                </td>

            </tr>

        `;

    }).join('');

}



function openAdminEnrollModal(studentId, fullName, rollNumber, isReplace) {

    const title = isReplace ? `Replace Face — ${fullName}` : `Add Face — ${fullName}`;

    const btnLabel = isReplace ? 'Confirm Replace' : 'Confirm Enrollment';

    const warningMsg = isReplace

        ? '<div class="alert alert-warning"><i class="fa-solid fa-triangle-exclamation"></i> <strong>Note:</strong> Replacing face will delete the student\'s existing biometric templates.</div>'

        : '';



    const body = `

        <div class="enroll-modal-content">

            <div class="card p-3 mb-3 bg-dark-subtle border">

                <strong>Student:</strong> ${escapeHtml(fullName)}<br>

                <strong>Roll Number:</strong> ${escapeHtml(rollNumber)}

            </div>

            ${warningMsg}

            <div class="form-group mb-3">

                <label><strong>Select Student Photo (JPEG/PNG):</strong></label>

                <input type="file" id="adminEnrollFileInput" class="form-control" accept="image/jpeg,image/png,image/webp" onchange="previewAdminEnrollImage(event)">

            </div>

            <div id="adminEnrollPreviewContainer" class="text-center mb-3" style="display: none;">

                <img id="adminEnrollPreviewImg" src="" alt="Face Preview" style="max-width: 220px; max-height: 220px; border-radius: 8px; border: 2px solid var(--accent, #c5a059); object-fit: cover;">

                <div class="text-success small mt-1"><i class="fa-solid fa-circle-check"></i> Image selected for enrollment</div>

            </div>

            <div id="adminEnrollError" class="alert alert-danger" style="display: none;"></div>

            <div class="modal-actions mt-3">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="button" id="adminEnrollSubmitBtn" class="btn ${isReplace ? 'btn-warning' : 'btn-success'}" onclick="executeAdminEnroll(${studentId}, ${isReplace})">

                    <i class="fa-solid fa-upload"></i> ${btnLabel}

                </button>

            </div>

        </div>

    `;

    openAdminModal(title, body);

}



function previewAdminEnrollImage(event) {

    const file = event.target.files && event.target.files[0];

    const previewContainer = document.getElementById('adminEnrollPreviewContainer');

    const previewImg = document.getElementById('adminEnrollPreviewImg');

    const errBox = document.getElementById('adminEnrollError');

    if (errBox) errBox.style.display = 'none';



    if (file) {

        const reader = new FileReader();

        reader.onload = function(e) {

            if (previewImg) previewImg.src = e.target.result;

            if (previewContainer) previewContainer.style.display = 'block';

        };

        reader.readAsDataURL(file);

    } else {

        if (previewContainer) previewContainer.style.display = 'none';

    }

}



async function executeAdminEnroll(studentId, isReplace) {

    const fileInput = document.getElementById('adminEnrollFileInput');

    const errBox = document.getElementById('adminEnrollError');

    const submitBtn = document.getElementById('adminEnrollSubmitBtn');



    if (!fileInput || !fileInput.files || fileInput.files.length === 0) {

        if (errBox) {

            errBox.innerText = 'Please select a photo file to enroll.';

            errBox.style.display = 'block';

        }

        return;

    }



    const file = fileInput.files[0];

    const formData = new FormData();

    formData.append('file', file);



    if (submitBtn) {

        submitBtn.disabled = true;

        submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Processing...';

    }

    if (errBox) errBox.style.display = 'none';



    try {

        const token = getAuthToken();

        const url = `/api/v1/admin/students/${studentId}/enroll-face?replace=${isReplace}`;

        const response = await fetch(url, {

            method: 'POST',

            credentials: 'include',

            headers: token ? { 'Authorization': `Bearer ${token}` } : {},

            body: formData

        });



        const data = await response.json();

        if (!response.ok) {

            throw new Error(data.detail || data.message || 'Enrollment failed');

        }



        showToast(data.message || 'Face enrolled successfully', 'success');

        closeAdminModal();

        loadBiometricsTab();

    } catch (err) {

        if (errBox) {

            errBox.innerText = err.message || 'Face enrollment failed. Ensure a single clear face is visible.';

            errBox.style.display = 'block';

        }

        if (submitBtn) {

            submitBtn.disabled = false;

            submitBtn.innerHTML = isReplace ? '<i class="fa-solid fa-upload"></i> Confirm Replace' : '<i class="fa-solid fa-upload"></i> Confirm Enrollment';

        }

    }

}



function confirmResetBiometrics(studentId, fullName, templateCount) {

    const body = `

        <div class="alert alert-danger">

            <i class="fa-solid fa-triangle-exclamation"></i>

            <strong>Revoke Biometrics Warning:</strong>

            Are you sure you want to revoke and delete all <strong>${templateCount}</strong> facial recognition template(s) for <strong>${escapeHtml(fullName)}</strong>?

        </div>

        <p class="text-muted small mt-2">The student will be returned to <em>Pending Enrollment</em> status and must re-enroll their face on a mobile device or at the administrative terminal before live camera attendance will recognize them.</p>

        <div class="modal-actions mt-4">

            <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

            <button type="button" class="btn btn-danger" onclick="executeResetBiometrics(${studentId})">

                <i class="fa-solid fa-trash-arrow-up"></i> Revoke & Reset

            </button>

        </div>

    `;

    openAdminModal(`Reset Biometrics — ${fullName}`, body);

}



async function executeResetBiometrics(studentId) {

    try {

        const res = await apiFetch(`/api/v1/admin/biometrics/${studentId}/reset`, { method: 'POST' });

        showToast(res.message || "Biometric templates deleted successfully", "success");

        closeAdminModal();

        loadBiometricsTab();

    } catch (err) {

        showToast(err.message || "Failed to reset biometrics", "danger");

    }

}



// ====================================================

// PHASE 7.8: CANONICAL STUDENT DATASET VIEWER & MULTI-PHOTO ENROLLMENT

// ====================================================



async function openStudentDatasetModal(studentId, fullName, rollNumber) {

    const title = `<i class="fa-solid fa-images text-info mr-2"></i> Face Dataset — ${escapeHtml(fullName)}`;

    const loadingBody = `

        <div class="text-center p-4">

            <i class="fa-solid fa-spinner fa-spin fa-2x text-primary mb-3"></i>

            <div>Loading student dataset photos...</div>

        </div>

    `;

    openAdminModal(title, loadingBody);



    try {

        const dataset = await apiFetch(`/api/v1/admin/students/${studentId}/photos`);

        renderStudentDatasetModal(studentId, fullName, rollNumber, dataset);

    } catch (err) {

        document.getElementById('modalBody').innerHTML = `

            <div class="alert alert-danger">

                <i class="fa-solid fa-circle-exclamation mr-1"></i> Failed to load dataset: ${escapeHtml(err.message)}

            </div>

            <div class="modal-actions">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Close</button>

            </div>

        `;

    }

}



function renderStudentDatasetModal(studentId, fullName, rollNumber, dataset) {

    const photos = dataset.photos || [];

    const photoCount = dataset.photo_count || photos.length;

    const templateCount = dataset.template_count || 0;

    // Same-origin HttpOnly session cookie authenticates image requests (avoid leaking JWTs in query URLs)
    const tokenParam = '';



    let galleryHtml = '';

    if (photos.length === 0) {

        galleryHtml = `

            <div class="text-center p-4 text-muted border rounded" style="background: rgba(15, 23, 42, 0.4);">

                <i class="fa-solid fa-camera fa-2x mb-2 text-secondary"></i>

                <div class="font-bold">No Face Photos Stored</div>

                <div class="small">No photos found in <code>data/student_faces/${escapeHtml(rollNumber)}/</code>.</div>

            </div>

        `;

    } else {

        galleryHtml = `

            <div class="row g-3" style="max-height: 380px; overflow-y: auto; padding-right: 4px;">

                ${photos.map((p, idx) => {

                    const photoId = p.embedding_id != null ? p.embedding_id : encodeURIComponent(p.filename);

                    const deleteArg = p.embedding_id != null ? p.embedding_id : `'${escapeHtml(p.filename)}'`;

                    const cardId = p.embedding_id != null ? `photoCard-${p.embedding_id}` : `photoCard-file-${idx}`;

                    return `

                    <div class="col-6 col-md-4" id="${cardId}">

                        <div class="card h-100 border p-2" style="background: rgba(15, 23, 42, 0.6); border-radius: 8px;">

                            <div class="position-relative" style="height: 120px; overflow: hidden; border-radius: 6px; background: #0b1120;">

                                <img src="/api/v1/admin/students/${studentId}/photos/${photoId}/image${tokenParam}" 

                                     alt="${escapeHtml(p.filename)}"

                                     class="w-100 h-100" 

                                     style="object-fit: cover;"

                                     loading="lazy"

                                     onerror="this.onerror=null; this.src='data:image/svg+xml;utf8,<svg xmlns=\'http://www.w3.org/2000/svg\' width=\'100\' height=\'100\'><rect width=\'100\' height=\'100\' fill=\'%23334155\'/><text x=\'50%\' y=\'50%\' fill=\'%2394a3b8\' font-size=\'12\' text-anchor=\'middle\' dy=\'.3em\'>No Image</text></svg>';">

                                <button type="button" class="btn btn-sm btn-danger position-absolute top-0 end-0 m-1" 

                                        style="padding: 2px 6px; border-radius: 50%; opacity: 0.85;"

                                        title="Delete photo"

                                        onclick="confirmDeleteStudentPhoto(${studentId}, ${deleteArg}, '${escapeHtml(p.filename)}', '${escapeHtml(fullName)}', '${escapeHtml(rollNumber)}')">

                                    <i class="fa-solid fa-trash-can" style="font-size: 10px;"></i>

                                </button>

                            </div>

                            <div class="mt-2 small">

                                <div class="font-bold text-truncate" title="${escapeHtml(p.filename)}">${escapeHtml(p.filename)}</div>

                                <div class="text-muted d-flex justify-content-between" style="font-size: 10px;">

                                    <span>${p.created_at ? p.created_at.split('T')[0] : (p.embedding_id ? 'ID: ' + p.embedding_id : 'Disk File')}</span>

                                    ${p.quality_score ? `<span class="text-success font-bold">Q: ${(p.quality_score * 100).toFixed(0)}%</span>` : (p.embedding_id ? '<span class="text-info font-bold">Active</span>' : '<span class="text-secondary">Unlinked</span>')}

                                </div>

                            </div>

                        </div>

                    </div>

                `}).join('')}

            </div>

        `;

    }



    const body = `

        <div class="student-dataset-view">

            <div class="p-3 mb-3 border rounded" style="background: rgba(15, 23, 42, 0.7); border-color: rgba(59, 130, 246, 0.3) !important;">

                <div class="d-flex justify-content-between align-items-center flex-wrap gap-2">

                    <div>

                        <h6 class="mb-0 font-bold text-white">${escapeHtml(fullName)} (${escapeHtml(rollNumber)})</h6>

                        <small class="text-muted"><code>data/student_faces/${escapeHtml(rollNumber)}/</code></small>

                    </div>

                    <div class="d-flex gap-2 flex-wrap align-items-center">

                        <span class="badge badge-primary">${photoCount} Photos</span>

                        <span class="badge badge-success">${templateCount} Active Templates</span>

                    </div>

                </div>

            </div>



            <div class="d-flex justify-content-between align-items-center mb-3">

                <h6 class="mb-0 font-bold"><i class="fa-solid fa-photo-film mr-1 text-primary"></i> Photo Gallery</h6>

                <div class="d-flex gap-2">

                    <button type="button" class="btn btn-sm btn-primary" onclick="openAdminMultiEnrollModal(${studentId}, '${escapeHtml(fullName)}', '${escapeHtml(rollNumber)}', false)">

                        <i class="fa-solid fa-plus mr-1"></i> Add Photos

                    </button>

                    <button type="button" class="btn btn-sm btn-outline-warning" onclick="openAdminMultiEnrollModal(${studentId}, '${escapeHtml(fullName)}', '${escapeHtml(rollNumber)}', true)">

                        <i class="fa-solid fa-arrows-rotate mr-1"></i> Replace All

                    </button>

                </div>

            </div>



            ${galleryHtml}



            <div class="modal-actions mt-3">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Close</button>

            </div>

        </div>

    `;



    document.getElementById('modalBody').innerHTML = body;

}



async function confirmDeleteStudentPhoto(studentId, photoRef, filename, fullName, rollNumber) {

    if (!confirm(`Are you sure you want to delete "${filename}"?\n\nThis will remove the file from data/student_faces/ and delete its biometric template.`)) {

        return;

    }



    try {

        const res = await apiFetch(`/api/v1/admin/students/${studentId}/photos/${photoRef}`, { method: 'DELETE' });

        showToast(res.message || "Photo deleted successfully", "success");

        // Reload dataset modal

        const dataset = await apiFetch(`/api/v1/admin/students/${studentId}/photos`);

        renderStudentDatasetModal(studentId, fullName, rollNumber, dataset);

        loadBiometricsTab();

    } catch (err) {

        showToast(err.message || "Failed to delete photo", "danger");

    }

}



function openAdminMultiEnrollModal(studentId, fullName, rollNumber, isReplace = false) {

    const title = isReplace 

        ? `<i class="fa-solid fa-arrows-rotate text-warning mr-2"></i> Replace Face Dataset — ${escapeHtml(fullName)}`

        : `<i class="fa-solid fa-cloud-arrow-up text-primary mr-2"></i> Add Face Photos — ${escapeHtml(fullName)}`;



    const warningHtml = isReplace

        ? `<div class="alert alert-warning py-2 small mb-3">

               <i class="fa-solid fa-triangle-exclamation mr-1"></i> 

               <strong>Warning:</strong> Replacing will delete ALL previous photos in <code>data/student_faces/${escapeHtml(rollNumber)}/</code> and regenerate templates from the new uploads.

           </div>`

        : '';



    const body = `

        <div class="multi-enroll-modal">

            <div class="p-2 mb-3 border rounded bg-dark-subtle small">

                <strong>Student:</strong> ${escapeHtml(fullName)} | <strong>Register No:</strong> ${escapeHtml(rollNumber)}

            </div>

            ${warningHtml}

            <div class="form-group mb-3">

                <label class="form-label font-bold small">Select 1 or More Face Photos (JPEG, PNG):</label>

                <input type="file" id="multiEnrollFilesInput" class="form-control" multiple accept="image/jpeg,image/png,image/webp">

                <small class="text-muted">You can select multiple photos at once. Each photo will be inspected for a single face.</small>

            </div>

            <div id="multiEnrollStatus" class="small mb-3" style="display: none;"></div>

            <div class="modal-actions">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="button" id="btnSubmitMultiEnroll" class="btn ${isReplace ? 'btn-warning' : 'btn-primary'}" onclick="executeAdminMultiEnroll(${studentId}, '${escapeHtml(fullName)}', '${escapeHtml(rollNumber)}', ${isReplace})">

                    <i class="fa-solid fa-upload mr-1"></i> ${isReplace ? 'Replace Dataset' : 'Upload & Enroll'}

                </button>

            </div>

        </div>

    `;



    openAdminModal(title, body);

}



async function executeAdminMultiEnroll(studentId, fullName, rollNumber, isReplace) {

    const fileInput = document.getElementById('multiEnrollFilesInput');

    const statusBox = document.getElementById('multiEnrollStatus');

    const submitBtn = document.getElementById('btnSubmitMultiEnroll');



    if (!fileInput || !fileInput.files || fileInput.files.length === 0) {

        if (statusBox) {

            statusBox.className = 'alert alert-warning py-2 small mb-3';

            statusBox.style.display = 'block';

            statusBox.innerText = 'Please select at least one photo file.';

        }

        return;

    }



    const formData = new FormData();

    for (let i = 0; i < fileInput.files.length; i++) {

        formData.append('files', fileInput.files[i]);

    }

    formData.append('replace', isReplace.toString());



    if (submitBtn) {

        submitBtn.disabled = true;

        submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Processing embeddings...';

    }

    if (statusBox) {

        statusBox.className = 'alert alert-info py-2 small mb-3';

        statusBox.style.display = 'block';

        statusBox.innerHTML = '<i class="fa-solid fa-gear fa-spin mr-1"></i> Running face detection, quality analysis & saving to canonical dataset...';

    }



    try {

        const token = getAuthToken();

        const url = `/api/v1/admin/students/${studentId}/enroll-photos?replace=${isReplace}`;

        const res = await fetch(url, {

            method: 'POST',

            headers: token ? { 'Authorization': `Bearer ${token}` } : {},

            body: formData,

            credentials: 'include'

        });



        const data = await res.json();

        if (!res.ok) {

            throw new Error(data.detail || data.message || 'Enrollment failed');

        }



        renderMultiEnrollResult(studentId, fullName, rollNumber, data);

        loadBiometricsTab();

    } catch (err) {

        if (statusBox) {

            statusBox.className = 'alert alert-danger py-2 small mb-3';

            statusBox.style.display = 'block';

            statusBox.innerText = err.message || 'Multi-photo enrollment failed.';

        }

        if (submitBtn) {

            submitBtn.disabled = false;

            submitBtn.innerHTML = isReplace ? '<i class="fa-solid fa-upload mr-1"></i> Replace Dataset' : '<i class="fa-solid fa-upload mr-1"></i> Upload & Enroll';

        }

    }

}



function renderMultiEnrollResult(studentId, fullName, rollNumber, result) {

    const items = result.items || [];

    const validCount = result.valid_enrolled || 0;

    const rejCount = result.rejected || 0;

    const total = result.total_files || items.length;



    const body = `

        <div class="multi-enroll-result">

            <div class="alert alert-${validCount > 0 ? 'success' : 'warning'} py-2 mb-3">

                <div class="d-flex align-items-center gap-2">

                    <i class="fa-solid fa-${validCount > 0 ? 'circle-check' : 'circle-exclamation'} fa-lg"></i>

                    <div>

                        <strong>${escapeHtml(result.message || 'Enrollment Finished')}</strong>

                        <div class="small">${validCount} of ${total} photos enrolled (${rejCount} rejected/skipped).</div>

                    </div>

                </div>

            </div>



            <div class="table-responsive" style="max-height: 260px; overflow-y: auto;">

                <table class="table table-sm table-bordered">

                    <thead>

                        <tr>

                            <th>File</th>

                            <th>Status</th>

                            <th>Faces</th>

                            <th>Detail</th>

                        </tr>

                    </thead>

                    <tbody>

                        ${items.map(it => {

                            const isOk = it.status === 'ENROLLED';

                            const badgeClass = isOk ? 'badge-success' : (it.status.includes('DUPLICATE') ? 'badge-warning' : 'badge-danger');

                            return `

                                <tr>

                                    <td><small class="font-bold">${escapeHtml(it.filename)}</small></td>

                                    <td><span class="badge ${badgeClass}">${escapeHtml(it.status)}</span></td>

                                    <td><small>${it.faces_detected}</small></td>

                                    <td><small class="text-muted">${escapeHtml(it.reason || '')}</small></td>

                                </tr>

                            `;

                        }).join('')}

                    </tbody>

                </table>

            </div>



            <div class="modal-actions mt-3 d-flex justify-content-between">

                <button type="button" class="btn btn-outline-info" onclick="openStudentDatasetModal(${studentId}, '${escapeHtml(fullName)}', '${escapeHtml(rollNumber)}')">

                    <i class="fa-solid fa-images mr-1"></i> View Dataset Gallery

                </button>

                <button type="button" class="btn btn-primary" onclick="closeAdminModal()">Done</button>

            </div>

        </div>

    `;



    document.getElementById('modalBody').innerHTML = body;

}





// ====================================================

// FOLDER-BASED STUDENT FACE ENROLLMENT (PHASE 7.7)

// ====================================================



let selectedFolderFiles = [];



function openAdminFolderEnrollModal() {

    selectedFolderFiles = [];

    const body = `

        <div class="folder-enroll-wrapper">

            <div class="alert alert-info py-2 px-3 mb-3 small" style="background: rgba(59, 130, 246, 0.1); border: 1px solid rgba(59, 130, 246, 0.25); border-radius: 8px;">

                <div class="d-flex align-items-center gap-2">

                    <i class="fa-solid fa-circle-info text-primary"></i>

                    <div>

                        <strong>Folder Name = Student Identity:</strong> The folder name MUST be the student's Register Number (e.g., <code>721025149001</code>). Image filenames are completely irrelevant to student identity.

                    </div>

                </div>

            </div>



            <!-- Tab Buttons -->

            <div class="d-flex gap-2 mb-3 border-bottom pb-2">

                <button type="button" id="tabBtnHostPath" class="btn btn-sm btn-primary" onclick="switchFolderEnrollMode('host')">

                    <i class="fa-solid fa-server mr-1"></i> Host / Server Directory

                </button>

                <button type="button" id="tabBtnBrowserUpload" class="btn btn-sm btn-secondary" onclick="switchFolderEnrollMode('browser')">

                    <i class="fa-solid fa-folder-open mr-1"></i> Browser Folder Upload

                </button>

            </div>



            <!-- Host Path Mode -->

            <div id="modeHostPath" class="folder-enroll-mode">

                <div class="form-group mb-3">

                    <label class="form-label font-bold small mb-1">Local Server Dataset Path *</label>

                    <div class="input-group d-flex gap-2">

                        <input type="text" id="adminServerFolderPath" class="form-control" 

                               value="" 

                               placeholder="e.g. data/student_faces or /path/to/dataset" style="flex: 1;">

                        <button type="button" class="btn btn-outline-primary" onclick="scanAdminServerFolderPath()">

                            <i class="fa-solid fa-magnifying-glass mr-1"></i> Scan / Preview

                        </button>

                    </div>

                    <div class="small text-muted mt-1">

                        Enter an absolute path to a student folder (e.g. <code>.../721025149001</code>) or a parent dataset containing multiple student folders.

                    </div>

                </div>



                <div class="form-check mb-3">

                    <label class="d-flex align-items-center gap-2 small">

                        <input type="checkbox" id="hostReplaceCheckbox" class="form-check-input">

                        <span><strong>Replace existing templates</strong> (Overwrites existing biometrics for these students. If unchecked, students with templates are safely skipped).</span>

                    </label>

                </div>



                <div id="hostPathPreviewContainer" class="mb-3" style="display: none;"></div>



                <div class="d-flex justify-content-end gap-2 mt-3">

                    <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                    <button type="button" id="hostEnrollBtn" class="btn btn-success" onclick="executeAdminServerPathEnroll()" style="display: none;">

                        <i class="fa-solid fa-id-card-clip mr-1"></i> Enroll Face Templates

                    </button>

                </div>

            </div>



            <!-- Browser Upload Mode -->

            <div id="modeBrowserUpload" class="folder-enroll-mode" style="display: none;">

                <div class="form-group mb-3">

                    <label class="form-label font-bold small mb-1">Select Student Face Folder *</label>

                    <input type="file" id="adminFolderFilesInput" class="form-control" webkitdirectory directory multiple onchange="handleAdminFolderFilesSelect(event)">

                    <div class="small text-muted mt-1">

                        Select a folder whose name is the student's register number, or a parent folder containing student register number subdirectories.

                    </div>

                </div>



                <div id="browserFolderStats" class="alert alert-secondary py-2 px-3 mb-3 small" style="display: none;"></div>



                <div class="form-check mb-3">

                    <label class="d-flex align-items-center gap-2 small">

                        <input type="checkbox" id="browserReplaceCheckbox" class="form-check-input">

                        <span><strong>Replace existing templates</strong> (Overwrites existing biometrics).</span>

                    </label>

                </div>



                <div class="d-flex justify-content-end gap-2 mt-3">

                    <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                    <button type="button" id="browserEnrollBtn" class="btn btn-primary" onclick="executeAdminFolderUpload()" disabled>

                        <i class="fa-solid fa-cloud-arrow-up mr-1"></i> Upload & Enroll

                    </button>

                </div>

            </div>



            <!-- Progress & Results Container -->

            <div id="folderEnrollProgressContainer" class="mt-3" style="display: none;"></div>

            <div id="folderEnrollResultsContainer" class="mt-3" style="display: none;"></div>

        </div>

    `;



    openAdminModal('Admin Folder-Based Face Enrollment', body);

}



function switchFolderEnrollMode(mode) {

    const hostEl = document.getElementById('modeHostPath');

    const browserEl = document.getElementById('modeBrowserUpload');

    const tabHost = document.getElementById('tabBtnHostPath');

    const tabBrowser = document.getElementById('tabBtnBrowserUpload');

    const previewContainer = document.getElementById('hostPathPreviewContainer');

    const resultsContainer = document.getElementById('folderEnrollResultsContainer');



    if (resultsContainer) resultsContainer.style.display = 'none';



    if (mode === 'host') {

        if (hostEl) hostEl.style.display = 'block';

        if (browserEl) browserEl.style.display = 'none';

        if (tabHost) {

            tabHost.classList.remove('btn-secondary');

            tabHost.classList.add('btn-primary');

        }

        if (tabBrowser) {

            tabBrowser.classList.remove('btn-primary');

            tabBrowser.classList.add('btn-secondary');

        }

    } else {

        if (hostEl) hostEl.style.display = 'none';

        if (browserEl) browserEl.style.display = 'block';

        if (tabHost) {

            tabHost.classList.remove('btn-primary');

            tabHost.classList.add('btn-secondary');

        }

        if (tabBrowser) {

            tabBrowser.classList.remove('btn-secondary');

            tabBrowser.classList.add('btn-primary');

        }

    }

}



function handleAdminFolderFilesSelect(event) {

    const files = event.target.files;

    selectedFolderFiles = Array.from(files || []);



    const statsEl = document.getElementById('browserFolderStats');

    const enrollBtn = document.getElementById('browserEnrollBtn');



    if (!selectedFolderFiles || selectedFolderFiles.length === 0) {

        if (statsEl) statsEl.style.display = 'none';

        if (enrollBtn) enrollBtn.disabled = true;

        return;

    }



    const supportedExts = ['.jpg', '.jpeg', '.png', '.webp'];

    const imageFiles = selectedFolderFiles.filter(f => {

        const ext = (f.name.substring(f.name.lastIndexOf('.')) || '').toLowerCase();

        return supportedExts.includes(ext);

    });



    const folderNames = new Set();

    selectedFolderFiles.forEach(f => {

        const path = f.webkitRelativePath || f.name;

        const parts = path.split('/');

        if (parts.length > 1) {

            for (let i = 0; i < parts.length - 1; i++) {

                if (/^[A-Za-z0-9_-]+$/.test(parts[i])) {

                    folderNames.add(parts[i]);

                }

            }

        }

    });



    if (statsEl) {

        statsEl.style.display = 'block';

        statsEl.innerHTML = `

            <div><strong>Selected:</strong> ${selectedFolderFiles.length} file(s) (${imageFiles.length} valid images).</div>

            <div class="text-muted mt-1">Detected potential student folder keys: <code>${Array.from(folderNames).slice(0, 5).join(', ')}${folderNames.size > 5 ? '...' : ''}</code></div>

        `;

    }



    if (enrollBtn) {

        enrollBtn.disabled = imageFiles.length === 0;

    }

}



async function scanAdminServerFolderPath() {

    const pathInput = document.getElementById('adminServerFolderPath');

    const previewContainer = document.getElementById('hostPathPreviewContainer');

    const enrollBtn = document.getElementById('hostEnrollBtn');



    const folderPath = (pathInput ? pathInput.value : '').trim();

    if (!folderPath) {

        showToast('Please specify a directory path', 'warning');

        return;

    }



    if (previewContainer) {

        previewContainer.style.display = 'block';

        previewContainer.innerHTML = '<div class="text-center p-3 text-muted"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Scanning folder hierarchy and matching registered students...</div>';

    }

    if (enrollBtn) enrollBtn.style.display = 'none';



    try {

        const data = await apiFetch('/api/v1/admin/preview-folder-path', {

            method: 'POST',

            body: JSON.stringify({ folder_path: folderPath })

        });



        let rowsHtml = '';

        data.students.forEach(st => {

            const badgeClass = st.exists_in_db ? 'badge-success' : 'badge-danger';

            const statusText = st.exists_in_db ? 'Registered in DB' : 'Not Found in DB';

            const templateInfo = st.exists_in_db ? `${st.current_template_count} template(s)` : 'N/A';

            rowsHtml += `

                <tr>

                    <td><strong>${escapeHtml(st.roll_number)}</strong></td>

                    <td>${st.full_name ? escapeHtml(st.full_name) : '<span class="text-muted">--</span>'}</td>

                    <td>${st.class_name ? escapeHtml(st.class_name) : '<span class="text-muted">--</span>'}</td>

                    <td><span class="badge ${badgeClass}">${statusText}</span></td>

                    <td>${st.image_files_count} photo(s)</td>

                    <td>${templateInfo}</td>

                </tr>

            `;

        });



        previewContainer.innerHTML = `

            <div class="card p-3 mb-2" style="background: rgba(15, 23, 42, 0.6); border: 1px solid rgba(255,255,255,0.08); border-radius: 8px;">

                <div class="d-flex justify-content-between align-items-center mb-2">

                    <h6 class="mb-0 font-bold"><i class="fa-solid fa-list-check mr-1 text-primary"></i> Pre-flight Manifest</h6>

                    <span class="small text-muted">${data.students_found_in_db} / ${data.total_folders} students identified</span>

                </div>

                <div class="small mb-2 text-muted">

                    Found <strong>${data.total_image_files}</strong> candidate image(s) across <strong>${data.total_folders}</strong> student folder(s). Ignored ${data.ignored_non_image_files} non-image file(s).

                </div>

                <div class="table-responsive" style="max-height: 220px; overflow-y: auto;">

                    <table class="table table-sm table-dark table-hover mb-0" style="font-size: 0.82rem;">

                        <thead>

                            <tr>

                                <th>Roll Number</th>

                                <th>Name</th>

                                <th>Class</th>

                                <th>DB Status</th>

                                <th>Photos</th>

                                <th>Current Biometrics</th>

                            </tr>

                        </thead>

                        <tbody>

                            ${rowsHtml}

                        </tbody>

                    </table>

                </div>

            </div>

        `;



        if (enrollBtn && data.students_found_in_db > 0) {

            enrollBtn.style.display = 'inline-block';

        }

    } catch (err) {

        if (previewContainer) {

            previewContainer.innerHTML = `<div class="alert alert-danger py-2 px-3 small">${escapeHtml(err.message || 'Failed to inspect path')}</div>`;

        }

        if (enrollBtn) enrollBtn.style.display = 'none';

    }

}



async function executeAdminServerPathEnroll() {

    const pathInput = document.getElementById('adminServerFolderPath');

    const replaceCheckbox = document.getElementById('hostReplaceCheckbox');

    const enrollBtn = document.getElementById('hostEnrollBtn');

    const progressContainer = document.getElementById('folderEnrollProgressContainer');

    const resultsContainer = document.getElementById('folderEnrollResultsContainer');



    const folderPath = (pathInput ? pathInput.value : '').trim();

    const isReplace = replaceCheckbox ? replaceCheckbox.checked : false;



    if (!folderPath) {

        showToast('Please specify folder path', 'warning');

        return;

    }



    if (enrollBtn) enrollBtn.disabled = true;

    if (progressContainer) {

        progressContainer.style.display = 'block';

        progressContainer.innerHTML = `

            <div class="alert alert-info py-3 text-center">

                <i class="fa-solid fa-circle-notch fa-spin fa-2x mb-2 text-primary"></i>

                <div><strong>Processing Biometric Enrollment Pipeline...</strong></div>

                <div class="small text-muted mt-1">Detecting faces and computing 128-d biometric feature vectors. Please do not close this window.</div>

            </div>

        `;

    }

    if (resultsContainer) resultsContainer.style.display = 'none';



    try {

        const data = await apiFetch('/api/v1/admin/enroll-folder-path', {

            method: 'POST',

            body: JSON.stringify({

                folder_path: folderPath,

                replace: isReplace

            })

        });



        if (progressContainer) progressContainer.style.display = 'none';

        renderFolderEnrollResults(data);

        showToast(data.message || 'Folder enrollment completed', 'success');

    } catch (err) {

        if (progressContainer) {

            progressContainer.innerHTML = `<div class="alert alert-danger py-2 px-3 small">${escapeHtml(err.message || 'Enrollment failed')}</div>`;

        }

        if (enrollBtn) enrollBtn.disabled = false;

    }

}



async function executeAdminFolderUpload() {

    const replaceCheckbox = document.getElementById('browserReplaceCheckbox');

    const enrollBtn = document.getElementById('browserEnrollBtn');

    const progressContainer = document.getElementById('folderEnrollProgressContainer');

    const resultsContainer = document.getElementById('folderEnrollResultsContainer');



    if (!selectedFolderFiles || selectedFolderFiles.length === 0) {

        showToast('No files selected', 'warning');

        return;

    }



    const isReplace = replaceCheckbox ? replaceCheckbox.checked : false;



    if (enrollBtn) enrollBtn.disabled = true;

    if (progressContainer) {

        progressContainer.style.display = 'block';

        progressContainer.innerHTML = `

            <div class="alert alert-info py-3 text-center">

                <i class="fa-solid fa-circle-notch fa-spin fa-2x mb-2 text-primary"></i>

                <div><strong>Uploading and processing face photos...</strong></div>

                <div class="small text-muted mt-1">Validating facial quality and extracting biometric embeddings.</div>

            </div>

        `;

    }

    if (resultsContainer) resultsContainer.style.display = 'none';



    try {

        const formData = new FormData();

        const pathsList = [];



        selectedFolderFiles.forEach(file => {

            formData.append('files', file);

            pathsList.push(file.webkitRelativePath || file.name);

        });



        formData.append('paths_json', JSON.stringify(pathsList));

        formData.append('replace', isReplace ? 'true' : 'false');



        const token = getAuthToken();

        const headers = {};

        if (token) headers['Authorization'] = `Bearer ${token}`;



        const res = await fetch('/api/v1/admin/enroll-folder', {

            method: 'POST',

            headers,

            body: formData

        });



        const data = await res.json();

        if (!res.ok) {

            throw new Error(data.detail || data.message || 'Folder upload enrollment failed');

        }



        if (progressContainer) progressContainer.style.display = 'none';

        renderFolderEnrollResults(data);

        showToast(data.message || 'Folder enrollment completed', 'success');

    } catch (err) {

        if (progressContainer) {

            progressContainer.innerHTML = `<div class="alert alert-danger py-2 px-3 small">${escapeHtml(err.message || 'Upload failed')}</div>`;

        }

        if (enrollBtn) enrollBtn.disabled = false;

    }

}



function renderFolderEnrollResults(data) {

    const resultsContainer = document.getElementById('folderEnrollResultsContainer');

    if (!resultsContainer) return;



    let studentsCardsHtml = '';

    (data.students || []).forEach(st => {

        let badgeColor = 'badge-success';

        if (st.status === 'PARTIAL_SUCCESS') badgeColor = 'badge-warning';

        else if (st.status === 'SKIPPED_ALREADY_ENROLLED') badgeColor = 'badge-info';

        else if (st.status === 'STUDENT_NOT_FOUND' || st.status === 'NO_VALID_IMAGES') badgeColor = 'badge-danger';



        let itemsSummary = '';

        if (st.items && st.items.length > 0) {

            itemsSummary = '<ul class="list-unstyled mb-0 mt-1 small" style="opacity: 0.85;">' +

                st.items.map(item => {

                    const icon = item.status === 'ENROLLED' ? '<i class="fa-solid fa-check text-success mr-1"></i>' : '<i class="fa-solid fa-xmark text-danger mr-1"></i>';

                    const detail = item.reason ? ` <span class="text-muted">(${escapeHtml(item.reason)})</span>` : '';

                    return `<li>${icon}<code>${escapeHtml(item.filename)}</code>: <strong>${item.status}</strong>${detail}</li>`;

                }).join('') +

                '</ul>';

        }



        studentsCardsHtml += `

            <div class="card p-2 mb-2" style="background: rgba(30, 41, 59, 0.5); border: 1px solid rgba(255,255,255,0.06); border-radius: 6px;">

                <div class="d-flex justify-content-between align-items-center">

                    <div>

                        <strong>${escapeHtml(st.roll_number)}</strong>

                        ${st.full_name ? ` <span class="text-muted">(${escapeHtml(st.full_name)})</span>` : ''}

                    </div>

                    <span class="badge ${badgeColor}">${escapeHtml(st.status)}</span>

                </div>

                <div class="small text-muted mt-1">

                    Enrolled: <strong>${st.valid_enrolled}</strong> / ${st.total_files} | Rejected: ${st.rejected} ${st.replaced_old_count > 0 ? `| Replaced: ${st.replaced_old_count}` : ''}

                </div>

                ${itemsSummary}

            </div>

        `;

    });



    resultsContainer.style.display = 'block';

    resultsContainer.innerHTML = `

        <div class="card p-3" style="background: rgba(15, 23, 42, 0.8); border: 1px solid rgba(59, 130, 246, 0.3); border-radius: 8px;">

            <div class="d-flex justify-content-between align-items-center mb-2">

                <h6 class="mb-0 font-bold text-success"><i class="fa-solid fa-circle-check mr-1"></i> Batch Enrollment Complete</h6>

                <button type="button" class="btn btn-sm btn-primary" onclick="closeAdminModal(); loadBiometricsTab();">

                    <i class="fa-solid fa-rotate-right mr-1"></i> Done & Refresh Biometrics

                </button>

            </div>

            <div class="d-flex gap-3 my-2 small text-muted border-top border-bottom py-2">

                <div>Total Folders: <strong>${data.total_folders}</strong></div>

                <div>Files Processed: <strong>${data.total_files_processed}</strong></div>

                <div>Students Succeeded: <strong class="text-success">${data.successful_students}</strong></div>

                <div>Students Failed/Skipped: <strong class="text-danger">${data.failed_students}</strong></div>

                <div>Templates Created: <strong class="text-primary">${data.total_embeddings_created}</strong></div>

            </div>

            <div class="mt-2" style="max-height: 260px; overflow-y: auto;">

                ${studentsCardsHtml}

            </div>

        </div>

    `;

}





// ====================================================

// TAB: CENTRAL USER ACCOUNTS & ACCESS CONTROL

// ====================================================

async function loadUsersTab() {

    try {

        const roleVal = document.getElementById('userRoleFilter')?.value;

        const statusVal = document.getElementById('userStatusFilter')?.value;



        const params = new URLSearchParams();

        if (roleVal) params.append('role', roleVal);

        if (statusVal !== "" && statusVal !== undefined) params.append('is_active', statusVal);



        const users = await apiFetch(`/api/v1/admin/users?${params.toString()}`);

        cachedUsers = users;

        renderUsersTable();

    } catch (e) {

        showToast("Failed to load user accounts", "danger");

    }

}



function renderUsersTable() {

    const searchVal = (document.getElementById('userSearch')?.value || '').toLowerCase().trim();

    const tbody = document.querySelector('#usersTable tbody');

    if (!tbody) return;



    const filtered = cachedUsers.filter(u => {

        const text = `${u.username || ''} ${u.email || ''} ${u.login_identifier || ''} ${u.role || ''}`.toLowerCase();

        return text.includes(searchVal);

    });



    if (filtered.length === 0) {

        tbody.innerHTML = '<tr><td colspan="9" class="text-center text-muted">No user accounts found.</td></tr>';

        return;

    }



    tbody.innerHTML = filtered.map(u => {

        let roleBadge = 'badge-info';

        if (u.role === 'ADMIN') roleBadge = 'badge-danger';

        else if (u.role === 'FACULTY') roleBadge = 'badge-primary';



        const statusBadge = u.is_active

            ? '<span class="badge badge-success"><i class="fa-solid fa-circle-check"></i> Active</span>'

            : '<span class="badge badge-danger"><i class="fa-solid fa-ban"></i> Disabled</span>';



        const forceBadge = u.force_password_change

            ? '<span class="badge badge-warning">Required</span>'

            : '<span class="badge badge-secondary">No</span>';



        const lockBadge = u.locked_until

            ? '<span class="badge badge-danger">Locked</span>'

            : '<span class="badge badge-success">Normal</span>';



        return `

            <tr>

                <td>#${u.id}</td>

                <td><strong>${escapeHtml(u.username)}</strong><br><small class="text-muted">${escapeHtml(u.login_identifier || '')}</small></td>

                <td>${escapeHtml(u.email || '—')}</td>

                <td><span class="badge ${roleBadge}">${u.role}</span></td>

                <td>${statusBadge}</td>

                <td>${forceBadge}</td>

                <td>${lockBadge}</td>

                <td><small class="text-muted">${formatDate(u.created_at)}</small></td>

                <td>

                    <div class="btn-group gap-1">

                        <button class="btn btn-sm btn-outline-secondary" onclick="openEditUserModal(${u.id})" title="Edit Account">

                            <i class="fa-solid fa-pen"></i>

                        </button>

                        <button class="btn btn-sm ${u.is_active ? 'btn-outline-danger' : 'btn-outline-success'}" onclick="confirmToggleUserActive(${u.id}, ${u.is_active}, '${escapeHtml(u.username)}')" title="${u.is_active ? 'Disable Account' : 'Enable Account'}">

                            <i class="fa-solid ${u.is_active ? 'fa-user-slash' : 'fa-user-check'}"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-warning" onclick="openResetUserPasswordModal(${u.id}, '${escapeHtml(u.username)}')" title="Reset Password">

                            <i class="fa-solid fa-key"></i>

                        </button>

                        <button class="btn btn-sm btn-outline-danger" onclick="confirmDeleteUser(${u.id}, '${escapeHtml(u.username)}', '${u.role}')" title="Delete Account">

                            <i class="fa-solid fa-trash"></i>

                        </button>

                    </div>

                </td>

            </tr>

        `;

    }).join('');

}



function openEditUserModal(userId) {

    const user = cachedUsers.find(u => u.id === userId);

    if (!user) return;



    const body = `

        <form id="editUserForm">

            <div class="grid-2-col gap-3">

                <div class="form-group">

                    <label>Username *</label>

                    <input type="text" id="editUsrUsername" class="form-control" required value="${escapeHtml(user.username)}">

                </div>

                <div class="form-group">

                    <label>Email</label>

                    <input type="email" id="editUsrEmail" class="form-control" value="${escapeHtml(user.email || '')}">

                </div>

            </div>



            <div class="form-group mt-2">

                <label>System Role</label>

                <select id="editUsrRole" class="form-control">

                    <option value="ADMIN" ${user.role === 'ADMIN' ? 'selected' : ''}>ADMIN</option>

                    <option value="FACULTY" ${user.role === 'FACULTY' ? 'selected' : ''}>FACULTY</option>

                    <option value="STUDENT" ${user.role === 'STUDENT' ? 'selected' : ''}>STUDENT</option>

                    <option value="HOD" ${user.role === 'HOD' ? 'selected' : ''}>HOD</option>

                    <option value="PRINCIPAL" ${user.role === 'PRINCIPAL' ? 'selected' : ''}>PRINCIPAL</option>

                </select>

            </div>



            <div class="form-group mt-3">

                <label>Security & Status</label>

                <div class="flex flex-col gap-2 mt-1">

                    <label class="d-flex align-center gap-2 font-normal">

                        <input type="checkbox" id="editUsrActive" ${user.is_active ? 'checked' : ''}>

                        <span>Account Active</span>

                    </label>

                    <label class="d-flex align-center gap-2 font-normal text-muted small">

                        <input type="checkbox" id="editUsrForcePw" ${user.force_password_change ? 'checked' : ''}>

                        <span>Require password change on next login</span>

                    </label>

                    ${user.locked_until ? `

                    <label class="d-flex align-center gap-2 font-normal text-warning small">

                        <input type="checkbox" id="editUsrUnlock" checked>

                        <span>Unlock Account & Clear Failed Attempts</span>

                    </label>` : ''}

                    <div class="mt-2">

                        <label class="small text-muted">Set New Password (optional, leave blank to keep unchanged):</label>

                        <input type="password" id="editUsrNewPw" class="form-control" placeholder="Enter new password">

                    </div>

                </div>

            </div>



            <div class="modal-actions mt-4">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-primary"><i class="fa-solid fa-save"></i> Save Changes</button>

            </div>

        </form>

    `;

    openAdminModal(`Edit User Account #${userId} (${user.username})`, body);



    document.getElementById('editUserForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const payload = {

            username: document.getElementById('editUsrUsername').value.trim(),

            email: document.getElementById('editUsrEmail').value.trim() || null,

            role: document.getElementById('editUsrRole').value,

            is_active: document.getElementById('editUsrActive').checked,

            force_password_change: document.getElementById('editUsrForcePw').checked

        };

        const unlockChk = document.getElementById('editUsrUnlock');

        if (unlockChk && unlockChk.checked) {

            payload.unlock = true;

        }

        const newPw = document.getElementById('editUsrNewPw').value;

        if (newPw) {

            payload.new_password = newPw;

        }



        try {

            await apiFetch(`/api/v1/admin/users/${userId}`, {

                method: 'PUT',

                body: JSON.stringify(payload)

            });

            showToast("User account updated successfully", "success");

            closeAdminModal();

            loadUsersTab();

        } catch (err) {

            showToast(err.message || "Failed to update user account", "danger");

        }

    });

}



async function toggleUserActive(userId, currentActive) {

    const action = currentActive ? "disable" : "enable";

    if (!confirm(`Are you sure you want to ${action} user #${userId}?`)) return;

    try {

        const res = await apiFetch(`/api/v1/admin/users/${userId}/toggle-active`, { method: 'POST' });

        showToast(res.message || `User account ${action}d successfully`, "success");

        loadUsersTab();

    } catch (err) {

        showToast(err.message || `Failed to ${action} user`, "danger");

    }

}



function openResetUserPwModal(userId, username) {
    return openResetUserPasswordModal(userId, username);
}
window.openResetUserPwModal = openResetUserPasswordModal;

function openResetUserPasswordModal(userId, username) {

    const body = `

        <form id="resetUserPwForm">

            <p class="text-muted">Reset credentials for User <strong>${escapeHtml(username)}</strong> (#${userId}):</p>

            

            <div class="form-group mt-3">

                <label>Reset Options</label>

                <div class="flex flex-col gap-2 mt-1">

                    <label class="d-flex align-center gap-2 font-normal">

                        <input type="checkbox" id="usrResetGenerateTemp" checked onchange="toggleCustomPasswordInput(this, 'usrResetCustomPwBox')">

                        <span>Generate Cryptographically Secure Temporary Password <em>(Recommended)</em></span>

                    </label>

                    <div id="usrResetCustomPwBox" style="display: none;" class="mt-1">

                        <input type="password" id="usrResetNewPw" class="form-control" placeholder="Enter custom new password">

                    </div>

                    <label class="d-flex align-center gap-2 font-normal text-muted small">

                        <input type="checkbox" id="usrResetForcePw" checked>

                        <span>Require password change on next login</span>

                    </label>

                </div>

            </div>



            <div class="modal-actions mt-4">

                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-warning"><i class="fa-solid fa-key"></i> Reset Password</button>

            </div>

        </form>

    `;

    openAdminModal(`Reset Password — ${username}`, body);



    document.getElementById('resetUserPwForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const generateTemp = document.getElementById('usrResetGenerateTemp').checked;

        const customPw = document.getElementById('usrResetNewPw').value;



        const payload = {

            generate_temporary: generateTemp,

            new_password: generateTemp ? null : customPw,

            force_password_change: document.getElementById('usrResetForcePw').checked

        };



        try {

            const res = await apiFetch(`/api/v1/admin/users/${userId}/reset-password`, {

                method: 'POST',

                body: JSON.stringify(payload)

            });

            showToast("Password reset successfully", "success");

            closeAdminModal();



            if (res.temporary_password) {
                const canonId = res.login_identifier || res.username || username;
                showTemporaryPasswordModal('User', res.full_name || username, res.temporary_password, canonId);
            }

        } catch (err) {

            showToast(err.message || "Failed to reset password", "danger");

        }

    });

}



// ============================================================================

// Phase 11 — Push Notification Center & Class Reminders Controller

// ============================================================================



async function loadNotificationsTab() {
    // Focus tracking for template variable insertion
    const titleInput = document.getElementById('notifTitle');
    const bodyInput = document.getElementById('notifBody');
    if (titleInput && !titleInput.dataset.focusBound) {
        titleInput.addEventListener('focus', () => { lastFocusedNotifField = 'notifTitle'; });
        titleInput.dataset.focusBound = 'true';
    }
    if (bodyInput && !bodyInput.dataset.focusBound) {
        bodyInput.addEventListener('focus', () => { lastFocusedNotifField = 'notifBody'; });
        bodyInput.dataset.focusBound = 'true';
    }

    await Promise.allSettled([
        loadAdminNotificationCenter(),
        loadNotificationSettings(),
        loadNotificationClasses(),
        loadNotificationDepartments(),
        loadNotificationUsers(),
        loadScheduledNotifications(),
        loadNotificationLogs()
    ]);
}

let lastFocusedNotifField = 'notifBody';
let allNotificationUsers = [];
let isCustomNotifSending = false;
let currentNotifLogPage = 1;
const notifLogsPerPage = 50;

function resetNotifLogsPageAndLoad() {
    currentNotifLogPage = 1;
    loadNotificationLogs();
}

function changeNotifLogsPage(delta) {
    currentNotifLogPage = Math.max(1, currentNotifLogPage + delta);
    loadNotificationLogs();
}

async function loadNotificationSettings() {
    let metrics = null;
    try {
        metrics = await apiFetch('/api/v1/admin/notifications/metrics');
    } catch (err) {
        console.warn("Metrics endpoint failed, falling back to settings:", err);
    }

    try {
        const settings = metrics || await apiFetch('/api/v1/admin/notifications/settings');

        // Populate form inputs
        const stuEnabled = document.getElementById('notifStudentEnabled');
        if (stuEnabled) stuEnabled.checked = !!settings.student_next_class_enabled;

        const stuLead = document.getElementById('notifStudentLead');
        if (stuLead && settings.student_next_class_lead_minutes) {
            stuLead.value = String(settings.student_next_class_lead_minutes);
        }

        const facEnabled = document.getElementById('notifFacultyEnabled');
        if (facEnabled) facEnabled.checked = !!settings.faculty_next_class_enabled;

        const facLead = document.getElementById('notifFacultyLead');
        if (facLead && settings.faculty_next_class_lead_minutes) {
            facLead.value = String(settings.faculty_next_class_lead_minutes);
        }

        const attEnabled = document.getElementById('notifAttendanceEnabled');
        if (attEnabled) attEnabled.checked = !!settings.attendance_status_enabled;

        const annEnabled = document.getElementById('notifAnnouncementsEnabled');
        if (annEnabled) annEnabled.checked = !!settings.admin_announcements_enabled;

        // Update Overview Metric Cards
        const statStu = document.getElementById('statNotifStudentStatus');
        if (statStu) {
            statStu.innerHTML = settings.student_next_class_enabled 
                ? `<span class="text-success">Active (${settings.student_next_class_lead_minutes}m)</span>`
                : `<span class="text-muted">Disabled</span>`;
        }

        const statFac = document.getElementById('statNotifFacultyStatus');
        if (statFac) {
            statFac.innerHTML = settings.faculty_next_class_enabled 
                ? `<span class="text-warning">Active (${settings.faculty_next_class_lead_minutes}m)</span>`
                : `<span class="text-muted">Disabled</span>`;
        }

        const statDevices = document.getElementById('statNotifDevices');
        if (statDevices) {
            if (metrics && typeof metrics.active_device_tokens === 'number') {
                const userCount = metrics.active_users_count || metrics.active_device_tokens;
                statDevices.innerText = `${metrics.active_device_tokens} Active (${userCount} Users)`;
                statDevices.title = `Total: ${metrics.active_device_tokens} active tokens across ${userCount} distinct users (Students: ${metrics.student_active_tokens || 0}, Faculty: ${metrics.faculty_active_tokens || 0})`;
            }
        }

        const statLogs = document.getElementById('statNotifTotalLogs');
        if (statLogs) {
            if (metrics && typeof metrics.total_dispatched_logs === 'number') {
                statLogs.innerText = Number(metrics.total_dispatched_logs).toLocaleString();
                statLogs.title = `Total in-app recipient logs recorded in system database (${metrics.total_dispatched_logs})`;
            }
        }
    } catch (err) {
        console.error("Failed to load notification settings:", err);
        const statStu = document.getElementById('statNotifStudentStatus');
        if (statStu) statStu.innerHTML = `<span class="text-danger">Load Error</span>`;
        const statFac = document.getElementById('statNotifFacultyStatus');
        if (statFac) statFac.innerHTML = `<span class="text-danger">Load Error</span>`;
        showToast("Error loading notification settings: " + (err.message || 'Network error'), "danger");
    }

    if (!metrics) {
        try {
            const users = await apiFetch('/api/v1/admin/users?limit=200');
            const statDevices = document.getElementById('statNotifDevices');
            if (statDevices && statDevices.innerText === '--') {
                statDevices.innerText = users ? `${users.length} Enrolled` : '--';
            }
        } catch (e) {}
    }
}

async function handleSaveNotificationSettings(e) {
    if (e) e.preventDefault();
    const btn = document.getElementById('btnSaveNotifSettings');
    if (btn) btn.disabled = true;

    const payload = {
        student_next_class_enabled: document.getElementById('notifStudentEnabled').checked,
        student_next_class_lead_minutes: parseInt(document.getElementById('notifStudentLead').value, 10),
        faculty_next_class_enabled: document.getElementById('notifFacultyEnabled').checked,
        faculty_next_class_lead_minutes: parseInt(document.getElementById('notifFacultyLead').value, 10),
        attendance_status_enabled: document.getElementById('notifAttendanceEnabled').checked,
        admin_announcements_enabled: document.getElementById('notifAnnouncementsEnabled').checked,
    };

    try {
        await apiFetch('/api/v1/admin/notifications/settings', {
            method: 'PUT',
            body: JSON.stringify(payload)
        });
        showToast("Notification settings saved successfully", "success");
        await loadNotificationSettings();
    } catch (err) {
        showToast(err.message || "Failed to save notification settings", "danger");
    } finally {
        if (btn) btn.disabled = false;
    }
}

async function triggerManualReminderCheck() {
    const resAlert = document.getElementById('manualReminderResult');
    const timeInput = document.getElementById('notifSimulateTime');
    const refTime = timeInput ? timeInput.value.trim() : '';

    let url = '/api/v1/admin/notifications/trigger-reminders';
    if (refTime) {
        url += `?reference_time=${encodeURIComponent(refTime)}`;
    }

    if (resAlert) {
        resAlert.className = 'alert alert-info mt-3';
        resAlert.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Running timetable reminder window evaluation...';
        resAlert.classList.remove('hidden');
    }

    try {
        const result = await apiFetch(url, { method: 'POST' });
        if (resAlert) {
            resAlert.className = 'alert alert-success mt-3';
            resAlert.innerHTML = `
                <strong><i class="fa-solid fa-circle-check text-success"></i> Check Finished (${result.current_time} ${result.timezone}):</strong><br>
                &bull; Students: <strong>${result.student_reminders_sent}</strong> sent, <strong>${result.student_reminders_skipped}</strong> skipped.<br>
                &bull; Faculty: <strong>${result.faculty_reminders_sent}</strong> sent, <strong>${result.faculty_reminders_skipped}</strong> skipped.
            `;
        }
        showToast(`Reminders check completed (${result.student_reminders_sent + result.faculty_reminders_sent} sent)`, "success");
        await loadNotificationSettings();
        await loadNotificationLogs();
    } catch (err) {
        if (resAlert) {
            resAlert.className = 'alert alert-danger mt-3';
            resAlert.innerHTML = `<i class="fa-solid fa-circle-xmark mr-1"></i> Error: ${escapeHtml(err.message || 'Evaluation failed')}`;
        }
    }
}

async function loadNotificationClasses() {
    const classSelect = document.getElementById('notifTargetClass');
    if (!classSelect) return;

    try {
        const classes = await apiFetch('/api/v1/admin/classes');
        classSelect.innerHTML = '<option value="">Select class section...</option>';
        classes.forEach(c => {
            const opt = document.createElement('option');
            opt.value = c.name;
            const dept = c.class_advisor_department || c.grade_level || 'General';
            const count = typeof c.student_count === 'number' ? ` (${c.student_count} Students)` : '';
            opt.textContent = `${c.name} — ${dept}${count}`;
            classSelect.appendChild(opt);
        });
    } catch (err) {
        console.error("Failed to load classes for notification composer:", err);
    }
}

async function loadNotificationDepartments() {
    const deptSelect = document.getElementById('notifTargetDepartment');
    if (!deptSelect) return;

    try {
        const res = await apiFetch('/api/v1/admin/notifications/departments');
        const depts = (res && Array.isArray(res.departments)) ? res.departments : [];
        deptSelect.innerHTML = '<option value="">Select department...</option>';
        depts.forEach(d => {
            const opt = document.createElement('option');
            opt.value = d;
            opt.textContent = d;
            deptSelect.appendChild(opt);
        });
    } catch (err) {
        console.error("Failed to load departments for notification composer:", err);
    }
}

async function loadNotificationUsers() {
    try {
        const users = await apiFetch('/api/v1/admin/users?limit=300');
        if (users && Array.isArray(users)) {
            allNotificationUsers = users;
            populateNotifUserDatalist();
        }
    } catch (e) {
        console.warn("Failed to load users for datalist:", e);
    }
}

function populateNotifUserDatalist() {
    const datalist = document.getElementById('notifUserDatalist');
    if (!datalist) return;
    const audience = document.getElementById('notifAudience')?.value || 'ALL';
    datalist.innerHTML = '';
    allNotificationUsers.forEach(u => {
        if (audience === 'STUDENT' && u.role !== 'STUDENT') return;
        if (audience === 'FACULTY' && u.role !== 'FACULTY') return;

        const opt = document.createElement('option');
        const ident = u.roll_number || u.employee_id || u.username;
        opt.value = ident;
        opt.label = `${u.full_name || u.username} (${u.role}${ident !== u.full_name ? ' • ' + ident : ''})`;
        datalist.appendChild(opt);
    });
}

function handleAudienceChange() {
    const audience = document.getElementById('notifAudience').value;
    const targetType = document.getElementById('notifTargetType');
    
    if (targetType) {
        if (audience === 'ALL') {
            targetType.value = 'ALL';
        }
    }
    handleTargetTypeChange();
    populateNotifUserDatalist();
}

function handleTargetTypeChange() {
    const targetType = document.getElementById('notifTargetType').value;
    const classGroup = document.getElementById('notifClassGroup');
    const deptGroup = document.getElementById('notifDeptGroup');
    const userGroup = document.getElementById('notifUserGroup');

    if (classGroup) {
        if (targetType === 'CLASS') {
            classGroup.classList.remove('hidden');
        } else {
            classGroup.classList.add('hidden');
        }
    }

    if (deptGroup) {
        if (targetType === 'DEPARTMENT') {
            deptGroup.classList.remove('hidden');
        } else {
            deptGroup.classList.add('hidden');
        }
    }

    if (userGroup) {
        if (targetType === 'USER') {
            userGroup.classList.remove('hidden');
        } else {
            userGroup.classList.add('hidden');
        }
    }
}

function insertNotifVar(varToken) {
    const fieldId = (lastFocusedNotifField === 'notifTitle') ? 'notifTitle' : 'notifBody';
    const field = document.getElementById(fieldId) || document.getElementById('notifBody');
    if (!field) return;

    const start = field.selectionStart ?? field.value.length;
    const end = field.selectionEnd ?? field.value.length;
    const text = field.value;

    field.value = text.substring(0, start) + varToken + text.substring(end);
    field.focus();
    field.selectionStart = field.selectionEnd = start + varToken.length;
}

function toggleTimingPicker() {
    const isSchedule = document.getElementById('timingSchedule').checked;
    const picker = document.getElementById('notifSchedulePicker');
    if (picker) {
        if (isSchedule) {
            picker.classList.remove('hidden');
            const dateInput = document.getElementById('notifScheduledAt');
            if (dateInput && !dateInput.value) {
                const now = new Date(Date.now() + 60 * 60 * 1000);
                now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
                dateInput.value = now.toISOString().slice(0, 16);
            }
        } else {
            picker.classList.add('hidden');
        }
    }
}

async function handleSendCustomNotification(e) {
    if (e) e.preventDefault();
    if (isCustomNotifSending) return;

    const btn = document.getElementById('btnSendNotif');
    const resAlert = document.getElementById('notifComposerResult');

    const audience = document.getElementById('notifAudience').value;
    const targetType = document.getElementById('notifTargetType').value;
    let targetId = null;

    if (targetType === 'CLASS') {
        targetId = document.getElementById('notifTargetClass').value.trim();
        if (!targetId) {
            showToast("Please select a target class section", "warning");
            return;
        }
    } else if (targetType === 'DEPARTMENT') {
        targetId = document.getElementById('notifTargetDepartment')?.value.trim() || '';
        if (!targetId) {
            showToast("Please select a target department", "warning");
            return;
        }
    } else if (targetType === 'USER') {
        targetId = document.getElementById('notifTargetUser').value.trim();
        if (!targetId) {
            showToast("Please enter a user ID, roll number, or employee ID", "warning");
            return;
        }
    }

    const title = document.getElementById('notifTitle').value.trim();
    const body = document.getElementById('notifBody').value.trim();
    const channel = document.getElementById('notifChannel').value;
    const priority = document.getElementById('notifPriority').value;
    const route = document.getElementById('notifRoute').value;

    if (!title || !body) {
        showToast("Title and message body are required", "warning");
        return;
    }

    let scheduledAt = null;
    const isSchedule = document.getElementById('timingSchedule').checked;
    if (isSchedule) {
        const schedVal = document.getElementById('notifScheduledAt').value;
        if (!schedVal) {
            showToast("Please select a date and time for scheduled delivery", "warning");
            return;
        }
        scheduledAt = new Date(schedVal).toISOString();
    }

    const payload = {
        audience: audience,
        target_type: targetType,
        target_id: targetId,
        title: title,
        body: body,
        channel: channel,
        priority: priority,
        route: route,
        scheduled_at: scheduledAt
    };

    isCustomNotifSending = true;
    if (btn) btn.disabled = true;
    if (resAlert) {
        resAlert.className = 'alert alert-info mb-3';
        resAlert.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Processing broadcast dispatch...';
        resAlert.classList.remove('hidden');
    }

    try {
        const res = await apiFetch('/api/v1/admin/notifications/send', {
            method: 'POST',
            body: JSON.stringify(payload)
        });

        const createdCount = res.notifications_created ?? res.recipients_count ?? 0;
        const activeSubs = res.active_subscriptions_found ?? res.tokens_found ?? 0;
        const attempted = res.push_attempted ?? 0;
        const accepted = res.push_service_accepted ?? res.devices_sent ?? 0;
        const failedCount = res.failed ?? res.devices_failed ?? 0;
        const withoutSubs = res.recipients_without_subscriptions ?? res.recipients_without_tokens ?? 0;
        const queuedCount = res.queued_for_delivery ?? 0;

        if (resAlert) {
            const breakdownHtml = `<br><small>Created: <strong>${createdCount}</strong> &bull; Active subscriptions: <strong>${activeSubs}</strong> &bull; Attempted: <strong>${attempted}</strong> &bull; Push service accepted: <strong>${accepted}</strong> &bull; Failed: <strong>${failedCount}</strong> &bull; Recipients without subscription: <strong>${withoutSubs}</strong></small>`;
            if (res.status === 'SCHEDULED') {
                resAlert.className = 'alert alert-info mb-3';
                resAlert.innerHTML = `<strong><i class="fa-solid fa-calendar-check mr-1"></i> Scheduled:</strong> ${escapeHtml(res.message || 'Queued for delivery')}`;
            } else if (res.is_simulated || res.status === 'SIMULATED') {
                resAlert.className = 'alert alert-info mb-3';
                resAlert.innerHTML = `<strong><i class="fa-solid fa-flask mr-1"></i> Simulated Dispatch (Test Mode):</strong>${breakdownHtml}`;
            } else if (res.status === 'QUEUED' || queuedCount > 0) {
                resAlert.className = 'alert alert-info mb-3';
                resAlert.innerHTML = `<strong><i class="fa-solid fa-paper-plane mr-1"></i> Queued for Non-Blocking Web Push Delivery (${queuedCount} job(s)):</strong>${breakdownHtml}`;
            } else if (res.status === 'PARTIAL_FAILURE' || (accepted > 0 && (failedCount > 0 || withoutSubs > 0))) {
                resAlert.className = 'alert alert-warning mb-3';
                resAlert.innerHTML = `<strong><i class="fa-solid fa-triangle-exclamation mr-1"></i> Partial Delivery:</strong>${breakdownHtml}`;
            } else if (accepted > 0) {
                resAlert.className = 'alert alert-success mb-3';
                resAlert.innerHTML = `<strong><i class="fa-solid fa-circle-check mr-1"></i> Push Delivery Accepted:</strong>${breakdownHtml}`;
            } else if (failedCount > 0) {
                resAlert.className = 'alert alert-danger mb-3';
                resAlert.innerHTML = `<strong><i class="fa-solid fa-circle-xmark mr-1"></i> Push Delivery Failed:</strong>${breakdownHtml}`;
            } else {
                resAlert.className = 'alert alert-info mb-3';
                resAlert.innerHTML = `<strong><i class="fa-solid fa-box-archive mr-1"></i> Stored in In-App Inbox (No Push Subscriptions):</strong>${breakdownHtml}`;
            }
        }

        if (res.outbox_batch_id && queuedCount > 0 && resAlert) {
            const batchId = res.outbox_batch_id;
            const pollOutbox = async (triesLeft) => {
                if (triesLeft <= 0) return;
                try {
                    const outbox = await apiFetch(`/api/v1/admin/notifications/outbox/${encodeURIComponent(batchId)}`);
                    const totAccepted = accepted + (outbox.push_service_accepted || 0);
                    const totAttempted = attempted + (outbox.push_attempted || 0);
                    const totFailed = failedCount + (outbox.failed || 0);
                    const statusLabel = outbox.done
                        ? (totAccepted > 0 && totFailed === 0 ? 'Push Delivery Accepted' : (totAccepted > 0 ? 'Partial Delivery' : 'Push Delivery Finished'))
                        : `Dispatching Web Push (${outbox.pending + outbox.retrying} pending)`;
                    const cls = outbox.done
                        ? (totAccepted > 0 && totFailed === 0 && withoutSubs === 0 ? 'alert alert-success mb-3' : (totFailed > 0 || withoutSubs > 0 ? 'alert alert-warning mb-3' : 'alert alert-info mb-3'))
                        : 'alert alert-info mb-3';
                    resAlert.className = cls;
                    resAlert.innerHTML = `<strong><i class="fa-solid fa-bell mr-1"></i> ${escapeHtml(statusLabel)}:</strong><br><small>Created: <strong>${createdCount}</strong> &bull; Active subscriptions: <strong>${activeSubs}</strong> &bull; Attempted: <strong>${totAttempted}</strong> &bull; Push service accepted: <strong>${totAccepted}</strong> &bull; Failed: <strong>${totFailed}</strong> &bull; Recipients without subscription: <strong>${withoutSubs}</strong></small>`;
                    if (!outbox.done) {
                        setTimeout(() => pollOutbox(triesLeft - 1), 1000);
                    }
                } catch (_) {}
            };
            setTimeout(() => pollOutbox(5), 600);
        }

        let toastMsg = `Created ${createdCount} in-app`;
        if (queuedCount > 0) {
            toastMsg += `, ${queuedCount} queued for push`;
        } else if (accepted > 0) {
            toastMsg += `, ${accepted} push accepted`;
        } else {
            toastMsg += `, 0 push subscriptions`;
        }
        showToast(res.status === 'SCHEDULED' ? "Notification scheduled" : toastMsg, (res.is_simulated || res.status === 'PARTIAL_FAILURE') ? "info" : "success");

        document.getElementById('notifTitle').value = '';
        document.getElementById('notifBody').value = '';

        await loadNotificationSettings();
        await loadScheduledNotifications();
        await loadNotificationLogs();
    } catch (err) {
        if (resAlert) {
            resAlert.className = 'alert alert-danger mb-3';
            resAlert.innerHTML = `<i class="fa-solid fa-triangle-exclamation mr-1"></i> Error: ${escapeHtml(err.message || 'Dispatch failed')}`;
        }
        showToast(err.message || "Failed to dispatch notification", "danger");
    } finally {
        isCustomNotifSending = false;
        if (btn) btn.disabled = false;
    }
}

async function loadScheduledNotifications() {
    const tbody = document.querySelector('#scheduledNotificationsTable tbody');
    if (!tbody) return;

    tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted"><i class="fa-solid fa-spinner fa-spin mr-2"></i>Loading scheduled broadcasts...</td></tr>';

    const statusFilter = document.getElementById('scheduledStatusFilter')?.value || 'PENDING';
    let url = '/api/v1/admin/notifications/scheduled';
    if (statusFilter) {
        url += `?status_filter=${encodeURIComponent(statusFilter)}`;
    }

    try {
        const list = await apiFetch(url);
        if (!list || list.length === 0) {
            tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted"><i class="fa-solid fa-inbox mr-2"></i>No ${statusFilter ? statusFilter.toLowerCase() : ''} scheduled broadcasts in queue.</td></tr>`;
            return;
        }

        tbody.innerHTML = list.map(item => {
            const schedDate = parseIsoUtc(item.scheduled_at);
            const dateStr = schedDate ? schedDate.toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' }) : '-';

            let statusBadge = `<span class="badge badge-status-scheduled">${escapeHtml(item.status)}</span>`;
            let actionBtn = '&mdash;';

            if (item.status === 'PENDING') {
                statusBadge = '<span class="badge badge-warning" style="background: rgba(245,158,11,0.15); color: #f59e0b; border: 1px solid rgba(245,158,11,0.3);"><i class="fa-solid fa-clock mr-1"></i>PENDING</span>';
                actionBtn = `
                    <button class="btn btn-sm btn-outline-danger" onclick="cancelScheduledBroadcast(${item.id})">
                        <i class="fa-solid fa-xmark mr-1"></i> Cancel
                    </button>
                `;
            } else if (item.status === 'SENT') {
                statusBadge = `<span class="badge badge-success" style="background: rgba(16,185,129,0.15); color: #10b981; border: 1px solid rgba(16,185,129,0.3);"><i class="fa-solid fa-check mr-1"></i>SENT (${item.recipients_count || 0})</span>`;
            } else if (item.status === 'CANCELLED') {
                statusBadge = '<span class="badge badge-secondary" style="background: rgba(100,116,139,0.15); color: #94a3b8; border: 1px solid rgba(100,116,139,0.3);"><i class="fa-solid fa-ban mr-1"></i>CANCELLED</span>';
            } else if (item.status === 'FAILED') {
                statusBadge = '<span class="badge badge-danger"><i class="fa-solid fa-triangle-exclamation mr-1"></i>FAILED</span>';
            }

            return `
                <tr>
                    <td><code>#${item.id}</code></td>
                    <td><strong class="text-info">${escapeHtml(dateStr)}</strong></td>
                    <td><strong>${escapeHtml(item.title)}</strong><br><small class="text-muted">${escapeHtml(item.body.slice(0, 50))}</small></td>
                    <td><span class="badge badge-secondary">${escapeHtml(item.audience)}</span> (${escapeHtml(item.target_type)}: ${escapeHtml(item.target_id || 'All')})</td>
                    <td><span class="badge badge-secondary">${escapeHtml(item.channel)}</span></td>
                    <td>${statusBadge}</td>
                    <td>${actionBtn}</td>
                </tr>
            `;
        }).join('');
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center text-danger"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Error loading scheduled notifications: ${escapeHtml(err.message || 'Network error')} <button class="btn btn-sm btn-outline-secondary ml-2" onclick="loadScheduledNotifications()"><i class="fa-solid fa-rotate-right"></i> Retry</button></td></tr>`;
    }
}

async function cancelScheduledBroadcast(id) {
    if (!confirm(`Cancel scheduled broadcast #${id}?`)) return;

    try {
        await apiFetch(`/api/v1/admin/notifications/scheduled/${id}`, { method: 'DELETE' });
        showToast(`Scheduled notification #${id} cancelled`, "success");
        await loadScheduledNotifications();
    } catch (err) {
        showToast(err.message || "Failed to cancel scheduled notification", "danger");
    }
}

async function loadNotificationLogs() {
    const tbody = document.querySelector('#notificationLogsTable tbody');
    if (!tbody) return;

    tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted"><i class="fa-solid fa-spinner fa-spin mr-2"></i>Loading notification logs...</td></tr>';

    const typeFilter = document.getElementById('notifLogTypeFilter')?.value || '';
    const statusFilter = document.getElementById('notifLogStatusFilter')?.value || '';
    const skip = (currentNotifLogPage - 1) * notifLogsPerPage;

    let url = `/api/v1/admin/notifications/logs?skip=${skip}&limit=${notifLogsPerPage}`;
    if (typeFilter) {
        url += `&notification_type=${encodeURIComponent(typeFilter)}`;
    }
    if (statusFilter) {
        url += `&delivery_status=${encodeURIComponent(statusFilter)}`;
    }

    try {
        const logs = await apiFetch(url);

        const badge = document.getElementById('notifLogsShowingBadge');
        if (badge) {
            badge.innerText = `Showing ${logs ? logs.length : 0} logs`;
        }

        const pageInfo = document.getElementById('notifLogsPaginationInfo');
        if (pageInfo) {
            pageInfo.innerText = `Page ${currentNotifLogPage} (Showing ${skip + 1} - ${skip + (logs ? logs.length : 0)})`;
        }

        const btnPrev = document.getElementById('btnPrevNotifLogs');
        if (btnPrev) btnPrev.disabled = (currentNotifLogPage <= 1);

        const btnNext = document.getElementById('btnNextNotifLogs');
        if (btnNext) btnNext.disabled = (!logs || logs.length < notifLogsPerPage);

        if (!logs || logs.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted"><i class="fa-solid fa-clipboard-list mr-2"></i>No notification logs matching criteria.</td></tr>';
            return;
        }

        tbody.innerHTML = logs.map(l => {
            const dt = parseIsoUtc(l.created_at);
            const dateStr = dt ? dt.toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' }) : '-';

            let statusBadge = '<span class="badge badge-status-sent">SENT</span>';
            if (l.status === 'PROVIDER_ACCEPTED' || l.status === 'FCM_ACCEPTED') {
                statusBadge = '<span class="badge" style="background: rgba(16,185,129,0.15); color: #10b981; border: 1px solid rgba(16,185,129,0.3);"><i class="fa-solid fa-check-double mr-1"></i>FCM ACCEPTED</span>';
            } else if (l.status === 'STORED' || l.status === 'NO_TOKEN') {
                statusBadge = '<span class="badge" style="background: rgba(100,116,139,0.15); color: #94a3b8; border: 1px solid rgba(100,116,139,0.3);"><i class="fa-solid fa-box-archive mr-1"></i>IN-APP ONLY</span>';
            } else if (l.status === 'PARTIAL_FAILURE') {
                statusBadge = '<span class="badge" style="background: rgba(245,158,11,0.15); color: #f59e0b; border: 1px solid rgba(245,158,11,0.3);"><i class="fa-solid fa-triangle-exclamation mr-1"></i>PARTIAL FAILURE</span>';
            } else if (l.status === 'RECORDED') {
                statusBadge = '<span class="badge" style="background: rgba(59,130,246,0.15); color: #3b82f6; border: 1px solid rgba(59,130,246,0.3);"><i class="fa-solid fa-bookmark mr-1"></i>RECORDED</span>';
            } else if (l.status === 'DELIVERY_CONFIRMED') {
                statusBadge = '<span class="badge" style="background: rgba(16,185,129,0.25); color: #059669; border: 1px solid rgba(16,185,129,0.5);"><i class="fa-solid fa-circle-check mr-1"></i>CONFIRMED</span>';
            } else if (l.status === 'SIMULATED') {
                statusBadge = '<span class="badge" style="background: rgba(14,165,233,0.15); color: #38bdf8; border: 1px solid rgba(14,165,233,0.3);"><i class="fa-solid fa-flask mr-1"></i>SIMULATED</span>';
            } else if (l.status === 'FAILED') {
                statusBadge = '<span class="badge badge-status-failed"><i class="fa-solid fa-xmark mr-1"></i>FAILED</span>';
            } else if (l.status === 'SKIPPED') {
                statusBadge = '<span class="badge badge-status-skipped"><i class="fa-solid fa-forward-step mr-1"></i>SKIPPED</span>';
            } else if (l.status === 'SCHEDULED') {
                statusBadge = '<span class="badge badge-status-scheduled"><i class="fa-solid fa-clock mr-1"></i>SCHEDULED</span>';
            }

            const payloadSafe = l.data_payload ? encodeURIComponent(l.data_payload) : '';

            return `
                <tr>
                    <td><code>#${l.id}</code></td>
                    <td style="white-space: nowrap; font-size: 0.85rem;">${escapeHtml(dateStr)}</td>
                    <td>
                        <strong>${escapeHtml(l.recipient_name || `User #${l.user_id}`)}</strong>
                        ${l.recipient_identifier ? `<br><small class="text-muted">${escapeHtml(l.recipient_identifier)}</small>` : ''}
                        ${l.recipient_role ? `<span class="badge badge-secondary ml-1" style="font-size: 0.72rem;">${escapeHtml(l.recipient_role)}</span>` : ''}
                    </td>
                    <td>
                        <span class="badge badge-secondary">${escapeHtml(l.notification_type)}</span><br>
                        <small class="text-muted">${escapeHtml(l.channel_id)}</small>
                    </td>
                    <td>
                        <strong>${escapeHtml(l.title)}</strong><br>
                        <span style="font-size: 0.85rem; color: #cbd5e1;">${escapeHtml(l.body)}</span>
                        ${l.error_message ? `<br><small class="text-danger">${escapeHtml(l.error_message)}</small>` : ''}
                    </td>
                    <td>${statusBadge}</td>
                    <td>
                        ${l.data_payload ? `
                            <button class="btn btn-sm btn-outline-secondary" onclick="showNotificationPayloadModal('${payloadSafe}')">
                                <i class="fa-solid fa-code"></i> Data
                            </button>
                        ` : '<span class="text-muted">&mdash;</span>'}
                    </td>
                </tr>
            `;
        }).join('');
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center text-danger"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Error loading notification logs: ${escapeHtml(err.message || 'Network error')} <button class="btn btn-sm btn-outline-secondary ml-2" onclick="loadNotificationLogs()"><i class="fa-solid fa-rotate-right"></i> Retry</button></td></tr>`;
    }
}

function showNotificationPayloadModal(encodedPayload) {
    let formatted = '';
    try {
        const parsed = JSON.parse(decodeURIComponent(encodedPayload));
        formatted = JSON.stringify(parsed, null, 2);
    } catch (e) {
        formatted = decodeURIComponent(encodedPayload);
    }

    const modal = document.createElement('div');
    modal.className = 'modal-backdrop';
    modal.innerHTML = `
        <div class="modal-content" style="max-width: 600px;">
            <div class="modal-header justify-between">
                <h4><i class="fa-solid fa-code text-info mr-1"></i> Notification Payload</h4>
                <button class="btn btn-sm btn-outline-secondary" onclick="this.closest('.modal-backdrop').remove()">
                    <i class="fa-solid fa-xmark"></i>
                </button>
            </div>
            <div class="modal-body">
                <pre style="background: var(--bg-surface); padding: 12px; border-radius: 6px; overflow-x: auto; max-height: 400px; font-size: 0.85rem;"><code>${escapeHtml(formatted)}</code></pre>
            </div>
            <div class="modal-footer justify-end">
                <button class="btn btn-secondary btn-sm" onclick="this.closest('.modal-backdrop').remove()">Close</button>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
}

// ============================================================================
// Super Admin Notification Center Inbox Logic
// ============================================================================

let adminInboxNotifications = [];
let currentAdminInboxFilter = 'all';
let adminNotificationCounts = { total_count: 0, unread_count: 0, read_count: 0 };
let adminInboxRequestSeq = 0;
let adminBadgeRequestSeq = 0;
const GOON_NOTIF_SYNC_CHANNEL = 'goon_notifications_sync';
const GOON_NOTIF_SYNC_STORAGE_KEY = 'goon_notif_sync_event';
let _goonNotifBroadcastChannel = null;

function _ensureAdminNotifSyncChannel() {
    if (typeof BroadcastChannel === 'undefined') return null;
    if (!_goonNotifBroadcastChannel) {
        try {
            _goonNotifBroadcastChannel = new BroadcastChannel(GOON_NOTIF_SYNC_CHANNEL);
            _goonNotifBroadcastChannel.onmessage = (event) => {
                _handleAdminNotifCrossTabEvent(event && event.data);
            };
        } catch (e) {
            _goonNotifBroadcastChannel = null;
        }
    }
    return _goonNotifBroadcastChannel;
}

function broadcastAdminNotificationSync(eventType, detail = {}) {
    const payload = {
        type: String(eventType || 'sync'),
        user_id: window.currentAdminUser ? window.currentAdminUser.id : null,
        ts: Date.now(),
        ...detail,
    };
    try {
        const ch = _ensureAdminNotifSyncChannel();
        if (ch) ch.postMessage(payload);
    } catch (e) {}
    try {
        localStorage.setItem(GOON_NOTIF_SYNC_STORAGE_KEY, JSON.stringify(payload));
    } catch (e) {}
}

function _handleAdminNotifCrossTabEvent(payload) {
    if (!payload || typeof payload !== 'object') return;
    if (!window.currentAdminUser) return;
    if (payload.user_id && String(payload.user_id) !== String(window.currentAdminUser.id)) {
        return;
    }
    if (payload.type === 'logout') {
        resetAdminNotificationState(false);
        return;
    }
    loadSupportTicketBadge();
    const activeTab = document.querySelector('.tab-content.active');
    if (activeTab && activeTab.id === 'tab-notifications') {
        loadAdminNotificationCenter();
    }
}

if (typeof window !== 'undefined') {
    _ensureAdminNotifSyncChannel();
    window.addEventListener('storage', (e) => {
        if (e.key === GOON_NOTIF_SYNC_STORAGE_KEY && e.newValue) {
            try {
                _handleAdminNotifCrossTabEvent(JSON.parse(e.newValue));
            } catch (err) {}
        }
    });
}

function applyAdminNotificationCounts(counts) {
    if (!counts || typeof counts !== 'object') return;
    const unread = Math.max(0, Number(counts.unread_count ?? 0) || 0);
    const total = Math.max(unread, Number(counts.total_count ?? adminNotificationCounts.total_count ?? 0) || 0);
    const read = Math.max(0, Number(counts.read_count ?? Math.max(0, total - unread)) || 0);
    adminNotificationCounts = { total_count: total, unread_count: unread, read_count: read };

    // Notification Center header & filter badges (authoritative SQL totals, never capped by history limit)
    const totalBadge = document.getElementById('adminInboxCountBadge');
    if (totalBadge) totalBadge.innerText = `${total} Messages`;

    const unreadBadge = document.getElementById('adminInboxUnreadBadge');
    if (unreadBadge) {
        unreadBadge.innerText = `${unread} Unread`;
        unreadBadge.style.display = unread > 0 ? 'inline-block' : 'none';
    }

    const elAll = document.getElementById('filterCountAll');
    if (elAll) elAll.innerText = total;
    const elUnread = document.getElementById('filterCountUnread');
    if (elUnread) elUnread.innerText = unread;

    // Sidebar Notifications badge & Header bell badge strictly track unread notifications (separate from Support Tickets)
    const notifBadge = document.getElementById('unreadNotificationsBadge');
    if (notifBadge) {
        if (unread > 0) {
            notifBadge.style.display = 'inline-block';
            notifBadge.innerText = unread;
        } else {
            notifBadge.style.display = 'none';
            notifBadge.innerText = '0';
        }
    }

    const headerBadge = document.getElementById('headerNotifBadge');
    if (headerBadge) {
        if (unread > 0) {
            headerBadge.style.display = 'flex';
            headerBadge.innerText = unread;
        } else {
            headerBadge.style.display = 'none';
            headerBadge.innerText = '0';
        }
    }

    const dropBadge = document.getElementById('headerNotifCountBadge');
    if (dropBadge) {
        dropBadge.innerText = `${unread} New`;
    }
}

function resetAdminNotificationState(shouldBroadcast = false) {
    adminInboxRequestSeq++;
    adminBadgeRequestSeq++;
    adminInboxNotifications = [];
    applyAdminNotificationCounts({ total_count: 0, unread_count: 0, read_count: 0 });
    const ticketBadge = document.getElementById('unreadTicketsBadge');
    if (ticketBadge) {
        ticketBadge.style.display = 'none';
        ticketBadge.innerText = '0';
    }
    const headerList = document.getElementById('headerNotifList');
    if (headerList) {
        headerList.innerHTML = '<div class="text-center text-muted py-3 small">No unread notifications</div>';
    }
    if (shouldBroadcast) {
        broadcastAdminNotificationSync('logout');
    }
}

async function loadAdminNotificationCenter() {
    const listEl = document.getElementById('adminInboxList');
    if (!listEl) return;
    const seq = ++adminInboxRequestSeq;

    try {
        const [countsRes, notifsRes] = await Promise.all([
            apiFetch('/api/v1/notifications/unread-count'),
            apiFetch('/api/v1/notifications/history?limit=100')
        ]);
        if (seq !== adminInboxRequestSeq) return;

        adminInboxNotifications = Array.isArray(notifsRes) ? notifsRes : [];

        // Authoritative counts from SQL aggregate (falls back to list only if unavailable)
        const totalCount = (countsRes && typeof countsRes.total_count === 'number')
            ? countsRes.total_count
            : adminInboxNotifications.length;
        const unreadCount = (countsRes && typeof countsRes.unread_count === 'number')
            ? countsRes.unread_count
            : adminInboxNotifications.filter(n => !n.is_read).length;
        const readCount = (countsRes && typeof countsRes.read_count === 'number')
            ? countsRes.read_count
            : Math.max(0, totalCount - unreadCount);

        applyAdminNotificationCounts({
            total_count: totalCount,
            unread_count: unreadCount,
            read_count: readCount,
        });

        const pinnedCount = adminInboxNotifications.filter(n => n.is_pinned).length;
        const supportCount = adminInboxNotifications.filter(n => {
            const t = (n.title || '').toLowerCase();
            const b = (n.body || '').toLowerCase();
            const ch = (n.channel_id || '').toLowerCase();
            return t.includes('support') || t.includes('ticket') || b.includes('ticket') || ch.includes('support');
        }).length;
        const systemCount = adminInboxNotifications.filter(n => {
            const t = (n.title || '').toLowerCase();
            const b = (n.body || '').toLowerCase();
            const ch = (n.channel_id || '').toLowerCase();
            return !t.includes('support') && !t.includes('ticket') && !b.includes('ticket') && !ch.includes('support');
        }).length;

        const pinnedBadge = document.getElementById('adminInboxPinnedBadge');
        if (pinnedBadge) {
            pinnedBadge.innerHTML = `<i class="fa-solid fa-thumbtack mr-1"></i>${pinnedCount} Pinned`;
            pinnedBadge.style.display = pinnedCount > 0 ? 'inline-block' : 'none';
        }

        const elPinned = document.getElementById('filterCountPinned');
        if (elPinned) elPinned.innerText = pinnedCount;
        const elSupport = document.getElementById('filterCountSupport');
        if (elSupport) elSupport.innerText = supportCount;
        const elSystem = document.getElementById('filterCountSystem');
        if (elSystem) elSystem.innerText = systemCount;

        renderAdminInbox();
    } catch (err) {
        if (seq !== adminInboxRequestSeq) return;
        console.error('[AdminNotificationCenter] Error loading notifications:', err);
        listEl.innerHTML = `<div class="text-center py-4 text-danger"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Failed to load notifications: ${escapeHtml(err.message || 'Error')} <button class="btn btn-sm btn-outline-secondary ml-2" onclick="loadAdminNotificationCenter()"><i class="fa-solid fa-rotate-right"></i> Retry</button></div>`;
    }
}
window.loadAdminNotificationCenter = loadAdminNotificationCenter;

function renderAdminInbox() {
    const listEl = document.getElementById('adminInboxList');
    if (!listEl) return;

    const searchTerm = (document.getElementById('adminInboxSearchInput')?.value || '').trim().toLowerCase();

    let filtered = adminInboxNotifications.slice();

    // 1. Filter by category
    if (currentAdminInboxFilter === 'unread') {
        filtered = filtered.filter(n => !n.is_read);
    } else if (currentAdminInboxFilter === 'pinned') {
        filtered = filtered.filter(n => n.is_pinned);
    } else if (currentAdminInboxFilter === 'support') {
        filtered = filtered.filter(n => {
            const t = (n.title || '').toLowerCase();
            const b = (n.body || '').toLowerCase();
            const ch = (n.channel_id || '').toLowerCase();
            return t.includes('support') || t.includes('ticket') || b.includes('ticket') || ch.includes('support');
        });
    } else if (currentAdminInboxFilter === 'system') {
        filtered = filtered.filter(n => {
            const t = (n.title || '').toLowerCase();
            const b = (n.body || '').toLowerCase();
            const ch = (n.channel_id || '').toLowerCase();
            return !t.includes('support') && !t.includes('ticket') && !b.includes('ticket') && !ch.includes('support');
        });
    }

    // 2. Search query filter
    if (searchTerm) {
        filtered = filtered.filter(n => 
            (n.title && n.title.toLowerCase().includes(searchTerm)) ||
            (n.body && n.body.toLowerCase().includes(searchTerm)) ||
            (n.notification_type && n.notification_type.toLowerCase().includes(searchTerm))
        );
    }

    // 3. Sorting: Pinned notifications ALWAYS strictly first!
    filtered.sort((a, b) => {
        if (a.is_pinned && !b.is_pinned) return -1;
        if (!a.is_pinned && b.is_pinned) return 1;
        if (a.is_pinned && b.is_pinned) {
            const timeA = a.pinned_at ? (parseIsoUtc(a.pinned_at)?.getTime() || 0) : (parseIsoUtc(a.created_at)?.getTime() || 0);
            const timeB = b.pinned_at ? (parseIsoUtc(b.pinned_at)?.getTime() || 0) : (parseIsoUtc(b.created_at)?.getTime() || 0);
            return timeB - timeA;
        }
        const timeA = parseIsoUtc(a.created_at)?.getTime() || 0;
        const timeB = parseIsoUtc(b.created_at)?.getTime() || 0;
        return timeB - timeA;
    });

    if (filtered.length === 0) {
        listEl.innerHTML = `
            <div class="text-center py-5 text-muted" style="background: var(--bg-input); border-radius: 8px; border: 1px dashed rgba(255,255,255,0.1);">
                <i class="fa-solid fa-inbox fa-3x mb-3" style="color: #64748b; opacity: 0.6;"></i>
                <h5 style="color: var(--text-secondary); font-weight: 500;">No notifications found</h5>
                <p class="small text-muted" style="max-width: 360px; margin: 0 auto;">${searchTerm ? `No notifications match "${escapeHtml(searchTerm)}". Try clearing your search.` : `There are no ${currentAdminInboxFilter !== 'all' ? currentAdminInboxFilter : ''} notifications in your inbox.`}</p>
            </div>
        `;
        return;
    }

    listEl.innerHTML = filtered.map(item => {
        const isPinned = !!item.is_pinned;
        const isUnread = !item.is_read;
        const dt = parseIsoUtc(item.created_at);
        const dateStr = dt ? dt.toLocaleString('en-IN', { timeZone: 'Asia/Kolkata', dateStyle: 'medium', timeStyle: 'short' }) : '-';

        // Check if ticket number or support link is present
        const titleText = item.title || '';
        const bodyText = item.body || '';
        const ticketMatch = (titleText + ' ' + bodyText).match(/(?:GOON|PRIN|HOD|STU|FAC)-\d{4}-\d{5}/i);
        const ticketCode = ticketMatch ? ticketMatch[0] : null;

        // Category badge
        let catBadge = `<span class="badge badge-secondary" style="font-size: 0.7rem;">${escapeHtml(item.notification_type || 'NOTIFICATION')}</span>`;
        if (ticketCode || titleText.toLowerCase().includes('support') || item.channel_id === 'support') {
            catBadge = `<span class="badge badge-info" style="font-size: 0.7rem; background: rgba(14, 165, 233, 0.15); color: #38bdf8; border: 1px solid rgba(14, 165, 233, 0.3);"><i class="fa-solid fa-headset mr-1"></i> SUPPORT</span>`;
        } else if (titleText.toLowerCase().includes('holiday')) {
            catBadge = `<span class="badge badge-warning" style="font-size: 0.7rem; background: rgba(245, 158, 11, 0.15); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.3);"><i class="fa-solid fa-calendar-day mr-1"></i> HOLIDAY</span>`;
        } else if (titleText.toLowerCase().includes('broadcast')) {
            catBadge = `<span class="badge badge-purple" style="font-size: 0.7rem; background: rgba(168, 85, 247, 0.15); color: #c084fc; border: 1px solid rgba(168, 85, 247, 0.3);"><i class="fa-solid fa-bullhorn mr-1"></i> BROADCAST</span>`;
        }

        return `
            <div class="inbox-item-card ${isPinned ? 'pinned' : ''} ${isUnread ? 'unread' : ''}" id="inbox-item-${item.id}">
                <div class="inbox-item-content">
                    <div class="inbox-item-header">
                        ${isPinned ? `<span class="badge badge-gold" title="Pinned to top"><i class="fa-solid fa-thumbtack mr-1"></i> Pinned</span>` : ''}
                        ${isUnread ? `<span class="badge" style="background: rgba(59, 130, 246, 0.2); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.4); font-size: 0.7rem;"><i class="fa-solid fa-circle mr-1" style="font-size: 6px;"></i> Unread</span>` : `<span class="text-muted small" style="font-size: 0.72rem;"><i class="fa-solid fa-check mr-1 text-muted"></i> Read</span>`}
                        ${catBadge}
                        <h4 class="inbox-item-title">${escapeHtml(titleText)}</h4>
                    </div>
                    <div class="inbox-item-body">${escapeHtml(bodyText)}</div>
                    <div class="inbox-item-footer">
                        <span><i class="fa-regular fa-clock mr-1"></i> ${escapeHtml(dateStr)}</span>
                        ${item.recipient_name ? `<span><i class="fa-solid fa-user mr-1"></i> To: ${escapeHtml(item.recipient_name)}</span>` : ''}
                        ${ticketCode ? `<button type="button" class="btn btn-sm btn-outline-info ml-2" style="padding: 2px 8px; font-size: 0.72rem;" onclick="openSupportTicketFromInbox('${escapeHtml(ticketCode)}')"><i class="fa-solid fa-arrow-up-right-from-square mr-1"></i> Open Ticket ${escapeHtml(ticketCode)}</button>` : ''}
                    </div>
                </div>
                <div class="inbox-item-actions">
                    ${isPinned ? `
                        <button type="button" class="btn btn-sm btn-warning" onclick="unpinAdminNotification(${item.id})" title="Unpin this notification">
                            <i class="fa-solid fa-thumbtack mr-1"></i> Unpin
                        </button>
                    ` : `
                        <button type="button" class="btn btn-sm btn-outline-warning" onclick="pinAdminNotification(${item.id})" title="Pin this notification to top">
                            <i class="fa-solid fa-thumbtack mr-1"></i> Pin
                        </button>
                    `}
                    ${isUnread ? `
                        <button type="button" class="btn btn-sm btn-outline-secondary" onclick="markAdminNotificationRead(${item.id})" title="Mark as read">
                            <i class="fa-solid fa-check mr-1"></i> Mark Read
                        </button>
                    ` : ''}
                    <button type="button" class="btn btn-sm btn-outline-danger" onclick="deleteAdminNotification(${item.id}, ${isPinned})" title="${isPinned ? 'Pinned items are protected' : 'Delete notification'}">
                        <i class="fa-solid fa-trash-can mr-1"></i> Delete
                    </button>
                </div>
            </div>
        `;
    }).join('');
}
window.renderAdminInbox = renderAdminInbox;

function setAdminInboxFilter(filterName) {
    currentAdminInboxFilter = filterName;
    const filterIds = {
        'all': 'btnFilterAll',
        'unread': 'btnFilterUnread',
        'pinned': 'btnFilterPinned',
        'support': 'btnFilterSupport',
        'system': 'btnFilterSystem'
    };
    document.querySelectorAll('.inbox-filter-btn').forEach(btn => {
        const targetId = filterIds[filterName];
        btn.classList.toggle('active', btn.id === targetId);
    });
    renderAdminInbox();
}
window.setAdminInboxFilter = setAdminInboxFilter;

function filterAdminInbox() {
    renderAdminInbox();
}
window.filterAdminInbox = filterAdminInbox;

async function pinAdminNotification(id) {
    try {
        const res = await apiFetch(`/api/v1/notifications/${id}/pin`, { method: 'POST' });
        showToast(res.message || 'Notification pinned to top', 'success');
        const item = adminInboxNotifications.find(n => n.id === id);
        if (item) {
            item.is_pinned = true;
            item.pinned_at = new Date().toISOString();
        }
        await loadAdminNotificationCenter();
        broadcastAdminNotificationSync('pin', { id });
    } catch (err) {
        console.error('Failed to pin notification:', err);
        showToast(err.message || 'Failed to pin notification', 'danger');
    }
}
window.pinAdminNotification = pinAdminNotification;

async function unpinAdminNotification(id) {
    try {
        const res = await apiFetch(`/api/v1/notifications/${id}/unpin`, { method: 'POST' });
        showToast(res.message || 'Notification unpinned', 'info');
        const item = adminInboxNotifications.find(n => n.id === id);
        if (item) {
            item.is_pinned = false;
            item.pinned_at = null;
        }
        await loadAdminNotificationCenter();
        broadcastAdminNotificationSync('unpin', { id });
    } catch (err) {
        console.error('Failed to unpin notification:', err);
        showToast(err.message || 'Failed to unpin notification', 'danger');
    }
}
window.unpinAdminNotification = unpinAdminNotification;

async function markAdminNotificationRead(id) {
    try {
        const res = await apiFetch(`/api/v1/notifications/${id}/read`, { method: 'POST' });
        const item = adminInboxNotifications.find(n => n.id === id);
        if (item) item.is_read = true;
        if (res && typeof res.unread_count === 'number') {
            applyAdminNotificationCounts(res);
        }
        renderAdminInbox();
        loadSupportTicketBadge();
        broadcastAdminNotificationSync('read', { id });
        showToast('Notification marked as read', 'info');
    } catch (err) {
        console.error('Failed to mark notification as read:', err);
        showToast(err.message || 'Failed to mark notification as read', 'danger');
    }
}
window.markAdminNotificationRead = markAdminNotificationRead;

async function markAllAdminInboxRead() {
    const unreadCount = typeof adminNotificationCounts.unread_count === 'number'
        ? adminNotificationCounts.unread_count
        : adminInboxNotifications.filter(n => !n.is_read).length;
    if (unreadCount === 0) {
        showToast('All notifications are already marked as read', 'info');
        return;
    }
    try {
        const res = await apiFetch('/api/v1/notifications/read-all', { method: 'POST' });
        if (res && typeof res.unread_count === 'number') {
            applyAdminNotificationCounts(res);
        }
        showToast(res.message || 'All unpinned notifications marked as read', 'success');
        await loadAdminNotificationCenter();
        loadSupportTicketBadge();
        broadcastAdminNotificationSync('read_all');
    } catch (err) {
        console.error('Failed to mark all as read:', err);
        showToast(err.message || 'Failed to mark all as read', 'danger');
    }
}
window.markAllAdminInboxRead = markAllAdminInboxRead;

async function deleteAdminNotification(id, isPinned) {
    if (isPinned) {
        alert('This notification is pinned and protected from deletion. Please unpin it first if you wish to delete it.');
        return;
    }
    if (!confirm('Are you sure you want to delete this notification?')) {
        return;
    }
    try {
        const res = await apiFetch(`/api/v1/notifications/${id}`, { method: 'DELETE' });
        showToast(res.message || 'Notification deleted', 'success');
        adminInboxNotifications = adminInboxNotifications.filter(n => n.id !== id);
        if (res && typeof res.unread_count === 'number') {
            applyAdminNotificationCounts(res);
        }
        await loadAdminNotificationCenter();
        loadSupportTicketBadge();
        broadcastAdminNotificationSync('delete', { id });
    } catch (err) {
        console.error('Failed to delete notification:', err);
        showToast(err.message || 'Failed to delete notification', 'danger');
    }
}
window.deleteAdminNotification = deleteAdminNotification;

async function confirmDeleteReadAdminInbox() {
    const readUnpinned = adminInboxNotifications.filter(n => n.is_read && !n.is_pinned);
    const readPinned = adminInboxNotifications.filter(n => n.is_read && n.is_pinned);
    const serverReadCount = Number(adminNotificationCounts.read_count ?? 0);

    if (readUnpinned.length === 0 && serverReadCount === 0) {
        if (readPinned.length > 0) {
            showToast('Only pinned notifications are read, and they are protected from deletion.', 'info');
        } else {
            showToast('No read notifications to delete.', 'info');
        }
        return;
    }

    const targetCount = readUnpinned.length > 0 ? readUnpinned.length : serverReadCount;
    const confirmMsg = `Are you sure you want to permanently delete ${targetCount} read notification(s)?${readPinned.length > 0 ? ` (${readPinned.length} pinned item(s) will be strictly preserved.)` : ''}`;
    if (!confirm(confirmMsg)) {
        return;
    }

    try {
        const res = await apiFetch('/api/v1/notifications/read', { method: 'DELETE' });
        if (res && typeof res.unread_count === 'number') {
            applyAdminNotificationCounts(res);
        }
        showToast(res.message || `Deleted ${res.deleted_count ?? targetCount} read notifications`, 'success');
        await loadAdminNotificationCenter();
        loadSupportTicketBadge();
        broadcastAdminNotificationSync('delete_read');
    } catch (err) {
        console.error('Failed to delete read notifications:', err);
        showToast(err.message || 'Failed to delete read notifications', 'danger');
    }
}
window.confirmDeleteReadAdminInbox = confirmDeleteReadAdminInbox;

function scrollToAdminInbox() {
    setTimeout(() => {
        const inboxCard = document.getElementById('adminNotificationCenterCard');
        if (inboxCard) {
            inboxCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
            inboxCard.classList.add('inbox-highlight-pulse');
            setTimeout(() => inboxCard.classList.remove('inbox-highlight-pulse'), 2500);
        }
        loadAdminNotificationCenter();
    }, 150);
}
window.scrollToAdminInbox = scrollToAdminInbox;

function openSupportTicketFromInbox(ticketCode) {
    if (!ticketCode) return;
    switchTab('support-tickets');
    setTimeout(() => {
        const searchInput = document.getElementById('supportSearchInput');
        if (searchInput) {
            searchInput.value = ticketCode;
            if (typeof filterSupportTickets === 'function') filterSupportTickets();
        }
    }, 200);
}
window.openSupportTicketFromInbox = openSupportTicketFromInbox;

let cachedHods = [];

async function loadHodManagementTab() {
    try {
        const tbody = document.querySelector('#hodAccountsTable tbody');
        if (tbody) {
            tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading HOD accounts...</td></tr>';
        }

        const data = await apiFetch('/api/v1/admin/hod-accounts');
        cachedHods = Array.isArray(data) ? data : [];

        // Update department filter dropdown
        const deptFilter = document.getElementById('hodDeptFilter');
        if (deptFilter) {
            const currentVal = deptFilter.value;
            const depts = [...new Set(cachedHods.map(h => h.department).filter(Boolean))].sort();
            deptFilter.innerHTML = '<option value="">All Departments</option>' +
                depts.map(d => `<option value="${escapeHtml(d)}" ${d === currentVal ? 'selected' : ''}>${escapeHtml(d)}</option>`).join('');
        }

        renderHodTable();
    } catch (err) {
        console.error('Failed to load HOD accounts:', err);
        const tbody = document.querySelector('#hodAccountsTable tbody');
        if (tbody) {
            tbody.innerHTML = `<tr><td colspan="8" class="text-center text-danger py-4"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Failed to load HOD accounts: ${escapeHtml(err.message || 'Network error')} <button class="btn btn-sm btn-outline-secondary ml-2" onclick="loadHodManagementTab()"><i class="fa-solid fa-rotate-right"></i> Retry</button></td></tr>`;
        }
    }
}
window.loadHodManagementTab = loadHodManagementTab;

function renderHodTable() {
    const tbody = document.querySelector('#hodAccountsTable tbody');
    if (!tbody) return;

    const searchVal = (document.getElementById('hodSearchInput')?.value || '').toLowerCase().trim();
    const deptVal = document.getElementById('hodDeptFilter')?.value || '';

    const filtered = cachedHods.filter(h => {
        const text = `${h.full_name || ''} ${h.employee_id || ''} ${h.username || ''} ${h.department || ''} ${h.email || ''}`.toLowerCase();
        const matchSearch = !searchVal || text.includes(searchVal);
        const matchDept = !deptVal || h.department === deptVal;
        return matchSearch && matchDept;
    });

    if (filtered.length === 0) {
        if (searchVal || deptVal) {
            tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4"><i class="fa-solid fa-filter-circle-xmark mr-2"></i> No HOD accounts match the selected filters.</td></tr>';
        } else {
            tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4"><i class="fa-solid fa-user-xmark mr-2"></i> No HOD accounts provisioned yet.<br><button type="button" class="btn btn-sm btn-primary mt-2" onclick="openCreateHodModal()"><i class="fa-solid fa-plus mr-1"></i> Provision First HOD</button></td></tr>';
        }
        return;
    }

    tbody.innerHTML = filtered.map(h => {
        const statusBadge = h.is_active
            ? '<span class="badge badge-success"><i class="fa-solid fa-check mr-1"></i> Active</span>'
            : '<span class="badge badge-danger"><i class="fa-solid fa-ban mr-1"></i> Disabled</span>';

        return `
            <tr>
                <td><strong>#${h.user_id}</strong></td>
                <td>
                    <div style="font-weight: 600; color: var(--text-main);">${escapeHtml(h.full_name)}</div>
                    <small class="text-muted">${h.gender || ''}</small>
                </td>
                <td><code>${escapeHtml(h.employee_id)}</code></td>
                <td><strong>${escapeHtml(h.username)}</strong></td>
                <td><span class="badge badge-primary" style="font-size: 12px;">${escapeHtml(h.department)}</span></td>
                <td>
                    <div>${escapeHtml(h.email || '—')}</div>
                    <small class="text-muted">${escapeHtml(h.phone || '')}</small>
                </td>
                <td>${statusBadge}</td>
                <td>
                    <div class="d-flex gap-1">
                        <button type="button" class="btn btn-sm btn-outline-secondary" onclick="openEditHodModal(${h.user_id})" title="Edit Details">
                            <i class="fa-solid fa-pen-to-square"></i> Edit
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-primary" onclick="openReassignHodModal(${h.user_id}, '${escapeHtml(h.department)}', '${escapeHtml(h.full_name)}')" title="Reassign Department">
                            <i class="fa-solid fa-arrow-right-arrow-left"></i> Reassign
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-warning" onclick="openResetUserPwModal(${h.user_id}, '${escapeHtml(h.username)}')" title="Reset Password">
                            <i class="fa-solid fa-key"></i> Reset PW
                        </button>
                        <button type="button" class="btn btn-sm ${h.is_active ? 'btn-outline-danger' : 'btn-outline-success'}" onclick="confirmToggleHodActive(${h.user_id}, ${h.is_active}, '${escapeHtml(h.full_name)}')" title="${h.is_active ? 'Deactivate HOD Account' : 'Activate HOD Account'}">
                            <i class="fa-solid ${h.is_active ? 'fa-ban' : 'fa-check'}"></i> ${h.is_active ? 'Deactivate' : 'Activate'}
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-danger" onclick="confirmDeleteHod(${h.user_id}, '${escapeHtml(h.full_name)}', '${escapeHtml(h.employee_id)}')" title="Delete HOD Account">
                            <i class="fa-solid fa-trash"></i>
                        </button>
                    </div>
                </td>
            </tr>
        `;
    }).join('');
}

async function openCreateHodModal() {
    let deptOptions = '';
    try {
        const filterOpts = await apiFetch('/api/v1/admin/accountability/filter-options').catch(() => null);
        let depts = [];
        if (filterOpts && Array.isArray(filterOpts.departments)) {
            depts = filterOpts.departments;
        } else {
            const classes = await apiFetch('/api/v1/admin/classes').catch(() => []);
            depts = [...new Set((classes || []).map(c => c.department).filter(Boolean))].sort();
        }
        if (depts.length === 0) {
            depts = ['CSE Cyber Security', 'I Year', 'II Year', 'II Year CSE Cyber Security', 'III Year', 'Main Campus'];
        }
        deptOptions = depts.map(d => `<option value="${escapeHtml(d)}">${escapeHtml(d)}</option>`).join('');
    } catch (e) {
        deptOptions = '<option value="CSE Cyber Security">CSE Cyber Security</option>';
    }

    const body = `
        <form id="createHodForm">
            <div class="form-group mb-3">
                <label>Full Name *</label>
                <input type="text" id="newHodName" class="form-control" placeholder="Dr. S. Ramesh" required>
            </div>
            <div class="row" style="display: flex; gap: 12px; margin-bottom: 12px;">
                <div style="flex: 1;">
                    <label>Employee ID *</label>
                    <input type="text" id="newHodEmpId" class="form-control" placeholder="HOD-CSE-01" required>
                </div>
                <div style="flex: 1;">
                    <label>Username *</label>
                    <input type="text" id="newHodUsername" class="form-control" placeholder="hod_cyber" required>
                </div>
            </div>
            <div class="form-group mb-3">
                <label>Department Scope *</label>
                <div style="display: flex; gap: 8px;">
                    <select id="newHodDeptSelect" class="form-control" onchange="document.getElementById('newHodDeptCustom').value = this.value">
                        <option value="">-- Select Existing Department --</option>
                        ${deptOptions}
                    </select>
                    <input type="text" id="newHodDeptCustom" class="form-control" placeholder="Or enter department name" required>
                </div>
                <small class="text-muted">The HOD will have oversight strictly limited to this department.</small>
            </div>
            <div class="row" style="display: flex; gap: 12px; margin-bottom: 12px;">
                <div style="flex: 1;">
                    <label>Email Address</label>
                    <input type="email" id="newHodEmail" class="form-control" placeholder="hod@institution.edu">
                </div>
                <div style="flex: 1;">
                    <label>Phone Number</label>
                    <input type="text" id="newHodPhone" class="form-control" placeholder="+91 9876543210">
                </div>
            </div>
            <div class="form-group mb-3">
                <label>Password Options</label>
                <div class="checkbox-group mb-2">
                    <label style="cursor: pointer; display: flex; align-items: center; gap: 6px;">
                        <input type="checkbox" id="newHodAutoPw" checked onchange="document.getElementById('newHodCustomPwGroup').style.display = this.checked ? 'none' : 'block'">
                        <span>Auto-generate secure temporary password (HOD must change on 1st login)</span>
                    </label>
                </div>
                <div id="newHodCustomPwGroup" style="display: none;">
                    <input type="password" id="newHodCustomPw" class="form-control" placeholder="Enter custom password">
                </div>
            </div>
            <div class="modal-actions mt-4" style="display: flex; justify-content: flex-end; gap: 8px;">
                <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                <button type="submit" class="btn btn-primary" id="btnSubmitCreateHod">
                    <i class="fa-solid fa-check mr-1"></i> Provision HOD Account
                </button>
            </div>
        </form>
    `;

    openAdminModal("Provision Head of Department (HOD) Account", body);

    document.getElementById('createHodForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const btn = document.getElementById('btnSubmitCreateHod');
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Provisioning...';

        const autoPw = document.getElementById('newHodAutoPw').checked;
        const customPw = document.getElementById('newHodCustomPw').value.trim();
        const dept = document.getElementById('newHodDeptCustom').value.trim();

        const payload = {
            full_name: document.getElementById('newHodName').value.trim(),
            employee_id: document.getElementById('newHodEmpId').value.trim(),
            username: document.getElementById('newHodUsername').value.trim(),
            department: dept,
            email: document.getElementById('newHodEmail').value.trim() || null,
            phone: document.getElementById('newHodPhone').value.trim() || null,
            password: autoPw ? null : customPw,
            force_password_change: true
        };

        try {
            const res = await apiFetch('/api/v1/admin/hod-accounts', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            closeAdminModal();
            showToast(res.message || "HOD account provisioned successfully!", "success");

            if (res.temporary_password) {
                alert(`HOD Account Created Successfully!

Username: ${res.username}
Temporary Password: ${res.temporary_password}
Department: ${res.department}

Please securely share these credentials with the HOD.`);
            }

            loadHodManagementTab();
        } catch (err) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-check mr-1"></i> Provision HOD Account';
            showToast(err.message || "Failed to create HOD account", "danger");
        }
    });
}

async function openReassignHodModal(userId, currentDept, hodName) {
    let deptOptions = '';
    try {
        const filterOpts = await apiFetch('/api/v1/admin/accountability/filter-options').catch(() => null);
        let depts = [];
        if (filterOpts && Array.isArray(filterOpts.departments)) {
            depts = filterOpts.departments;
        } else {
            const classes = await apiFetch('/api/v1/admin/classes').catch(() => []);
            depts = [...new Set((classes || []).map(c => c.department).filter(Boolean))].sort();
        }
        if (depts.length === 0) {
            depts = ['CSE Cyber Security', 'I Year', 'II Year', 'II Year CSE Cyber Security', 'III Year', 'Main Campus'];
        }
        deptOptions = depts.map(d => `<option value="${escapeHtml(d)}" ${d === currentDept ? 'selected' : ''}>${escapeHtml(d)}</option>`).join('');
    } catch (e) {
        deptOptions = '<option value="CSE Cyber Security">CSE Cyber Security</option>';
    }

    const body = `
        <form id="reassignDeptForm">
            <p>Reassign department oversight for <strong>${escapeHtml(hodName)}</strong>.</p>
            <div class="form-group mb-3">
                <label>Current Department</label>
                <input type="text" class="form-control" value="${escapeHtml(currentDept)}" disabled>
            </div>
            <div class="form-group mb-3">
                <label>Target Department Scope *</label>
                <div style="display: flex; gap: 8px;">
                    <select id="reassignDeptSelect" class="form-control" onchange="document.getElementById('reassignDeptInput').value = this.value">
                        <option value="">-- Select Existing Department --</option>
                        ${deptOptions}
                    </select>
                    <input type="text" id="reassignDeptInput" class="form-control" value="${escapeHtml(currentDept)}" placeholder="Or enter target department" required>
                </div>
                <small class="text-muted">The HOD's access scope will immediately shift to this department.</small>
            </div>
            <div class="modal-actions mt-4" style="display: flex; justify-content: flex-end; gap: 8px;">
                <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                <button type="submit" class="btn btn-primary" id="btnSubmitReassign">
                    <i class="fa-solid fa-check mr-1"></i> Update Department
                </button>
            </div>
        </form>
    `;

    openAdminModal(`Reassign Department — ${hodName}`, body);

    document.getElementById('reassignDeptForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const newDept = document.getElementById('reassignDeptInput').value.trim();
        const btn = document.getElementById('btnSubmitReassign');
        btn.disabled = true;

        try {
            const res = await apiFetch(`/api/v1/admin/hod-accounts/${userId}/reassign`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ department: newDept })
            });

            closeAdminModal();
            showToast(res.message || "Department reassigned successfully!", "success");
            loadHodManagementTab();
        } catch (err) {
            btn.disabled = false;
            showToast(err.message || "Failed to reassign department", "danger");
        }
    });
}

// ─────────────────────────────────────────────────────────────────────────────
// 2. Super Admin Support Inbox

// ─────────────────────────────────────────────────────────────────────────────



async function loadSupportTicketsTab() {

    try {

        const tbody = document.querySelector('#supportTicketsTable tbody');

        if (tbody) {

            tbody.innerHTML = '<tr><td colspan="9" class="text-center text-muted py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading support tickets...</td></tr>';

        }



        const data = await apiFetch('/api/v1/admin/support-tickets');

        cachedTickets = (data && data.tickets) ? data.tickets : (data || []);



        // Update stats

        const total = cachedTickets.length;

        const openCount = cachedTickets.filter(t => ['NEW', 'OPEN', 'IN_PROGRESS'].includes(t.status)).length;

        const waitingCount = cachedTickets.filter(t => t.status === 'WAITING_FOR_HOD').length;

        const resolvedCount = cachedTickets.filter(t => ['RESOLVED', 'CLOSED'].includes(t.status)).length;



        document.getElementById('statTotalTickets').innerText = total;

        document.getElementById('statOpenTickets').innerText = openCount;

        document.getElementById('statWaitingHodTickets').innerText = waitingCount;

        document.getElementById('statResolvedTickets').innerText = resolvedCount;



        // Unread badge in sidebar

        const totalUnread = cachedTickets.reduce((acc, t) => acc + (t.unread_hod_messages || 0), 0);

        const badge = document.getElementById('unreadTicketsBadge');

        if (badge) {

            if (totalUnread > 0) {

                badge.style.display = 'inline-block';

                badge.innerText = totalUnread;

            } else {

                badge.style.display = 'none';

            }

        }



        // Departments filter

        const deptFilter = document.getElementById('ticketDeptFilter');

        if (deptFilter) {

            const currentVal = deptFilter.value;

            const depts = [...new Set(cachedTickets.map(t => t.department).filter(Boolean))].sort();

            deptFilter.innerHTML = '<option value="">All Departments</option>' +

                depts.map(d => `<option value="${escapeHtml(d)}" ${d === currentVal ? 'selected' : ''}>${escapeHtml(d)}</option>`).join('');

        }



        filterSupportTickets();

    } catch (e) {

        console.error('Error loading support tickets:', e);

        showToast(e.message || "Failed to load support tickets", "danger");

    }

}



function filterSupportTickets() {

    const searchVal = (document.getElementById('ticketSearchInput')?.value || '').toLowerCase().trim();

    const statusVal = document.getElementById('ticketStatusFilter')?.value || '';

    const priorityVal = document.getElementById('ticketPriorityFilter')?.value || '';

    const deptVal = document.getElementById('ticketDeptFilter')?.value || '';

    const roleVal = document.getElementById('ticketRoleFilter')?.value || '';



    const filtered = cachedTickets.filter(t => {

        const text = `${t.ticket_number || ''} ${t.title || ''} ${t.department || ''} ${t.creator_name || ''} ${t.category || ''}`.toLowerCase();

        const matchSearch = !searchVal || text.includes(searchVal);

        const matchStatus = !statusVal || t.status === statusVal;

        const matchPriority = !priorityVal || t.priority === priorityVal;

        const matchDept = !deptVal || t.department === deptVal;

        const matchRole = !roleVal || (t.creator_role === roleVal);

        return matchSearch && matchStatus && matchPriority && matchDept && matchRole;

    });



    renderSupportTicketsTable(filtered);

}



function renderSupportTicketsTable(tickets) {

    const tbody = document.querySelector('#supportTicketsTable tbody');

    if (!tbody) return;



    if (tickets.length === 0) {

        tbody.innerHTML = '<tr><td colspan="9" class="text-center text-muted py-4">No support tickets match the current filters.</td></tr>';

        return;

    }



    tbody.innerHTML = tickets.map(t => {

        // Priority Pill

        let prioClass = 'badge-secondary';

        if (t.priority === 'URGENT') prioClass = 'badge-danger';

        else if (t.priority === 'HIGH') prioClass = 'badge-warning';

        else if (t.priority === 'MEDIUM') prioClass = 'badge-info';



        // Status Pill

        let statusClass = 'badge-secondary';

        if (t.status === 'NEW') statusClass = 'badge-warning';

        else if (t.status === 'OPEN' || t.status === 'IN_PROGRESS') statusClass = 'badge-primary';

        else if (t.status === 'WAITING_FOR_HOD') statusClass = 'badge-purple';

        else if (t.status === 'RESOLVED') statusClass = 'badge-success';

        else if (t.status === 'CLOSED') statusClass = 'badge-secondary';



        const unreadBadge = (t.unread_hod_messages && t.unread_hod_messages > 0)

            ? `<span class="badge badge-warning" style="font-weight: 700;">${t.unread_hod_messages} new</span>`

            : '<span class="text-muted" style="font-size: 11px;">0</span>';



        const updatedDate = t.updated_at ? new Date(t.updated_at).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—';



        return `

            <tr>

                <td><code style="font-weight: 700; color: #60a5fa;">${escapeHtml(t.ticket_number)}</code></td>

                <td><span class="badge badge-primary">${escapeHtml(t.department)}</span></td>

                <td>

                    <div style="font-weight: 600; color: #f8fafc;">${escapeHtml(t.title)}</div>

                    <small class="text-muted"><i class="fa-solid fa-tag mr-1"></i> ${escapeHtml(t.category)}</small>

                </td>

                <td><span class="badge ${prioClass}">${escapeHtml(t.priority)}</span></td>

                <td><span class="badge ${statusClass}">${escapeHtml(t.status)}</span></td>

                <td>

                    <div style="font-weight: 600; display: flex; align-items: center; gap: 4px;">

                        ${escapeHtml(t.creator_name || 'User')}

                        ${t.creator_role === 'PRINCIPAL' 

                            ? '<span class="badge badge-warning" style="font-size: 10px;"><i class="fa-solid fa-graduation-cap mr-1"></i>Principal</span>' 

                            : '<span class="badge badge-info" style="font-size: 10px;"><i class="fa-solid fa-user-tie mr-1"></i>HOD</span>'}

                    </div>

                    <small class="text-muted">${escapeHtml(t.institution || t.department || '')}</small>

                </td>

                <td>${unreadBadge}</td>

                <td><small class="text-muted">${updatedDate}</small></td>

                <td>

                    <button type="button" class="btn btn-sm btn-primary" onclick="openTicketDetailModal(${t.id})">

                        <i class="fa-solid fa-comments mr-1"></i> View & Reply

                    </button>

                </td>

            </tr>

        `;

    }).join('');

}



async function openTicketDetailModal(ticketId) {

    try {
        window.currentlyOpenSupportTicketId = ticketId;

        const ticket = await apiFetch(`/api/v1/admin/support-tickets/${ticketId}`);

        if (!ticket) return;



        // Render Conversation Thread

        const messagesHtml = (ticket.messages || []).map(m => {

            const isAdmin = m.sender_role === 'ADMIN';

            const alignStyle = isAdmin ? 'align-self: flex-end; background: #1e3a8a; border: 1px solid #3b82f6;' : 'align-self: flex-start; background: #1e293b; border: 1px solid #334155;';

            const roleBadge = isAdmin

                ? '<span style="color: #93c5fd; font-weight: 700; font-size: 11px;"><i class="fa-solid fa-user-shield mr-1"></i> Super Admin</span>'

                : `<span style="color: #cbd5e1; font-weight: 700; font-size: 11px;"><i class="fa-solid fa-user-tie mr-1"></i> HOD (${escapeHtml(m.sender_name || 'Department')})</span>`;

            const dateStr = m.created_at ? new Date(m.created_at).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }) : '';



            return `

                <div style="max-width: 80%; margin-bottom: 12px; padding: 12px 14px; border-radius: 12px; ${alignStyle}">

                    <div style="display: flex; justify-content: space-between; gap: 12px; margin-bottom: 4px;">

                        ${roleBadge}

                        <small style="color: #94a3b8; font-size: 10px;">${dateStr}</small>

                    </div>

                    <div style="color: #f8fafc; font-size: 13px; line-height: 1.4; white-space: pre-wrap;">${escapeHtml(m.message)}</div>

                </div>

            `;

        }).join('');



        // Allowed transitions for admin

        const currentStatus = ticket.status;

        const allStatuses = ['NEW', 'OPEN', 'IN_PROGRESS', 'WAITING_FOR_HOD', 'RESOLVED', 'CLOSED'];

        const statusOptions = allStatuses.map(s => `<option value="${s}" ${s === currentStatus ? 'selected' : ''}>${s}</option>`).join('');



        const body = `

            <div style="display: flex; flex-direction: column; gap: 14px;">

                <!-- Header Card -->

                <div style="background: #0f172a; padding: 14px; border-radius: 10px; border: 1px solid #1e293b;">

                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">

                        <div>

                            <span style="font-weight: 700; font-size: 1.1rem; color: #60a5fa;">${escapeHtml(ticket.ticket_number)}</span>

                            <span class="badge badge-primary ml-2">${escapeHtml(ticket.department)}</span>

                            <span class="badge badge-info ml-1">${escapeHtml(ticket.category)}</span>

                        </div>

                        <div>

                            <span class="badge badge-warning">${escapeHtml(ticket.priority)}</span>

                            <span class="badge badge-success ml-1" id="ticketDetailCurrentStatusBadge">${escapeHtml(ticket.status)}</span>

                        </div>

                    </div>

                    <h4 style="margin: 0 0 6px 0; color: #f8fafc;">${escapeHtml(ticket.title)}</h4>

                    <p style="margin: 0; color: #cbd5e1; font-size: 13px; background: #0b1120; padding: 10px; border-radius: 6px; border: 1px solid #1e293b;">

                        ${escapeHtml(ticket.description)}

                    </p>

                </div>



                <!-- Status Transition Action Bar -->

                <div style="display: flex; gap: 8px; align-items: center; background: #0f172a; padding: 10px 14px; border-radius: 8px; border: 1px solid #1e293b;">

                    <label style="color: #94a3b8; font-size: 12px; margin: 0; font-weight: 600;">Update Status:</label>

                    <select id="modalTicketStatusSelect" class="form-control" style="width: auto; height: 32px; padding: 4px 8px; font-size: 12px;">

                        ${statusOptions}

                    </select>

                    <input type="text" id="modalTicketResNotes" class="form-control" placeholder="Optional resolution notes" style="height: 32px; padding: 4px 8px; font-size: 12px;">

                    <button type="button" class="btn btn-sm btn-outline-primary" onclick="executeAdminUpdateTicketStatus(${ticket.id})">

                        <i class="fa-solid fa-arrows-rotate mr-1"></i> Update

                    </button>

                </div>



                <!-- Messages Thread -->

                <div style="height: 280px; overflow-y: auto; background: #090d16; padding: 14px; border-radius: 10px; border: 1px solid #1e293b; display: flex; flex-direction: column;" id="ticketMessagesContainer">

                    ${messagesHtml || '<div class="text-center text-muted py-4">No additional messages yet.</div>'}

                </div>



                <!-- Admin Reply Input -->

                <form id="adminReplyForm" style="display: flex; gap: 8px;">

                    <textarea id="adminReplyInput" class="form-control" placeholder="Type your response to the HOD here..." rows="2" style="resize: none;" required></textarea>

                    <button type="submit" class="btn btn-primary" id="btnAdminSendReply" style="min-width: 110px;">

                        <i class="fa-solid fa-paper-plane mr-1"></i> Send Reply

                    </button>

                </form>

            </div>

        `;



        openAdminModal(`Support Ticket — ${ticket.ticket_number}`, body);



        // Scroll to bottom of message thread

        const container = document.getElementById('ticketMessagesContainer');

        if (container) container.scrollTop = container.scrollHeight;



        // Wire reply submission

        document.getElementById('adminReplyForm').addEventListener('submit', async (e) => {

            e.preventDefault();

            const input = document.getElementById('adminReplyInput');

            const msg = input.value.trim();

            if (!msg) return;



            const btn = document.getElementById('btnAdminSendReply');

            btn.disabled = true;

            btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i>';



            try {

                await apiFetch(`/api/v1/admin/support-tickets/${ticketId}/reply`, {

                    method: 'POST',

                    headers: { 'Content-Type': 'application/json' },

                    body: JSON.stringify({ message: msg })

                });



                showToast("Reply sent to HOD", "success");

                openTicketDetailModal(ticketId); // reload modal conversation

                loadSupportTicketsTab(); // refresh table & badges

            } catch (err) {

                btn.disabled = false;

                btn.innerHTML = '<i class="fa-solid fa-paper-plane mr-1"></i> Send Reply';

                showToast(err.message || "Failed to send reply", "danger");

            }

        });



    } catch (e) {

        console.error('Error opening ticket detail:', e);

        showToast(e.message || "Failed to load ticket details", "danger");

    }

}



async function executeAdminUpdateTicketStatus(ticketId) {

    const statusSelect = document.getElementById('modalTicketStatusSelect');

    const notesInput = document.getElementById('modalTicketResNotes');

    if (!statusSelect) return;



    const newStatus = statusSelect.value;

    const notes = notesInput ? notesInput.value.trim() : null;



    try {

        const res = await apiFetch(`/api/v1/admin/support-tickets/${ticketId}/status`, {

            method: 'PUT',

            headers: { 'Content-Type': 'application/json' },

            body: JSON.stringify({ status: newStatus, resolution_notes: notes })

        });



        showToast(res.message || `Status updated to ${newStatus}`, "success");

        openTicketDetailModal(ticketId);

        loadSupportTicketsTab();

    } catch (err) {

        showToast(err.message || "Failed to update status", "danger");

    }

}





// ─────────────────────────────────────────────────────────────────────────────

// Principal Management & Institutional Scoping (Super Admin)

// ─────────────────────────────────────────────────────────────────────────────



let cachedPrincipals = [];



async function loadPrincipalManagementTab() {

    try {

        const tbody = document.querySelector('#principalAccountsTable tbody');

        if (tbody) {

            tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading Principal accounts...</td></tr>';

        }



        const data = await apiFetch('/api/v1/admin/principal-accounts');

        cachedPrincipals = data || [];



        // Update stats

        const total = cachedPrincipals.length;

        const active = cachedPrincipals.filter(p => p.is_active).length;

        const institutions = [...new Set(cachedPrincipals.map(p => p.institution).filter(Boolean))].length;



        const statTotal = document.getElementById('statTotalPrincipals');

        const statActive = document.getElementById('statActivePrincipals');

        const statInst = document.getElementById('statCoveredInstitutions');



        if (statTotal) statTotal.innerText = total;

        if (statActive) statActive.innerText = active;

        if (statInst) statInst.innerText = institutions;



        // Institution filter dropdown

        const instFilter = document.getElementById('principalInstFilter');

        if (instFilter) {

            const currentVal = instFilter.value;

            const insts = [...new Set(cachedPrincipals.map(p => p.institution).filter(Boolean))].sort();

            instFilter.innerHTML = '<option value="">All Institutions</option>' +

                insts.map(i => `<option value="${escapeHtml(i)}" ${i === currentVal ? 'selected' : ''}>${escapeHtml(i)}</option>`).join('');

        }



        renderPrincipalTable();

    } catch (e) {

        console.error('Error loading principal accounts:', e);

        showToast(e.message || "Failed to load Principal accounts", "danger");

    }

}



function renderPrincipalTable() {

    const tbody = document.querySelector('#principalAccountsTable tbody');

    if (!tbody) return;



    const searchVal = (document.getElementById('principalSearchInput')?.value || '').toLowerCase().trim();

    const instVal = document.getElementById('principalInstFilter')?.value || '';



    const filtered = cachedPrincipals.filter(p => {

        const text = `${p.full_name || ''} ${p.employee_id || ''} ${p.username || ''} ${p.institution || ''} ${p.email || ''}`.toLowerCase();

        const matchSearch = !searchVal || text.includes(searchVal);

        const matchInst = !instVal || p.institution === instVal;

        return matchSearch && matchInst;

    });



    if (filtered.length === 0) {

        tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4">No Principal accounts found.</td></tr>';

        return;

    }



    tbody.innerHTML = filtered.map(p => {

        const statusBadge = p.is_active

            ? '<span class="badge badge-success"><i class="fa-solid fa-check mr-1"></i> Active</span>'

            : '<span class="badge badge-danger"><i class="fa-solid fa-ban mr-1"></i> Disabled</span>';



        return `

            <tr>

                <td><strong>#${p.id}</strong></td>

                <td>

                    <div style="font-weight: 600; color: var(--text-main);">${escapeHtml(p.full_name)}</div>

                    <small class="badge badge-warning" style="font-size: 10px;"><i class="fa-solid fa-graduation-cap mr-1"></i> Principal</small>

                </td>

                <td><code>${escapeHtml(p.employee_id || '—')}</code></td>

                <td><strong>${escapeHtml(p.username)}</strong></td>

                <td><span class="badge badge-purple" style="font-size: 12px;"><i class="fa-solid fa-building-columns mr-1"></i>${escapeHtml(p.institution || 'Main Campus')}</span></td>

                <td>

                    <div>${escapeHtml(p.email || '—')}</div>

                    <small class="text-muted">${escapeHtml(p.phone || '')}</small>

                </td>

                <td>${statusBadge}</td>

                <td>

                    <div class="d-flex gap-1">

                        <button type="button" class="btn btn-sm btn-outline-secondary" onclick="openEditPrincipalModal(${p.id})" title="Edit Details">
                            <i class="fa-solid fa-pen-to-square"></i> Edit
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-primary" onclick="openReassignPrincipalModal(${p.id}, '${escapeHtml(p.institution || 'Main Campus')}', '${escapeHtml(p.full_name)}')" title="Reassign Institution">

                            <i class="fa-solid fa-arrow-right-arrow-left"></i> Reassign

                        </button>

                        <button type="button" class="btn btn-sm btn-outline-warning" onclick="openResetPrincipalPwModal(${p.id}, '${escapeHtml(p.username)}')" title="Reset Password">

                            <i class="fa-solid fa-key"></i> Reset PW

                        </button>

                        <button type="button" class="btn btn-sm ${p.is_active ? 'btn-outline-danger' : 'btn-outline-success'}" onclick="confirmTogglePrincipalActive(${p.id}, ${p.is_active}, '${escapeHtml(p.full_name)}')" title="${p.is_active ? 'Deactivate Principal Account' : 'Activate Principal Account'}">

                            <i class="fa-solid ${p.is_active ? 'fa-ban' : 'fa-check'}"></i> ${p.is_active ? 'Deactivate' : 'Activate'}

                        </button>

                        <button type="button" class="btn btn-sm btn-outline-danger" onclick="confirmDeletePrincipal(${p.id}, '${escapeHtml(p.full_name)}', '${escapeHtml(p.employee_id || p.username)}')" title="Delete Principal Account">

                            <i class="fa-solid fa-trash"></i>

                        </button>

                    </div>

                </td>

            </tr>

        `;

    }).join('');

}



async function openCreatePrincipalModal() {

    const body = `

        <form id="createPrincipalForm">

            <div class="form-group mb-3">

                <label>Full Name *</label>

                <input type="text" id="newPrinName" class="form-control" placeholder="Dr. K. S. Balasubramanian" required>

            </div>

            <div class="row" style="display: flex; gap: 12px; margin-bottom: 12px;">

                <div style="flex: 1;">

                    <label>Employee ID *</label>

                    <input type="text" id="newPrinEmpId" class="form-control" placeholder="PRIN-MC-01" required>

                </div>

                <div style="flex: 1;">

                    <label>Username *</label>

                    <input type="text" id="newPrinUsername" class="form-control" placeholder="principal_main" required>

                </div>

            </div>

            <div class="form-group mb-3">

                <label>Institution / Campus *</label>

                <input type="text" id="newPrinInstitution" class="form-control" value="Main Campus" placeholder="e.g. Main Campus or Engineering College" required>

                <small class="text-muted">The Principal will have college-wide executive oversight over this institution.</small>

            </div>

            <div class="row" style="display: flex; gap: 12px; margin-bottom: 12px;">

                <div style="flex: 1;">

                    <label>Email Address</label>

                    <input type="email" id="newPrinEmail" class="form-control" placeholder="principal@institution.edu">

                </div>

                <div style="flex: 1;">

                    <label>Phone Number</label>

                    <input type="text" id="newPrinPhone" class="form-control" placeholder="+91 9876543210">

                </div>

            </div>

            <div class="form-group mb-3">

                <label>Password Setup</label>

                <div class="checkbox-group mb-2">

                    <label style="cursor: pointer; display: flex; align-items: center; gap: 6px;">

                        <input type="checkbox" id="newPrinAutoPw" checked onchange="document.getElementById('newPrinCustomPwGroup').style.display = this.checked ? 'none' : 'block'">

                        <span>Auto-generate secure temporary password (Principal must change on 1st login)</span>

                    </label>

                </div>

                <div id="newPrinCustomPwGroup" style="display: none;">

                    <input type="password" id="newPrinCustomPw" class="form-control" placeholder="Enter custom password">

                </div>

            </div>

            <div class="modal-actions mt-4" style="display: flex; justify-content: flex-end; gap: 8px;">

                <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-primary" id="btnSubmitCreatePrin">

                    <i class="fa-solid fa-check mr-1"></i> Provision Principal Account

                </button>

            </div>

        </form>

    `;



    openAdminModal("Provision Principal Account", body);



    document.getElementById('createPrincipalForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const btn = document.getElementById('btnSubmitCreatePrin');

        btn.disabled = true;

        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Provisioning...';



        const autoPw = document.getElementById('newPrinAutoPw').checked;

        const customPw = document.getElementById('newPrinCustomPw').value.trim();



        const payload = {

            full_name: document.getElementById('newPrinName').value.trim(),

            employee_id: document.getElementById('newPrinEmpId').value.trim(),

            username: document.getElementById('newPrinUsername').value.trim(),

            institution: document.getElementById('newPrinInstitution').value.trim() || 'Main Campus',

            email: document.getElementById('newPrinEmail').value.trim() || null,

            phone: document.getElementById('newPrinPhone').value.trim() || null,

            password: autoPw ? null : customPw,

            force_password_change: true

        };



        try {

            const res = await apiFetch('/api/v1/admin/principal-accounts', {

                method: 'POST',

                headers: { 'Content-Type': 'application/json' },

                body: JSON.stringify(payload)

            });



            closeAdminModal();

            showToast(res.message || "Principal account provisioned successfully!", "success");



            if (res.temporary_password) {

                alert(`Principal Account Created Successfully!



Username: ${res.username}

Temporary Password: ${res.temporary_password}

Institution: ${res.institution}



Please securely share these credentials with the Principal.`);

            }



            loadPrincipalManagementTab();

        } catch (err) {

            btn.disabled = false;

            btn.innerHTML = '<i class="fa-solid fa-check mr-1"></i> Provision Principal Account';

            showToast(err.message || "Failed to create Principal account", "danger");

        }

    });

}



function openReassignPrincipalModal(userId, currentInst, name) {

    const body = `

        <form id="reassignInstForm">

            <p>Reassign institutional oversight for <strong>${escapeHtml(name)}</strong>.</p>

            <div class="form-group mb-3">

                <label>Institution / Campus Name *</label>

                <input type="text" id="reassignInstInput" class="form-control" value="${escapeHtml(currentInst)}" required>

            </div>

            <div class="modal-actions mt-4" style="display: flex; justify-content: flex-end; gap: 8px;">

                <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-primary" id="btnSubmitReassignInst">

                    <i class="fa-solid fa-check mr-1"></i> Confirm Reassignment

                </button>

            </div>

        </form>

    `;



    openAdminModal("Reassign Principal Institution", body);



    document.getElementById('reassignInstForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const btn = document.getElementById('btnSubmitReassignInst');

        btn.disabled = true;



        const newInst = document.getElementById('reassignInstInput').value.trim();



        try {

            const res = await apiFetch(`/api/v1/admin/principal-accounts/${userId}/reassign-institution`, {

                method: 'POST',

                headers: { 'Content-Type': 'application/json' },

                body: JSON.stringify({ institution: newInst })

            });



            closeAdminModal();

            showToast(res.message || "Institution reassigned successfully!", "success");

            loadPrincipalManagementTab();

        } catch (err) {

            btn.disabled = false;

            showToast(err.message || "Failed to reassign institution", "danger");

        }

    });

}



async function togglePrincipalActive(userId) {

    if (!confirm("Are you sure you want to change the active status of this Principal account?")) return;

    try {

        const res = await apiFetch(`/api/v1/admin/principal-accounts/${userId}/toggle-active`, { method: 'POST' });

        showToast(res.message || "Principal status updated", "success");

        loadPrincipalManagementTab();

    } catch (e) {

        showToast(e.message || "Failed to update Principal status", "danger");

    }

}



function openResetPrincipalPwModal(userId, username) {

    const body = `

        <form id="resetPrinPwForm">

            <p>Reset password for Principal <strong>${escapeHtml(username)}</strong>.</p>

            <div class="form-group mb-3">

                <label>New Password (leave blank to auto-generate temporary password)</label>

                <input type="password" id="resetPrinNewPw" class="form-control" placeholder="Auto-generate if empty">

            </div>

            <div class="modal-actions mt-4" style="display: flex; justify-content: flex-end; gap: 8px;">

                <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>

                <button type="submit" class="btn btn-warning" id="btnSubmitResetPrinPw">

                    <i class="fa-solid fa-key mr-1"></i> Reset Password

                </button>

            </div>

        </form>

    `;



    openAdminModal("Reset Principal Password", body);



    document.getElementById('resetPrinPwForm').addEventListener('submit', async (e) => {

        e.preventDefault();

        const btn = document.getElementById('btnSubmitResetPrinPw');

        btn.disabled = true;



        const newPw = document.getElementById('resetPrinNewPw').value.trim();



        try {

            const res = await apiFetch(`/api/v1/admin/principal-accounts/${userId}/reset-password`, {

                method: 'POST',

                headers: { 'Content-Type': 'application/json' },

                body: JSON.stringify({ new_password: newPw || null })

            });



            closeAdminModal();

            showToast(res.message || "Password reset successfully!", "success");



            if (res.temporary_password) {

                alert(`Password Reset Successful for ${username}!



New Temporary Password: ${res.temporary_password}



The Principal will be required to change it on their next login.`);

            }

        } catch (err) {

            btn.disabled = false;

            showToast(err.message || "Failed to reset password", "danger");

        }

    });

}





// ============================================================================

// TAB: CLASS-WISE ATTENDANCE TRACKING & FACULTY ACCOUNTABILITY

// ============================================================================



let cachedAccountabilityFilterOptions = null;

let currentAccountabilityPage = 1;

let currentAccountabilityTotalPages = 1;



async function loadAccountabilityTab() {

    initAccountabilityDates();

    await loadAccountabilityFilterOptions();

    await Promise.all([

        loadAccountabilitySummary(),

        loadAccountabilityRegister(currentAccountabilityPage)

    ]);

}



function initAccountabilityDates() {

    const fromEl = document.getElementById('accountabilityDateFrom');

    const toEl = document.getElementById('accountabilityDateTo');

    if (fromEl && !fromEl.value) {

        const todayStr = new Date().toISOString().slice(0, 10);

        fromEl.value = todayStr;

    }

    if (toEl && !toEl.value) {

        const todayStr = new Date().toISOString().slice(0, 10);

        toEl.value = todayStr;

    }

}



function setAccountabilityQuickDate(type) {

    const fromEl = document.getElementById('accountabilityDateFrom');

    const toEl = document.getElementById('accountabilityDateTo');

    const now = new Date();

    const todayStr = now.toISOString().slice(0, 10);



    if (type === 'today') {

        fromEl.value = todayStr;

        toEl.value = todayStr;

    } else if (type === 'yesterday') {

        const y = new Date();

        y.setDate(y.getDate() - 1);

        const yStr = y.toISOString().slice(0, 10);

        fromEl.value = yStr;

        toEl.value = yStr;

    } else if (type === 'week') {

        const w = new Date();

        w.setDate(w.getDate() - 6);

        fromEl.value = w.toISOString().slice(0, 10);

        toEl.value = todayStr;

    }



    loadAccountabilityTab();

}



function switchAccountabilitySubTab(subTab) {

    const regView = document.getElementById('accViewRegister');

    const facView = document.getElementById('accViewFaculty');

    const regBtn = document.getElementById('accSubTabRegister');

    const facBtn = document.getElementById('accSubTabFaculty');



    if (subTab === 'register') {

        regView.classList.remove('hidden');

        facView.classList.add('hidden');

        regBtn.className = 'btn btn-sm btn-primary';

        facBtn.className = 'btn btn-sm btn-outline-secondary';

    } else {

        regView.classList.add('hidden');

        facView.classList.remove('hidden');

        regBtn.className = 'btn btn-sm btn-outline-secondary';

        facBtn.className = 'btn btn-sm btn-primary';

        if (document.getElementById('accFacultySelector')?.value) {

            loadSelectedFacultyActivity();

        }

    }

}



function filterAccountabilityByStatus(statusVal) {

    switchAccountabilitySubTab('register');

    const stEl = document.getElementById('accFilterStatus');

    if (stEl) {

        stEl.value = statusVal;

    }

    loadAccountabilityRegister(1);

}



async function loadAccountabilityFilterOptions() {

    if (cachedAccountabilityFilterOptions) return;

    try {

        const res = await apiFetch('/api/v1/admin/accountability/filter-options');

        cachedAccountabilityFilterOptions = res;



        // Populate Dept dropdown

        const deptEl = document.getElementById('accFilterDept');

        if (deptEl) {

            deptEl.innerHTML = '<option value="">All Departments</option>' +

                (res.departments || []).map(d => `<option value="${escapeHtml(d)}">${escapeHtml(d)}</option>`).join('');

        }



        // Populate Class dropdown

        const clsEl = document.getElementById('accFilterClass');

        if (clsEl) {

            clsEl.innerHTML = '<option value="">All Classes / Sections</option>' +

                (res.classes || []).map(c => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join('');

        }



        // Populate Subject dropdown

        const subEl = document.getElementById('accFilterSubject');

        if (subEl) {

            subEl.innerHTML = '<option value="">All Subjects</option>' +

                (res.subjects || []).map(s => `<option value="${s.id}">${escapeHtml(s.code)} - ${escapeHtml(s.name)}</option>`).join('');

        }



        // Populate Faculty dropdowns

        const schedEl = document.getElementById('accFilterScheduledFaculty');

        const markedEl = document.getElementById('accFilterMarkedFaculty');

        const facSelect = document.getElementById('accFacultySelector');



        const facOptions = (res.faculty || []).map(f =>

            `<option value="${f.id}">${escapeHtml(f.name)} (${escapeHtml(f.employee_id)}) - ${escapeHtml(f.department || 'General')}</option>`

        ).join('');



        if (schedEl) schedEl.innerHTML = '<option value="">Scheduled Faculty (All)</option>' + facOptions;

        if (markedEl) markedEl.innerHTML = '<option value="">Marking Faculty (All)</option>' + facOptions;

        if (facSelect) facSelect.innerHTML = '<option value="">-- Choose a Faculty Member --</option>' + facOptions;

    } catch (err) {

        console.error("Failed to load accountability filter options:", err);

    }

}



async function loadAccountabilitySummary() {

    const fromVal = document.getElementById('accountabilityDateFrom')?.value || '';

    const toVal = document.getElementById('accountabilityDateTo')?.value || '';

    const deptVal = document.getElementById('accFilterDept')?.value || '';



    const params = new URLSearchParams();

    if (fromVal) params.append('date_from', fromVal);

    if (toVal) params.append('date_to', toVal);

    if (deptVal) params.append('department', deptVal);



    try {

        const res = await apiFetch(`/api/v1/admin/accountability/overview?${params.toString()}`);

        const s = res.summary || {};



        document.getElementById('accMetricExpected').innerText = s.total_classes_expected || 0;

        document.getElementById('accMetricMarked').innerText = s.classes_marked || 0;

        document.getElementById('accMetricPending').innerText = s.classes_pending || 0;

        document.getElementById('accMetricPartial').innerText = s.classes_partially_marked || 0;

        document.getElementById('accMetricSessions').innerText = s.total_sessions_recorded || 0;

        document.getElementById('accMetricPresent').innerText = s.total_present || 0;

        document.getElementById('accMetricAbsent').innerText = s.total_absent || 0;

        document.getElementById('accMetricODHint').innerText = `OD: ${s.total_od || 0}`;

        document.getElementById('accMetricFacultyMarked').innerText = s.faculty_marked_count || 0;

        document.getElementById('accMetricFacultyPending').innerText = s.faculty_pending_count || 0;

    } catch (err) {

        console.error("Failed to load accountability summary:", err);

    }

}



async function loadAccountabilityRegister(page = 1) {

    currentAccountabilityPage = page;

    const tbody = document.getElementById('accountabilityTableBody');

    if (!tbody) return;



    tbody.innerHTML = '<tr><td colspan="11" class="text-center text-muted py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading attendance register...</td></tr>';



    const params = new URLSearchParams();

    const dFrom = document.getElementById('accountabilityDateFrom')?.value;

    const dTo = document.getElementById('accountabilityDateTo')?.value;

    const dept = document.getElementById('accFilterDept')?.value;

    const cls = document.getElementById('accFilterClass')?.value;

    const sub = document.getElementById('accFilterSubject')?.value;

    const sFac = document.getElementById('accFilterScheduledFaculty')?.value;

    const mFac = document.getElementById('accFilterMarkedFaculty')?.value;

    const st = document.getElementById('accFilterStatus')?.value;

    const srch = document.getElementById('accFilterSearch')?.value?.trim();



    if (dFrom) params.append('date_from', dFrom);

    if (dTo) params.append('date_to', dTo);

    if (dept) params.append('department', dept);

    if (cls) params.append('class_id', cls);

    if (sub) params.append('subject_id', sub);

    if (sFac) params.append('scheduled_faculty_id', sFac);

    if (mFac) params.append('marked_faculty_id', mFac);

    if (st && st !== 'ALL') params.append('completion_status', st);

    if (srch) params.append('search', srch);

    params.append('page', page);

    params.append('page_size', 20);



    try {

        const res = await apiFetch(`/api/v1/admin/accountability/register?${params.toString()}`);

        const items = res.items || [];

        currentAccountabilityTotalPages = res.total_pages || 1;



        // Update pagination

        document.getElementById('accPaginationInfo').innerText = `Showing ${items.length} of ${res.total_records || 0} records`;

        document.getElementById('accCurrentPageBadge').innerText = `Page ${page} of ${currentAccountabilityTotalPages}`;

        document.getElementById('accPrevPageBtn').disabled = (page <= 1);

        document.getElementById('accNextPageBtn').disabled = (page >= currentAccountabilityTotalPages);



        if (items.length === 0) {

            tbody.innerHTML = '<tr><td colspan="11" class="text-center text-muted py-4"><i class="fa-solid fa-inbox mr-2"></i> No matching attendance records found. Try adjusting filters.</td></tr>';

            return;

        }



        tbody.innerHTML = items.map(item => {

            // Status badge

            let statusBadge = '<span class="badge badge-warning">Pending</span>';

            if (item.completion_status === 'COMPLETED') {

                statusBadge = '<span class="badge badge-success">Completed</span>';

            } else if (item.completion_status === 'PARTIAL') {

                statusBadge = '<span class="badge badge-purple" style="background: #a855f7; color: white;">Partial</span>';

            }



            // Substitute column content
            let subHtml = '<span class="text-muted text-xs">--</span>';
            if (item.is_substitute && item.substitute_faculty_name) {
                const subStatus = item.substitution_status || 'CONFIRMED';
                const badgeColor = subStatus === 'CONFIRMED' ? 'badge-warning' : (subStatus === 'PENDING' ? 'badge-info' : 'badge-secondary');
                subHtml = `
                    <div class="font-semibold" style="color: #f59e0b;">
                        <i class="fa-solid fa-shuffle mr-1"></i>${escapeHtml(item.substitute_faculty_name)}
                    </div>
                    <div class="text-muted text-xs">
                        ID: ${escapeHtml(item.substitute_faculty_employee_id || 'N/A')}
                        <span class="badge ${badgeColor} text-xs ml-1" title="${escapeHtml(item.substitution_reason || 'Substitute Assigned')}">${escapeHtml(subStatus)}</span>
                    </div>
                `;
            }

            // Actual Marking faculty column
            let markedFacHtml = '';
            if (item.marked_faculty_name && item.marked_faculty_name !== 'Not Marked (Pending)') {
                markedFacHtml = `
                    <strong>${escapeHtml(item.marked_faculty_name)}</strong>
                    <div class="text-muted text-xs">ID: ${escapeHtml(item.marked_faculty_employee_id || 'N/A')}</div>
                `;
            } else {
                markedFacHtml = `<span class="text-muted italic text-xs">Not Marked (Pending)</span>`;
            }

            // Timestamps
            const subTime = item.first_submitted_at ? new Date(item.first_submitted_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '<span class="text-muted">--</span>';
            const lastMod = item.last_modified_by_name ? `<span title="${escapeHtml(item.last_modified_at || '')}">${escapeHtml(item.last_modified_by_name)}</span>` : '<span class="text-muted">--</span>';

            return `
                <tr>
                    <td>
                        <strong>${escapeHtml(item.date)}</strong>
                        <div class="text-muted text-xs">${escapeHtml(item.period_name)} (${escapeHtml(item.period_time)})</div>
                    </td>
                    <td>
                        <span class="font-semibold text-primary">${escapeHtml(item.class_name)}</span>
                        <div class="text-muted text-xs">${escapeHtml(item.department || '')}</div>
                    </td>
                    <td>
                        <strong>${escapeHtml(item.subject_code)}</strong>
                        <div class="text-muted text-xs">${escapeHtml(item.subject_name)}</div>
                    </td>
                    <td>
                        <div>${escapeHtml(item.scheduled_faculty_name)}</div>
                        <div class="text-muted text-xs">ID: ${escapeHtml(item.scheduled_faculty_employee_id || 'N/A')}</div>
                    </td>
                    <td>${subHtml}</td>
                    <td>${markedFacHtml}</td>

                    <td>${statusBadge}</td>

                    <td>

                        <span class="text-success font-bold">${item.present_count}P</span> / 

                        <span class="text-danger font-bold">${item.absent_count}A</span>

                        ${item.od_count ? ` / <span class="text-info font-bold">${item.od_count}OD</span>` : ''}

                        <div class="text-muted text-xs">${item.total_recorded_students} / ${item.total_expected_students} Recorded</div>

                    </td>

                    <td>${subTime}</td>

                    <td>${lastMod}</td>

                    <td class="text-right">

                        <button type="button" class="btn btn-sm btn-outline-info" onclick="openAccountabilityDetail('${item.id}')" title="Inspect Full Record & Audit Trail">

                            <i class="fa-solid fa-eye"></i> Detail

                        </button>

                    </td>

                </tr>

            `;

        }).join('');

    } catch (err) {

        tbody.innerHTML = `<tr><td colspan="11" class="text-center text-danger py-4"><i class="fa-solid fa-circle-exclamation mr-2"></i> Error loading register: ${escapeHtml(err.message || 'Unknown error')}</td></tr>`;

    }

}



function changeAccountabilityPage(delta) {

    const target = currentAccountabilityPage + delta;

    if (target >= 1 && target <= currentAccountabilityTotalPages) {

        loadAccountabilityRegister(target);

    }

}



function resetAccountabilityFilters() {

    document.getElementById('accFilterSearch').value = '';

    document.getElementById('accFilterDept').value = '';

    document.getElementById('accFilterClass').value = '';

    document.getElementById('accFilterSubject').value = '';

    document.getElementById('accFilterScheduledFaculty').value = '';

    document.getElementById('accFilterMarkedFaculty').value = '';

    document.getElementById('accFilterStatus').value = 'ALL';

    loadAccountabilityRegister(1);

}



// Detail Modal Handler

async function openAccountabilityDetail(slotId) {

    const modal = document.getElementById('accountabilityDetailModal');

    if (!modal) return;

    modal.classList.remove('hidden');



    // Reset fields

    document.getElementById('accDetailTitle').innerText = 'Loading Attendance Session...';

    document.getElementById('accDetailSubtitle').innerText = 'Retrieving roster and audit trail...';

    document.getElementById('accModalRosterTbody').innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading roster...</td></tr>';

    document.getElementById('accModalMissingTbody').innerHTML = '';

    document.getElementById('accModalAuditTbody').innerHTML = '';

    document.getElementById('accModalNotifTbody').innerHTML = '';

    switchAccModalTab('roster');



    try {

        const data = await apiFetch(`/api/v1/admin/accountability/sessions/${encodeURIComponent(slotId)}/detail`);

        

        // Header

        const cls = data.class_section?.name || 'Class';

        const sub = `${data.subject?.code || ''} - ${data.subject?.name || ''}`;

        const dt = data.date || '';

        const per = `${data.period?.name || ''} (${data.period?.time || ''})`;



        document.getElementById('accDetailTitle').innerText = `${cls} • ${sub}`;

        document.getElementById('accDetailSubtitle').innerText = `${dt} | ${per}`;

        document.getElementById('accModalSlotIdDisplay').innerText = `Slot Identifier: ${slotId}`;



        // Attribution Box
        document.getElementById('accDetailSchedFaculty').innerText = data.scheduled_faculty?.name || 'Unassigned';
        document.getElementById('accDetailSchedFacultyMeta').innerText = `Employee ID: ${data.scheduled_faculty?.employee_id || 'N/A'} • Dept: ${data.scheduled_faculty?.department || 'N/A'}`;

        const subCard = document.getElementById('accDetailSubCard');
        const subFacEl = document.getElementById('accDetailSubFaculty');
        const subMetaEl = document.getElementById('accDetailSubFacultyMeta');
        if (data.substitution?.is_substitute && data.substitution?.substitute_faculty_name) {
            if (subFacEl) subFacEl.innerText = data.substitution.substitute_faculty_name;
            const subReason = data.substitution.reason ? ` (${data.substitution.reason})` : '';
            if (subMetaEl) subMetaEl.innerText = `ID: ${data.substitution.substitute_faculty_employee_id || 'N/A'} • Status: ${data.substitution.status || 'CONFIRMED'}${subReason}`;
            if (subCard) subCard.style.borderColor = '#f59e0b';
        } else {
            if (subFacEl) subFacEl.innerText = 'None Assigned';
            if (subMetaEl) subMetaEl.innerText = 'Status: Regular / No Substitute';
            if (subCard) subCard.style.borderColor = '#374151';
        }

        document.getElementById('accDetailMarkedFaculty').innerText = data.marked_faculty?.name || 'Not Marked / Pending';
        document.getElementById('accDetailMarkedFacultyMeta').innerText = `Employee ID: ${data.marked_faculty?.employee_id || 'N/A'} • Dept: ${data.marked_faculty?.department || 'N/A'}`;

        // Substitute callout

        const subBox = document.getElementById('accDetailSubstituteNotice');

        if (data.substitution?.is_substitute) {

            subBox.classList.remove('hidden');

            document.getElementById('accDetailSubstituteText').innerText = `SUBSTITUTE ATTRIBUTION: Marked by ${data.substitution.substitute_faculty_name || 'Substitute'} (${data.substitution.reason || 'Substitute Assigned'}).`;

        } else {

            subBox.classList.add('hidden');

        }



        // Timestamps

        const subAt = data.timestamps?.first_submitted_at ? new Date(data.timestamps.first_submitted_at).toLocaleString() : 'Not submitted';

        const modBy = data.timestamps?.last_modified_by ? `${data.timestamps.last_modified_by} (${new Date(data.timestamps.last_modified_at).toLocaleString()})` : 'None';

        document.getElementById('accDetailFirstSubmitted').innerText = `First Submitted: ${subAt}`;

        document.getElementById('accDetailLastModified').innerText = `Last Modified: ${modBy}`;



        // Counters

        const sum = data.summary || {};

        document.getElementById('accDetailCntExpected').innerText = sum.total_expected || 0;

        document.getElementById('accDetailCntRecorded').innerText = sum.total_recorded || 0;

        document.getElementById('accDetailCntPresent').innerText = sum.present_count || 0;

        document.getElementById('accDetailCntAbsent').innerText = sum.absent_count || 0;

        document.getElementById('accDetailCntOD').innerText = sum.od_count || 0;

        document.getElementById('accDetailCntUnmarked').innerText = sum.unmarked_count || 0;



        const stBadge = document.getElementById('accDetailStatusBadge');

        if (sum.completion_status === 'COMPLETED') {

            stBadge.className = 'badge badge-success';

            stBadge.innerText = 'COMPLETED';

        } else if (sum.completion_status === 'PARTIAL') {

            stBadge.className = 'badge badge-purple';

            stBadge.innerText = 'PARTIALLY MARKED';

        } else {

            stBadge.className = 'badge badge-warning';

            stBadge.innerText = 'PENDING';

        }



        // Roster

        const roster = data.roster || [];

        document.getElementById('accModalRosterCount').innerText = roster.length;

        if (roster.length === 0) {

            document.getElementById('accModalRosterTbody').innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4">No enrolled students found.</td></tr>';

        } else {

            document.getElementById('accModalRosterTbody').innerHTML = roster.map(r => {

                let badge = '<span class="badge badge-secondary">UNMARKED</span>';

                if (r.status === 'PRESENT') badge = '<span class="badge badge-success">PRESENT</span>';

                else if (r.status === 'ABSENT') badge = '<span class="badge badge-danger">ABSENT</span>';

                else if (r.status === 'OD') badge = `<span class="badge badge-info" title="${escapeHtml(r.od_reason || 'On Duty')}">OD</span>`;



                const conf = r.confidence ? `${r.confidence.toFixed(1)}%` : '--';

                const timeStr = r.marked_at ? new Date(r.marked_at).toLocaleTimeString() : '--';

                return `

                    <tr>

                        <td><strong>${escapeHtml(r.roll_number)}</strong></td>

                        <td>${escapeHtml(r.full_name)}</td>

                        <td>${badge}</td>

                        <td>${conf}</td>

                        <td><span class="text-xs text-muted">${escapeHtml(r.recognized_via || '--')}</span></td>

                        <td>${escapeHtml(r.marked_by || '--')}</td>

                        <td>${escapeHtml(r.last_modified_by || '--')}</td>

                        <td><span class="text-xs text-muted">${timeStr}</span></td>

                    </tr>

                `;

            }).join('');

        }



        // Missing Students

        const missing = data.missing_students || [];

        document.getElementById('accModalMissingCount').innerText = missing.length;

        if (missing.length === 0) {

            document.getElementById('accModalMissingTbody').innerHTML = '<tr><td colspan="4" class="text-center text-success py-4"><i class="fa-solid fa-check mr-2"></i> All enrolled students have an attendance record.</td></tr>';

        } else {

            document.getElementById('accModalMissingTbody').innerHTML = missing.map(m => `

                <tr>

                    <td><strong>${escapeHtml(m.roll_number)}</strong></td>

                    <td>${escapeHtml(m.full_name)}</td>

                    <td>${escapeHtml(m.email || 'N/A')}</td>

                    <td><span class="badge badge-warning">${escapeHtml(m.reason || 'Unmarked')}</span></td>

                </tr>

            `).join('');

        }



        // Audit Trail

        const audits = data.audit_history || [];

        document.getElementById('accModalAuditCount').innerText = audits.length;

        if (audits.length === 0) {

            document.getElementById('accModalAuditTbody').innerHTML = '<tr><td colspan="7" class="text-center text-muted py-4">No audit changes recorded for this session.</td></tr>';

        } else {

            document.getElementById('accModalAuditTbody').innerHTML = audits.map(a => `

                <tr>

                    <td><span class="text-xs text-muted">${a.timestamp ? new Date(a.timestamp).toLocaleString() : '--'}</span></td>

                    <td><span class="badge badge-secondary">${escapeHtml(a.action)}</span></td>

                    <td>${escapeHtml(a.student_name)} (${escapeHtml(a.student_roll)})</td>

                    <td><strong>${escapeHtml(a.old_status)}</strong> &rarr; <span class="text-success font-bold">${escapeHtml(a.new_status)}</span></td>

                    <td>${escapeHtml(a.changed_by)}</td>

                    <td><span class="badge badge-info">${escapeHtml(a.changed_by_role)}</span></td>

                    <td><span class="text-xs text-muted">${escapeHtml(a.reason)}</span></td>

                </tr>

            `).join('');

        }



        // Notification Log

        const notifs = data.notification_history || [];

        document.getElementById('accModalNotifCount').innerText = notifs.length;

        if (notifs.length === 0) {

            document.getElementById('accModalNotifTbody').innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">No notifications dispatched for this session.</td></tr>';

        } else {

            document.getElementById('accModalNotifTbody').innerHTML = notifs.map(n => `

                <tr>

                    <td><span class="text-xs text-muted">${n.created_at ? new Date(n.created_at).toLocaleTimeString() : '--'}</span></td>

                    <td><strong>${escapeHtml(n.title)}</strong></td>

                    <td><span class="badge badge-secondary">${escapeHtml(n.channel)}</span></td>

                    <td><span class="badge badge-${n.status === 'PROVIDER_ACCEPTED' ? 'success' : 'warning'}">${escapeHtml(n.status)}</span></td>

                    <td><span class="text-xs text-muted">${escapeHtml(n.body)}</span></td>

                </tr>

            `).join('');

        }



    } catch (err) {

        document.getElementById('accDetailTitle').innerText = 'Error Loading Session';

        document.getElementById('accDetailSubtitle').innerText = err.message || 'Failed to fetch details';

    }

}



function closeAccountabilityDetailModal() {

    const modal = document.getElementById('accountabilityDetailModal');

    if (modal) modal.classList.add('hidden');

}



function switchAccModalTab(tabKey) {

    const tabs = ['roster', 'missing', 'audit', 'notif'];

    tabs.forEach(t => {

        const pane = document.getElementById(`accModalTab${t.charAt(0).toUpperCase() + t.slice(1)}`);

        const btn = document.getElementById(`accModalTab${t.charAt(0).toUpperCase() + t.slice(1)}Btn`);

        if (pane) pane.classList.add('hidden');

        if (btn) {

            btn.className = 'btn btn-sm btn-link text-muted';

            btn.style.borderBottom = 'none';

        }

    });



    const activePane = document.getElementById(`accModalTab${tabKey.charAt(0).toUpperCase() + tabKey.slice(1)}`);

    const activeBtn = document.getElementById(`accModalTab${tabKey.charAt(0).toUpperCase() + tabKey.slice(1)}Btn`);

    if (activePane) activePane.classList.remove('hidden');

    if (activeBtn) {

        activeBtn.className = 'btn btn-sm btn-link text-primary active';

        activeBtn.style.borderBottom = '2px solid #3b82f6';

    }

}



// Faculty Activity Handler

async function loadSelectedFacultyActivity() {

    const facId = document.getElementById('accFacultySelector')?.value;

    const container = document.getElementById('accFacultySummaryContainer');

    const tablesContainer = document.getElementById('accFacultyActivityTables');



    if (!facId) {

        container.innerHTML = '<p class="text-muted text-center py-4"><i class="fa-solid fa-arrow-up mr-1"></i> Select a faculty member above to view their attendance submission track record.</p>';

        tablesContainer.classList.add('hidden');

        return;

    }



    container.innerHTML = '<div class="text-center py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading faculty attendance activity...</div>';



    const dFrom = document.getElementById('accountabilityDateFrom')?.value || '';

    const dTo = document.getElementById('accountabilityDateTo')?.value || '';

    const params = new URLSearchParams();

    if (dFrom) params.append('date_from', dFrom);

    if (dTo) params.append('date_to', dTo);



    try {

        const res = await apiFetch(`/api/v1/admin/accountability/faculty/${facId}/activity?${params.toString()}`);

        const fac = res.faculty || {};

        const met = res.metrics || {};

        const marked = res.marked_sessions || [];

        const pending = res.pending_sessions || [];



        container.innerHTML = `

            <div class="bg-darker p-3 rounded" style="border: 1px solid #334155;">

                <div class="flex items-center justify-between flex-wrap gap-3">

                    <div class="flex items-center gap-3">

                        <div class="card-icon" style="background: rgba(59, 130, 246, 0.2); color: #3b82f6; width: 48px; height: 48px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 1.3rem;">

                            <i class="fa-solid fa-chalkboard-user"></i>

                        </div>

                        <div>

                            <h4 style="color: #f8fafc; font-size: 1.1rem; font-weight: 700; margin: 0;">${escapeHtml(fac.name)}</h4>

                            <div class="text-muted text-xs mt-1">

                                <span>Employee ID: <strong>${escapeHtml(fac.employee_id || 'N/A')}</strong></span> • 

                                <span>Dept: <strong>${escapeHtml(fac.department || 'N/A')}</strong></span> • 

                                <span>Email: ${escapeHtml(fac.email || 'N/A')}</span>

                            </div>

                        </div>

                    </div>

                    <div class="flex items-center gap-2 flex-wrap">

                        <div class="bg-dark px-3 py-2 rounded text-center" style="border: 1px solid #1e293b;">

                            <span class="text-xs text-muted block">Completed Sessions</span>

                            <span class="stat-num text-success text-lg">${met.sessions_completed || 0}</span>

                        </div>

                        <div class="bg-dark px-3 py-2 rounded text-center" style="border: 1px solid #1e293b;">

                            <span class="text-xs text-muted block">Pending Sessions</span>

                            <span class="stat-num text-warning text-lg">${met.sessions_pending || 0}</span>

                        </div>

                        <div class="bg-dark px-3 py-2 rounded text-center" style="border: 1px solid #1e293b;">

                            <span class="text-xs text-muted block">Edits / Corrections</span>

                            <span class="stat-num text-primary text-lg">${met.modifications_count || 0}</span>

                        </div>

                    </div>

                </div>

            </div>

        `;



        tablesContainer.classList.remove('hidden');



        // Marked Table

        const markedTbody = document.getElementById('accFacultyMarkedTableBody');

        if (marked.length === 0) {

            markedTbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-3">No completed sessions in this date range.</td></tr>';

        } else {

            markedTbody.innerHTML = marked.map(m => `

                <tr>

                    <td>

                        <strong>${escapeHtml(m.date)}</strong>

                        <div class="text-muted text-xs">${escapeHtml(m.period_name)}</div>

                    </td>

                    <td>

                        <strong>${escapeHtml(m.class_name)}</strong>

                        <div class="text-muted text-xs">${escapeHtml(m.subject_code)}</div>

                    </td>

                    <td>

                        <span class="text-success">${m.present_count}P</span> / <span class="text-danger">${m.absent_count}A</span>

                        ${m.od_count ? ` / <span class="text-info">${m.od_count}OD</span>` : ''}

                    </td>

                    <td><span class="text-xs text-muted">${m.first_submitted_at ? new Date(m.first_submitted_at).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}) : '--'}</span></td>

                    <td>

                        <button type="button" class="btn btn-xs btn-outline-info" onclick="openAccountabilityDetail('${m.id}')">

                            <i class="fa-solid fa-eye"></i> Detail

                        </button>

                    </td>

                </tr>

            `).join('');

        }



        // Pending Table

        const pendingTbody = document.getElementById('accFacultyPendingTableBody');

        if (pending.length === 0) {

            pendingTbody.innerHTML = '<tr><td colspan="4" class="text-center text-success py-3"><i class="fa-solid fa-circle-check mr-1"></i> All scheduled classes have been marked!</td></tr>';

        } else {

            pendingTbody.innerHTML = pending.map(p => `

                <tr>

                    <td>

                        <strong>${escapeHtml(p.date)}</strong>

                        <div class="text-muted text-xs">${escapeHtml(p.period_name)} (${escapeHtml(p.period_time)})</div>

                    </td>

                    <td>

                        <strong>${escapeHtml(p.class_name)}</strong>

                        <div class="text-muted text-xs">${escapeHtml(p.subject_code)}</div>

                    </td>

                    <td><span class="badge badge-warning">NOT MARKED</span></td>

                    <td>

                        <button type="button" class="btn btn-xs btn-outline-warning" onclick="openAccountabilityDetail('${p.id}')">

                            <i class="fa-solid fa-eye"></i> View Slot

                        </button>

                    </td>

                </tr>

            `).join('');

        }



    } catch (err) {

        container.innerHTML = `<div class="text-danger text-center py-4">Error loading faculty activity: ${escapeHtml(err.message || 'Unknown error')}</div>`;

        tablesContainer.classList.add('hidden');

    }

}



function exportAccountability(format) {

    exportAdminPage('faculty-accountability', format);

}





function showAccountProvisioningSummaryModal(role, res, payload) {

    const fullName = res.full_name || payload.full_name || res.username || 'User';

    const identifier = res.roll_number || res.employee_id || res.username || 'N/A';

    const loginId = res.login_identifier || identifier;

    const deptClass = res.class_name || res.department || payload.department || 'General';

    const tempPw = res.temporary_password;



    const pwSection = tempPw ? `

        <div class="credential-reveal-box mt-3">

            <span class="credential-reveal-label">Generated Temporary Password:</span>

            <div class="credential-reveal-value" id="revealedModalPw">${escapeHtml(tempPw)}</div>

            <button type="button" class="btn btn-sm btn-outline-warning" onclick="copyTemporaryPassword('${escapeHtml(tempPw)}')">

                <i class="fa-solid fa-copy"></i> Copy Password

            </button>

            <p class="small text-muted mb-0 mt-2"><i class="fa-solid fa-shield-halved text-warning"></i> Stored as secure one-way bcrypt hash. Password change required upon first login.</p>

        </div>

    ` : '';



    const body = `

        <div class="provisioning-summary-card">

            <div class="alert alert-success d-flex align-items-center mb-3">

                <i class="fa-solid fa-circle-check text-success mr-2" style="font-size: 24px;"></i>

                <div>

                    <strong>Account Successfully Provisioned</strong>

                    <div class="small">The ${escapeHtml(role.toLowerCase())} profile and linked authentication account are active.</div>

                </div>

            </div>



            <div class="account-details-grid" style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px; background: rgba(255,255,255,0.04); padding: 14px; border-radius: 8px;">

                <div>

                    <span class="text-muted small">Full Name:</span>

                    <div style="font-weight: 600;">${escapeHtml(fullName)}</div>

                </div>

                <div>

                    <span class="text-muted small">Assigned Role:</span>

                    <div><span class="badge badge-info">${escapeHtml(role.toUpperCase())}</span></div>

                </div>

                <div>

                    <span class="text-muted small">Official Identifier:</span>

                    <div><code>${escapeHtml(identifier)}</code></div>

                </div>

                <div>

                    <span class="text-muted small">Login Identifier:</span>

                    <div><strong>${escapeHtml(loginId)}</strong></div>

                </div>

                <div style="grid-column: span 2;">

                    <span class="text-muted small">Institution / Department / Class:</span>

                    <div>${escapeHtml(deptClass)}</div>

                </div>

                <div style="grid-column: span 2;">

                    <span class="text-muted small">Credential Setup Status:</span>

                    <div>

                        <span class="badge badge-warning"><i class="fa-solid fa-key mr-1"></i> Temporary Password Active (Must Change on First Login)</span>

                    </div>

                </div>

            </div>



            ${pwSection}



            <div class="modal-actions mt-4 d-flex justify-between gap-2">

                <button type="button" class="btn btn-outline-secondary" onclick="copyTemporaryPassword('Login ID: ${escapeHtml(loginId)} | Password: ${escapeHtml(tempPw || '')}')">

                    <i class="fa-solid fa-copy"></i> Copy All Credentials

                </button>

                <button type="button" class="btn btn-primary" onclick="closeAdminModal()">

                    <i class="fa-solid fa-check"></i> Done

                </button>

            </div>

        </div>

    `;



    openAdminModal(`New ${role} Account Provisioned`, body);

}





// =============================================================================
// Institutional Class Advisors Module (Super Admin)
// =============================================================================

let cachedAdvisorsData = null;

async function loadAdvisorsTab() {
    try {
        const tbody = document.querySelector('#advisorsTable tbody');
        if (tbody) {
            tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading class advisor assignments...</td></tr>';
        }

        const data = await apiFetch('/api/v1/admin/class-advisors');
        cachedAdvisorsData = data || {};
        cachedAdvisorClassesList = data?.classes || [];

        // Metric overview counters
        const statTotal = document.getElementById('advisorsStatTotalClasses');
        const statAssigned = document.getElementById('advisorsStatAssigned');
        const statUnassigned = document.getElementById('advisorsStatUnassigned');
        const statFaculty = document.getElementById('advisorsStatEligibleFaculty');

        if (statTotal) statTotal.innerText = data.total_classes ?? 0;
        if (statAssigned) statAssigned.innerText = data.assigned_count ?? 0;
        if (statUnassigned) statUnassigned.innerText = data.unassigned_count ?? 0;
        if (statFaculty) statFaculty.innerText = data.eligible_faculty_count ?? 0;

        // Year filter options
        const yearFilter = document.getElementById('advisorsYearFilter');
        if (yearFilter && Array.isArray(data.academic_years)) {
            const currentYear = yearFilter.value;
            yearFilter.innerHTML = '<option value="">All Academic Years</option>' +
                data.academic_years.map(y => `<option value="${escapeHtml(y)}" ${y === currentYear ? 'selected' : ''}>${escapeHtml(y)}</option>`).join('');
        }

        // Grade filter options
        const gradeFilter = document.getElementById('advisorsGradeFilter');
        if (gradeFilter && Array.isArray(data.grade_levels)) {
            const currentGrade = gradeFilter.value;
            gradeFilter.innerHTML = '<option value="">All Grades/Years</option>' +
                data.grade_levels.map(g => `<option value="${escapeHtml(g)}" ${g === currentGrade ? 'selected' : ''}>${escapeHtml(g)}</option>`).join('');
        }

        filterAdvisorsTable();
    } catch (err) {
        console.error('Failed to load class advisors:', err);
        const tbody = document.querySelector('#advisorsTable tbody');
        if (tbody) {
            tbody.innerHTML = `<tr><td colspan="6" class="text-center text-danger py-4"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Failed to load class advisors: ${escapeHtml(err.message || 'Network error')} <button class="btn btn-sm btn-outline-secondary ml-2" onclick="loadAdvisorsTab()"><i class="fa-solid fa-rotate-right"></i> Retry</button></td></tr>`;
        }
    }
}
window.loadAdvisorsTab = loadAdvisorsTab;

function filterAdvisorsTable() {
    const tbody = document.querySelector('#advisorsTable tbody');
    if (!tbody || !cachedAdvisorsData || !Array.isArray(cachedAdvisorsData.classes)) return;

    const search = (document.getElementById('advisorsSearchInput')?.value || '').toLowerCase().trim();
    const yearVal = document.getElementById('advisorsYearFilter')?.value || '';
    const gradeVal = document.getElementById('advisorsGradeFilter')?.value || '';
    const statusVal = document.getElementById('advisorsStatusFilter')?.value || '';

    const filtered = cachedAdvisorsData.classes.filter(c => {
        const text = `${c.name || ''} ${c.class_advisor_name || ''} ${c.class_advisor_employee_id || ''} ${c.class_advisor_department || ''}`.toLowerCase();
        const matchSearch = !search || text.includes(search);
        const matchYear = !yearVal || c.academic_year === yearVal;
        const matchGrade = !gradeVal || c.grade_level === gradeVal;
        const matchStatus = !statusVal || (statusVal === 'assigned' ? c.class_advisor_id !== null : c.class_advisor_id === null);
        return matchSearch && matchYear && matchGrade && matchStatus;
    });

    const countBadge = document.getElementById('advisorsFilterCount');
    if (countBadge) {
        countBadge.innerText = `Showing ${filtered.length} of ${cachedAdvisorsData.classes.length} classes`;
    }

    if (filtered.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-4"><i class="fa-solid fa-filter-circle-xmark mr-2"></i> No class sections match the specified filters.</td></tr>';
        return;
    }

    tbody.innerHTML = filtered.map(c => {
        const escapedName = escapeHtml(c.name);
        const isAssigned = c.class_advisor_id !== null;
        let advisorDisplay = '';
        if (isAssigned) {
            const empBadge = c.class_advisor_employee_id ? `<code class="ml-1">${escapeHtml(c.class_advisor_employee_id)}</code>` : '';
            const deptText = c.class_advisor_department ? `<small class="text-muted d-block">${escapeHtml(c.class_advisor_department)}</small>` : '';
            advisorDisplay = `
                <div style="font-weight: 600; color: #f8fafc;">
                    <i class="fa-solid fa-user-tie mr-1 text-primary"></i> ${escapeHtml(c.class_advisor_name || 'Assigned')}
                    ${empBadge}
                </div>
                ${deptText}
            `;
        } else {
            advisorDisplay = `<span class="badge badge-warning"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Not Assigned</span>`;
        }

        const currentAdvName = c.class_advisor_name ? escapeHtml(c.class_advisor_name) : '';
        const currentAdvEmpId = c.class_advisor_employee_id ? escapeHtml(c.class_advisor_employee_id) : '';

        return `
            <tr>
                <td><strong>${escapedName}</strong></td>
                <td><span class="badge badge-secondary">${escapeHtml(c.grade_level || '—')}</span></td>
                <td><code>${escapeHtml(c.academic_year || '—')}</code></td>
                <td><span class="badge badge-info">${c.student_count ?? 0} Students</span></td>
                <td>${advisorDisplay}</td>
                <td style="text-align: right;">
                    <div class="d-inline-flex gap-1">
                        <button type="button" class="btn btn-sm btn-outline-primary" onclick="openAssignAdvisorModal(${c.id}, '${escapedName}', ${c.class_advisor_id || 'null'}, '${currentAdvName}', '${currentAdvEmpId}')" title="${isAssigned ? 'Change Class Advisor' : 'Assign Class Advisor'}">
                            <i class="fa-solid ${isAssigned ? 'fa-pen-to-square' : 'fa-plus'} mr-1"></i> ${isAssigned ? 'Change' : 'Assign'}
                        </button>
                        ${isAssigned ? `
                            <button type="button" class="btn btn-sm btn-outline-danger" onclick="removeAdvisor(${c.id}, '${escapedName}')" title="Remove Class Advisor">
                                <i class="fa-solid fa-user-xmark"></i>
                            </button>
                        ` : ''}
                    </div>
                </td>
            </tr>
        `;
    }).join('');
}
window.filterAdvisorsTable = filterAdvisorsTable;

// =============================================================================
// APK Update Management & Mobile Distribution Module (Super Admin)
// =============================================================================

let stagedApkInfo = null;

async function loadAppUpdatesTab() {
    try {
        const tbody = document.getElementById('appReleasesTableBody');
        if (tbody) {
            tbody.innerHTML = '<tr><td colspan="10" class="text-center text-muted py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading release history...</td></tr>';
        }

        const data = await apiFetch('/api/v1/admin/app-updates');
        const active = data?.active_release || null;
        const releases = data?.releases || [];
        const deviceStats = data?.device_stats || {};

        // Update KPIs
        const statActive = document.getElementById('appUpdatesStatActiveVersion');
        const statActiveSub = document.getElementById('appUpdatesStatActiveSub');
        const statDevices = document.getElementById('appUpdatesStatDevices');
        const statDownloads = document.getElementById('appUpdatesStatDownloads');
        const statBroadcast = document.getElementById('appUpdatesStatBroadcast');
        const statBroadcastSub = document.getElementById('appUpdatesStatBroadcastSub');

        if (statActive) {
            statActive.innerText = active ? `v${active.version_name} (+${active.version_code})` : 'None';
        }
        if (statActiveSub) {
            statActiveSub.innerText = active ? (active.is_mandatory ? 'Mandatory Production Update' : 'Production Release (Optional)') : 'No active production release';
        }
        if (statDevices) {
            statDevices.innerText = deviceStats.total_registered_devices ?? deviceStats.registered_android_devices ?? 0;
        }

        initAppUpdatesDropZone();

        const totalDownloads = releases.reduce((acc, r) => acc + (r.download_count || 0), 0);
        if (statDownloads) {
            statDownloads.innerText = totalDownloads;
        }

        if (statBroadcast) {
            if (active && active.notification_devices_targeted) {
                const pct = Math.round((active.notification_devices_received / active.notification_devices_targeted) * 100);
                statBroadcast.innerText = `${active.notification_devices_received}/${active.notification_devices_targeted} (${pct}%)`;
            } else {
                statBroadcast.innerText = active ? 'Ready' : '—';
            }
        }
        if (statBroadcastSub) {
            statBroadcastSub.innerText = active && active.notification_devices_opened ? `${active.notification_devices_opened} devices opened update` : 'Push notification status';
        }

        // Active release hero banner
        const activeContainer = document.getElementById('activeReleaseCardContainer');
        if (activeContainer) {
            if (active) {
                const mbSize = (active.file_size_bytes / (1024 * 1024)).toFixed(1);
                const pubDate = active.published_at ? new Date(active.published_at).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' }) : 'Recently';
                activeContainer.innerHTML = `
                    <div class="panel-card" style="border-left: 4px solid #16a34a; background: linear-gradient(135deg, rgba(22, 163, 74, 0.08), rgba(15, 23, 42, 0.6));">
                        <div class="card-body p-4">
                            <div class="d-flex justify-between align-center flex-wrap gap-3">
                                <div>
                                    <div class="d-flex align-center gap-2 mb-1">
                                        <span class="badge badge-success"><i class="fa-solid fa-circle-check mr-1"></i> Active Production Release</span>
                                        ${active.is_mandatory ? '<span class="badge badge-danger">Mandatory</span>' : ''}
                                    </div>
                                    <h3 class="m-0" style="color: #f8fafc; font-size: 1.35rem;">Go-On Android App v${escapeHtml(active.version_name)} <code style="font-size: 0.9rem;">(Build +${active.version_code})</code></h3>
                                    <p class="text-muted text-sm mt-1 mb-2">Package: <code>${escapeHtml(active.package_name || 'com.aifaceattendance.mobile_app')}</code> &bull; Size: ${mbSize} MB &bull; Published: ${pubDate} (IST)</p>
                                    <div style="color: #cbd5e1; font-size: 0.88rem; max-width: 700px; white-space: pre-wrap; background: rgba(0,0,0,0.25); padding: 8px 12px; border-radius: 6px;">${escapeHtml(active.release_notes || 'Production release for Go-On institutional attendance.')}</div>
                                </div>
                                <div class="d-flex gap-2 align-center flex-wrap">
                                    <button type="button" class="btn btn-primary" onclick="pushAppUpdateToAllUsers(${active.id}, '${escapeHtml(active.version_name)}', ${active.version_code}, this)">
                                        <i class="fa-solid fa-bell mr-1"></i> Push Update to All Users
                                    </button>
                                    <button type="button"
                                            class="btn ${active.download_available === false ? 'btn-outline-warning' : 'btn-success'}"
                                            onclick="downloadAppRelease(${active.id}, '${escapeHtml(active.download_url || `/api/v1/app-updates/download/id/${active.id}`)}', '${escapeHtml(active.file_name || `go-On-v${active.version_name}.apk`)}', 'v${escapeHtml(active.version_name)}', this)"
                                            title="${active.download_available === false ? 'APK binary missing on server storage — click to verify' : 'Download APK'}">
                                        <i class="fa-solid fa-cloud-arrow-down mr-1"></i> Download APK (${mbSize} MB)
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                `;
            } else {
                activeContainer.innerHTML = `
                    <div class="alert alert-warning">
                        <i class="fa-solid fa-triangle-exclamation mr-2"></i> No active production release configured. Publish a new APK below to distribute to mobile devices.
                    </div>
                `;
            }
        }

        // Releases table
        const countBadge = document.getElementById('appReleasesCountBadge');
        if (countBadge) countBadge.innerText = `${releases.length} Release${releases.length === 1 ? '' : 's'}`;

        if (tbody) {
            if (releases.length === 0) {
                tbody.innerHTML = '<tr><td colspan="10" class="text-center text-muted py-4"><i class="fa-solid fa-box-open mr-2"></i> No APK releases published yet.</td></tr>';
            } else {
                tbody.innerHTML = releases.map(r => {
                    const mb = (r.file_size_bytes / (1024 * 1024)).toFixed(1);
                    const pub = r.published_at ? new Date(r.published_at).toLocaleDateString('en-IN') : '—';
                    const dlUrl = r.download_url || `/api/v1/app-updates/download/id/${r.id}`;
                    const fileName = r.file_name || `go-On-v${r.version_name}-code${r.version_code}.apk`;
                    const isAvailable = r.download_available !== false;
                    return `
                        <tr>
                            <td><strong>v${escapeHtml(r.version_name)}</strong></td>
                            <td><code>+${r.version_code}</code></td>
                            <td>${r.is_mandatory ? '<span class="badge badge-danger">Mandatory</span>' : '<span class="badge badge-secondary">Optional</span>'}</td>
                            <td>${mb} MB</td>
                            <td><code style="font-size: 0.75rem;" title="${escapeHtml(r.sha256_checksum || '')}">${(r.sha256_checksum || '—').substring(0, 10)}...</code></td>
                            <td>${pub}</td>
                            <td><span class="badge badge-info">${r.download_count || 0}</span></td>
                            <td>${r.notification_devices_received ?? '—'}/${r.notification_devices_targeted ?? '—'}</td>
                            <td>${r.is_active ? '<span class="badge badge-success">ACTIVE</span>' : '<span class="badge badge-secondary">ARCHIVED</span>'}</td>
                            <td class="text-center">
                                <div class="d-inline-flex gap-1">
                                    <button type="button" class="btn btn-xs btn-outline-primary" onclick="pushAppUpdateToAllUsers(${r.id}, '${escapeHtml(r.version_name)}', ${r.version_code}, this)" title="Push Update Notification to All Users">
                                        <i class="fa-solid fa-bell"></i>
                                    </button>
                                    <button type="button"
                                            class="btn btn-xs ${isAvailable ? 'btn-outline-info' : 'btn-outline-secondary'}"
                                            onclick="downloadAppRelease(${r.id}, '${escapeHtml(dlUrl)}', '${escapeHtml(fileName)}', 'v${escapeHtml(r.version_name)}', this)"
                                            title="${isAvailable ? 'Download APK' : 'APK binary missing on server storage — click to verify'}">
                                        <i class="fa-solid fa-download"></i>
                                    </button>
                                    ${!r.is_active ? `
                                        <button type="button" class="btn btn-xs btn-outline-success" onclick="activateAppRelease(${r.id})" title="Set as Active Production Release">
                                            <i class="fa-solid fa-circle-check"></i>
                                        </button>
                                    ` : `
                                        <button type="button" class="btn btn-xs btn-outline-warning" onclick="deactivateAppRelease(${r.id})" title="Deactivate Release">
                                            <i class="fa-solid fa-ban"></i>
                                        </button>
                                    `}
                                    <button type="button" class="btn btn-xs btn-outline-danger" onclick="deleteAppRelease(${r.id})" title="Delete Release Record">
                                        <i class="fa-solid fa-trash"></i>
                                    </button>
                                </div>
                            </td>
                        </tr>
                    `;
                }).join('');
            }
        }
    } catch (err) {
        console.error('Failed to load app updates tab:', err);
        const tbody = document.getElementById('appReleasesTableBody');
        if (tbody) {
            tbody.innerHTML = `<tr><td colspan="10" class="text-center text-danger py-4"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Failed to load app updates: ${escapeHtml(err.message || 'Network error')} <button class="btn btn-sm btn-outline-secondary ml-2" onclick="loadAppUpdatesTab()"><i class="fa-solid fa-rotate-right"></i> Retry</button></td></tr>`;
        }
    }
}
window.loadAppUpdatesTab = loadAppUpdatesTab;

async function downloadAppRelease(releaseId, dlUrl, fileName, versionLabel, btnEl) {
    const candidateUrls = [
        dlUrl || `/api/v1/app-updates/download/id/${releaseId}`,
        `/api/v1/admin/app-updates/${releaseId}/download`
    ];
    const safeName = fileName || `go-On-${versionLabel || 'release'}.apk`;
    const origHtml = btnEl ? btnEl.innerHTML : '';
    if (btnEl) {
        btnEl.disabled = true;
        btnEl.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i>';
    }

    const token = typeof getAuthToken === 'function' ? getAuthToken() : '';
    const authHeaders = token ? { 'Authorization': `Bearer ${token}` } : {};

    try {
        let resolvedUrl = null;
        let lastError = 'APK binary not available on server storage.';

        for (const candidate of candidateUrls) {
            try {
                const probeResp = await fetch(candidate, {
                    method: 'GET',
                    headers: {
                        ...(candidate.includes('/admin/') ? authHeaders : {}),
                        'Range': 'bytes=0-0',
                        'X-Download-Probe': '1'
                    },
                    credentials: 'include',
                    redirect: 'manual',
                    cache: 'no-store'
                });
                const isRedirect = probeResp.type === 'opaqueredirect' || (probeResp.status >= 300 && probeResp.status < 400);
                const contentType = (probeResp.headers.get('content-type') || '').toLowerCase();
                const isErrorMime = contentType.includes('application/json') || contentType.includes('text/html') || contentType.includes('text/plain');
                if (isRedirect || ((probeResp.status === 200 || probeResp.status === 206) && !isErrorMime)) {
                    try { await probeResp.body?.cancel(); } catch (_) {}
                    resolvedUrl = candidate;
                    break;
                }
                lastError = `HTTP ${probeResp.status}`;
                try {
                    const errJson = await probeResp.json().catch(() => null);
                    if (errJson && errJson.detail) {
                        lastError = errJson.detail;
                    }
                } catch (_) {}
            } catch (e) {
                lastError = e.message || 'Network error';
            }
        }

        if (!resolvedUrl) {
            showToast(`Download failed (${versionLabel || 'APK'}): ${lastError}`, 'danger');
            if (typeof showAlert === 'function') {
                showAlert(`${lastError} Upload or stage the APK build again to enable downloads.`, 'warning');
            }
            return;
        }

        if (resolvedUrl.includes('/admin/') && token) {
            const dlResp = await fetch(resolvedUrl, {
                method: 'GET',
                headers: authHeaders,
                credentials: 'include'
            });
            if (!dlResp.ok) {
                const errJson = await dlResp.json().catch(() => ({}));
                throw new Error(errJson.detail || `Download failed with HTTP ${dlResp.status}`);
            }
            const blob = await dlResp.blob();
            const objUrl = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = objUrl;
            a.download = safeName;
            a.style.display = 'none';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            setTimeout(() => URL.revokeObjectURL(objUrl), 10000);
        } else {
            const a = document.createElement('a');
            a.href = resolvedUrl;
            a.setAttribute('download', safeName);
            a.style.display = 'none';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
        }

        showToast(`Starting download: ${safeName}`, 'success');
        setTimeout(() => {
            if (typeof loadAppUpdatesTab === 'function') {
                loadAppUpdatesTab();
            }
        }, 2500);
    } catch (err) {
        console.error('APK download failed:', err);
        showToast(`Download failed (${versionLabel || 'APK'}): ${err.message || 'Network error'}`, 'danger');
    } finally {
        if (btnEl) {
            btnEl.disabled = false;
            btnEl.innerHTML = origHtml;
        }
    }
}
window.downloadAppRelease = downloadAppRelease;

async function stageLocalWorkspaceApk() {
    const btn = document.getElementById('stageLocalApkBtn');
    const statusText = document.getElementById('apkUploadStatusText');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin mr-1"></i> Staging Workspace APK...`;
    }
    if (statusText) statusText.innerText = 'Locating and verifying dist/go-On-latest.apk...';

    try {
        const res = await apiFetch('/api/v1/admin/app-updates/stage-local', { method: 'POST' });
        handleStagedApkSuccess(res);
    } catch (err) {
        console.error('Failed to stage local workspace APK:', err);
        if (statusText) statusText.innerHTML = `<span class="text-danger"><i class="fa-solid fa-circle-xmark mr-1"></i> ${escapeHtml(err.message || 'Failed to stage APK')}</span>`;
        showToast(err.message || 'Failed to stage workspace APK', 'danger');
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = `<i class="fa-solid fa-folder-open mr-1"></i> Use Latest Workspace Build (dist/go-On-latest.apk)`;
        }
    }
}
window.stageLocalWorkspaceApk = stageLocalWorkspaceApk;

async function onApkFileSelected(input) {
    if (!input || !input.files || input.files.length === 0) return;
    const file = input.files[0];
    const statusText = document.getElementById('apkUploadStatusText');
    if (statusText) statusText.innerText = `Uploading and inspecting ${file.name}...`;

    const formData = new FormData();
    formData.append('file', file);

    try {
        const token = getAuthToken();
        const headers = {};
        if (token) headers['Authorization'] = `Bearer ${token}`;

        const resp = await fetch('/api/v1/admin/app-updates/upload', {
            method: 'POST',
            headers: headers,
            body: formData,
            credentials: 'include'
        });

        if (!resp.ok) {
            const errJson = await resp.json().catch(() => ({}));
            throw new Error(errJson.detail || resp.statusText);
        }

        const res = await resp.json();
        handleStagedApkSuccess(res);
    } catch (err) {
        console.error('APK upload failed:', err);
        const errMsg = err.message || 'APK upload failed';
        let displayMsg = errMsg;
        if (errMsg.includes('413') || errMsg.includes('Entity Too Large') || errMsg.includes('Failed to fetch') || (file && file.size > 25 * 1024 * 1024)) {
            displayMsg = 'Upload failed (Cloud gateway size limit for direct upload). Click "Use Latest Workspace Build" below instead.';
        }
        if (statusText) statusText.innerHTML = `<span class="text-danger"><i class="fa-solid fa-circle-xmark mr-1"></i> ${escapeHtml(displayMsg)}</span>`;
        showToast(err.message || 'Failed to upload APK', 'danger');
    }
}
window.onApkFileSelected = onApkFileSelected;

function initAppUpdatesDropZone() {
    const dropZone = document.getElementById('apkDropZone');
    const fileInput = document.getElementById('apkFileInput');
    if (!dropZone || !fileInput || dropZone.dataset.initialized === 'true') return;

    dropZone.dataset.initialized = 'true';

    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropZone.style.borderColor = '#3b82f6';
        dropZone.style.background = 'rgba(59, 130, 246, 0.1)';
    });

    dropZone.addEventListener('dragleave', (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropZone.style.borderColor = '';
        dropZone.style.background = '';
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropZone.style.borderColor = '';
        dropZone.style.background = '';

        const files = e.dataTransfer?.files;
        if (files && files.length > 0) {
            fileInput.files = files;
            onApkFileSelected(fileInput);
        }
    });
}
window.initAppUpdatesDropZone = initAppUpdatesDropZone;

function handleStagedApkSuccess(data) {
    stagedApkInfo = data;
    const statusText = document.getElementById('apkUploadStatusText');
    const insp = data.inspection || {};
    const evalData = data.evaluation || {};

    // Normalize checks from checks_list array or checks object
    let checks = [];
    if (Array.isArray(evalData.checks_list)) {
        checks = evalData.checks_list;
    } else if (Array.isArray(evalData.checks)) {
        checks = evalData.checks;
    } else if (evalData.checks && typeof evalData.checks === 'object') {
        const checkLabels = {
            is_apk_valid: 'APK Structure and Manifest Integrity',
            package_matches: 'Package Identity (com.aifaceattendance.mobile_app)',
            version_code_greater: 'Monotonic Version Code Progression',
            signature_verified: 'Cryptographic Signing and Integrity',
            target_sdk_valid: 'Target Android SDK Compatibility (>= 26)'
        };
        checks = Object.entries(evalData.checks).map(([key, val]) => ({
            name: checkLabels[key] || key.replace(/_/g, ' '),
            passed: Boolean(val)
        }));
    }

    const canPublish = Boolean(evalData.can_publish ?? evalData.allowed ?? false);
    const warnings = Array.isArray(evalData.warnings) ? evalData.warnings.filter(Boolean) : [];

    if (statusText) {
        const mb = ((insp.file_size_bytes || 0) / (1024 * 1024)).toFixed(1);
        statusText.innerHTML = `<span class="text-success"><i class="fa-solid fa-circle-check mr-1"></i> Staged: v${escapeHtml(insp.version_name || '')} (+${insp.version_code || 0}) &bull; ${mb} MB</span>`;
    }

    // Auto-populate default release notes if empty
    const notesInput = document.getElementById('apkReleaseNotes');
    if (notesInput && !notesInput.value.trim()) {
        notesInput.value = `• Go-On Android App Release v${insp.version_name || '2.2.2'}
• Biometric face synchronization enhancements
• Offline attendance resilience and network retry optimizations
• Performance improvements and bug fixes`;
    }

    const placeholder = document.getElementById('apkValidationPlaceholder');
    const results = document.getElementById('apkValidationResults');
    if (placeholder) placeholder.classList.add('hidden');
    if (results) {
        results.classList.remove('hidden');
        results.innerHTML = `
            <div style="font-size: 0.85rem; padding: 12px; background: rgba(15, 23, 42, 0.7); border-radius: 8px;">
                <div style="display: flex; align-items: center; justify-content: space-between; font-weight: 600; color: #f8fafc; margin-bottom: 8px;">
                    <span><i class="fa-solid fa-shield-halved text-primary mr-1"></i> Pre-flight Verification: v${escapeHtml(insp.version_name || '')} (code ${insp.version_code || 0})</span>
                    <span class="badge ${canPublish ? 'badge-success' : 'badge-danger'}">${canPublish ? 'READY TO PUBLISH' : 'CHECK FAILED'}</span>
                </div>
                <div style="font-size: 0.78rem; color: #94a3b8; margin-bottom: 10px;">
                    Package: <code>${escapeHtml(insp.package_name || '')}</code> &bull; Size: ${((insp.file_size_bytes || 0) / (1024 * 1024)).toFixed(1)} MB
                </div>
                ${checks.map(c => `
                    <div style="display: flex; align-items: center; justify-content: space-between; padding: 5px 0; border-bottom: 1px solid rgba(255,255,255,0.05);">
                        <span style="color: #cbd5e1;">${escapeHtml(c.name || 'Check')}</span>
                        <span class="${c.passed ? 'text-success' : 'text-danger'}" style="font-weight: 600; font-size: 0.82rem;">
                            <i class="fa-solid ${c.passed ? 'fa-circle-check' : 'fa-circle-xmark'} mr-1"></i> ${c.passed ? 'PASSED' : 'FAILED'}
                        </span>
                    </div>
                `).join('')}
                ${warnings.length > 0 ? `
                    <div style="margin-top: 10px; padding: 8px 12px; background: rgba(239, 68, 68, 0.15); border: 1px solid rgba(239, 68, 68, 0.3); border-radius: 6px; color: #fca5a5; font-size: 0.8rem;">
                        <div style="font-weight: 600; margin-bottom: 4px;"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Attention:</div>
                        <ul style="margin: 0; padding-left: 18px;">
                            ${warnings.map(w => `<li>${escapeHtml(w)}</li>`).join('')}
                        </ul>
                    </div>
                ` : ''}
            </div>
        `;
    }

    const publishBtn = document.getElementById('publishApkBtn');
    const cancelBtn = document.getElementById('cancelStagedApkBtn');
    if (publishBtn) {
        publishBtn.disabled = !canPublish;
        if (canPublish) {
            publishBtn.classList.remove('btn-secondary');
            publishBtn.classList.add('btn-primary');
        } else {
            publishBtn.classList.remove('btn-primary');
            publishBtn.classList.add('btn-secondary');
        }
    }
    if (cancelBtn) cancelBtn.disabled = false;

    if (canPublish) {
        showToast(`APK v${insp.version_name} (+${insp.version_code}) verified & ready to publish!`, 'success');
    } else {
        showToast(`APK verification flagged issues. Please inspect Step 3 checklist.`, 'warning');
    }
}

async function publishStagedApk() {
    if (!stagedApkInfo || !stagedApkInfo.stage_id) {
        showToast('Please stage an APK file first', 'warning');
        return;
    }

    const notes = (document.getElementById('apkReleaseNotes')?.value || '').trim();
    if (!notes) {
        showToast('Please provide release notes in Step 2', 'warning');
        return;
    }

    const isMandatory = document.getElementById('apkIsMandatory')?.checked || false;
    const sendNotifications = document.getElementById('apkSendNotifications')?.checked ?? true;

    const btn = document.getElementById('publishApkBtn');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin mr-2"></i> Publishing Release & Broadcasting FCM...`;
    }

    try {
        const payload = {
            stage_id: stagedApkInfo.stage_id,
            release_notes: notes,
            is_mandatory: isMandatory,
            send_notifications: sendNotifications,
            platform: 'android'
        };

        const res = await apiFetch('/api/v1/admin/app-updates/publish', {
            method: 'POST',
            body: JSON.stringify(payload)
        });

        showToast(res.message || 'Release successfully published to mobile devices!', 'success');
        resetApkWorkflow();
        loadAppUpdatesTab();
    } catch (err) {
        console.error('Failed to publish release:', err);
        showToast(err.message || 'Failed to publish release', 'danger');
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = `<i class="fa-solid fa-cloud-arrow-up mr-2"></i> Publish Update to Mobile Devices`;
        }
    }
}
window.publishStagedApk = publishStagedApk;

function resetApkWorkflow() {
    stagedApkInfo = null;
    const fileInput = document.getElementById('apkFileInput');
    if (fileInput) fileInput.value = '';

    const statusText = document.getElementById('apkUploadStatusText');
    if (statusText) statusText.innerText = '';

    const placeholder = document.getElementById('apkValidationPlaceholder');
    const results = document.getElementById('apkValidationResults');
    if (placeholder) placeholder.classList.remove('hidden');
    if (results) {
        results.classList.add('hidden');
        results.innerHTML = '';
    }

    const publishBtn = document.getElementById('publishApkBtn');
    const cancelBtn = document.getElementById('cancelStagedApkBtn');
    if (publishBtn) {
        publishBtn.disabled = true;
        publishBtn.classList.remove('btn-primary');
        publishBtn.classList.add('btn-secondary');
        publishBtn.innerHTML = `<i class="fa-solid fa-cloud-arrow-up mr-2"></i> Publish Update to Mobile Devices`;
    }
    if (cancelBtn) cancelBtn.disabled = true;
}
window.resetApkWorkflow = resetApkWorkflow;

async function pushAppUpdateToAllUsers(releaseId, versionName, versionCode, btnEl) {
    const origHtml = btnEl ? btnEl.innerHTML : '';
    if (btnEl) {
        btnEl.disabled = true;
        btnEl.innerHTML = `<i class="fa-solid fa-spinner fa-spin mr-1"></i> Pushing...`;
    }
    try {
        const res = await apiFetch(`/api/v1/admin/app-updates/${releaseId}/retry-notifications`, {
            method: 'POST'
        });
        showToast(res.message || `Update v${versionName} (+${versionCode}) pushed to all active users!`, 'success');
        await loadAppUpdatesTab();
    } catch (err) {
        console.error('Failed to push update notification:', err);
        showToast(err.message || 'Failed to push update notification', 'danger');
    } finally {
        if (btnEl) {
            btnEl.disabled = false;
            btnEl.innerHTML = origHtml;
        }
    }
}
window.pushAppUpdateToAllUsers = pushAppUpdateToAllUsers;

async function activateAppRelease(id) {
    if (!confirm('Are you sure you want to activate this release as the active production update?')) return;
    try {
        const res = await apiFetch(`/api/v1/admin/app-updates/${id}/activate`, { method: 'POST' });
        showToast(res.message || 'Release activated', 'success');
        loadAppUpdatesTab();
    } catch (err) {
        showToast(err.message || 'Failed to activate release', 'danger');
    }
}
window.activateAppRelease = activateAppRelease;

async function deactivateAppRelease(id) {
    if (!confirm('Are you sure you want to deactivate this release? Client devices will no longer be offered this version.')) return;
    try {
        const res = await apiFetch(`/api/v1/admin/app-updates/${id}/deactivate`, { method: 'POST' });
        showToast(res.message || 'Release deactivated', 'warning');
        loadAppUpdatesTab();
    } catch (err) {
        showToast(err.message || 'Failed to deactivate release', 'danger');
    }
}
window.deactivateAppRelease = deactivateAppRelease;

async function deleteAppRelease(id) {
    if (!confirm('Are you sure you want to permanently delete this APK release record?')) return;
    try {
        await apiFetch(`/api/v1/admin/app-updates/${id}`, { method: 'DELETE' });
        showToast('Release record deleted', 'success');
        loadAppUpdatesTab();
    } catch (err) {
        showToast(err.message || 'Failed to delete release', 'danger');
    }
}
window.deleteAppRelease = deleteAppRelease;

// Helper: Collapsible element toggling
function toggleElement(elId, iconId) {
    const el = document.getElementById(elId);
    if (!el) return;
    const isHidden = el.classList.toggle('hidden');
    if (iconId) {
        const icon = document.getElementById(iconId);
        if (icon) {
            if (isHidden) {
                icon.classList.remove('fa-chevron-up');
                icon.classList.add('fa-chevron-down');
            } else {
                icon.classList.remove('fa-chevron-down');
                icon.classList.add('fa-chevron-up');
            }
        }
    }
}
window.toggleElement = toggleElement;

// =============================================================================
// Authoritative PDF & Excel Binary Exporters (Super Admin)
// =============================================================================

function getCurrentActiveTab() {
    const activeTab = document.querySelector('.tab-content.active');
    if (activeTab && activeTab.id) {
        return activeTab.id.replace('tab-', '');
    }
    const hash = window.location.hash.replace('#', '');
    return hash || 'dashboard';
}

function exportCurrentAdminPage(format) {
    const page = getCurrentActiveTab();
    return exportAdminPage(page, format);
}
window.exportCurrentAdminPage = exportCurrentAdminPage;

let _activeExportController = null;
let _exportInFlight = false;

function _setExportProgressUi(active, labelText = '') {
    document.querySelectorAll('.btn-export-action').forEach(btn => {
        btn.disabled = active;
        btn.setAttribute('aria-busy', active ? 'true' : 'false');
    });
    let banner = document.getElementById('exportProgressBanner');
    if (active) {
        if (!banner) {
            banner = document.createElement('div');
            banner.id = 'exportProgressBanner';
            banner.setAttribute('role', 'status');
            banner.style.cssText = 'position:fixed;bottom:20px;right:20px;z-index:9999;background:var(--bg-card,#0f172a);color:var(--text-main,#f8fafc);border:1px solid var(--border-color,#273449);border-radius:10px;padding:12px 16px;display:flex;align-items:center;gap:12px;box-shadow:0 10px 25px rgba(0,0,0,0.4);';
            document.body.appendChild(banner);
        }
        banner.innerHTML = `<span id="exportProgressText">${escapeHtml(labelText)}</span><button type="button" id="exportCancelBtn" class="btn btn-sm btn-outline-danger">Cancel</button>`;
        banner.style.display = 'flex';
        const cancelBtn = document.getElementById('exportCancelBtn');
        if (cancelBtn) {
            cancelBtn.onclick = () => {
                if (_activeExportController) _activeExportController.abort();
            };
        }
    } else if (banner) {
        banner.style.display = 'none';
    }
}

async function exportAdminPage(page, format) {
    if (_exportInFlight) {
        showToast("An export is already in progress. Cancel it first or wait.", "warning");
        return;
    }
    const rawFmt = (format || 'pdf').toLowerCase();
    const fmt = rawFmt === 'excel' ? 'excel' : (rawFmt === 'csv' ? 'csv' : 'pdf');
    const ext = fmt === 'excel' ? 'xlsx' : (fmt === 'csv' ? 'csv' : 'pdf');
    const pageNorm = (page || 'dashboard').toLowerCase().trim();

    _exportInFlight = true;
    _activeExportController = new AbortController();
    _setExportProgressUi(true, `Generating ${fmt.toUpperCase()} report for ${pageNorm}...`);
    showToast(`Generating ${fmt.toUpperCase()} report for ${pageNorm}...`, "info");

    try {
        const params = new URLSearchParams();

        // Extract active search query if present
        const searchInput = document.querySelector(`#${pageNorm}SearchInput`) ||
                            document.querySelector(`#${pageNorm}Search`) ||
                            document.querySelector(`#studentSearch`) ||
                            document.querySelector(`#facultySearch`) ||
                            document.querySelector(`#userSearch`);
        if (searchInput && searchInput.value.trim()) {
            params.set('search', searchInput.value.trim());
        }

        // Extract active date filter if present
        const dateInput = document.querySelector(`#${pageNorm}DateFilter`) ||
                          document.querySelector(`#attendanceDateFilter`) ||
                          document.querySelector(`#sessionDateFilter`);
        if (dateInput && dateInput.value) {
            params.set('date', dateInput.value);
        }

        // Extract active status filter if present
        const statusInput = document.querySelector(`#${pageNorm}StatusFilter`) ||
                            document.querySelector(`#attendanceStatusFilter`);
        if (statusInput && statusInput.value) {
            params.set('status', statusInput.value);
        }

        // Extract active department filter if present
        const deptInput = document.querySelector(`#${pageNorm}DeptFilter`) ||
                          document.querySelector(`#hodDeptFilter`) ||
                          document.querySelector(`#facultyDeptFilter`) ||
                          document.querySelector(`#studentDeptFilter`);
        if (deptInput && deptInput.value) {
            params.set('department', deptInput.value);
        }

        const token = getAuthToken();
        const queryString = params.toString() ? `?${params.toString()}` : '';
        const url = `/api/v1/admin/export/${encodeURIComponent(pageNorm)}/${encodeURIComponent(fmt)}${queryString}`;

        const headers = {};
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const response = await fetch(url, {
            method: 'GET',
            headers: headers,
            credentials: 'include',
            signal: _activeExportController.signal
        });

        if (!response.ok) {
            let detail = `${response.status} ${response.statusText}`;
            try {
                const j = await response.json();
                if (j && j.detail) detail = j.detail;
            } catch (_) {}
            throw new Error(detail);
        }

        let filename = `go_on_${pageNorm}_${Date.now()}.${ext}`;
        const disposition = response.headers.get('content-disposition');
        if (disposition && disposition.includes('filename=')) {
            const match = /filename[^;=]*=((['"]).*?\2|[^;]*)/.exec(disposition);
            if (match && match[1]) {
                filename = match[1].replace(/['"]/g, '').trim();
            }
        }

        const blob = await response.blob();
        if (blob.size === 0) {
            throw new Error("Received empty report from server");
        }

        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = downloadUrl;
        a.download = filename;
        document.body.appendChild(a);
        a.click();

        setTimeout(() => {
            document.body.removeChild(a);
            window.URL.revokeObjectURL(downloadUrl);
        }, 1500);

        showToast(`${fmt.toUpperCase()} downloaded: ${filename}`, "success");
    } catch (err) {
        if (err && err.name === 'AbortError') {
            showToast("Export cancelled.", "info");
        } else {
            console.error(`Export failed for ${pageNorm} as ${fmt}:`, err);
            showToast(`Export failed: ${err.message || "Network error"}`, "danger");
        }
    } finally {
        _exportInFlight = false;
        _activeExportController = null;
        _setExportProgressUi(false);
    }
}
window.exportAdminPage = exportAdminPage;
window.exportAdminReport = exportAdminPage;





// =============================================================================
// Comprehensive Account Management & Role Operations (Super Admin)
// =============================================================================

function confirmToggleUserActive(userId, isCurrentlyActive, username) {
    const action = isCurrentlyActive ? "disable" : "enable";
    const actionCap = isCurrentlyActive ? "Disable" : "Enable";
    const btnClass = isCurrentlyActive ? "btn-danger" : "btn-success";
    const icon = isCurrentlyActive ? "fa-user-slash" : "fa-user-check";

    const body = `
        <div class="confirm-dialog-content">
            <p>Are you sure you want to <strong>${action}</strong> user <strong>${escapeHtml(username)}</strong> (#${userId})?</p>
            ${isCurrentlyActive ? `
            <div class="alert alert-warning mt-3" style="font-size: 13px;">
                <i class="fa-solid fa-triangle-exclamation mr-1"></i>
                <strong>Access will be revoked immediately:</strong>
                <ul class="mb-0 mt-1 pl-3">
                    <li>Active sessions and authentication tokens are invalidated immediately.</li>
                    <li>The user will be blocked from logging into the portal and mobile application.</li>
                    <li>All institutional history, attendance records, and audit logs remain intact.</li>
                </ul>
            </div>` : `
            <p class="text-muted small mt-2">The account will be re-enabled, allowing the user to sign in normally.</p>
            `}
            <div class="modal-actions mt-4" style="display: flex; justify-content: flex-end; gap: 8px;">
                <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                <button type="button" class="btn ${btnClass}" id="btnConfirmUserToggle" onclick="executeToggleUserActive(${userId})">
                    <i class="fa-solid ${icon} mr-1"></i> ${actionCap} User
                </button>
            </div>
        </div>
    `;
    openAdminModal(`Confirm ${actionCap} User — ${username}`, body);
}

async function executeToggleUserActive(userId) {
    const btn = document.getElementById('btnConfirmUserToggle');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Updating...';
    }
    try {
        const res = await apiFetch(`/api/v1/admin/users/${userId}/toggle-active`, { method: 'POST' });
        showToast(res.message || "User account status updated successfully", "success");
        closeAdminModal();
        loadUsersTab();
    } catch (err) {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-triangle-exclamation mr-1"></i> Retry';
        }
        showToast(err.message || "Failed to update user account status", "danger");
    }
}

function confirmDeleteUser(userId, username, role) {
    openAccountDeletionDialog({ targetType: 'user', id: userId, fullName: username, identifier: `#${userId}`, role: role });
}

async function executeDeleteUser(userId) {
    const btn = document.getElementById('btnConfirmUserDelete');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Deleting...';
    }
    try {
        const res = await apiFetch(`/api/v1/admin/users/${userId}`, { method: 'DELETE' });
        showToast(res.message || "User account deleted successfully", "success");
        closeAdminModal();
        loadUsersTab();
    } catch (err) {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-trash mr-1"></i> Delete User Account';
        }
        showToast(err.message || "Failed to delete user account", "danger");
    }
}

function confirmToggleHodActive(userId, isCurrentlyActive, fullName) {
    const action = isCurrentlyActive ? "deactivate" : "reactivate";
    const actionCap = isCurrentlyActive ? "Deactivate" : "Reactivate";
    const btnClass = isCurrentlyActive ? "btn-danger" : "btn-success";
    const icon = isCurrentlyActive ? "fa-ban" : "fa-check";

    const body = `
        <div class="confirm-dialog-content">
            <p>Are you sure you want to <strong>${action}</strong> the Head of Department account for <strong>${escapeHtml(fullName)}</strong>?</p>
            ${isCurrentlyActive ? `
            <div class="alert alert-warning mt-3" style="font-size: 13px;">
                <i class="fa-solid fa-triangle-exclamation mr-1"></i>
                <strong>Access will be revoked immediately:</strong>
                <ul class="mb-0 mt-1 pl-3">
                    <li>Active sessions and authentication tokens are invalidated immediately.</li>
                    <li>The HOD will be blocked from logging into the portal and mobile app.</li>
                    <li>All departmental records, substitution histories, and support tickets remain 100% intact.</li>
                </ul>
            </div>` : `
            <p class="text-muted small mt-2">The account will be restored to active status, permitting normal login access.</p>
            `}
            <div class="modal-actions mt-4" style="display: flex; justify-content: flex-end; gap: 8px;">
                <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                <button type="button" class="btn ${btnClass}" id="btnConfirmHodToggle" onclick="executeToggleHodActive(${userId})">
                    <i class="fa-solid ${icon} mr-1"></i> ${actionCap} HOD Account
                </button>
            </div>
        </div>
    `;
    openAdminModal(`Confirm ${actionCap} HOD — ${fullName}`, body);
}

async function executeToggleHodActive(userId) {
    const btn = document.getElementById('btnConfirmHodToggle');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Updating...';
    }
    try {
        const res = await apiFetch(`/api/v1/admin/hod-accounts/${userId}/toggle-active`, { method: 'POST' });
        showToast(res.message || "HOD account status updated successfully", "success");
        closeAdminModal();
        loadHodManagementTab();
    } catch (err) {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-triangle-exclamation mr-1"></i> Retry';
        }
        showToast(err.message || "Failed to update HOD account status", "danger");
    }
}



function confirmTogglePrincipalActive(userId, isCurrentlyActive, fullName) {
    const action = isCurrentlyActive ? "deactivate" : "reactivate";
    const actionCap = isCurrentlyActive ? "Deactivate" : "Reactivate";
    const btnClass = isCurrentlyActive ? "btn-danger" : "btn-success";
    const icon = isCurrentlyActive ? "fa-ban" : "fa-check";

    const body = `
        <div class="confirm-dialog-content">
            <p>Are you sure you want to <strong>${action}</strong> the Principal account for <strong>${escapeHtml(fullName)}</strong>?</p>
            ${isCurrentlyActive ? `
            <div class="alert alert-warning mt-3" style="font-size: 13px;">
                <i class="fa-solid fa-triangle-exclamation mr-1"></i>
                <strong>Access will be revoked immediately:</strong>
                <ul class="mb-0 mt-1 pl-3">
                    <li>Active sessions and authentication tokens are invalidated immediately.</li>
                    <li>The Principal will be blocked from logging into the portal and mobile app.</li>
                    <li>All institutional approval requests, announcements, and audit records remain 100% intact.</li>
                </ul>
            </div>` : `
            <p class="text-muted small mt-2">The account will be restored to active status, permitting normal executive access.</p>
            `}
            <div class="modal-actions mt-4" style="display: flex; justify-content: flex-end; gap: 8px;">
                <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                <button type="button" class="btn ${btnClass}" id="btnConfirmPrinToggle" onclick="executeTogglePrincipalActive(${userId})">
                    <i class="fa-solid ${icon} mr-1"></i> ${actionCap} Principal
                </button>
            </div>
        </div>
    `;
    openAdminModal(`Confirm ${actionCap} Principal — ${fullName}`, body);
}

async function executeTogglePrincipalActive(userId) {
    const btn = document.getElementById('btnConfirmPrinToggle');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Updating...';
    }
    try {
        const res = await apiFetch(`/api/v1/admin/principal-accounts/${userId}/toggle-active`, { method: 'POST' });
        showToast(res.message || "Principal account status updated successfully", "success");
        closeAdminModal();
        loadPrincipalManagementTab();
    } catch (err) {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-triangle-exclamation mr-1"></i> Retry';
        }
        showToast(err.message || "Failed to update Principal account status", "danger");
    }
}

// =============================================================================
// Comprehensive Proactive Account Deletion & Lifecycle Management Subsystem
// =============================================================================

async function openAccountDeletionDialog({ targetType, id, fullName, identifier, role }) {
    const title = `Manage Account Removal & Retention — ${escapeHtml(fullName)}`;
    const loadingBody = `
        <div class="p-4 text-center">
            <i class="fa-solid fa-spinner fa-spin fa-2x text-primary mb-3"></i>
            <h6 class="font-weight-bold">Auditing Institutional Records & Safety Rules</h6>
            <p class="text-muted small mb-0">Checking attendance records, class assignments, session logs, and helpdesk history for <strong>${escapeHtml(fullName)}</strong> (${escapeHtml(identifier)})...</p>
        </div>
    `;
    openAdminModal(title, loadingBody);

    let checkUrl = '';
    if (targetType === 'hod') {
        checkUrl = `/api/v1/admin/hod-accounts/${id}/deletion-check`;
    } else if (targetType === 'principal') {
        checkUrl = `/api/v1/admin/principal-accounts/${id}/deletion-check`;
    } else if (targetType === 'faculty') {
        checkUrl = `/api/v1/admin/faculty/${id}/deletion-check`;
    } else if (targetType === 'student') {
        checkUrl = `/api/v1/admin/students/${id}/deletion-check`;
    } else {
        checkUrl = `/api/v1/admin/users/${id}/deletion-check`;
    }

    try {
        const diag = await apiFetch(checkUrl);
        renderAccountDeletionDialogContent(targetType, id, fullName, identifier, role, diag);
    } catch (err) {
        const errorBody = `
            <div class="alert alert-danger">
                <i class="fa-solid fa-triangle-exclamation mr-1"></i>
                <strong>Failed to load account diagnostics:</strong> ${escapeHtml(err.message || 'Server communication error')}
            </div>
            <div class="modal-actions mt-3 text-right">
                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Close</button>
                <button type="button" class="btn btn-primary" onclick="openAccountDeletionDialog({ targetType: '${targetType}', id: ${id}, fullName: '${escapeHtml(fullName).replace(/'/g, "\\'")}', identifier: '${escapeHtml(identifier).replace(/'/g, "\\'")}', role: '${escapeHtml(role).replace(/'/g, "\\'")}' })">
                    <i class="fa-solid fa-arrow-rotate-right mr-1"></i> Retry
                </button>
            </div>
        `;
        document.getElementById('modalBody').innerHTML = errorBody;
    }
}

function renderAccountDeletionDialogContent(targetType, id, fullName, identifier, role, diag) {
    const isSelf = diag.is_self;
    const isLastAdmin = diag.is_last_admin;
    const isActive = diag.is_active;
    const dependencies = diag.dependencies || [];
    const hasHistorical = dependencies.length > 0;

    let bodyHtml = `
        <div class="account-deletion-dialog">
            <div class="card admin-surface-box mb-3 p-3">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h6 class="mb-1 font-weight-bold" style="font-size: 15px;">${escapeHtml(diag.full_name || fullName)}</h6>
                        <div class="text-muted small">
                            <code>${escapeHtml(diag.identifier || identifier)}</code> &bull; 
                            ${escapeHtml(diag.department || '')} &bull; 
                            Role: <span class="badge badge-info">${escapeHtml(diag.role || role)}</span>
                        </div>
                    </div>
                    <div>
                        ${isActive ? '<span class="badge badge-success px-2 py-1"><i class="fa-solid fa-circle-check mr-1"></i> Active</span>' : '<span class="badge badge-secondary px-2 py-1"><i class="fa-solid fa-ban mr-1"></i> Deactivated</span>'}
                    </div>
                </div>
            </div>
    `;

    if (isSelf) {
        bodyHtml += `
            <div class="alert alert-danger">
                <i class="fa-solid fa-triangle-exclamation mr-1"></i>
                <strong>Action Prohibited:</strong> You cannot delete or remove your own administrative account session.
            </div>
            <div class="modal-actions mt-4 text-right">
                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Close</button>
            </div>
        </div>
        `;
    } else if (isLastAdmin) {
        bodyHtml += `
            <div class="alert alert-danger">
                <i class="fa-solid fa-triangle-exclamation mr-1"></i>
                <strong>Action Prohibited:</strong> Cannot delete or remove the last remaining active Administrator account.
            </div>
            <div class="modal-actions mt-4 text-right">
                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Close</button>
            </div>
        </div>
        `;
    } else if (hasHistorical) {
        bodyHtml += `
            <div class="alert admin-alert-info mb-3">
                <div class="d-flex align-items-start">
                    <i class="fa-solid fa-box-archive fa-lg text-primary mr-2 mt-1"></i>
                    <div>
                        <strong class="alert-heading">Account Removal with Historical Record Preservation</strong>
                        <p class="mb-2 mt-1 small">This account has active historical records linked to it. Institutional compliance requires preserving these historical records while removing active account access:</p>
                        <ul class="mb-2 pl-3 small font-weight-bold text-primary">
                            ${dependencies.map(d => `<li><i class="fa-solid fa-file-lines mr-1 text-muted"></i> ${escapeHtml(d)}</li>`).join('')}
                        </ul>
                    </div>
                </div>
            </div>

            <div class="admin-surface-box p-3 mb-3 rounded small">
                <div class="font-weight-bold text-danger mb-2"><i class="fa-solid fa-user-xmark mr-1"></i> Actions executed upon account removal:</div>
                <ul class="mb-0 pl-3 text-muted small">
                    <li>Login credentials will be permanently disabled and all active session tokens revoked immediately.</li>
                    <li>Account will be removed from active account listings and active count metrics.</li>
                    <li>Active class advisor assignments and course allocations will be unassigned.</li>
                    <li>Student biometric face templates will be purged immediately from the recognition index (if applicable).</li>
                    <li>Historical attendance, session logs, published announcements, and helpdesk records remain preserved for audit compliance.</li>
                </ul>
            </div>

            <div class="modal-actions mt-4 d-flex justify-content-between align-items-center">
                <div>
                    ${isActive ? `
                        <button type="button" class="btn btn-outline-warning btn-sm" onclick="executeAccountLifecycleAction('${targetType}', ${id}, 'deactivate', '${escapeHtml(fullName).replace(/'/g, "\'")}')">
                            <i class="fa-solid fa-ban mr-1"></i> Deactivate Only
                        </button>
                    ` : ''}
                </div>
                <div class="d-flex gap-2">
                    <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                    <button type="button" class="btn btn-danger font-weight-bold" id="btnLifecycleAction" onclick="executeAccountRemoval('${targetType}', ${id}, '${escapeHtml(fullName).replace(/'/g, "\'")}', true)">
                        <i class="fa-solid fa-user-xmark mr-1"></i> Remove Account
                    </button>
                </div>
            </div>
        </div>
        `;
    } else {
        bodyHtml += `
            <div class="alert admin-alert-success mb-2">
                <div class="d-flex align-items-start">
                    <i class="fa-solid fa-circle-check fa-lg text-success mr-2 mt-1"></i>
                    <div>
                        <strong class="alert-heading">Safe to Delete: Zero Historical Dependencies</strong>
                        <p class="mb-0 mt-1 small">This account has no linked attendance records, timetable entries, substitutions, or support tickets. Permanent deletion is safe and permitted.</p>
                    </div>
                </div>
            </div>

            <div class="alert alert-danger py-2 small mb-3">
                <i class="fa-solid fa-triangle-exclamation mr-1"></i>
                <strong>Warning:</strong> Permanent deletion completely purges user credentials and profiles from the database. This action cannot be undone.
            </div>

            <div class="modal-actions mt-4 d-flex justify-content-between align-items-center">
                <div>
                    ${isActive ? `
                        <button type="button" class="btn btn-outline-warning btn-sm" onclick="executeAccountLifecycleAction('${targetType}', ${id}, 'deactivate', '${escapeHtml(fullName).replace(/'/g, "\'")}')">
                            <i class="fa-solid fa-ban mr-1"></i> Deactivate Instead
                        </button>
                    ` : ''}
                </div>
                <div class="d-flex gap-2">
                    <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                    <button type="button" class="btn btn-danger font-weight-bold" id="btnLifecycleAction" onclick="executeAccountRemoval('${targetType}', ${id}, '${escapeHtml(fullName).replace(/'/g, "\'")}', false)">
                        <i class="fa-solid fa-trash mr-1"></i> Permanently Erase Account
                    </button>
                </div>
            </div>
        </div>
        `;
    }

    document.getElementById('modalBody').innerHTML = bodyHtml;
}

async function executeAccountLifecycleAction(targetType, id, action, fullName) {
    const btn = document.getElementById('btnLifecycleAction');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Processing...';
    }

    let url = '';
    if (targetType === 'hod') {
        url = `/api/v1/admin/hod-accounts/${id}/${action === 'deactivate' ? 'deactivate' : 'enable'}`;
    } else if (targetType === 'principal') {
        url = `/api/v1/admin/principal-accounts/${id}/${action === 'deactivate' ? 'deactivate' : 'enable'}`;
    } else if (targetType === 'faculty') {
        url = `/api/v1/admin/faculty/${id}/${action === 'deactivate' ? 'disable' : 'enable'}`;
    } else if (targetType === 'student') {
        url = `/api/v1/admin/students/${id}/${action === 'deactivate' ? 'disable' : 'enable'}`;
    } else {
        url = `/api/v1/admin/users/${id}/${action === 'deactivate' ? 'deactivate' : 'enable'}`;
    }

    try {
        const res = await apiFetch(url, { method: 'POST' });
        showToast(res.message || `Account ${action === 'deactivate' ? 'deactivated' : 'reactivated'} successfully`, "success");
        closeAdminModal();
        refreshTargetAccountTable(targetType);
    } catch (err) {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = `<i class="fa-solid fa-triangle-exclamation mr-1"></i> Retry ${action === 'deactivate' ? 'Deactivation' : 'Reactivation'}`;
        }
        showToast(err.message || `Failed to ${action} account`, "danger");
    }
}

async function executeAccountRemoval(targetType, id, fullName, hasHistorical) {
    const btn = document.getElementById('btnLifecycleAction');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Processing Removal...';
    }

    let url = '';
    if (targetType === 'hod') {
        url = `/api/v1/admin/hod-accounts/${id}`;
    } else if (targetType === 'principal') {
        url = `/api/v1/admin/principal-accounts/${id}`;
    } else if (targetType === 'faculty') {
        url = `/api/v1/admin/faculty/${id}`;
    } else if (targetType === 'student') {
        url = `/api/v1/admin/students/${id}`;
    } else {
        url = `/api/v1/admin/users/${id}`;
    }

    try {
        const res = await apiFetch(url, { method: 'DELETE' });
        showToast(res.message || `Account for '${fullName}' removed successfully.`, "success");
        closeAdminModal();
        refreshTargetAccountTable(targetType);
        if (typeof loadDashboardStats === 'function') {
            loadDashboardStats();
        }
    } catch (err) {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-triangle-exclamation mr-1"></i> Retry Removal';
        }
        showToast(err.message || "Failed to remove account", "danger");
    }
}

async function executeAccountPermanentDelete(targetType, id, fullName) {
    return executeAccountRemoval(targetType, id, fullName, false);
}

function refreshTargetAccountTable(targetType) {
    if (targetType === 'hod') {
        loadHodManagementTab();
    } else if (targetType === 'principal') {
        loadPrincipalManagementTab();
    } else if (targetType === 'faculty') {
        if (typeof loadFaculty === 'function') loadFaculty();
    } else if (targetType === 'student') {
        if (typeof loadStudents === 'function') loadStudents();
    } else {
        if (typeof loadUsers === 'function') loadUsers();
    }
}

function confirmDeleteHod(userId, fullName, empId) {
    openAccountDeletionDialog({ targetType: 'hod', id: userId, fullName: fullName, identifier: empId, role: 'HOD' });
}

function confirmDeletePrincipal(userId, fullName, empId) {
    openAccountDeletionDialog({ targetType: 'principal', id: userId, fullName: fullName, identifier: empId, role: 'PRINCIPAL' });
}

// HOD and Principal Profile Edit Modals
async function openEditHodModal(userId) {
    openAdminModal("Edit HOD Profile", '<div class="p-4 text-center"><i class="fa-solid fa-spinner fa-spin fa-2x text-primary"></i><p class="mt-2 text-muted">Loading HOD details...</p></div>');
    try {
        const hod = await apiFetch(`/api/v1/admin/hod-accounts/${userId}`);
        const body = `
            <form id="editHodForm" onsubmit="event.preventDefault(); saveEditHod(${userId});">
                <div class="row g-2 mb-3">
                    <div class="col-md-6 form-group">
                        <label class="form-label font-weight-bold">Username</label>
                        <input type="text" class="form-control" value="${escapeHtml(hod.username)}" disabled readonly style="background: #f1f5f9;">
                    </div>
                    <div class="col-md-6 form-group">
                        <label class="form-label font-weight-bold">Employee ID</label>
                        <input type="text" class="form-control" value="${escapeHtml(hod.employee_id || '')}" disabled readonly style="background: #f1f5f9;">
                    </div>
                </div>
                <div class="form-group mb-3">
                    <label class="form-label font-weight-bold">Full Name *</label>
                    <input type="text" id="editHodFullName" class="form-control" required value="${escapeHtml(hod.full_name || '')}">
                </div>
                <div class="form-group mb-3">
                    <label class="form-label font-weight-bold">Department *</label>
                    <input type="text" id="editHodDepartment" class="form-control" required value="${escapeHtml(hod.department || '')}">
                </div>
                <div class="row g-2 mb-3">
                    <div class="col-md-6 form-group">
                        <label class="form-label font-weight-bold">Email</label>
                        <input type="email" id="editHodEmail" class="form-control" value="${escapeHtml(hod.email || '')}">
                    </div>
                    <div class="col-md-6 form-group">
                        <label class="form-label font-weight-bold">Phone</label>
                        <input type="text" id="editHodPhone" class="form-control" value="${escapeHtml(hod.phone || '')}">
                    </div>
                </div>
                <div class="modal-actions mt-4 text-right">
                    <button type="button" class="btn btn-secondary mr-2" onclick="closeAdminModal()">Cancel</button>
                    <button type="submit" class="btn btn-primary" id="btnSaveHod">
                        <i class="fa-solid fa-floppy-disk mr-1"></i> Save Changes
                    </button>
                </div>
            </form>
        `;
        openAdminModal(`Edit HOD Profile — ${escapeHtml(hod.full_name || hod.username)}`, body);
    } catch (err) {
        showToast(err.message || "Failed to load HOD profile", "danger");
        closeAdminModal();
    }
}

async function saveEditHod(userId) {
    const btn = document.getElementById('btnSaveHod');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Saving...';
    }
    const payload = {
        full_name: document.getElementById('editHodFullName').value.trim(),
        department: document.getElementById('editHodDepartment').value.trim(),
        email: document.getElementById('editHodEmail').value.trim() || null,
        phone: document.getElementById('editHodPhone').value.trim() || null,
    };
    try {
        const res = await apiFetch(`/api/v1/admin/hod-accounts/${userId}`, {
            method: 'PUT',
            body: JSON.stringify(payload)
        });
        showToast(res.message || "HOD profile updated successfully", "success");
        closeAdminModal();
        loadHodManagementTab();
    } catch (err) {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-floppy-disk mr-1"></i> Save Changes';
        }
        showToast(err.message || "Failed to update HOD profile", "danger");
    }
}

async function openEditPrincipalModal(userId) {
    openAdminModal("Edit Principal Profile", '<div class="p-4 text-center"><i class="fa-solid fa-spinner fa-spin fa-2x text-primary"></i><p class="mt-2 text-muted">Loading Principal details...</p></div>');
    try {
        const prin = await apiFetch(`/api/v1/admin/principal-accounts/${userId}`);
        const body = `
            <form id="editPrinForm" onsubmit="event.preventDefault(); saveEditPrincipal(${userId});">
                <div class="row g-2 mb-3">
                    <div class="col-md-6 form-group">
                        <label class="form-label font-weight-bold">Username</label>
                        <input type="text" class="form-control" value="${escapeHtml(prin.username)}" disabled readonly style="background: #f1f5f9;">
                    </div>
                    <div class="col-md-6 form-group">
                        <label class="form-label font-weight-bold">Employee ID</label>
                        <input type="text" class="form-control" value="${escapeHtml(prin.employee_id || '')}" disabled readonly style="background: #f1f5f9;">
                    </div>
                </div>
                <div class="form-group mb-3">
                    <label class="form-label font-weight-bold">Full Name *</label>
                    <input type="text" id="editPrinFullName" class="form-control" required value="${escapeHtml(prin.full_name || '')}">
                </div>
                <div class="form-group mb-3">
                    <label class="form-label font-weight-bold">Institution / Campus *</label>
                    <input type="text" id="editPrinInstitution" class="form-control" required value="${escapeHtml(prin.institution || 'Main Campus')}">
                </div>
                <div class="row g-2 mb-3">
                    <div class="col-md-6 form-group">
                        <label class="form-label font-weight-bold">Email</label>
                        <input type="email" id="editPrinEmail" class="form-control" value="${escapeHtml(prin.email || '')}">
                    </div>
                    <div class="col-md-6 form-group">
                        <label class="form-label font-weight-bold">Phone</label>
                        <input type="text" id="editPrinPhone" class="form-control" value="${escapeHtml(prin.phone || '')}">
                    </div>
                </div>
                <div class="modal-actions mt-4 text-right">
                    <button type="button" class="btn btn-secondary mr-2" onclick="closeAdminModal()">Cancel</button>
                    <button type="submit" class="btn btn-primary" id="btnSavePrin">
                        <i class="fa-solid fa-floppy-disk mr-1"></i> Save Changes
                    </button>
                </div>
            </form>
        `;
        openAdminModal(`Edit Principal Profile — ${escapeHtml(prin.full_name || prin.username)}`, body);
    } catch (err) {
        showToast(err.message || "Failed to load Principal profile", "danger");
        closeAdminModal();
    }
}

async function saveEditPrincipal(userId) {
    const btn = document.getElementById('btnSavePrin');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Saving...';
    }
    const payload = {
        full_name: document.getElementById('editPrinFullName').value.trim(),
        institution: document.getElementById('editPrinInstitution').value.trim(),
        email: document.getElementById('editPrinEmail').value.trim() || null,
        phone: document.getElementById('editPrinPhone').value.trim() || null,
    };
    try {
        const res = await apiFetch(`/api/v1/admin/principal-accounts/${userId}`, {
            method: 'PUT',
            body: JSON.stringify(payload)
        });
        showToast(res.message || "Principal profile updated successfully", "success");
        closeAdminModal();
        loadPrincipalManagementTab();
    } catch (err) {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-floppy-disk mr-1"></i> Save Changes';
        }
        showToast(err.message || "Failed to update Principal profile", "danger");
    }
}


// ─────────────────────────────────────────────────────────────────────────────
// Real-Time In-App Support Message Notifications & Badges
// ─────────────────────────────────────────────────────────────────────────────

window.activeSupportPopupKeys = window.activeSupportPopupKeys || new Set();

function reloadOpenTicketModalIfMatches(ticketId) {
    if (!ticketId) return;
    const modal = document.getElementById('adminModal');
    if (modal && !modal.classList.contains('hidden') && window.currentlyOpenSupportTicketId == ticketId) {
        console.log(`[Admin] Live refreshing open support modal for ticket #${ticketId}`);
        openTicketDetailModal(ticketId);
    }
}

async function loadSupportTicketBadge() {
    if (!window.currentAdminUser) return;
    const seq = ++adminBadgeRequestSeq;
    try {
        const [ticketsRes, countsRes, notifsRes] = await Promise.allSettled([
            apiFetch('/api/v1/admin/support-tickets'),
            apiFetch('/api/v1/notifications/unread-count'),
            apiFetch('/api/v1/notifications/history?limit=15')
        ]);
        if (seq !== adminBadgeRequestSeq) return;
        
        const ticketsData = ticketsRes.status === 'fulfilled' ? ticketsRes.value : null;
        const tickets = (ticketsData && ticketsData.tickets) ? ticketsData.tickets : (ticketsData || []);
        const countsData = (countsRes.status === 'fulfilled' && countsRes.value && typeof countsRes.value === 'object')
            ? countsRes.value
            : null;
        const notifs = (notifsRes.status === 'fulfilled' && Array.isArray(notifsRes.value)) ? notifsRes.value : [];
        
        let ticketUnread = 0;
        tickets.forEach(t => {
            ticketUnread += (t.unread_messages || t.unread_hod_messages || 0);
        });

        // 1. Sidebar support inbox badge (strictly support tickets)
        const badge = document.getElementById('unreadTicketsBadge');
        if (badge) {
            if (ticketUnread > 0) {
                badge.style.display = 'inline-block';
                badge.innerText = ticketUnread;
            } else {
                badge.style.display = 'none';
                badge.innerText = '0';
            }
        }

        // 2-4. Notification badges strictly reflect authoritative SQL unread_count (never combined with ticketUnread and never capped by history?limit=...)
        if (countsData && typeof countsData.unread_count === 'number') {
            applyAdminNotificationCounts(countsData);
        }

        renderHeaderNotificationList(tickets, notifs);
    } catch (e) {
        console.warn('[Badge] Error updating support ticket badge:', e);
    }
}

function renderHeaderNotificationList(tickets, notifs = []) {
    const listEl = document.getElementById('headerNotifList');
    if (!listEl) return;

    const unreadTickets = (tickets || []).filter(t => (t.unread_messages || t.unread_hod_messages || 0) > 0);
    const unreadNotifs = (notifs || []).filter(n => !n.is_read);

    if (unreadTickets.length === 0 && unreadNotifs.length === 0) {
        listEl.innerHTML = '<div class="text-center text-muted py-3 small"><i class="fa-solid fa-check-circle mr-1 text-success"></i> All notifications caught up</div>';
        return;
    }

    let itemsHtml = '';

    // Render unread tickets
    unreadTickets.slice(0, 3).forEach(t => {
        const dateStr = t.updated_at ? new Date(t.updated_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '';
        itemsHtml += `
            <div class="notif-dropdown-item unread" onclick="switchTab('support-tickets'); openTicketDetailModal(${t.id}); closeHeaderNotifications();">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <strong style="color: #60a5fa; font-size: 12px;">${escapeHtml(t.ticket_number)}</strong>
                    <small style="color: #94a3b8; font-size: 10px;">${dateStr}</small>
                </div>
                <div style="color: #f1f5f9; font-size: 12px; font-weight: 600;">${escapeHtml(t.title)}</div>
                <div style="color: #94a3b8; font-size: 11px; display: flex; justify-content: space-between;">
                    <span><i class="fa-solid fa-user mr-1"></i> ${escapeHtml(t.creator_name || t.creator_role)}</span>
                    <span class="badge badge-warning" style="font-size: 9px;">${t.unread_messages || t.unread_hod_messages} new</span>
                </div>
            </div>
        `;
    });

    // Render unread notifications
    unreadNotifs.slice(0, 5).forEach(n => {
        const dt = parseIsoUtc(n.created_at);
        const timeStr = dt ? dt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '';
        itemsHtml += `
            <div class="notif-dropdown-item unread" onclick="switchTab('notifications'); scrollToAdminInbox(); closeHeaderNotifications();">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <strong style="color: #38bdf8; font-size: 11px;"><i class="fa-solid fa-bell mr-1"></i>${escapeHtml(n.notification_type || 'ALERT')}</strong>
                    <small style="color: #94a3b8; font-size: 10px;">${timeStr}</small>
                </div>
                <div style="color: #f1f5f9; font-size: 12px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${escapeHtml(n.title)}</div>
                <div style="color: #94a3b8; font-size: 11px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${escapeHtml(n.body)}</div>
            </div>
        `;
    });

    listEl.innerHTML = itemsHtml;
}

function toggleHeaderNotifications() {
    const dropdown = document.getElementById('headerNotifDropdown');
    if (!dropdown) return;
    dropdown.classList.toggle('hidden');
    if (!dropdown.classList.contains('hidden')) {
        loadSupportTicketBadge();
    }
}

function closeHeaderNotifications() {
    const dropdown = document.getElementById('headerNotifDropdown');
    if (dropdown) dropdown.classList.add('hidden');
}

// Close dropdown on outside click
document.addEventListener('click', (e) => {
    const bellBtn = document.getElementById('headerNotifBellBtn');
    const dropdown = document.getElementById('headerNotifDropdown');
    if (!bellBtn || !dropdown) return;
    if (!bellBtn.contains(e.target) && !dropdown.contains(e.target)) {
        dropdown.classList.add('hidden');
    }
});

function showSupportMessagePopup(evt) {
    if (!evt) return;

    // 1. Deduplication Check
    const popupKey = evt.message_id ? `msg_${evt.message_id}` : `evt_${evt.ticket_id || evt.entity_id}_${evt.id || evt.timestamp || Date.now()}`;
    if (window.activeSupportPopupKeys.has(popupKey)) {
        console.log(`[AdminPopup] Duplicate event suppressed for key: ${popupKey}`);
        return;
    }
    // Also check DOM
    if (document.querySelector(`.support-popup-notification[data-key="${popupKey}"]`)) {
        return;
    }
    window.activeSupportPopupKeys.add(popupKey);

    // 2. Filter: Do not show popup to the sender themselves
    if (window.currentAdminUser) {
        const myId = String(window.currentAdminUser.id);
        const myUsername = (window.currentAdminUser.username || '').toLowerCase();
        if (evt.sender_id && String(evt.sender_id) === myId) {
            console.log('[AdminPopup] Suppressed for sender session.');
            return;
        }
        if (evt.sender_name && evt.sender_name.toLowerCase() === myUsername) {
            console.log('[AdminPopup] Suppressed for sender username match.');
            return;
        }
        if (evt.user_id && String(evt.user_id) !== myId && String(evt.user_id) !== 'all') {
            console.log(`[AdminPopup] Targeted to user ${evt.user_id}, skipping for user ${myId}`);
            return;
        }
    }

    // 3. Extract Fields
    const ticketId = evt.ticket_id || evt.entity_id;
    const ticketNum = evt.ticket_number || (ticketId ? `Ticket #${ticketId}` : '');
    const sender = evt.sender_name || (evt.sender_role ? `${evt.sender_role}` : 'Super Admin');
    const title = evt.ticket_title || evt.title || 'Support Notification';
    const rawMsg = evt.message || evt.body || 'A new support message has been received.';
    const msgPreview = rawMsg.length > 150 ? (rawMsg.substring(0, 150) + '...') : rawMsg;

    // 4. Ensure container exists
    let container = document.getElementById('supportPopupContainer');
    if (!container) {
        container = document.createElement('div');
        container.id = 'supportPopupContainer';
        container.className = 'support-popup-container';
        document.body.appendChild(container);
    }

    // 5. Build and inject popup card
    const popup = document.createElement('div');
    popup.className = 'support-popup-notification';
    popup.dataset.key = popupKey;
    popup.innerHTML = `
        <div class="support-popup-header">
            <div class="support-popup-sender">
                <span class="support-popup-sender-badge"><i class="fa-solid fa-headset"></i> ${escapeHtml(sender)}</span>
                <small style="color: #94a3b8; font-size: 11px;">Just now</small>
            </div>
            <button type="button" class="support-popup-close" title="Dismiss" onclick="dismissSupportPopup(this)">×</button>
        </div>
        <h5 class="support-popup-title">
            <i class="fa-solid fa-envelope-open-text text-primary"></i> ${escapeHtml(ticketNum ? (ticketNum + ' — ' + title) : title)}
        </h5>
        <p class="support-popup-message">${escapeHtml(msgPreview)}</p>
        <div class="support-popup-actions">
            <button type="button" class="support-popup-btn-dismiss" onclick="dismissSupportPopup(this)">Dismiss</button>
            <button type="button" class="support-popup-btn-open" onclick="openSupportFromPopup(${ticketId}, this)">
                <i class="fa-solid fa-comments"></i> Open Conversation
            </button>
        </div>
        <div class="support-popup-progress"></div>
    `;

    container.appendChild(popup);

    // 6. Sound / Desktop Notification API
    if (window.Notification && Notification.permission === 'granted') {
        try {
            new Notification(`Support: ${ticketNum || sender}`, {
                body: `${title}: ${msgPreview}`,
                icon: '/static/favicon.ico'
            });
        } catch (e) {}
    }

    // 7. Auto-dismiss after 15 seconds
    const timer = setTimeout(() => {
        if (popup && popup.parentElement) {
            popup.classList.add('dismissing');
            setTimeout(() => popup.remove(), 250);
        }
    }, 15000);
    popup._dismissTimer = timer;

    // 8. Refresh badge counts
    loadSupportTicketBadge();
}

function dismissSupportPopup(btn) {
    const popup = (btn && btn.classList && btn.classList.contains('support-popup-notification')) ? btn : (btn ? btn.closest('.support-popup-notification') : null);
    if (!popup) return;
    if (popup._dismissTimer) clearTimeout(popup._dismissTimer);
    popup.classList.add('dismissing');
    setTimeout(() => {
        try { popup.remove(); } catch (e) {}
    }, 150);
    // Non-destructive: Does NOT mark read or delete
}

function openSupportFromPopup(ticketId, btn) {
    if (btn) dismissSupportPopup(btn);
    document.querySelectorAll('.support-popup-notification').forEach(p => {
        try { p.remove(); } catch (e) {}
    });
    if (!ticketId) return;
    
    // 1. Navigate to Support Tickets tab
    switchTab('support-tickets');

    // 2. Open specific conversation modal
    openTicketDetailModal(ticketId);
}

// ─────────────────────────────────────────────────────────────────────────────
// Super Admin Support Ticket Creation Workflow
// ─────────────────────────────────────────────────────────────────────────────

async function openNewTicketModal() {
    const body = `
        <form id="newSupportTicketForm" onsubmit="submitNewAdminTicket(event)">
            <div class="form-group mb-3">
                <label class="form-label font-weight-bold">Recipient Account <span class="text-danger">*</span></label>
                <select id="newTicketRecipient" class="form-control" required>
                    <option value="">Select Recipient...</option>
                    <option value="1242" selected>super_admin_tester (Administrator / Test Recipient)</option>
                    <option value="1457">principal (Principal — Institutional Admin)</option>
                    <option value="1463">hod_cse (HOD — Computer Science & Engineering)</option>
                </select>
                <small class="text-muted">Target administrator or departmental head who will receive this message and live popup.</small>
            </div>
            <div class="row g-2 mb-3">
                <div class="col-md-8 form-group">
                    <label class="form-label font-weight-bold">Subject / Title <span class="text-danger">*</span></label>
                    <input type="text" id="newTicketTitle" class="form-control" placeholder="e.g. Infrastructure Maintenance Notice" required>
                </div>
                <div class="col-md-4 form-group">
                    <label class="form-label font-weight-bold">Priority</label>
                    <select id="newTicketPriority" class="form-control">
                        <option value="NORMAL" selected>Normal</option>
                        <option value="HIGH">High</option>
                        <option value="URGENT">Urgent</option>
                        <option value="LOW">Low</option>
                    </select>
                </div>
            </div>
            <div class="form-group mb-3">
                <label class="form-label font-weight-bold">Message Content <span class="text-danger">*</span></label>
                <textarea id="newTicketMessage" class="form-control" rows="4" placeholder="Enter detailed support message or directive..." required style="resize: vertical;"></textarea>
            </div>
            <div class="d-flex justify-content-end gap-2 pt-2 border-top">
                <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                <button type="submit" class="btn btn-primary" id="btnSubmitNewTicket">
                    <i class="fa-solid fa-paper-plane mr-1"></i> Send Support Message
                </button>
            </div>
        </form>
    `;

    openAdminModal("Create Support Message / Admin Directive", body);
}

async function submitNewAdminTicket(e) {
    e.preventDefault();
    const recipientId = document.getElementById('newTicketRecipient').value;
    const title = document.getElementById('newTicketTitle').value.trim();
    const priority = document.getElementById('newTicketPriority').value;
    const message = document.getElementById('newTicketMessage').value.trim();

    if (!recipientId || !title || !message) {
        showToast("Please fill all required fields", "warning");
        return;
    }

    const btn = document.getElementById('btnSubmitNewTicket');
    btn.disabled = true;
    btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Sending...';

    try {
        const res = await apiFetch('/api/v1/admin/support-tickets', {
            method: 'POST',
            body: JSON.stringify({
                recipient_user_id: parseInt(recipientId),
                title: title,
                message: message,
                priority: priority,
                category: 'Administrative Support'
            })
        });

        showToast(res.message || "Support message dispatched successfully", "success");
        closeAdminModal();
        loadSupportTicketsTab();
        loadSupportTicketBadge();
    } catch (err) {
        btn.disabled = false;
        btn.innerHTML = '<i class="fa-solid fa-paper-plane mr-1"></i> Send Support Message';
        showToast(err.message || "Failed to dispatch support message", "danger");
    }
}
