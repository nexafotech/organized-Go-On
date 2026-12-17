import os, sys

ADMIN_JS = os.path.abspath("app/static/js/admin_app.js")

with open(ADMIN_JS, "r", encoding="utf-8") as f:
    content = f.read()

# Normalize CRLF
content_normalized = content.replace("\r\n", "\n")

# 1. Update session restoration at top
old_restore_block = """    // Restore active support session if present and unexpired
    const savedSupport = sessionStorage.getItem('activeSupportSession');
    if (savedSupport) {
        try {
            const sess = JSON.parse(savedSupport);
            const exp = new Date(sess.expires_at).getTime();
            if (exp > Date.now()) {
                startSupportClientSession(sess);
            } else {
                sessionStorage.removeItem('activeSupportSession');
            }
        } catch (e) {}
    }"""

new_restore_block = """    // Restore active support session if present and unexpired
    const savedSupport = sessionStorage.getItem('activeSupportSession');
    if (savedSupport) {
        try {
            const sess = JSON.parse(savedSupport);
            const exp = parseIsoDateUtc(sess.expires_at);
            if (exp > Date.now()) {
                startSupportClientSession(sess);
            } else {
                sessionStorage.removeItem('activeSupportSession');
            }
        } catch (e) {}
    }"""

assert old_restore_block in content_normalized, "old_restore_block not found in admin_app.js"
content_normalized = content_normalized.replace(old_restore_block, new_restore_block)

# 2. Update promptStartSupportMode, countdown, and inspection functions
old_support_section = """let activeSupportSession = null;
let supportTimerInterval = null;

function promptStartSupportMode(targetType, targetId, targetName) {
    const body = `
        <form id="supportAuthForm">
            <div class="alert alert-info">
                <i class="fa-solid fa-shield-halved"></i>
                <strong>Security Re-Authentication Required:</strong>
                Entering Support Mode creates an audited, short-lived (15 min) read-only inspection session for <strong>${escapeHtml(targetName)}</strong>.
            </div>

            <div class="form-group mt-3">
                <label>Admin Password Confirmation *</label>
                <input type="password" id="adminReauthPassword" class="form-control" required placeholder="Enter your current Admin password" autocomplete="current-password">
                <small class="text-muted">Re-authentication confirms your administrative identity before entering support mode.</small>
            </div>

            <div class="form-group mt-3">
                <label>Support Reason / Ticket ID (Optional)</label>
                <input type="text" id="supportReason" class="form-control" placeholder="e.g. Inspecting timetable conflict, Support ticket #1042">
            </div>

            <div class="modal-footer mt-4">
                <button type="button" class="btn btn-secondary" onclick="closeAdminModal()">Cancel</button>
                <button type="submit" class="btn btn-primary"><i class="fa-solid fa-user-secret"></i> Start Support Mode</button>
            </div>
        </form>
    `;
    openAdminModal(`Enter Support Mode: ${targetName}`, body);

    document.getElementById('supportAuthForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const admin_password = document.getElementById('adminReauthPassword').value;
        const reason = document.getElementById('supportReason').value.trim() || undefined;

        const payload = {
            admin_password,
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
            showToast(err.message || "Failed to start support session. Check admin password.", "danger");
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
    const expiresAt = new Date(activeSupportSession.expires_at).getTime();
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
}"""

new_support_section = """let activeSupportSession = null;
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
        alertBox.classList.add('hidden');
        alertBox.innerText = '';

        const admin_password = pwdInput ? pwdInput.value : '';
        if (!admin_password || !admin_password.trim()) {
            alertBox.innerText = 'Admin password confirmation is required.';
            alertBox.classList.remove('hidden');
            if (pwdInput) pwdInput.focus();
            return;
        }

        const reason = reasonInput ? (reasonInput.value.trim() || undefined) : undefined;

        // Prevent duplicate submissions and show loading state
        submitBtn.disabled = true;
        cancelBtn.disabled = true;
        const originalBtnHtml = submitBtn.innerHTML;
        submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Starting Support Mode...';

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
            submitBtn.disabled = false;
            cancelBtn.disabled = false;
            submitBtn.innerHTML = originalBtnHtml;
            const errMsg = err.message || "Failed to start support session. Check admin password.";
            alertBox.innerText = errMsg;
            alertBox.classList.remove('hidden');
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
}"""

assert old_support_section in content_normalized, "old_support_section not found in admin_app.js"
content_normalized = content_normalized.replace(old_support_section, new_support_section)

# 3. Enhance inspectSupportCurrentTarget to render attendance metrics
old_inspect_fn = """        if (data.role === 'STUDENT') {
            const ttRows = (data.timetable || []).map(t => `
                <tr>
                    <td>Day ${t.day_of_week} (Period ${t.period_id})</td>
                    <td><strong>${escapeHtml(t.subject)}</strong></td>
                    <td>${escapeHtml(t.faculty)}</td>
                </tr>
            `).join('') || '<tr><td colspan="3" class="text-center text-muted">No timetable entries found</td></tr>';

            contentHtml = `
                <div class="profile-card mb-3">
                    <h4><i class="fa-solid fa-user-graduate"></i> Student Profile (Read-Only)</h4>
                    <p><strong>Roll Number:</strong> ${escapeHtml(data.roll_number)}</p>
                    <p><strong>Name:</strong> ${escapeHtml(data.full_name)}</p>
                    <p><strong>Class Section:</strong> ${escapeHtml(data.class_name || 'Unassigned')}</p>
                    <p><strong>Email:</strong> ${escapeHtml(data.email || '—')}</p>
                    <p><strong>Phone:</strong> ${escapeHtml(data.phone || '—')}</p>
                </div>
                <h5><i class="fa-solid fa-calendar-days"></i> Enrolled Timetable Slots (${data.timetable_count})</h5>
                <table class="data-table mt-2">
                    <thead><tr><th>Slot</th><th>Subject</th><th>Faculty</th></tr></thead>
                    <tbody>${ttRows}</tbody>
                </table>
            `;"""

new_inspect_fn = """        if (data.role === 'STUDENT') {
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
            `;"""

assert old_inspect_fn in content_normalized, "old_inspect_fn not found in admin_app.js"
content_normalized = content_normalized.replace(old_inspect_fn, new_inspect_fn)

# Write back with CRLF
with open(ADMIN_JS, "w", encoding="utf-8", newline="\r\n") as f:
    f.write(content_normalized)

print("Successfully patched app/static/js/admin_app.js!")
