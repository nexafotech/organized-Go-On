import os

js_path = "app/static/js/admin_app.js"
with open(js_path, "r", encoding="utf-8") as f:
    js_content = f.read()

# 1. Update titleMap
title_target = "'hod-management': 'Head of Department (HOD) Accounts & Department Scoping',"
title_replacement = """'principal-management': 'Principal Accounts & Institutional Provisioning',
        'hod-management': 'Head of Department (HOD) Accounts & Department Scoping',"""

if title_target in js_content:
    js_content = js_content.replace(title_target, title_replacement, 1)
    print("titleMap updated!")
else:
    print("Warning: titleMap target not found directly")

# 2. Update switchTab case
switch_target = "case 'hod-management': loadHodManagementTab(); break;"
switch_replacement = """case 'principal-management': loadPrincipalManagementTab(); break;
        case 'hod-management': loadHodManagementTab(); break;"""

if switch_target in js_content:
    js_content = js_content.replace(switch_target, switch_replacement, 1)
    print("switchTab case updated!")
else:
    print("Warning: switchTab target not found directly")

# 3. Add ticketRoleFilter to filterSupportTickets
filter_target = "const deptVal = document.getElementById('ticketDeptFilter')?.value || '';"
filter_replacement = """const deptVal = document.getElementById('ticketDeptFilter')?.value || '';
    const roleVal = document.getElementById('ticketRoleFilter')?.value || '';"""

if filter_target in js_content:
    js_content = js_content.replace(filter_target, filter_replacement, 1)
    print("ticketRoleFilter retrieved in filterSupportTickets!")

# 4. Add matchRole in filter
match_target = "return matchSearch && matchStatus && matchPriority && matchDept;"
match_replacement = """const matchRole = !roleVal || (t.creator_role === roleVal);
        return matchSearch && matchStatus && matchPriority && matchDept && matchRole;"""

if match_target in js_content:
    js_content = js_content.replace(match_target, match_replacement, 1)
    print("matchRole condition added in filterSupportTickets!")

# 5. In renderSupportTicketsTable: enhance requester name with role pill
creator_cell_target = """                <td>
                    <div style="font-weight: 500;">${escapeHtml(t.creator_name || 'HOD')}</div>
                </td>"""

creator_cell_replacement = """                <td>
                    <div style="font-weight: 600; display: flex; align-items: center; gap: 4px;">
                        ${escapeHtml(t.creator_name || 'User')}
                        ${t.creator_role === 'PRINCIPAL' 
                            ? '<span class="badge badge-warning" style="font-size: 10px;"><i class="fa-solid fa-graduation-cap mr-1"></i>Principal</span>' 
                            : '<span class="badge badge-info" style="font-size: 10px;"><i class="fa-solid fa-user-tie mr-1"></i>HOD</span>'}
                    </div>
                    <small class="text-muted">${escapeHtml(t.institution || t.department || '')}</small>
                </td>"""

if creator_cell_target in js_content:
    js_content = js_content.replace(creator_cell_target, creator_cell_replacement, 1)
    print("Creator cell with role pill updated in renderSupportTicketsTable!")

# 6. Append Principal Management Logic at the bottom of admin_app.js
principal_js_code = """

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
                    <div style="font-weight: 600; color: #f8fafc;">${escapeHtml(p.full_name)}</div>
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
                        <button type="button" class="btn btn-sm btn-outline-primary" onclick="openReassignPrincipalModal(${p.id}, '${escapeHtml(p.institution || 'Main Campus')}', '${escapeHtml(p.full_name)}')" title="Reassign Institution">
                            <i class="fa-solid fa-arrow-right-arrow-left"></i> Reassign
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-warning" onclick="openResetPrincipalPwModal(${p.id}, '${escapeHtml(p.username)}')" title="Reset Password">
                            <i class="fa-solid fa-key"></i> Reset PW
                        </button>
                        <button type="button" class="btn btn-sm ${p.is_active ? 'btn-outline-danger' : 'btn-outline-success'}" onclick="togglePrincipalActive(${p.id})" title="${p.is_active ? 'Deactivate' : 'Activate'}">
                            <i class="fa-solid ${p.is_active ? 'fa-ban' : 'fa-check'}"></i>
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
                alert(`Principal Account Created Successfully!\n\nUsername: ${res.username}\nTemporary Password: ${res.temporary_password}\nInstitution: ${res.institution}\n\nPlease securely share these credentials with the Principal.`);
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
                alert(`Password Reset Successful for ${username}!\n\nNew Temporary Password: ${res.temporary_password}\n\nThe Principal will be required to change it on their next login.`);
            }
        } catch (err) {
            btn.disabled = false;
            showToast(err.message || "Failed to reset password", "danger");
        }
    });
}
"""

js_content += principal_js_code

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_content)
print("Saved admin_app.js successfully!")
