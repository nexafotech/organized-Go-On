# patch_admin_app_hod_audit.py
import re

with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add getCookie and getAuthToken, update apiFetch
cookie_and_token_helpers = """// Helper for reading cookies
function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return decodeURIComponent(parts.pop().split(';').shift().trim());
    return null;
}

// Resilient auth token resolution across localStorage, sessionStorage, and cookies
function getAuthToken() {
    return localStorage.getItem('access_token') ||
           localStorage.getItem('token') ||
           sessionStorage.getItem('token') ||
           sessionStorage.getItem('access_token') ||
           getCookie('am_token') ||
           getCookie('attendance_session') ||
           '';
}

// Helper API Fetcher reusing existing session auth
async function apiFetch(url, options = {}) {
    const defaultHeaders = {
        'Accept': 'application/json',
        'Content-Type': 'application/json'
    };

    if (options.body instanceof FormData) {
        delete defaultHeaders['Content-Type'];
    }

    // Include bearer token if stored
    const token = getAuthToken();
    if (token) {
        defaultHeaders['Authorization'] = `Bearer ${token}`;
        if (!localStorage.getItem('access_token')) {
            try { localStorage.setItem('access_token', token); } catch (e) {}
        }
    }
"""

# Replace old apiFetch header
api_fetch_pattern = re.compile(
    r"// Helper API Fetcher reusing existing session auth\s+async function apiFetch\(url,\s*options\s*=\s*\{\}\)\s*\{.*?"
    r"const token = localStorage\.getItem\('access_token'\);\s+if \(token\) \{\s+defaultHeaders\['Authorization'\] = `Bearer \$\{token\}`;\s+\}",
    re.DOTALL
)

assert api_fetch_pattern.search(content) is not None, "apiFetch pattern not found"
content = api_fetch_pattern.sub(cookie_and_token_helpers.strip(), content, count=1)
print("1. Successfully updated apiFetch with resilient token resolution.")

# 2. Update exportAdminPage token retrieval
content = content.replace(
    "const token = localStorage.getItem('access_token');\n\n        const headers = { 'Accept': fmt === 'excel'",
    "const token = getAuthToken();\n\n        const headers = { 'Accept': fmt === 'excel'"
)
content = content.replace(
    "const token = localStorage.getItem('access_token');\r\n\r\n        const headers = { 'Accept': fmt === 'excel'",
    "const token = getAuthToken();\r\n\r\n        const headers = { 'Accept': fmt === 'excel'"
)
print("2. Successfully updated exportAdminPage token resolution.")

# 3. Add cases in collectPageExportParams
collect_export_cases = """        case 'advisors': {
            const s = document.getElementById('advisorsSearchInput')?.value?.trim();
            const st = document.getElementById('advisorsStatusFilter')?.value;
            if (s) params.append('search', s);
            if (st && st !== 'all') params.append('status', st);
            break;
        }
        case 'hod-management':
        case 'hod_management': {
            const s = document.getElementById('hodSearchInput')?.value?.trim();
            const d = document.getElementById('hodDeptFilter')?.value?.trim();
            if (s) params.append('search', s);
            if (d) params.append('department', d);
            break;
        }
        case 'principal-management':
        case 'principal_management': {
            const s = document.getElementById('principalSearchInput')?.value?.trim();
            if (s) params.append('search', s);
            break;
        }
        case 'support-tickets':
        case 'support_tickets': {
            const s = document.getElementById('ticketSearchInput')?.value?.trim();
            const st = document.getElementById('ticketStatusFilter')?.value?.trim();
            const pr = document.getElementById('ticketPriorityFilter')?.value?.trim();
            const dp = document.getElementById('ticketDeptFilter')?.value?.trim();
            if (s) params.append('search', s);
            if (st) params.append('status', st);
            if (pr) params.append('priority', pr);
            if (dp) params.append('department', dp);
            break;
        }"""

