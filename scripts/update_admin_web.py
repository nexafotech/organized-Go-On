import os

# 1. Update app/templates/admin_panel.html
html_path = "app/templates/admin_panel.html"
with open(html_path, "r", encoding="utf-8") as f:
    html_content = f.read()

# Sidebar replacement
sidebar_target = """                <a href="#hod-management" class="menu-item" data-tab="hod-management">
                    <i class="fa-solid fa-user-tie"></i>
                    <span>HOD Accounts</span>
                </a>"""

sidebar_replacement = """                <a href="#principal-management" class="menu-item" data-tab="principal-management">
                    <i class="fa-solid fa-graduation-cap"></i>
                    <span>Principal Accounts</span>
                </a>
                <a href="#hod-management" class="menu-item" data-tab="hod-management">
                    <i class="fa-solid fa-user-tie"></i>
                    <span>HOD Accounts</span>
                </a>"""

if sidebar_target in html_content:
    html_content = html_content.replace(sidebar_target, sidebar_replacement, 1)
    print("Sidebar updated successfully!")
else:
    print("Warning: sidebar target not found directly. Checking with CRLF...")
    sidebar_target_crlf = sidebar_target.replace("\n", "\r\n")
    sidebar_replacement_crlf = sidebar_replacement.replace("\n", "\r\n")
    if sidebar_target_crlf in html_content:
        html_content = html_content.replace(sidebar_target_crlf, sidebar_replacement_crlf, 1)
        print("Sidebar updated with CRLF!")

# Rename HOD Support Inbox in sidebar to Support & Helpdesk Inbox
html_content = html_content.replace("<span>HOD Support Inbox</span>", "<span>Support & Helpdesk Inbox</span>")

# Tab section: Add Tab Principal Management before Tab HOD Management
tab_target = "            <!-- Tab: HOD Management -->"
principal_tab_html = """            <!-- Tab: Principal Management -->
            <section id="tab-principal-management" class="tab-content">
                <div class="metrics-grid mb-4">
                    <div class="metric-card">
                        <div class="card-icon bg-info-glow"><i class="fa-solid fa-graduation-cap"></i></div>
                        <div class="card-data">
                            <h3 id="statTotalPrincipals">0</h3>
                            <span>Total Principals</span>
                        </div>
                    </div>
                    <div class="metric-card">
                        <div class="card-icon bg-success-glow"><i class="fa-solid fa-circle-check"></i></div>
                        <div class="card-data">
                            <h3 id="statActivePrincipals">0</h3>
                            <span>Active Accounts</span>
                        </div>
                    </div>
                    <div class="metric-card">
                        <div class="card-icon bg-purple-glow"><i class="fa-solid fa-building-columns"></i></div>
                        <div class="card-data">
                            <h3 id="statCoveredInstitutions">0</h3>
                            <span>Institutions Covered</span>
                        </div>
                    </div>
                </div>

                <div class="panel-card mb-4">
                    <div class="card-header justify-between flex-wrap gap-2">
                        <div>
                            <h3><i class="fa-solid fa-graduation-cap text-primary mr-2"></i> Principal Accounts & Institutional Scope</h3>
                            <p class="text-muted text-sm mt-1">Provision institutional Principal accounts, assign college executive scopes, and manage access credentials.</p>
                        </div>
                        <div class="d-flex align-center gap-2">
                            <button type="button" class="btn btn-primary" onclick="openCreatePrincipalModal()">
                                <i class="fa-solid fa-plus mr-1"></i> Provision Principal
                            </button>
                            <button type="button" class="btn btn-outline-secondary" onclick="loadPrincipalManagementTab()">
                                <i class="fa-solid fa-rotate mr-1"></i> Refresh
                            </button>
                        </div>
                    </div>
                    <div class="card-body">
                        <div class="search-filter-box flex-wrap gap-2 mb-3">
                            <input type="text" id="principalSearchInput" placeholder="Search by name, employee ID, institution..." class="form-control" style="min-width: 260px;" oninput="renderPrincipalTable()">
                            <select id="principalInstFilter" class="form-control" onchange="renderPrincipalTable()">
                                <option value="">All Institutions</option>
                            </select>
                        </div>
                        <div class="table-responsive">
                            <table class="data-table" id="principalAccountsTable">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>Full Name</th>
                                        <th>Employee ID</th>
                                        <th>Username</th>
                                        <th>Institution / College</th>
                                        <th>Email / Phone</th>
                                        <th>Status</th>
                                        <th>Actions</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr><td colspan="8" class="text-center text-muted py-4"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Loading Principal accounts...</td></tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </section>

"""

if tab_target in html_content:
    html_content = html_content.replace(tab_target, principal_tab_html + tab_target, 1)
    print("Principal tab HTML inserted!")
else:
    tab_target_crlf = tab_target.replace("\n", "\r\n")
    if tab_target_crlf in html_content:
        html_content = html_content.replace(tab_target_crlf, principal_tab_html.replace("\n", "\r\n") + tab_target_crlf, 1)
        print("Principal tab HTML inserted with CRLF!")

# Add Role filter to Support Tickets filter box
support_filter_target = '<select id="ticketStatusFilter" class="form-control" onchange="filterSupportTickets()">'
support_filter_replacement = """<select id="ticketRoleFilter" class="form-control" onchange="filterSupportTickets()">
                                <option value="">All Requesters</option>
                                <option value="PRINCIPAL">Principals Only</option>
                                <option value="HOD">HODs Only</option>
                            </select>
                            <select id="ticketStatusFilter" class="form-control" onchange="filterSupportTickets()">"""

if support_filter_target in html_content:
    html_content = html_content.replace(support_filter_target, support_filter_replacement, 1)
    print("Role filter added to support tickets!")

# Update table headers in Support Tickets
html_content = html_content.replace("<th>Department</th>", "<th>Institution / Dept</th>")
html_content = html_content.replace("<th>HOD Requester</th>", "<th>Requester & Role</th>")
html_content = html_content.replace("HOD Support & Helpdesk Inbox", "Support & Helpdesk Inbox")

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)
print("Saved admin_panel.html successfully!")
