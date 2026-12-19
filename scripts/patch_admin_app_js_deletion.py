import re

def main():
    with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
        js = f.read()

    # Locate renderAccountDeletionDialogContent and replace through executeAccountPermanentDelete
    start_str = "function renderAccountDeletionDialogContent(targetType, id, fullName, identifier, role, diag) {"
    end_str = "function refreshTargetAccountTable(targetType) {"

    idx_start = js.find(start_str)
    idx_end = js.find(end_str)

    if idx_start == -1 or idx_end == -1:
        print(f"Error: Could not locate bounds: start={idx_start}, end={idx_end}")
        return

    new_block = """function renderAccountDeletionDialogContent(targetType, id, fullName, identifier, role, diag) {
    const isSelf = diag.is_self;
    const isLastAdmin = diag.is_last_admin;
    const isActive = diag.is_active;
    const dependencies = diag.dependencies || [];
    const hasHistorical = dependencies.length > 0;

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
            <div class="alert alert-info mb-3" style="border-left: 4px solid #3b82f6; background: #eff6ff;">
                <div class="d-flex align-items-start">
                    <i class="fa-solid fa-box-archive fa-lg text-primary mr-2 mt-1"></i>
                    <div>
                        <strong style="color: #1e40af; font-size: 14px;">Account Removal with Historical Record Preservation</strong>
                        <p class="mb-2 mt-1 small text-dark">This account has active historical records linked to it. Institutional compliance requires preserving these historical records while removing active account access:</p>
                        <ul class="mb-2 pl-3 small font-weight-bold text-primary">
                            ${dependencies.map(d => `<li><i class="fa-solid fa-file-lines mr-1 text-muted"></i> ${escapeHtml(d)}</li>`).join('')}
                        </ul>
                    </div>
                </div>
            </div>

            <div class="p-3 mb-3 rounded small" style="background: #f8fafc; border: 1px solid #e2e8f0;">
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
                        <button type="button" class="btn btn-outline-warning btn-sm" onclick="executeAccountLifecycleAction('${targetType}', ${id}, 'deactivate', '${escapeHtml(fullName).replace(/'/g, "\\'")}')">
                            <i class="fa-solid fa-ban mr-1"></i> Deactivate Only
                        </button>
                    ` : ''}
                </div>
                <div class="d-flex gap-2">
                    <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                    <button type="button" class="btn btn-danger font-weight-bold" id="btnLifecycleAction" onclick="executeAccountRemoval('${targetType}', ${id}, '${escapeHtml(fullName).replace(/'/g, "\\'")}', true)">
                        <i class="fa-solid fa-user-xmark mr-1"></i> Remove Account
                    </button>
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
                        <button type="button" class="btn btn-outline-warning btn-sm" onclick="executeAccountLifecycleAction('${targetType}', ${id}, 'deactivate', '${escapeHtml(fullName).replace(/'/g, "\\'")}')">
                            <i class="fa-solid fa-ban mr-1"></i> Deactivate Instead
                        </button>
                    ` : ''}
                </div>
                <div class="d-flex gap-2">
                    <button type="button" class="btn btn-outline-secondary" onclick="closeAdminModal()">Cancel</button>
                    <button type="button" class="btn btn-danger font-weight-bold" id="btnLifecycleAction" onclick="executeAccountRemoval('${targetType}', ${id}, '${escapeHtml(fullName).replace(/'/g, "\\'")}', false)">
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

"""

    updated_js = js[:idx_start] + new_block + js[idx_end:]
    with open('app/static/js/admin_app.js', 'w', encoding='utf-8') as f:
        f.write(updated_js)
    print("admin_app.js successfully patched!")

if __name__ == '__main__':
    main()
