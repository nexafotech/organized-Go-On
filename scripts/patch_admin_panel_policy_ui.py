import os

with open("app/templates/admin_panel.html", "r", encoding="utf-8") as f:
    content = f.read()

# Target block to replace: lines 1563-1611
target_old = """                    <!-- Attendance Policy Settings -->
                    <div class="panel-card">
                        <div class="card-header justify-between flex-wrap gap-2">
                            <h3><i class="fa-solid fa-scale-balanced"></i> Attendance Policy Settings</h3>
                            <div class="export-btn-group">
                                <button type="button" class="btn btn-sm btn-outline-danger btn-export-action" onclick="exportAdminPage('settings', 'pdf')" title="Export Settings PDF">
                                    <i class="fa-solid fa-file-pdf"></i> <span class="export-btn-text">Export PDF</span>
                                </button>
                                <button type="button" class="btn btn-sm btn-outline-success btn-export-action" onclick="exportAdminPage('settings', 'excel')" title="Export Settings Excel">
                                    <i class="fa-solid fa-file-excel"></i> <span class="export-btn-text">Export Excel</span>
                                </button>
                            </div>
                        </div>
                        <div class="card-body">
                            <form id="policyForm">
                                <div class="form-group">
                                    <label>Minimum Required Attendance (%)</label>
                                    <input type="number" id="policyMinPct" class="form-control" min="0" max="100" step="0.1" required>
                                </div>
                                <div class="form-group">
                                    <label>Calculation Mode</label>
                                    <select id="policyCalcMode" class="form-control">
                                        <option value="RECORD_BASED">Record Based</option>
                                        <option value="IMPACT_BASED">Impact Based</option>
                                    </select>
                                </div>
                                <div class="form-row-3">
                                    <div class="form-group">
                                        <label>Period Absent Loss</label>
                                        <input type="number" id="policyPeriodLoss" class="form-control" min="0" step="0.1">
                                    </div>
                                    <div class="form-group">
                                        <label>Class Absent Loss</label>
                                        <input type="number" id="policyClassLoss" class="form-control" min="0" step="0.1">
                                    </div>
                                    <div class="form-group">
                                        <label>Day Absent Loss</label>
                                        <input type="number" id="policyDayLoss" class="form-control" min="0" step="0.1">
                                    </div>
                                </div>
                                <div class="form-group-checkbox mt-2">
                                    <label><input type="checkbox" id="policyAllowOD"> Allow On Duty (OD) Marking</label>
                                </div>
                                <div class="form-group-checkbox">
                                    <label><input type="checkbox" id="policyODPresent"> Count OD as Present</label>
                                </div>
                                <button type="submit" class="btn btn-primary mt-3"><i class="fa-solid fa-floppy-disk"></i> Save Policy</button>
                            </form>
                        </div>
                    </div>"""

