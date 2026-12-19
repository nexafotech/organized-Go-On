"""
Patch script for admin_app.js to integrate proactive account deletion dialog
and HOD/Principal edit modals.
"""
import os

PATH = "app/static/js/admin_app.js"

with open(PATH, "rb") as f:
    raw_content = f.read()

# Detect line endings
is_crlf = b"\r\n" in raw_content
nl = "\r\n" if is_crlf else "\n"
text = raw_content.decode("utf-8")

# 1. Add Edit button to HOD table actions
old_hod_actions = """                        <button type="button" class="btn btn-sm btn-outline-primary" onclick="openReassignHodModal(${h.user_id}, '${escapeHtml(h.department)}', '${escapeHtml(h.full_name)}')" title="Reassign Department">"""
new_hod_actions = """                        <button type="button" class="btn btn-sm btn-outline-secondary" onclick="openEditHodModal(${h.user_id})" title="Edit Details">
                            <i class="fa-solid fa-pen-to-square"></i> Edit
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-primary" onclick="openReassignHodModal(${h.user_id}, '${escapeHtml(h.department)}', '${escapeHtml(h.full_name)}')" title="Reassign Department">"""

# 2. Add Edit button to Principal table actions
old_prin_actions = """                        <button type="button" class="btn btn-sm btn-outline-primary" onclick="openReassignPrincipalModal(${p.id}, '${escapeHtml(p.institution || 'Main Campus')}', '${escapeHtml(p.full_name)}')" title="Reassign Institution">"""
new_prin_actions = """                        <button type="button" class="btn btn-sm btn-outline-secondary" onclick="openEditPrincipalModal(${p.id})" title="Edit Details">
                            <i class="fa-solid fa-pen-to-square"></i> Edit
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-primary" onclick="openReassignPrincipalModal(${p.id}, '${escapeHtml(p.institution || 'Main Campus')}', '${escapeHtml(p.full_name)}')" title="Reassign Institution">"""

# Normalize newlines for matching
def norm(s):
    return s.replace("\r\n", "\n")

text_norm = norm(text)

if norm(old_hod_actions) in text_norm:
    text_norm = text_norm.replace(norm(old_hod_actions), norm(new_hod_actions), 1)
    print("Patched HOD table actions with Edit button.")
else:
    print("Warning: old_hod_actions not found!")

if norm(old_prin_actions) in text_norm:
    text_norm = text_norm.replace(norm(old_prin_actions), norm(new_prin_actions), 1)
    print("Patched Principal table actions with Edit button.")
else:
    print("Warning: old_prin_actions not found!")

# 3. Replace confirmDeleteHod and confirmDeletePrincipal blocks
target_delete_block = """function confirmDeleteHod(userId, fullName, empId) {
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
}"""

target_delete_prin_block = """function confirmDeletePrincipal(userId, fullName, empId) {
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
}"""

