import os
import sys

def patch_template():
    html_path = os.path.join("app", "templates", "admin_panel.html")
    with open(html_path, "r", encoding="utf-8") as f:
        content = f.read()

    start_marker = '<div class="import-options-grid">'
    end_marker = '<!-- Tab 10: Password Control & Support -->'

    idx_start = content.find(start_marker)
    idx_end = content.find(end_marker)

    if idx_start == -1 or idx_end == -1:
        print("ERROR: Markers not found in admin_panel.html")
        sys.exit(1)

    new_section = '''<div class="import-options-grid">
                            <!-- Official College Seed Bundle Import -->
                            <div class="import-box border-highlight">
                                <h4><i class="fa-solid fa-building-columns text-primary"></i> Official College Seed Bundle</h4>
                                <p class="text-muted">Import official II Year CSE Cyber Security college data package from <code>college_seed/</code>.</p>
                                <button class="btn btn-primary btn-block mt-3" onclick="triggerSeedImport()">
                                    <i class="fa-solid fa-cloud-arrow-up"></i> Import Official College Seed
                                </button>
                            </div>

                            <!-- Timetable Import -->
                            <div class="import-box border-highlight">
                                <h4><i class="fa-solid fa-calendar-days text-info"></i> Import Timetable Schedule (JSON)</h4>
                                <div class="file-upload-row mb-2">
                                    <input type="file" id="timetableFileInput" accept=".json" style="display:none" onchange="handleImportFileSelected('timetable', this)">
                                    <button type="button" class="btn btn-sm btn-outline-info" onclick="document.getElementById('timetableFileInput').click()">
                                        <i class="fa-solid fa-folder-open"></i> Upload Timetable JSON
                                    </button>
                                    <span id="timetableFileName" class="small text-muted ml-2">No file chosen</span>
                                </div>
                                <textarea id="importTimetableJSON" class="form-control code-input" rows="4" placeholder='[{"class_name": "Class 1", "day_of_week": "Monday", "period_number": 1, "subject_code": "FDS"}]'></textarea>
                                <div class="btn-group w-100 gap-2 mt-2">
                                    <button class="btn btn-outline-info flex-1" onclick="submitImport('timetable', true)">
                                        <i class="fa-solid fa-magnifying-glass"></i> Preview & Validate
                                    </button>
                                    <button class="btn btn-primary flex-1" onclick="submitImport('timetable', false)">
                                        <i class="fa-solid fa-cloud-arrow-up"></i> Confirm Import
                                    </button>
                                </div>
                            </div>

                            <!-- Students Import -->
                            <div class="import-box">
                                <h4><i class="fa-solid fa-user-graduate text-success"></i> Import Students (JSON)</h4>
                                <div class="file-upload-row mb-2">
                                    <input type="file" id="studentsFileInput" accept=".json" style="display:none" onchange="handleImportFileSelected('students', this)">
                                    <button type="button" class="btn btn-sm btn-outline-success" onclick="document.getElementById('studentsFileInput').click()">
                                        <i class="fa-solid fa-folder-open"></i> Upload Students JSON
                                    </button>
                                    <span id="studentsFileName" class="small text-muted ml-2">No file chosen</span>
                                </div>
                                <textarea id="importStudentsJSON" class="form-control code-input" rows="4" placeholder='[{"roll_number": "STU001", "full_name": "John Doe", "class_name": "Class 1"}]'></textarea>
                                <div class="btn-group w-100 gap-2 mt-2">
                                    <button class="btn btn-outline-info flex-1" onclick="submitImport('students', true)">
                                        <i class="fa-solid fa-magnifying-glass"></i> Preview & Validate
                                    </button>
                                    <button class="btn btn-success flex-1" onclick="submitImport('students', false)">
                                        <i class="fa-solid fa-user-plus"></i> Confirm Import
                                    </button>
                                </div>
                            </div>

                            <!-- Faculty Import -->
                            <div class="import-box">
                                <h4><i class="fa-solid fa-chalkboard-user text-warning"></i> Import Faculty (JSON)</h4>
                                <div class="file-upload-row mb-2">
                                    <input type="file" id="facultyFileInput" accept=".json" style="display:none" onchange="handleImportFileSelected('faculty', this)">
                                    <button type="button" class="btn btn-sm btn-outline-warning" onclick="document.getElementById('facultyFileInput').click()">
                                        <i class="fa-solid fa-folder-open"></i> Upload Faculty JSON
                                    </button>
                                    <span id="facultyFileName" class="small text-muted ml-2">No file chosen</span>
                                </div>
                                <textarea id="importFacultyJSON" class="form-control code-input" rows="4" placeholder='[{"username": "prof_smith", "email": "smith@college.edu", "employee_id": "FAC001", "full_name": "Dr. Smith"}]'></textarea>
                                <div class="btn-group w-100 gap-2 mt-2">
                                    <button class="btn btn-outline-info flex-1" onclick="submitImport('faculty', true)">
                                        <i class="fa-solid fa-magnifying-glass"></i> Preview & Validate
                                    </button>
                                    <button class="btn btn-warning flex-1" onclick="submitImport('faculty', false)">
                                        <i class="fa-solid fa-user-tie"></i> Confirm Import
                                    </button>
                                </div>
                            </div>

                            <!-- Classes & Subjects Import -->
                            <div class="import-box">
                                <h4><i class="fa-solid fa-book text-secondary"></i> Import Subjects / Classes (JSON)</h4>
                                <div class="file-upload-row mb-2">
                                    <input type="file" id="subjectsFileInput" accept=".json" style="display:none" onchange="handleImportFileSelected('subjects', this)">
                                    <button type="button" class="btn btn-sm btn-outline-secondary" onclick="document.getElementById('subjectsFileInput').click()">
                                        <i class="fa-solid fa-folder-open"></i> Upload Subjects JSON
                                    </button>
                                    <span id="subjectsFileName" class="small text-muted ml-2">No file chosen</span>
                                </div>
                                <textarea id="importSubjectsJSON" class="form-control code-input" rows="4" placeholder='[{"code": "FDS", "name": "Foundations of Data Science"}]'></textarea>
                                <div class="btn-group w-100 gap-2 mt-2">
                                    <button class="btn btn-outline-info flex-1" onclick="submitImport('subjects', true)">
                                        <i class="fa-solid fa-magnifying-glass"></i> Preview & Validate
                                    </button>
                                    <button class="btn btn-secondary flex-1" onclick="submitImport('subjects', false)">
                                        <i class="fa-solid fa-file-import"></i> Confirm Import
                                    </button>
                                </div>
                            </div>
                        </div>

                        <!-- Import Results Output Modal/Box -->
                        <div id="importResultsBox" class="panel-card bg-darker mt-4 hidden">
                            <div class="card-header justify-between flex-wrap gap-2">
                                <h4 id="importResultHeaderTitle"><i class="fa-solid fa-square-poll-vertical"></i> Import Execution Summary</h4>
                                <div id="importSummaryBadges" class="d-flex flex-wrap gap-2"></div>
                            </div>
                            <div class="card-body">
                                <div id="importDiagnosticsBanner" class="hidden mb-3"></div>
                                <div id="importResultTableContainer" class="table-responsive"></div>
                                <details class="mt-3">
                                    <summary class="text-muted" style="cursor: pointer;"><i class="fa-solid fa-code"></i> Raw JSON Response</summary>
                                    <pre id="importResultJSON" class="json-display mt-2"></pre>
                                </details>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            '''

    new_content = content[:idx_start] + new_section + content[idx_end:]
    with open(html_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(new_content)
    print("Successfully patched admin_panel.html")

def patch_js():
    js_path = os.path.join("app", "static", "js", "admin_app.js")
    with open(js_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update submitImport and displayImportResults
    start_marker = "async function submitImport(type) {"
    end_marker = "// TAB 9: AUDIT LOGS"

    idx_start = content.find(start_marker)
    idx_end = content.find(end_marker)

    if idx_start == -1 or idx_end == -1:
        print("ERROR: JS import markers not found in admin_app.js")
        sys.exit(1)

    new_js_import_code = '''function handleImportFileSelected(type, inputEl) {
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

async function submitImport(type, dryRun = false) {
    let inputId = '';
    let url = '';
    if (type === 'students') { inputId = 'importStudentsJSON'; url = '/api/v1/admin/import/students'; }
    else if (type === 'faculty') { inputId = 'importFacultyJSON'; url = '/api/v1/admin/import/faculty'; }
    else if (type === 'timetable') { inputId = 'importTimetableJSON'; url = '/api/v1/admin/import/timetable'; }
    else if (type === 'subjects') { inputId = 'importSubjectsJSON'; url = '/api/v1/admin/import/subjects'; }

    const raw = document.getElementById(inputId).value.trim();
    if (!raw) {
        showToast("Please paste JSON or upload a file first", "danger");
        return;
    }

    try {
        const parsed = JSON.parse(raw);
        const fullUrl = `${url}?dry_run=${dryRun}`;
        const res = await apiFetch(fullUrl, { method: 'POST', body: JSON.stringify(parsed) });

        if (dryRun) {
            showToast(`Preview: ${res.valid_count || 0} valid, ${res.error_count || 0} errors`, res.error_count > 0 ? "warning" : "info");
        } else {
            showToast(`Import finished: ${res.imported || 0} created, ${res.skipped_existing || 0} skipped`, "success");
            if (type === 'students') loadStudentsTab();
            if (type === 'faculty') loadFacultyTab();
            if (type === 'timetable') loadAcademicTab();
        }

        displayImportResults(res, type, dryRun);
    } catch (err) {
        showToast(err.message || "Import operation failed", "danger");
        if (err.data || err.detail) {
            displayImportResults(err.data || err.detail, type, dryRun);
        }
    }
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

    // Title
    const modeLabel = dryRun ? 'Preview / Dry-Run Results' : 'Import Execution Summary';
    if (headerTitle) {
        headerTitle.innerHTML = `<i class="fa-solid fa-square-poll-vertical"></i> ${escapeHtml(type.toUpperCase())} — ${modeLabel}`;
    }

    // Summary Badges
    const total = data.total_records || (data.records ? data.records.length : 0);
    const valid = data.valid_count || data.imported || 0;
    const skipped = data.skipped_existing || 0;
    const errors = data.error_count || (data.errors ? data.errors.length : 0);
    const conflicts = data.conflicts || 0;

    if (badgesContainer) {
        badgesContainer.innerHTML = `
            <span class="badge badge-info"><i class="fa-solid fa-list-ol mr-1"></i> Total: ${total}</span>
            <span class="badge badge-success"><i class="fa-solid fa-circle-check mr-1"></i> ${dryRun ? 'Valid' : 'Created'}: ${valid}</span>
            <span class="badge badge-warning"><i class="fa-solid fa-forward mr-1"></i> Skipped: ${skipped}</span>
            ${conflicts > 0 ? `<span class="badge badge-danger"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Conflicts: ${conflicts}</span>` : ''}
            ${errors > 0 ? `<span class="badge badge-danger"><i class="fa-solid fa-circle-xmark mr-1"></i> Errors: ${errors}</span>` : ''}
        `;
    }

    // Raw Fixture Diagnostics Banner
    if (bannerContainer) {
        if (data.fixture_diagnostics) {
            const diag = data.fixture_diagnostics;
            bannerContainer.classList.remove('hidden');
            bannerContainer.innerHTML = `
                <div class="alert alert-warning" style="border-left: 4px solid #f59e0b; background: rgba(245, 158, 11, 0.08);">
                    <h5 class="mb-2"><i class="fa-solid fa-shield-halved text-warning mr-1"></i> Raw Test Fixture Diagnostics (${escapeHtml(diag.institution.name)})</h5>
                    <p class="mb-2"><strong>Status:</strong> Unverified photographic transcription data. Cannot be committed directly to production.</p>
                    <div class="grid-2-col gap-2 small">
                        <div>
                            <strong>Blocking Discrepancies:</strong>
                            <ul class="pl-3 mt-1 mb-2 text-danger">
                                ${diag.errors.map(e => `<li>${escapeHtml(e)}</li>`).join('')}
                            </ul>
                        </div>
                        <div>
                            <strong>Recommended Action:</strong>
                            <ul class="pl-3 mt-1 mb-2 text-info">
                                ${diag.recommendations.map(r => `<li>${escapeHtml(r)}</li>`).join('')}
                            </ul>
                        </div>
                    </div>
                </div>
            `;
        } else if (data.errors && data.errors.length > 0 && (!data.records || data.records.length === 0)) {
            bannerContainer.classList.remove('hidden');
            bannerContainer.innerHTML = `
                <div class="alert alert-danger mb-3">
                    <strong><i class="fa-solid fa-circle-exclamation mr-1"></i> Validation Errors:</strong>
                    <ul class="pl-3 mt-1 mb-0">
                        ${data.errors.map(e => `<li>${escapeHtml(typeof e === 'string' ? e : e.message || JSON.stringify(e))}</li>`).join('')}
                    </ul>
                </div>
            `;
        } else {
            bannerContainer.classList.add('hidden');
            bannerContainer.innerHTML = '';
        }
    }

    // Table of Records
    if (tableContainer) {
        if (data.records && data.records.length > 0) {
            tableContainer.innerHTML = `
                <table class="data-table">
                    <thead>
                        <tr>
                            <th style="width: 50px;">Row</th>
                            <th>Identifier</th>
                            <th>Name / Subject / Slot</th>
                            <th>Dept / Class</th>
                            <th>Status</th>
                            <th>Credential / Setup</th>
                            <th>Details</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${data.records.map(r => {
                            let badgeClass = 'badge-secondary';
                            if (r.status === 'VALID' || r.status === 'CREATED') badgeClass = 'badge-success';
                            else if (r.status === 'SKIPPED') badgeClass = 'badge-warning';
                            else if (r.status === 'ERROR' || r.status === 'CONFLICT') badgeClass = 'badge-danger';

                            const credBadge = r.credential_status === 'TEMPORARY_PASSWORD_ACTIVE'
                                ? '<span class="badge badge-warning"><i class="fa-solid fa-key mr-1"></i> Temp PW Active</span>'
                                : (r.credential_status === 'EXISTING_ACCOUNT' ? '<span class="badge badge-secondary">Active</span>' : '—');

                            const slotDesc = r.day_of_week ? `${r.day_of_week} P${r.period_number} (${r.subject_code || ''})` : (r.name || r.code || '—');
                            const deptOrClass = r.class_name || r.department || '—';

                            return `
                                <tr>
                                    <td><strong>#${r.row}</strong></td>
                                    <td><code>${escapeHtml(r.identifier || r.code || r.period_number || '—')}</code></td>
                                    <td>${escapeHtml(slotDesc)}</td>
                                    <td>${escapeHtml(deptOrClass)}</td>
                                    <td><span class="badge ${badgeClass}">${escapeHtml(r.status)}</span></td>
                                    <td>${credBadge}</td>
                                    <td><small>${escapeHtml(r.details || '—')}</small></td>
                                </tr>
                            `;
                        }).join('')}
                    </tbody>
                </table>
            `;
        } else {
            tableContainer.innerHTML = '';
        }
    }

    // JSON display
    if (jsonDisplay) {
        jsonDisplay.innerText = JSON.stringify(data, null, 2);
    }
}

// ----------------------------------------------------
'''

    content = content[:idx_start] + new_js_import_code + content[idx_end:]

    # 2. Add showAccountProvisioningSummaryModal
    provisioning_func = '''
function showAccountProvisioningSummaryModal(role, res, payload) {
    const fullName = res.full_name || payload.full_name || res.username || 'User';
    const identifier = res.roll_number || res.employee_id || res.username || 'N/A';
    const loginId = res.login_identifier || identifier;
    const deptClass = res.class_name || res.department || payload.department || 'General';
    const tempPw = res.temporary_password;

    const pwSection = tempPw ? `
        <div class="credential-reveal-box mt-3" style="background: rgba(245, 158, 11, 0.08); border: 1px dashed #f59e0b; border-radius: 8px; padding: 14px; text-align: center;">
            <span style="font-size: 11px; color: #b45309; font-weight: bold; text-transform: uppercase;">Generated Temporary Password:</span>
            <div style="font-family: monospace; font-size: 20px; font-weight: bold; color: #1e293b; margin: 6px 0;" id="revealedModalPw">${escapeHtml(tempPw)}</div>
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
'''

    content = content + "\n" + provisioning_func

    # Replace old toast / showTemporaryPasswordModal call in openCreateStudentModal
    old_stu_block = '''            showToast("Student created successfully", "success");
            closeAdminModal();
            loadStudentsTab();

            // If temporary password was returned, reveal it in a secure one-time dialog
            if (res.temporary_password) {
                showTemporaryPasswordModal('Student', fullName, res.temporary_password);
            }'''

    new_stu_block = '''            showToast("Student created successfully", "success");
            closeAdminModal();
            loadStudentsTab();
            showAccountProvisioningSummaryModal('Student', res, payload);'''

    if old_stu_block in content:
        content = content.replace(old_stu_block, new_stu_block, 1)

    # Replace old toast / showTemporaryPasswordModal call in openCreateFacultyModal
    old_fac_block = '''            showToast("Faculty member created successfully", "success");
            closeAdminModal();
            loadFacultyTab();

            if (res.temporary_password) {
                showTemporaryPasswordModal('Faculty', fullName, res.temporary_password);
            }'''

    new_fac_block = '''            showToast("Faculty member created successfully", "success");
            closeAdminModal();
            loadFacultyTab();
            showAccountProvisioningSummaryModal('Faculty', res, payload);'''

    if old_fac_block in content:
        content = content.replace(old_fac_block, new_fac_block, 1)

    with open(js_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("Successfully patched admin_app.js")

if __name__ == "__main__":
    patch_template()
    patch_js()