target_new = """                    <!-- Attendance Policy Settings (Redesigned) -->
                    <div class="panel-card policy-card">
                        <div class="card-header justify-between flex-wrap gap-2">
                            <div class="d-flex align-center gap-2">
                                <h3><i class="fa-solid fa-scale-balanced text-primary"></i> Attendance Policy & Calculation Engine</h3>
                                <span class="badge bg-success" id="policyActiveStatusBadge"><i class="fa-solid fa-circle-check mr-1"></i> Active Policy</span>
                            </div>
                            <div class="d-flex align-center gap-2 flex-wrap">
                                <button type="button" class="btn btn-sm btn-outline-info" onclick="openPolicyHistoryModal()" title="View Chronological Policy Audit Trail">
                                    <i class="fa-solid fa-clock-rotate-left mr-1"></i> Policy History
                                </button>
                                <div class="export-btn-group">
                                    <button type="button" class="btn btn-sm btn-outline-danger btn-export-action" onclick="exportAdminPage('settings', 'pdf')" title="Export Settings PDF">
                                        <i class="fa-solid fa-file-pdf"></i> <span class="export-btn-text">Export PDF</span>
                                    </button>
                                    <button type="button" class="btn btn-sm btn-outline-success btn-export-action" onclick="exportAdminPage('settings', 'excel')" title="Export Settings Excel">
                                        <i class="fa-solid fa-file-excel"></i> <span class="export-btn-text">Export Excel</span>
                                    </button>
                                </div>
                            </div>
                        </div>
                        <div class="card-body">
                            <form id="policyForm">
                                <!-- Section 1: Calculation Model & Unit -->
                                <div class="policy-section mb-4">
                                    <h4 class="policy-section-title" style="font-size: 0.95rem; font-weight: 600; color: #cbd5e1; margin-bottom: 12px;">
                                        <i class="fa-solid fa-calculator text-primary mr-2"></i> Attendance Calculation Model
                                    </h4>
                                    <div class="form-row-2">
                                        <div class="form-group">
                                            <label for="policyCalcMode">Calculation Method</label>
                                            <select id="policyCalcMode" class="form-control" onchange="updatePolicyLivePreview()">
                                                <option value="RECORD_BASED">Record-Based (Eligible Units Attended / Total Eligible Units) — Standard</option>
                                                <option value="IMPACT_BASED">Weighted Period Impact (Custom Percentage Weights)</option>
                                            </select>
                                            <small class="text-muted d-block mt-1">Authoritative formula: <code>Attendance % = (Credited Units / Eligible Units) &times; 100</code></small>
                                        </div>
                                        <div class="form-group">
                                            <label for="policyCalcUnit">Calculation Unit</label>
                                            <select id="policyCalcUnit" class="form-control" onchange="updatePolicyLivePreview()">
                                                <option value="PERIOD">Period-Based (Timetable Sessions / 7 Periods per Day)</option>
                                                <option value="HOUR">Hour-Based (Contact Hours)</option>
                                            </select>
                                            <small class="text-muted d-block mt-1">Calculates attendance aggregated by authoritative timetable periods.</small>
                                        </div>
                                    </div>
                                </div>

                                <!-- Section 2: Thresholds & Alert Zones -->
                                <div class="policy-section mb-4">
                                    <h4 class="policy-section-title" style="font-size: 0.95rem; font-weight: 600; color: #cbd5e1; margin-bottom: 12px;">
                                        <i class="fa-solid fa-gauge-high text-warning mr-2"></i> Attendance Thresholds & Eligibility Rules
                                    </h4>
                                    <div class="form-row-3">
                                        <div class="form-group">
                                            <label for="policyMinPct"><span class="badge bg-primary mr-1">Minimum</span> Required Attendance (%)</label>
                                            <div class="input-group d-flex">
                                                <input type="number" id="policyMinPct" class="form-control font-weight-bold" min="0" max="100" step="0.5" required oninput="updatePolicyLivePreview()">
                                                <span class="input-group-text" style="background: #334155; color: #94a3b8; border: 1px solid #475569; padding: 6px 12px; border-radius: 0 8px 8px 0;">%</span>
                                            </div>
                                            <small class="text-muted d-block mt-1">Mandatory minimum to sit for University Examinations.</small>
                                        </div>
                                        <div class="form-group">
                                            <label for="policyWarningPct"><span class="badge bg-warning text-dark mr-1">Warning</span> Alert Threshold (%)</label>
                                            <div class="input-group d-flex">
                                                <input type="number" id="policyWarningPct" class="form-control font-weight-bold" min="0" max="100" step="0.5" required oninput="updatePolicyLivePreview()">
                                                <span class="input-group-text" style="background: #334155; color: #94a3b8; border: 1px solid #475569; padding: 6px 12px; border-radius: 0 8px 8px 0;">%</span>
                                            </div>
                                            <small class="text-muted d-block mt-1">Triggers early attendance warnings to student & advisor.</small>
                                        </div>
                                        <div class="form-group">
                                            <label for="policyCriticalPct"><span class="badge bg-danger mr-1">Critical</span> Shortage Threshold (%)</label>
                                            <div class="input-group d-flex">
                                                <input type="number" id="policyCriticalPct" class="form-control font-weight-bold" min="0" max="100" step="0.5" required oninput="updatePolicyLivePreview()">
                                                <span class="input-group-text" style="background: #334155; color: #94a3b8; border: 1px solid #475569; padding: 6px 12px; border-radius: 0 8px 8px 0;">%</span>
                                            </div>
                                            <small class="text-muted d-block mt-1">Critical shortage zone requiring immediate parent summons.</small>
                                        </div>
                                    </div>
                                    <div class="threshold-indicator-bar mt-2 p-2 rounded" style="background: rgba(15, 23, 42, 0.6); border: 1px solid rgba(255, 255, 255, 0.08);">
                                        <div class="d-flex align-center justify-between text-xs text-muted flex-wrap gap-2">
                                            <span><span class="badge bg-danger mr-1">0% - <span id="lblCritVal">65</span>%</span> Critical Risk</span>
                                            <span><span class="badge bg-warning text-dark mr-1"><span id="lblCritVal2">65</span>% - <span id="lblWarnVal">75</span>%</span> Warning Shortage</span>
                                            <span><span class="badge bg-success mr-1">&ge; <span id="lblMinVal">75</span>%</span> Exam Eligible</span>
                                        </div>
                                    </div>
                                </div>

                                <!-- Section 3: Period-Level Credit Rules & Denominator Exclusions -->
                                <div class="policy-section mb-4">
                                    <h4 class="policy-section-title" style="font-size: 0.95rem; font-weight: 600; color: #cbd5e1; margin-bottom: 12px;">
                                        <i class="fa-solid fa-list-check text-info mr-2"></i> Period-Level Credit & Absence Rules
                                    </h4>
                                    <div class="form-row-2 mb-3">
                                        <div class="form-group">
                                            <label for="policyPeriodPresentGain">Period Present Credit (per attended period)</label>
                                            <div class="input-group d-flex">
                                                <input type="number" id="policyPeriodPresentGain" class="form-control" min="0" max="100" step="0.05" value="1.0" oninput="updatePolicyLivePreview()">
                                                <span class="input-group-text" style="background: #334155; color: #94a3b8; border: 1px solid #475569; padding: 6px 12px; border-radius: 0 8px 8px 0;">Credit Unit</span>
                                            </div>
                                            <small class="text-muted d-block mt-1">Standard: <strong>1.0 credit unit</strong> (100% of period weight) awarded when marked Present.</small>
                                        </div>
                                        <div class="form-group">
                                            <label for="policyPeriodAbsentLoss">Period Absent Loss (per unexcused absence)</label>
                                            <div class="input-group d-flex">
                                                <input type="number" id="policyPeriodAbsentLoss" class="form-control" min="0" max="100" step="0.05" value="1.0" oninput="updatePolicyLivePreview()">
                                                <span class="input-group-text" style="background: #334155; color: #94a3b8; border: 1px solid #475569; padding: 6px 12px; border-radius: 0 8px 8px 0;">Credit Unit</span>
                                            </div>
                                            <small class="text-muted d-block mt-1">Standard: <strong>0.0 credit units</strong> awarded; period is counted in total denominator.</small>
                                        </div>
                                    </div>
                                    <div class="form-group mb-3">
                                        <label for="policyUnmarkedBehavior">Unmarked Session Handling (Faculty has not entered attendance yet)</label>
                                        <select id="policyUnmarkedBehavior" class="form-control" onchange="updatePolicyLivePreview()">
                                            <option value="NOT_ENTERED">Exclude from Denominator (Recommended: Do not penalize student before faculty marks)</option>
                                            <option value="EXCLUDED">Strict Neutral Exclusion (Exclude from denominator)</option>
                                            <option value="ABSENT">Treat as Absent (Count in denominator with 0 credit)</option>
                                            <option value="PRESENT">Treat as Present (Temporary grace credit)</option>
                                        </select>
                                        <small class="text-muted d-block mt-1">Controls how sessions that have taken place but remain unmarked by faculty affect attendance %.</small>
                                    </div>
                                    <div class="d-flex flex-wrap gap-4 mt-2">
                                        <label class="d-flex align-center gap-2 m-0" style="cursor: pointer; color: #cbd5e1; font-size: 0.88rem;">
                                            <input type="checkbox" id="policyExcludeNoClass" checked style="width: 17px; height: 17px; accent-color: #3b82f6;" onchange="updatePolicyLivePreview()">
                                            <span><strong>Exclude Cancelled Classes</strong> (<code>NO_CLASS</code> removed from total denominator)</span>
                                        </label>
                                        <label class="d-flex align-center gap-2 m-0" style="cursor: pointer; color: #cbd5e1; font-size: 0.88rem;">
                                            <input type="checkbox" id="policyExcludeSuspended" checked style="width: 17px; height: 17px; accent-color: #3b82f6;" onchange="updatePolicyLivePreview()">
                                            <span><strong>Exclude Suspended Periods</strong> (<code>SUSPENDED</code> removed from total denominator)</span>
                                        </label>
                                    </div>
                                </div>

                                <!-- Section 4: On-Duty (OD) & Leave Sanctions -->
                                <div class="policy-section mb-4">
                                    <h4 class="policy-section-title" style="font-size: 0.95rem; font-weight: 600; color: #cbd5e1; margin-bottom: 12px;">
                                        <i class="fa-solid fa-id-badge text-primary mr-2"></i> On Duty (OD) & Leave Rules
                                    </h4>
                                    <div class="form-row-2 mb-3">
                                        <div class="form-group">
                                            <label for="policyODCalcMode">On Duty (OD) Calculation Treatment</label>
                                            <select id="policyODCalcMode" class="form-control" onchange="updatePolicyLivePreview()">
                                                <option value="COUNT_AS_PRESENT">Count as 100% Present Credit (1.0 Unit in Numerator & Denominator) — Recommended</option>
                                                <option value="EXCLUDE_FROM_DENOMINATOR">Neutral Exclusion (Exclude OD periods completely from Denominator)</option>
                                                <option value="COUNT_SEPARATELY">Count in Denominator, Track OD Separately (0 Numerator Credit)</option>
                                            </select>
                                            <small class="text-muted d-block mt-1">Determines how approved college duties, sports, and seminars affect percentage.</small>
                                        </div>
                                        <div class="form-group">
                                            <label for="policyLeaveCalcMode">Medical / Approved Leave Treatment</label>
                                            <select id="policyLeaveCalcMode" class="form-control" onchange="updatePolicyLivePreview()">
                                                <option value="ABSENT">Standard Academic Policy (Leave counts as Absent in Denominator)</option>
                                                <option value="EXCLUDED">Medical Exemption (Leave is excluded from total denominator)</option>
                                            </select>
                                            <small class="text-muted d-block mt-1">Treatment of approved student leave applications.</small>
                                        </div>
                                    </div>
                                    <div class="d-flex flex-wrap gap-4 mt-2">
                                        <label class="d-flex align-center gap-2 m-0" style="cursor: pointer; color: #cbd5e1; font-size: 0.88rem;">
                                            <input type="checkbox" id="policyAllowOD" checked style="width: 17px; height: 17px; accent-color: #3b82f6;" onchange="updatePolicyLivePreview()">
                                            <span>Enable On Duty (OD) Sanctioning</span>
                                        </label>
                                        <label class="d-flex align-center gap-2 m-0" style="cursor: pointer; color: #cbd5e1; font-size: 0.88rem;">
                                            <input type="checkbox" id="policyODFacultyMark" checked style="width: 17px; height: 17px; accent-color: #3b82f6;">
                                            <span>Allow Subject Faculty to Mark OD</span>
                                        </label>
                                        <label class="d-flex align-center gap-2 m-0" style="cursor: pointer; color: #cbd5e1; font-size: 0.88rem;">
                                            <input type="checkbox" id="policyODRequireReason" style="width: 17px; height: 17px; accent-color: #3b82f6;">
                                            <span>Require Written Event / Duty Reason</span>
                                        </label>
                                    </div>
                                </div>

                                <!-- Section 5: Half-Day & Daily Rollup Reference -->
                                <div class="policy-section mb-4 p-3 rounded" style="background: rgba(30, 41, 59, 0.4); border: 1px solid rgba(255, 255, 255, 0.06);">
                                    <div class="d-flex align-center justify-between flex-wrap gap-2 mb-2">
                                        <h5 class="m-0" style="font-size: 0.9rem; color: #94a3b8;"><i class="fa-solid fa-circle-info text-info mr-2"></i> Official Daily Half-Day Session Structure</h5>
                                        <span class="badge bg-secondary">Automatic Rollup</span>
                                    </div>
                                    <div class="row text-xs text-muted" style="display: flex; flex-wrap: wrap; gap: 16px;">
                                        <div style="flex: 1 1 200px;">
                                            <strong style="color: #cbd5e1;">Morning Session:</strong> P1 to P4 (4 periods). &ge; 2 periods attended qualifies for Morning Present.
                                        </div>
                                        <div style="flex: 1 1 200px;">
                                            <strong style="color: #cbd5e1;">Lunch Break:</strong> 12:50 PM - 01:40 PM. Strictly excluded from calculation and denominator.
                                        </div>
                                        <div style="flex: 1 1 200px;">
                                            <strong style="color: #cbd5e1;">Afternoon Session:</strong> P5 to P7 (3 periods). &ge; 2 periods attended qualifies for Afternoon Present.
                                        </div>
                                    </div>
                                </div>

                                <!-- Section 6: Interactive Live Formula & Simulation Preview Card -->
                                <div class="panel-card mb-4" id="policyFormulaPreviewCard" style="background: #0f172a; border: 1px solid #334155; border-radius: 12px; overflow: hidden;">
                                    <div class="card-header justify-between align-center p-3" style="background: rgba(255, 255, 255, 0.03); border-bottom: 1px solid #334155;">
                                        <h5 class="m-0" style="font-size: 0.95rem; font-weight: 600; color: #f8fafc;">
                                            <i class="fa-solid fa-flask-vial text-success mr-2"></i> Live Policy Formula & Real-Time Calculation Preview
                                        </h5>
                                        <span class="badge bg-info" id="previewStatusBadge">Live Simulation</span>
                                    </div>
                                    <div class="card-body p-3">
                                        <div class="mb-3 p-3 rounded" style="background: #1e293b; border: 1px solid #475569; text-align: center;">
                                            <div class="text-xs text-muted mb-1 text-uppercase tracking-wider">Authoritative Mathematical Formula</div>
                                            <div id="liveFormulaMath" style="font-size: 1.15rem; font-weight: 700; color: #38bdf8; font-family: monospace;">
                                                Attendance % = (Credited Eligible Units / Total Eligible Units) &times; 100%
                                            </div>
                                        </div>
                                        <div class="d-flex align-center justify-between flex-wrap gap-3 p-3 rounded" style="background: rgba(15, 23, 42, 0.8); border: 1px solid #334155;">
                                            <div>
                                                <div class="text-xs text-muted">Simulation Case (60 Scheduled Periods)</div>
                                                <div class="font-weight-bold text-sm text-light mt-1" id="previewScenarioDesc">
                                                    50 Present + 2 OD + 8 Absent (4 Cancelled excluded)
                                                </div>
                                                <div class="text-xs text-muted mt-1" id="previewFormulaText">
                                                    Credited: 52.0 units / Eligible: 60.0 units
                                                </div>
                                            </div>
                                            <div class="text-right">
                                                <div class="text-xs text-muted">Computed Percentage</div>
                                                <div class="d-flex align-center gap-2 justify-end mt-1">
                                                    <span style="font-size: 1.6rem; font-weight: 800; color: #22c55e;" id="previewPercentageVal">86.7%</span>
                                                    <span class="badge bg-success" id="previewEligibilityBadge"><i class="fa-solid fa-check mr-1"></i> Exam Eligible</span>
                                                </div>
                                                <div class="text-xs text-muted mt-1" id="previewStatusText">Status: OK</div>
                                            </div>
                                        </div>
                                    </div>
                                </div>

                                <!-- Section 7: Save & Reset Actions -->
                                <div class="d-flex align-center justify-between flex-wrap gap-3 mt-3">
                                    <div class="d-flex align-center gap-2">
                                        <button type="submit" class="btn btn-primary btn-lg" id="btnSavePolicy" style="padding: 10px 24px; font-weight: 600;">
                                            <i class="fa-solid fa-floppy-disk mr-2"></i> Save Attendance Policy
                                        </button>
                                        <button type="button" class="btn btn-outline-secondary" onclick="resetPolicyDefaults()" title="Reset to standard institutional defaults">
                                            <i class="fa-solid fa-rotate-left mr-1"></i> Reset to Defaults
                                        </button>
                                    </div>
                                    <div id="policySaveFeedback" class="text-sm font-weight-bold" style="display: none;"></div>
                                </div>
                            </form>
                        </div>
                    </div>"""