replacement_core = """// =============================================================================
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
                <button type="button" class="btn btn-primary" onclick="openAccountDeletionDialog({ targetType: '${targetType}', id: ${id}, fullName: '${escapeHtml(fullName).replace(/'/g, "\\\\'")}', identifier: '${escapeHtml(identifier).replace(/'/g, "\\\\'")}', role: '${escapeHtml(role).replace(/'/g, "\\\\'")}' })">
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
    const canDelete = diag.can_delete;
    const isActive = diag.is_active;
    const dependencies = diag.dependencies || [];

    let bodyHtml = `
        <div class="account-deletion-dialog">
            <div class="card mb-3 p-3" style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px;">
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
                <strong>Action Prohibited:</strong> You cannot delete or deactivate your own administrative account session.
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
                <strong>Action Prohibited:</strong> Cannot delete or deactivate the last remaining active Administrator account.
            </div>
            <div class="modal-actions mt-4 text-right">
                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Close</button>
            </div>
        </div>
        `;
    } else if (!canDelete) {
        bodyHtml += `
            <div class="alert alert-warning mb-3" style="border-left: 4px solid #f59e0b; background: #fffbeb;">
                <div class="d-flex align-items-start">
                    <i class="fa-solid fa-shield-halved fa-lg text-warning mr-2 mt-1"></i>
                    <div>
                        <strong style="color: #92400e; font-size: 14px;">Institutional Retention Policy: Permanent Deletion Blocked</strong>
                        <p class="mb-2 mt-1 small text-dark">This account cannot be permanently deleted because active historical records are linked to it:</p>
                        <ul class="mb-2 pl-3 small font-weight-bold text-danger">
                            ${dependencies.map(d => `<li><i class="fa-solid fa-file-lines mr-1 text-muted"></i> ${escapeHtml(d)}</li>`).join('')}
                        </ul>
                        <p class="mb-0 small text-muted">
                            <strong>Governance Policy:</strong> Academic records, class session attendance, course allocations, and support tickets must remain preserved for institutional audit history.
                            <strong>Deactivation</strong> will immediately terminate login privileges and revoke all active session tokens while preserving 100% data integrity.
                        </p>
                    </div>
                </div>
            </div>

            <div class="modal-actions mt-4 d-flex justify-content-between align-items-center">
                <div>
                    <button type="button" class="btn btn-outline-danger btn-sm" disabled title="Permanent deletion is blocked because historical records exist" style="cursor: not-allowed; opacity: 0.65;">
                        <i class="fa-solid fa-lock mr-1"></i> Delete Blocked (Records Exist)
                    </button>
                </div>
                <div class="d-flex gap-2">
                    <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                    ${isActive ? `
                        <button type="button" class="btn btn-danger font-weight-bold" id="btnLifecycleAction" onclick="executeAccountLifecycleAction('${targetType}', ${id}, 'deactivate', '${escapeHtml(fullName).replace(/'/g, "\\\\'")}')">
                            <i class="fa-solid fa-ban mr-1"></i> Deactivate Account & Revoke Sessions
                        </button>
                    ` : `
                        <button type="button" class="btn btn-success font-weight-bold" id="btnLifecycleAction" onclick="executeAccountLifecycleAction('${targetType}', ${id}, 'reactivate', '${escapeHtml(fullName).replace(/'/g, "\\\\'")}')">
                            <i class="fa-solid fa-circle-check mr-1"></i> Reactivate Account
                        </button>
                    `}
                </div>
            </div>
        </div>
        `;
    } else {
        bodyHtml += `
            <div class="alert alert-success mb-2" style="border-left: 4px solid #10b981; background: #ecfdf5;">
                <div class="d-flex align-items-start">
                    <i class="fa-solid fa-circle-check fa-lg text-success mr-2 mt-1"></i>
                    <div>
                        <strong style="color: #065f46; font-size: 14px;">Safe to Delete: Zero Historical Dependencies</strong>
                        <p class="mb-0 mt-1 small text-dark">This account has no linked attendance records, timetable entries, substitutions, or support tickets. Permanent deletion is safe and permitted.</p>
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
                        <button type="button" class="btn btn-outline-warning btn-sm" onclick="executeAccountLifecycleAction('${targetType}', ${id}, 'deactivate', '${escapeHtml(fullName).replace(/'/g, "\\\\'")}')">
                            <i class="fa-solid fa-ban mr-1"></i> Deactivate Instead
                        </button>
                    ` : ''}
                </div>
                <div class="d-flex gap-2">
                    <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                    <button type="button" class="btn btn-danger font-weight-bold" id="btnLifecycleAction" onclick="executeAccountPermanentDelete('${targetType}', ${id}, '${escapeHtml(fullName).replace(/'/g, "\\\\'")}')">
                        <i class="fa-solid fa-trash mr-1"></i> Permanently Delete Account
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

async function executeAccountPermanentDelete(targetType, id, fullName) {
    const btn = document.getElementById('btnLifecycleAction');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Deleting Permanently...';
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
        showToast(res.message || "Account permanently deleted successfully", "success");
        closeAdminModal();
        refreshTargetAccountTable(targetType);
    } catch (err) {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-trash mr-1"></i> Permanently Delete Account';
        }
        showToast(err.message || "Failed to delete account", "danger");
    }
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
}"""

if norm(target_delete_block) in text_norm:
    text_norm = text_norm.replace(norm(target_delete_block), "")
    print("Removed old confirmDeleteHod block.")
else:
    print("Warning: target_delete_block not found!")

