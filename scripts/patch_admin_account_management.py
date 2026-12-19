import re

with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    js = f.read()

# 1. Update Users Table actions
old_user_actions = """                        <button class="btn btn-sm ${u.is_active ? 'btn-outline-danger' : 'btn-outline-success'}" onclick="toggleUserActive(${u.id}, ${u.is_active})" title="${u.is_active ? 'Disable Account' : 'Enable Account'}">
                            <i class="fa-solid ${u.is_active ? 'fa-user-slash' : 'fa-user-check'}"></i>
                        </button>
                        <button class="btn btn-sm btn-outline-warning" onclick="openResetUserPasswordModal(${u.id}, '${escapeHtml(u.username)}')" title="Reset Password">
                            <i class="fa-solid fa-key"></i>
                        </button>
                    </div>"""

new_user_actions = """                        <button class="btn btn-sm ${u.is_active ? 'btn-outline-danger' : 'btn-outline-success'}" onclick="confirmToggleUserActive(${u.id}, ${u.is_active}, '${escapeHtml(u.username)}')" title="${u.is_active ? 'Disable Account' : 'Enable Account'}">
                            <i class="fa-solid ${u.is_active ? 'fa-user-slash' : 'fa-user-check'}"></i>
                        </button>
                        <button class="btn btn-sm btn-outline-warning" onclick="openResetUserPasswordModal(${u.id}, '${escapeHtml(u.username)}')" title="Reset Password">
                            <i class="fa-solid fa-key"></i>
                        </button>
                        <button class="btn btn-sm btn-outline-danger" onclick="confirmDeleteUser(${u.id}, '${escapeHtml(u.username)}', '${u.role}')" title="Delete Account">
                            <i class="fa-solid fa-trash"></i>
                        </button>
                    </div>"""

# 2. Update Edit User Role Dropdown
old_role_select = """                <select id="editUsrRole" class="form-control">
                    <option value="ADMIN" ${user.role === 'ADMIN' ? 'selected' : ''}>ADMIN</option>
                    <option value="FACULTY" ${user.role === 'FACULTY' ? 'selected' : ''}>FACULTY</option>
                    <option value="STUDENT" ${user.role === 'STUDENT' ? 'selected' : ''}>STUDENT</option>
                </select>"""

new_role_select = """                <select id="editUsrRole" class="form-control">
                    <option value="ADMIN" ${user.role === 'ADMIN' ? 'selected' : ''}>ADMIN</option>
                    <option value="FACULTY" ${user.role === 'FACULTY' ? 'selected' : ''}>FACULTY</option>
                    <option value="STUDENT" ${user.role === 'STUDENT' ? 'selected' : ''}>STUDENT</option>
                    <option value="HOD" ${user.role === 'HOD' ? 'selected' : ''}>HOD</option>
                    <option value="PRINCIPAL" ${user.role === 'PRINCIPAL' ? 'selected' : ''}>PRINCIPAL</option>
                </select>"""

# 3. Update HOD Table actions
old_hod_actions = """                    <div class="d-flex gap-1">
                        <button type="button" class="btn btn-sm btn-outline-primary" onclick="openReassignHodModal(${h.user_id}, '${escapeHtml(h.department)}', '${escapeHtml(h.full_name)}')" title="Reassign Department">
                            <i class="fa-solid fa-arrow-right-arrow-left"></i> Reassign
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-warning" onclick="openResetUserPwModal(${h.user_id}, '${escapeHtml(h.username)}')" title="Reset Password">
                            <i class="fa-solid fa-key"></i> Reset PW
                        </button>
                    </div>"""

new_hod_actions = """                    <div class="d-flex gap-1">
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
                    </div>"""

# 4. Update Principal Table actions
old_prin_actions = """                    <div class="d-flex gap-1">
                        <button type="button" class="btn btn-sm btn-outline-primary" onclick="openReassignPrincipalModal(${p.id}, '${escapeHtml(p.institution || 'Main Campus')}', '${escapeHtml(p.full_name)}')" title="Reassign Institution">
                            <i class="fa-solid fa-arrow-right-arrow-left"></i> Reassign
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-warning" onclick="openResetPrincipalPwModal(${p.id}, '${escapeHtml(p.username)}')" title="Reset Password">
                            <i class="fa-solid fa-key"></i> Reset PW
                        </button>
                        <button type="button" class="btn btn-sm ${p.is_active ? 'btn-outline-danger' : 'btn-outline-success'}" onclick="togglePrincipalActive(${p.id})" title="${p.is_active ? 'Deactivate' : 'Activate'}">
                            <i class="fa-solid ${p.is_active ? 'fa-ban' : 'fa-check'}"></i>
                        </button>
                    </div>"""

new_prin_actions = """                    <div class="d-flex gap-1">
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
                    </div>"""

# Normalize CRLF / LF for comparison
def safe_replace(source, old, new):
    source_norm = source.replace('\r\n', '\n')
    old_norm = old.replace('\r\n', '\n')
    new_norm = new.replace('\r\n', '\n')
    if old_norm in source_norm:
        res = source_norm.replace(old_norm, new_norm, 1)
        # Restore CRLF
        return res.replace('\n', '\r\n'), True
    return source, False

js, r1 = safe_replace(js, old_user_actions, new_user_actions)
print(f"Users table actions replaced: {r1}")

js, r2 = safe_replace(js, old_role_select, new_role_select)
print(f"Role select replaced: {r2}")

js, r3 = safe_replace(js, old_hod_actions, new_hod_actions)
print(f"HOD table actions replaced: {r3}")

js, r4 = safe_replace(js, old_prin_actions, new_prin_actions)
print(f"Principal table actions replaced: {r4}")

