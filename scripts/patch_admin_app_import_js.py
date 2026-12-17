import os

def patch_admin_app():
    path = "app/static/js/admin_app.js"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # Normalize line endings
    content = content.replace("\r\n", "\n")

    # 1. Patch apiFetch to attach customErr.data and customErr.status
    old_apifetch_block = """        if (!response.ok) {
            const errData = await response.json().catch(() => ({ detail: response.statusText }));
            const errMsg = typeof errData.detail === 'object' ? JSON.stringify(errData.detail) : (errData.detail || 'API Error');
            throw new Error(errMsg);
        }"""

    new_apifetch_block = """        if (!response.ok) {
            const errData = await response.json().catch(() => ({ detail: response.statusText }));
            const errMsg = typeof errData.detail === 'string' ? errData.detail : (typeof errData.detail === 'object' ? (errData.detail.message || JSON.stringify(errData.detail)) : (errData.message || 'API Error'));
            const customErr = new Error(errMsg);
            customErr.data = (errData && errData.detail && typeof errData.detail === 'object') ? errData.detail : errData;
            customErr.status = response.status;
            throw customErr;
        }"""

    if old_apifetch_block in content:
        content = content.replace(old_apifetch_block, new_apifetch_block)
        print("Patched apiFetch in admin_app.js")
    else:
        print("apiFetch target block not found")

    # 2. Patch submitImport and displayImportResults block
    # Locate from 'async function submitImport' up to '// TAB 9: AUDIT LOGS'
    start_str = "async function submitImport(type, dryRun = false) {"
    end_str = "// TAB 9: AUDIT LOGS"

    start_idx = content.find(start_str)
    end_idx = content.find(end_str)

    if start_idx == -1 or end_idx == -1:
        print("Could not find submitImport or end_str indices!")
        return

    # Check for clearImportBox function before submitImport
    new_import_functions = """function clearImportBox(type) {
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
        records = records.filter(r => r.status === 'ERROR' || r.blocking === true);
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
                    } else if (r.status === 'SKIPPED') {
                        badgeClass = 'badge-warning';
                    } else if (r.status === 'ERROR' || r.blocking) {
                        badgeClass = 'badge-danger';
                        statusLabel = 'BLOCKING ERROR';
                    } else if (r.status === 'CONFLICT') {
                        badgeClass = 'badge-danger';
                    } else if (r.status === 'VERIFICATION_REQUIRED' || r.verification_required) {
                        badgeClass = 'badge-warning';
                        statusLabel = 'VERIFY';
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
        const errCount = data.records.filter(r => r.status === 'ERROR' || r.blocking).length;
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
                    Warnings (${warnCount})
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

"""

    content = content[:start_idx] + new_import_functions + content[end_idx:]
    print("Replaced submitImport and displayImportResults in admin_app.js")

    with open(path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(content)
    print("Saved admin_app.js")

if __name__ == "__main__":
    patch_admin_app()
