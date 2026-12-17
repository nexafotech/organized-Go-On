import os, sys

ADMIN_JS = os.path.abspath("app/static/js/admin_app.js")

with open(ADMIN_JS, "r", encoding="utf-8") as f:
    lines = f.readlines()

# Verify section 1
idx1_start = None
idx1_end = None
for i, l in enumerate(lines[:350]):
    if "// Restore active support session" in l:
        idx1_start = i
    if idx1_start is not None and "sessionStorage.removeItem('activeSupportSession')" in l:
        # find the closing brace
        for j in range(i, i + 10):
            if lines[j].strip() == "}":
                idx1_end = j + 1
                break
        break

print(f"Section 1 located: {idx1_start} to {idx1_end}")
print("".join(lines[idx1_start:idx1_end]))

# Verify section 2
idx2_start = None
idx2_end = None
for i, l in enumerate(lines):
    if "let activeSupportSession = null;" in l:
        idx2_start = i
    if idx2_start is not None and "async function loadAttendanceTab" in l:
        idx2_end = i
        break

print(f"Section 2 located: {idx2_start} to {idx2_end}")

new_section_2 = """let activeSupportSession = null;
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
        showToast(e.message || "Failed to inspect target account", "danger");
    }
}

"""

new_section_1 = """    // Restore active support session if present and unexpired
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
    }
"""

# Replace section 2 first (since it's lower down)
lines[idx2_start:idx2_end] = [new_section_2 + "\n\n"]

# Replace section 1
lines[idx1_start:idx1_end] = [new_section_1 + "\n"]

with open(ADMIN_JS, "w", encoding="utf-8") as f:
    f.writelines(lines)

print("Successfully updated app/static/js/admin_app.js!")