# Additional helper functions for Users, HODs, and Principals
helper_funcs = """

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
    const body = `
        <div class="confirm-dialog-content">
            <p>Are you sure you want to <strong>permanently delete</strong> user account <strong>${escapeHtml(username)}</strong> (Role: <span class="badge badge-primary">${escapeHtml(role)}</span>, ID: #${userId})?</p>
            <div class="alert alert-danger mt-3" style="font-size: 13px;">
                <i class="fa-solid fa-triangle-exclamation mr-1"></i>
                <strong>Permanent Removal & Safety Policy:</strong>
                <ul class="mb-0 mt-1 pl-3">
                    <li>Deletion is only permitted if this account has no historical attendance, session references, course assignments, or helpdesk tickets.</li>
                    <li>If institutional records exist, the server will reject deletion and you should use <strong>Disable Account</strong> instead.</li>
                    <li>You cannot delete your own administrative session or the last active Super Admin.</li>
                </ul>
            </div>
            <div class="modal-actions mt-4" style="display: flex; justify-content: flex-end; gap: 8px;">
                <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                <button type="button" class="btn btn-danger" id="btnConfirmUserDelete" onclick="executeDeleteUser(${userId})">
                    <i class="fa-solid fa-trash mr-1"></i> Delete User Account
                </button>
            </div>
        </div>
    `;
    openAdminModal(`Delete User Account — ${username}`, body);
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

function confirmDeleteHod(userId, fullName, empId) {
    const body = `
        <div class="confirm-dialog-content">
            <p>Are you sure you want to <strong>permanently delete</strong> the Head of Department account for <strong>${escapeHtml(fullName)}</strong> (<code>${escapeHtml(empId)}</code>)?</p>
            <div class="alert alert-danger mt-3" style="font-size: 13px;">
                <i class="fa-solid fa-triangle-exclamation mr-1"></i>
                <strong>Data Retention & Safety Rules:</strong>
                <ul class="mb-0 mt-1 pl-3">
                    <li>Permanent deletion is only permitted if this account has no historical records (e.g., support tickets, faculty substitutions, class sessions, or course assignments).</li>
                    <li>If institutional records exist, deletion will be blocked server-side and you must use <strong>Deactivate</strong> instead.</li>
                    <li>This action cannot be undone once executed.</li>
                </ul>
            </div>
            <div class="modal-actions mt-4" style="display: flex; justify-content: flex-end; gap: 8px;">
                <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                <button type="button" class="btn btn-danger" id="btnConfirmHodDelete" onclick="executeDeleteHod(${userId})">
                    <i class="fa-solid fa-trash mr-1"></i> Delete HOD Account
                </button>
            </div>
        </div>
    `;
    openAdminModal(`Delete HOD Account — ${fullName}`, body);
}

async function executeDeleteHod(userId) {
    const btn = document.getElementById('btnConfirmHodDelete');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Deleting...';
    }
    try {
        const res = await apiFetch(`/api/v1/admin/hod-accounts/${userId}`, { method: 'DELETE' });
        showToast(res.message || "HOD account deleted successfully", "success");
        closeAdminModal();
        loadHodManagementTab();
    } catch (err) {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-trash mr-1"></i> Delete HOD Account';
        }
        showToast(err.message || "Failed to delete HOD account", "danger");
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

function confirmDeletePrincipal(userId, fullName, empId) {
    const body = `
        <div class="confirm-dialog-content">
            <p>Are you sure you want to <strong>permanently delete</strong> the Principal account for <strong>${escapeHtml(fullName)}</strong> (<code>${escapeHtml(empId)}</code>)?</p>
            <div class="alert alert-danger mt-3" style="font-size: 13px;">
                <i class="fa-solid fa-triangle-exclamation mr-1"></i>
                <strong>Data Retention & Safety Rules:</strong>
                <ul class="mb-0 mt-1 pl-3">
                    <li>Permanent deletion is only permitted if this account has no historical records (e.g., approval requests, published announcements, support tickets).</li>
                    <li>If institutional records exist, deletion will be blocked server-side and you must use <strong>Deactivate</strong> instead.</li>
                    <li>This action cannot be undone once executed.</li>
                </ul>
            </div>
            <div class="modal-actions mt-4" style="display: flex; justify-content: flex-end; gap: 8px;">
                <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                <button type="button" class="btn btn-danger" id="btnConfirmPrinDelete" onclick="executeDeletePrincipal(${userId})">
                    <i class="fa-solid fa-trash mr-1"></i> Delete Principal Account
                </button>
            </div>
        </div>
    `;
    openAdminModal(`Delete Principal Account — ${fullName}`, body);
}

async function executeDeletePrincipal(userId) {
    const btn = document.getElementById('btnConfirmPrinDelete');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Deleting...';
    }
    try {
        const res = await apiFetch(`/api/v1/admin/principal-accounts/${userId}`, { method: 'DELETE' });
        showToast(res.message || "Principal account deleted successfully", "success");
        closeAdminModal();
        loadPrincipalManagementTab();
    } catch (err) {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-trash mr-1"></i> Delete Principal Account';
        }
        showToast(err.message || "Failed to delete Principal account", "danger");
    }
}
"""

import os

# Append helper functions if not present
if "function confirmToggleHodActive" not in js:
    js += helper_funcs
    print("Helper functions appended!")
else:
    print("Helper functions already present!")

tmp_path = 'app/static/js/admin_app.js.tmp'
with open(tmp_path, 'w', encoding='utf-8') as f:
    f.write(js)
os.replace(tmp_path, 'app/static/js/admin_app.js')

print("Patching admin_app.js completed successfully!")
