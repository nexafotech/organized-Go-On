# Patch app/static/js/admin_app.js
with open("app/static/js/admin_app.js", "r", encoding="utf-8") as f:
    js_code = f.read()

old_switch = "    switch (page) {"
new_switch = """    switch (page) {
        case 'principal-management':
        case 'principal_management':
        case 'principals':
        case 'principal': {
            const s = document.getElementById('principalSearchInput')?.value?.trim();
            const inst = document.getElementById('principalInstFilter')?.value;
            if (s) params.append('search', s);
            if (inst) params.append('institution', inst);
            break;
        }
        case 'hod-management':
        case 'hod_management':
        case 'hods':
        case 'hod': {
            const s = document.getElementById('hodSearchInput')?.value?.trim();
            const dept = document.getElementById('hodDeptFilter')?.value;
            if (s) params.append('search', s);
            if (dept) params.append('department', dept);
            break;
        }"""

if old_switch in js_code and "case 'principal-management':" not in js_code:
    js_code = js_code.replace(old_switch, new_switch, 1)
    print("Added principal & hod cases to collectPageExportParams in admin_app.js")
    with open("app/static/js/admin_app.js", "w", encoding="utf-8") as f:
        f.write(js_code)


# Patch app/templates/admin_panel.html
with open("app/templates/admin_panel.html", "r", encoding="utf-8") as f:
    html_code = f.read()

old_prin_header = """                        <div class="d-flex align-center gap-2">
                            <button type="button" class="btn btn-primary" onclick="openCreatePrincipalModal()">
                                <i class="fa-solid fa-plus mr-1"></i> Provision Principal
                            </button>
                            <button type="button" class="btn btn-outline-secondary" onclick="loadPrincipalManagementTab()">
                                <i class="fa-solid fa-rotate mr-1"></i> Refresh
                            </button>
                        </div>"""

new_prin_header = """                        <div class="d-flex align-center gap-2">
                            <div class="export-btn-group">
                                <button type="button" class="btn btn-sm btn-outline-danger btn-export-action" onclick="exportAdminReport('principal-management', 'pdf')">
                                    <i class="fa-solid fa-file-pdf"></i> <span class="export-btn-text">PDF</span>
                                </button>
                                <button type="button" class="btn btn-sm btn-outline-success btn-export-action" onclick="exportAdminReport('principal-management', 'excel')">
                                    <i class="fa-solid fa-file-excel"></i> <span class="export-btn-text">Excel</span>
                                </button>
                            </div>
                            <button type="button" class="btn btn-primary" onclick="openCreatePrincipalModal()">
                                <i class="fa-solid fa-plus mr-1"></i> Provision Principal
                            </button>
                            <button type="button" class="btn btn-outline-secondary" onclick="loadPrincipalManagementTab()">
                                <i class="fa-solid fa-rotate mr-1"></i> Refresh
                            </button>
                        </div>"""

if old_prin_header in html_code:
    html_code = html_code.replace(old_prin_header, new_prin_header)
    print("Added export button group to tab-principal-management")

old_hod_header = """                        <div class="d-flex align-center gap-2">
                            <button type="button" class="btn btn-primary" onclick="openCreateHodModal()">
                                <i class="fa-solid fa-plus mr-1"></i> Provision HOD
                            </button>
                            <button type="button" class="btn btn-outline-secondary" onclick="loadHodManagementTab()">
                                <i class="fa-solid fa-rotate mr-1"></i> Refresh
                            </button>
                        </div>"""

new_hod_header = """                        <div class="d-flex align-center gap-2">
                            <div class="export-btn-group">
                                <button type="button" class="btn btn-sm btn-outline-danger btn-export-action" onclick="exportAdminReport('hod-management', 'pdf')">
                                    <i class="fa-solid fa-file-pdf"></i> <span class="export-btn-text">PDF</span>
                                </button>
                                <button type="button" class="btn btn-sm btn-outline-success btn-export-action" onclick="exportAdminReport('hod-management', 'excel')">
                                    <i class="fa-solid fa-file-excel"></i> <span class="export-btn-text">Excel</span>
                                </button>
                            </div>
                            <button type="button" class="btn btn-primary" onclick="openCreateHodModal()">
                                <i class="fa-solid fa-plus mr-1"></i> Provision HOD
                            </button>
                            <button type="button" class="btn btn-outline-secondary" onclick="loadHodManagementTab()">
                                <i class="fa-solid fa-rotate mr-1"></i> Refresh
                            </button>
                        </div>"""

if old_hod_header in html_code:
    html_code = html_code.replace(old_hod_header, new_hod_header)
    print("Added export button group to tab-hod-management")

with open("app/templates/admin_panel.html", "w", encoding="utf-8") as f:
    f.write(html_code)