if norm(target_delete_prin_block) in text_norm:
    text_norm = text_norm.replace(norm(target_delete_prin_block), norm(replacement_core))
    print("Replaced old confirmDeletePrincipal block with replacement_core.")
else:
    print("Warning: target_delete_prin_block not found!")

# 4. Update confirmDeleteFaculty, confirmDeleteStudent, confirmDeleteUser
old_confirm_faculty = """function confirmDeleteFaculty(facultyId, fullName, employeeId) {

    const body = `

        <div class="alert alert-danger">

            <i class="fa-solid fa-triangle-exclamation"></i>

            <strong>Permanent Deletion Warning:</strong>

            Deleting faculty member <strong>${escapeHtml(fullName)} (${escapeHtml(employeeId)})</strong> will permanently remove their profile and login account.

        </div>

        <p class="text-muted small mt-2"><strong>Referential Safety Rule:</strong> If this faculty member is referenced by class sessions or course assignments, deletion will be rejected. Deactivate the account or reassign courses first.</p>

        <div class="modal-actions mt-4">

            <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

            <button type="button" class="btn btn-danger" onclick="executeDeleteFaculty(${facultyId})">

                <i class="fa-solid fa-trash"></i> Delete Faculty

            </button>

        </div>

    `;

    openAdminModal(`Delete Faculty — ${fullName}`, body);"""

new_confirm_faculty = """function confirmDeleteFaculty(facultyId, fullName, employeeId) {
    openAccountDeletionDialog({ targetType: 'faculty', id: facultyId, fullName: fullName, identifier: employeeId, role: 'FACULTY' });"""

if norm(old_confirm_faculty) in text_norm:
    text_norm = text_norm.replace(norm(old_confirm_faculty), norm(new_confirm_faculty), 1)
    print("Patched confirmDeleteFaculty to openAccountDeletionDialog.")
else:
    print("Warning: old_confirm_faculty not found!")

old_confirm_student = """function confirmDeleteStudent(studentId, fullName, rollNumber) {

    const body = `

        <div class="alert alert-danger">

            <i class="fa-solid fa-triangle-exclamation"></i>

            <strong>Permanent Deletion Warning:</strong>

            Deleting <strong>${escapeHtml(fullName)} (${escapeHtml(rollNumber)})</strong> will permanently remove their profile, biometric face embeddings, and linked user account.

        </div>

        <p class="text-muted small mt-2"><strong>Referential Safety Rule:</strong> If this student has existing attendance records, deletion will be blocked to preserve historical academic integrity. You should disable the account instead.</p>

        <div class="modal-actions mt-4">

            <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>

            <button type="button" class="btn btn-danger" onclick="executeDeleteStudent(${studentId})">

                <i class="fa-solid fa-trash"></i> Delete Student

            </button>

        </div>

    `;"""

new_confirm_student = """function confirmDeleteStudent(studentId, fullName, rollNumber) {
    openAccountDeletionDialog({ targetType: 'student', id: studentId, fullName: fullName, identifier: rollNumber, role: 'STUDENT' });"""

if norm(old_confirm_student) in text_norm:
    text_norm = text_norm.replace(norm(old_confirm_student), norm(new_confirm_student), 1)
    print("Patched confirmDeleteStudent to openAccountDeletionDialog.")
else:
    print("Warning: old_confirm_student not found!")

old_confirm_user = """function confirmDeleteUser(userId, username, role) {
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
}"""

new_confirm_user = """function confirmDeleteUser(userId, username, role) {
    openAccountDeletionDialog({ targetType: 'user', id: userId, fullName: username, identifier: `#${userId}`, role: role });
}"""

if norm(old_confirm_user) in text_norm:
    text_norm = text_norm.replace(norm(old_confirm_user), norm(new_confirm_user), 1)
    print("Patched confirmDeleteUser to openAccountDeletionDialog.")
else:
    print("Warning: old_confirm_user not found!")

# Convert back to original newline
final_text = text_norm.replace("\n", nl)

tmp_path = PATH + ".tmp"
with open(tmp_path, "wb") as f:
    f.write(final_text.encode("utf-8"))

os.replace(tmp_path, PATH)
print("admin_app.js safely updated and replaced.")