old_advisor_case_pattern = re.compile(
    r"case 'advisors':\s*\{\s*const s = document\.getElementById\('advisorsSearchInput'\)\?\.value\?\.trim\(\);\s*"
    r"const st = document\.getElementById\('advisorsStatusFilter'\)\?\.value;\s*"
    r"if \(s\) params\.append\('search', s\);\s*"
    r"if \(st && st !== 'all'\) params\.append\('status', st\);\s*break;\s*\}",
    re.DOTALL
)

assert old_advisor_case_pattern.search(content) is not None, "Advisor case pattern not found"
content = old_advisor_case_pattern.sub(collect_export_cases, content, count=1)
print("3. Successfully updated collectPageExportParams with HOD/Principal/Tickets filters.")

# 4. Replace HOD Tab implementation: loadHodManagementTab, renderHodTable, openCreateHodModal, openReassignHodModal
hod_tab_replacement = """async function loadHodManagementTab() {
    const tbody = document.querySelector('#hodAccountsTable tbody');
    try {
        if (tbody) {
            tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading HOD accounts...</td></tr>';
        }

        const [hodsRes, filterRes] = await Promise.allSettled([
            apiFetch('/api/v1/admin/hod-accounts'),
            apiFetch('/api/v1/admin/accountability/filter-options')
        ]);

        if (hodsRes.status === 'rejected') {
            throw hodsRes.reason;
        }

        cachedHods = hodsRes.value || [];

        // Department filter dropdown: include all institutional departments + any existing HOD depts
        const deptFilter = document.getElementById('hodDeptFilter');
        if (deptFilter) {
            const currentVal = deptFilter.value;
            const allDepts = new Set();
            if (filterRes.status === 'fulfilled' && filterRes.value && Array.isArray(filterRes.value.departments)) {
                filterRes.value.departments.forEach(d => { if (d && d.trim()) allDepts.add(d.trim()); });
            }
            cachedHods.forEach(h => {
                if (h.department && h.department.trim()) allDepts.add(h.department.trim());
            });

            const sortedDepts = Array.from(allDepts).sort();
            deptFilter.innerHTML = '<option value="">All Departments</option>' +
                sortedDepts.map(d => `<option value="${escapeHtml(d)}" ${d === currentVal ? 'selected' : ''}>${escapeHtml(d)}</option>`).join('');
        }

        renderHodTable();
    } catch (e) {
        console.error('Error loading HOD accounts:', e);
        if (tbody) {
            tbody.innerHTML = `<tr><td colspan="8" class="text-center text-danger py-4">
                <i class="fa-solid fa-triangle-exclamation mr-2"></i> Failed to load HOD accounts: ${escapeHtml(e.message || "Request failed")}<br>
                <button type="button" class="btn btn-sm btn-outline-primary mt-2" onclick="loadHodManagementTab()">
                    <i class="fa-solid fa-rotate mr-1"></i> Retry
                </button>
            </td></tr>`;
        }
        showToast(e.message || "Failed to load HOD accounts", "danger");
    }
}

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
                    <div style="font-weight: 600; color: #f8fafc;">${escapeHtml(h.full_name)}</div>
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
                alert(`HOD Account Created Successfully!\\n\\nUsername: ${res.username}\\nTemporary Password: ${res.temporary_password}\\nDepartment: ${res.department}\\n\\nPlease securely share these credentials with the HOD.`);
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
}"""

hod_block_pattern = re.compile(
    r"async function loadHodManagementTab\(\)\s*\{.*?"
    r"// ─+\s*\n\s*// 2\. Super Admin Support Inbox",
    re.DOTALL
)

assert hod_block_pattern.search(content) is not None, "HOD block pattern not found"
content = hod_block_pattern.sub(hod_tab_replacement + "\n\n// ─────────────────────────────────────────────────────────────────────────────\n// 2. Super Admin Support Inbox", content, count=1)
print("4. Successfully updated HOD Management Tab logic.")

with open('app/static/js/admin_app.js', 'w', encoding='utf-8') as f:
    f.write(content)

print("ALL PATCHES APPLIED TO admin_app.js SUCCESSFULLY!")
