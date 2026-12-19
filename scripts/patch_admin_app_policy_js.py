import os

with open("app/static/js/admin_app.js", "r", encoding="utf-8") as f:
    content = f.read()

# Target block to replace: lines ~6170 to ~6352
target_start = """// ----------------------------------------------------

async function loadSettingsTab() {"""

target_end = """        if (submitBtn) {

            submitBtn.disabled = false;

            submitBtn.innerHTML = origHtml;

        }

    }

}"""

new_code = """// ----------------------------------------------------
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

        // Policy Form population
        const calcModeSelect = document.getElementById('policyCalcMode');
        if (calcModeSelect) {
            calcModeSelect.value = (policy.calculation_mode === 'IMPACT_BASED') ? 'IMPACT_BASED' : 'RECORD_BASED';
        }

        const calcUnitSelect = document.getElementById('policyCalcUnit');
        if (calcUnitSelect) {
            calcUnitSelect.value = policy.calculation_unit || 'PERIOD';
        }

        if (document.getElementById('policyMinPct')) {
            document.getElementById('policyMinPct').value = policy.minimum_percentage != null ? policy.minimum_percentage : 75.0;
        }
        if (document.getElementById('policyWarningPct')) {
            document.getElementById('policyWarningPct').value = policy.warning_threshold != null ? policy.warning_threshold : 75.0;
        }
        if (document.getElementById('policyCriticalPct')) {
            document.getElementById('policyCriticalPct').value = policy.critical_threshold != null ? policy.critical_threshold : 65.0;
        }

        if (document.getElementById('policyPeriodPresentGain')) {
            document.getElementById('policyPeriodPresentGain').value = policy.period_present_gain != null ? policy.period_present_gain : 1.0;
        }
        if (document.getElementById('policyPeriodAbsentLoss')) {
            document.getElementById('policyPeriodAbsentLoss').value = policy.period_absent_loss != null ? policy.period_absent_loss : 1.0;
        }

        const unmarkedSel = document.getElementById('policyUnmarkedBehavior');
        if (unmarkedSel) {
            unmarkedSel.value = policy.unmarked_behavior || 'NOT_ENTERED';
        }

        if (document.getElementById('policyExcludeNoClass')) {
            document.getElementById('policyExcludeNoClass').checked = policy.exclude_no_class !== false;
        }
        if (document.getElementById('policyExcludeSuspended')) {
            document.getElementById('policyExcludeSuspended').checked = policy.exclude_suspended !== false;
        }

        if (document.getElementById('policyAllowOD')) {
            document.getElementById('policyAllowOD').checked = policy.od_enabled !== false;
        }
        if (document.getElementById('policyODFacultyMark')) {
            document.getElementById('policyODFacultyMark').checked = policy.od_faculty_can_mark !== false;
        }
        if (document.getElementById('policyODRequireReason')) {
            document.getElementById('policyODRequireReason').checked = !!policy.od_require_reason;
        }

        const odModeSel = document.getElementById('policyODCalcMode');
        if (odModeSel) {
            odModeSel.value = policy.od_calculation_mode || 'COUNT_AS_PRESENT';
        }

        const leaveModeSel = document.getElementById('policyLeaveCalcMode');
        if (leaveModeSel) {
            leaveModeSel.value = policy.leave_calculation_mode || 'ABSENT';
        }

        // Run live formula preview
        updatePolicyLivePreview();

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

function updatePolicyLivePreview() {
    const minInput = document.getElementById('policyMinPct');
    const warnInput = document.getElementById('policyWarningPct');
    const critInput = document.getElementById('policyCriticalPct');

    const minPct = minInput ? (parseFloat(minInput.value) || 75.0) : 75.0;
    const warnPct = warnInput ? (parseFloat(warnInput.value) || 75.0) : 75.0;
    const critPct = critInput ? (parseFloat(critInput.value) || 65.0) : 65.0;

    // Update threshold indicator badges
    const lblCrit = document.getElementById('lblCritVal');
    const lblCrit2 = document.getElementById('lblCritVal2');
    const lblWarn = document.getElementById('lblWarnVal');
    const lblMin = document.getElementById('lblMinVal');

    if (lblCrit) lblCrit.textContent = critPct;
    if (lblCrit2) lblCrit2.textContent = critPct;
    if (lblWarn) lblWarn.textContent = warnPct;
    if (lblMin) lblMin.textContent = minPct;

    const calcModeSel = document.getElementById('policyCalcMode');
    const calcMode = calcModeSel ? calcModeSel.value : 'RECORD_BASED';

    const odModeSel = document.getElementById('policyODCalcMode');
    const odMode = odModeSel ? odModeSel.value : 'COUNT_AS_PRESENT';

    const allowODCheck = document.getElementById('policyAllowOD');
    const allowOD = allowODCheck ? allowODCheck.checked : true;

    // Simulation: 60 scheduled periods (50 Present, 2 OD, 8 Absent, 4 Cancelled excluded)
    let eligibleUnits = 60.0;
    let creditedUnits = 50.0;

    let odExplanation = "";
    if (allowOD) {
        if (odMode === 'COUNT_AS_PRESENT') {
            creditedUnits += 2.0;
            odExplanation = "2 OD counted as Present (100% credit)";
        } else if (odMode === 'EXCLUDE_FROM_DENOMINATOR') {
            eligibleUnits = Math.max(0, eligibleUnits - 2.0);
            odExplanation = "2 OD excluded from denominator";
        } else {
            odExplanation = "2 OD tracked separately";
        }
    } else {
        odExplanation = "OD disabled (counted as Absent)";
    }

    let calculatedPct = 0.0;
    if (eligibleUnits > 0) {
        calculatedPct = Math.min(100.0, Math.max(0.0, (creditedUnits / eligibleUnits) * 100.0));
    }

    let status = "OK";
    let statusBadgeClass = "bg-success";
    let statusText = "OK — Good Standing";

    if (calculatedPct < critPct) {
        status = "CRITICAL";
        statusBadgeClass = "bg-danger";
        statusText = "CRITICAL SHORTAGE — Debarment Risk";
    } else if (calculatedPct < warnPct) {
        status = "WARNING";
        statusBadgeClass = "bg-warning text-dark";
        statusText = "WARNING — Advisory Notice";
    }

    const isEligible = calculatedPct >= minPct;

    // DOM updates
    const mathEl = document.getElementById('liveFormulaMath');
    if (mathEl) {
        if (calcMode === 'RECORD_BASED') {
            mathEl.innerHTML = `Attendance % = min(100, max(0, <sup>Credited Units (${creditedUnits.toFixed(1)})</sup> / <sub>Eligible Units (${eligibleUnits.toFixed(1)})</sub> &times; 100)) = <strong>${calculatedPct.toFixed(1)}%</strong>`;
        } else {
            mathEl.innerHTML = `Attendance % = min(100, max(0, Weighted Period Credits &minus; Absence Penalties)) = <strong>${calculatedPct.toFixed(1)}%</strong>`;
        }
    }

    const pctEl = document.getElementById('previewPercentageVal');
    if (pctEl) {
        pctEl.textContent = `${calculatedPct.toFixed(1)}%`;
        pctEl.style.color = (status === 'CRITICAL') ? '#ef4444' : ((status === 'WARNING') ? '#f59e0b' : '#22c55e');
    }

    const eligBadge = document.getElementById('previewEligibilityBadge');
    if (eligBadge) {
        if (isEligible) {
            eligBadge.className = 'badge bg-success';
            eligBadge.innerHTML = '<i class="fa-solid fa-check mr-1"></i> Exam Eligible';
        } else {
            eligBadge.className = 'badge bg-danger';
            eligBadge.innerHTML = '<i class="fa-solid fa-triangle-exclamation mr-1"></i> Debarred / Shortage';
        }
    }

    const statusEl = document.getElementById('previewStatusText');
    if (statusEl) {
        statusEl.textContent = `Status: ${statusText}`;
    }

    const formulaEl = document.getElementById('previewFormulaText');
    if (formulaEl) {
        formulaEl.textContent = `Credited: ${creditedUnits.toFixed(1)} units / Denominator: ${eligibleUnits.toFixed(1)} units (${odExplanation})`;
    }
}

let isSavingPolicy = false;

async function handleSavePolicy(e) {
    e.preventDefault();
    if (isSavingPolicy) return;

    const minInput = document.getElementById('policyMinPct');
    const warnInput = document.getElementById('policyWarningPct');
    const critInput = document.getElementById('policyCriticalPct');

    const minPct = parseFloat(minInput ? minInput.value : 75.0) || 75.0;
    const warnPct = parseFloat(warnInput ? warnInput.value : 75.0) || 75.0;
    const critPct = parseFloat(critInput ? critInput.value : 65.0) || 65.0;

    // Validation
    if (minPct < 0 || minPct > 100) {
        showToast("Minimum attendance percentage must be between 0% and 100%", "danger");
        if (minInput) minInput.focus();
        return;
    }
    if (critPct > warnPct) {
        showToast("Critical shortage threshold cannot exceed Warning alert threshold", "danger");
        if (critInput) critInput.focus();
        return;
    }
    if (warnPct > 100 || critPct < 0) {
        showToast("Threshold values must be between 0% and 100%", "danger");
        return;
    }

    isSavingPolicy = true;
    const submitBtn = document.getElementById('btnSavePolicy');
    const origHtml = submitBtn ? submitBtn.innerHTML : '';
    if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-2"></i> Saving & Enforcing Policy...';
    }

    const feedbackEl = document.getElementById('policySaveFeedback');
    if (feedbackEl) {
        feedbackEl.style.display = 'none';
    }

    try {
        const payload = {
            calculation_mode: document.getElementById('policyCalcMode') ? document.getElementById('policyCalcMode').value : 'RECORD_BASED',
            calculation_unit: document.getElementById('policyCalcUnit') ? document.getElementById('policyCalcUnit').value : 'PERIOD',
            minimum_percentage: minPct,
            warning_threshold: warnPct,
            critical_threshold: critPct,
            period_present_gain: parseFloat(document.getElementById('policyPeriodPresentGain') ? document.getElementById('policyPeriodPresentGain').value : 1.0) || 1.0,
            period_absent_loss: parseFloat(document.getElementById('policyPeriodAbsentLoss') ? document.getElementById('policyPeriodAbsentLoss').value : 1.0) || 1.0,
            unmarked_behavior: document.getElementById('policyUnmarkedBehavior') ? document.getElementById('policyUnmarkedBehavior').value : 'NOT_ENTERED',
            exclude_no_class: document.getElementById('policyExcludeNoClass') ? document.getElementById('policyExcludeNoClass').checked : true,
            exclude_suspended: document.getElementById('policyExcludeSuspended') ? document.getElementById('policyExcludeSuspended').checked : true,
            od_enabled: document.getElementById('policyAllowOD') ? document.getElementById('policyAllowOD').checked : true,
            od_faculty_can_mark: document.getElementById('policyODFacultyMark') ? document.getElementById('policyODFacultyMark').checked : true,
            od_require_reason: document.getElementById('policyODRequireReason') ? document.getElementById('policyODRequireReason').checked : false,
            od_calculation_mode: document.getElementById('policyODCalcMode') ? document.getElementById('policyODCalcMode').value : 'COUNT_AS_PRESENT',
            leave_calculation_mode: document.getElementById('policyLeaveCalcMode') ? document.getElementById('policyLeaveCalcMode').value : 'ABSENT',
        };

        const updated = await apiFetch('/api/v1/admin/settings/attendance-policy', {
            method: 'PUT',
            body: JSON.stringify(payload)
        });

        activePolicyData = updated;
        showToast("Attendance policy updated successfully and enforced system-wide.", "success");

        if (feedbackEl) {
            feedbackEl.className = "text-sm text-success font-weight-bold";
            feedbackEl.innerHTML = '<i class="fa-solid fa-circle-check mr-1"></i> Policy saved & active across all portals';
            feedbackEl.style.display = 'block';
            setTimeout(() => { if (feedbackEl) feedbackEl.style.display = 'none'; }, 5000);
        }

        updatePolicyLivePreview();

    } catch (err) {
        showToast(err.message || "Failed to update policy", "danger");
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
    if (!confirm("Reset attendance policy settings to recommended institutional defaults? (75% Minimum, 75% Warning, 65% Critical, Record-Based, OD=Present)")) {
        return;
    }
    if (document.getElementById('policyCalcMode')) document.getElementById('policyCalcMode').value = 'RECORD_BASED';
    if (document.getElementById('policyCalcUnit')) document.getElementById('policyCalcUnit').value = 'PERIOD';
    if (document.getElementById('policyMinPct')) document.getElementById('policyMinPct').value = 75.0;
    if (document.getElementById('policyWarningPct')) document.getElementById('policyWarningPct').value = 75.0;
    if (document.getElementById('policyCriticalPct')) document.getElementById('policyCriticalPct').value = 65.0;
    if (document.getElementById('policyPeriodPresentGain')) document.getElementById('policyPeriodPresentGain').value = 1.0;
    if (document.getElementById('policyPeriodAbsentLoss')) document.getElementById('policyPeriodAbsentLoss').value = 1.0;
    if (document.getElementById('policyUnmarkedBehavior')) document.getElementById('policyUnmarkedBehavior').value = 'NOT_ENTERED';
    if (document.getElementById('policyExcludeNoClass')) document.getElementById('policyExcludeNoClass').checked = true;
    if (document.getElementById('policyExcludeSuspended')) document.getElementById('policyExcludeSuspended').checked = true;
    if (document.getElementById('policyAllowOD')) document.getElementById('policyAllowOD').checked = true;
    if (document.getElementById('policyODFacultyMark')) document.getElementById('policyODFacultyMark').checked = true;
    if (document.getElementById('policyODRequireReason')) document.getElementById('policyODRequireReason').checked = false;
    if (document.getElementById('policyODCalcMode')) document.getElementById('policyODCalcMode').value = 'COUNT_AS_PRESENT';
    if (document.getElementById('policyLeaveCalcMode')) document.getElementById('policyLeaveCalcMode').value = 'ABSENT';

    updatePolicyLivePreview();
    showToast("Restored recommended institutional defaults. Click Save Policy to apply.", "info");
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
}"""

c_norm = content.replace("\r\n", "\n")
t_start_norm = target_start.replace("\r\n", "\n")
t_end_norm = target_end.replace("\r\n", "\n")

idx_start = c_norm.find(t_start_norm)
if idx_start != -1:
    idx_end = c_norm.find(t_end_norm, idx_start)
    if idx_end != -1:
        idx_end += len(t_end_norm)
        c_norm = c_norm[:idx_start] + new_code + c_norm[idx_end:]
        if "\r\n" in content:
            c_norm = c_norm.replace("\n", "\r\n")
        with open("app/static/js/admin_app.js", "w", encoding="utf-8") as f:
            f.write(c_norm)
        print("SUCCESS: app/static/js/admin_app.js patched")
    else:
        print("ERROR: target_end not found")
else:
    print("ERROR: target_start not found")