# Policy History Modal to append before </body>
modal_html = """
    <!-- Attendance Policy History Audit Modal -->
    <div id="policyHistoryModal" class="modal-overlay hidden" style="background: rgba(10, 15, 29, 0.96); z-index: 99999; backdrop-filter: blur(8px);">
        <div class="modal-card" style="max-width: 760px; margin: auto; background: #131b2e; border: 1px solid rgba(255, 255, 255, 0.12); border-radius: 16px; box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.7);">
            <div class="modal-header justify-between align-center p-3" style="border-bottom: 1px solid rgba(255, 255, 255, 0.08);">
                <h4 class="m-0" style="font-size: 1.05rem; font-weight: 600; color: #f8fafc;">
                    <i class="fa-solid fa-clock-rotate-left text-info mr-2"></i> Attendance Policy Modification History
                </h4>
                <button type="button" class="btn btn-sm btn-link text-muted" onclick="closePolicyHistoryModal()">
                    <i class="fa-solid fa-xmark" style="font-size: 1.2rem;"></i>
                </button>
            </div>
            <div class="modal-body p-3" style="max-height: 480px; overflow-y: auto;">
                <div class="table-responsive">
                    <table class="data-table">
                        <thead>
                            <tr>
                                <th>Timestamp</th>
                                <th>Admin User</th>
                                <th>Action</th>
                                <th>Policy Changes</th>
                            </tr>
                        </thead>
                        <tbody id="policyHistoryTbody">
                            <tr><td colspan="4" class="text-center text-muted py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading history...</td></tr>
                        </tbody>
                    </table>
                </div>
            </div>
            <div class="modal-footer justify-end p-3" style="border-top: 1px solid rgba(255, 255, 255, 0.08);">
                <button type="button" class="btn btn-secondary" onclick="closePolicyHistoryModal()">Close</button>
            </div>
        </div>
    </div>
"""

c_norm = content.replace("\r\n", "\n")
t_old_norm = target_old.replace("\r\n", "\n")
t_new_norm = target_new.replace("\r\n", "\n")

if t_old_norm in c_norm:
    c_norm = c_norm.replace(t_old_norm, t_new_norm)
    # Append modal before </body>
    if "</body>" in c_norm:
        c_norm = c_norm.replace("</body>", modal_html + "\n</body>")
    if "\r\n" in content:
        c_norm = c_norm.replace("\n", "\r\n")
    with open("app/templates/admin_panel.html", "w", encoding="utf-8") as f:
        f.write(c_norm)
    print("SUCCESS: app/templates/admin_panel.html patched")
else:
    print("ERROR: Target block not found in admin_panel.html")
