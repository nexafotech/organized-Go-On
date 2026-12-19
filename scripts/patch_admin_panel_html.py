import sys

path = 'app/templates/admin_panel.html'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Update Total Dispatched Logs label to Total Dispatch Records
old_card = '''                    <div class="metric-card">
                        <div class="card-icon bg-purple-glow"><i class="fa-solid fa-paper-plane"></i></div>
                        <div class="card-data">
                            <h3 id="statNotifTotalLogs">--</h3>
                            <span>Total Dispatched Logs</span>
                        </div>
                    </div>'''

new_card = '''                    <div class="metric-card">
                        <div class="card-icon bg-purple-glow"><i class="fa-solid fa-paper-plane"></i></div>
                        <div class="card-data">
                            <h3 id="statNotifTotalLogs">--</h3>
                            <span title="Total in-app recipient notification records stored in system">Total Dispatch Records</span>
                        </div>
                    </div>'''

# 2. Update user group input to have datalist
old_user_group = '''                                <div class="form-group hidden" id="notifUserGroup">
                                    <label><i class="fa-solid fa-user mr-1"></i> Enter User Identifier</label>
                                    <input type="text" id="notifTargetUser" class="form-control" placeholder="e.g. 721025149001, fac01, or numeric ID">
                                </div>'''

new_user_group = '''                                <div class="form-group hidden" id="notifUserGroup">
                                    <label><i class="fa-solid fa-user mr-1"></i> Select or Enter User Identifier</label>
                                    <input type="text" id="notifTargetUser" list="notifUserDatalist" class="form-control" placeholder="Search by roll number, employee ID, username, or name...">
                                    <datalist id="notifUserDatalist"></datalist>
                                    <small class="text-muted">Type to search active students or faculty members.</small>
                                </div>'''

# 3. Update Card 3 and Card 4
old_cards_3_4 = '''                <!-- Card 3: Pending Scheduled Broadcasts -->
                <div class="panel-card mt-4">
                    <div class="card-header justify-between">
                        <h3><i class="fa-solid fa-calendar-check"></i> Pending Scheduled Broadcasts</h3>
                        <button class="btn btn-outline-secondary btn-sm" onclick="loadScheduledNotifications()">
                            <i class="fa-solid fa-rotate-right"></i> Refresh Queue
                        </button>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="data-table" id="scheduledNotificationsTable">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>Scheduled For (UTC / Local)</th>
                                        <th>Title</th>
                                        <th>Audience & Target</th>
                                        <th>Channel</th>
                                        <th>Status</th>
                                        <th>Action</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr><td colspan="7" class="text-center text-muted">Loading scheduled queue...</td></tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                <!-- Card 4: Notification Delivery & Audit History -->
                <div class="panel-card mt-4">
                    <div class="card-header justify-between">
                        <h3><i class="fa-solid fa-list-check"></i> Notification Delivery & Audit Logs</h3>
                        <div class="d-flex align-center gap-2">
                            <select id="notifLogTypeFilter" class="form-control form-control-sm" style="width: 200px;" onchange="loadNotificationLogs()">
                                <option value="">All Notification Types</option>
                                <option value="ADMIN">ADMIN (Broadcasts)</option>
                                <option value="NEXT_CLASS_STUDENT">NEXT_CLASS_STUDENT</option>
                                <option value="NEXT_CLASS_FACULTY">NEXT_CLASS_FACULTY</option>
                                <option value="ATTENDANCE">ATTENDANCE</option>
                                <option value="ACCOUNT">ACCOUNT</option>
                            </select>
                            <button class="btn btn-outline-secondary btn-sm" onclick="loadNotificationLogs()">
                                <i class="fa-solid fa-rotate-right"></i> Refresh Logs
                            </button>
                        </div>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="data-table" id="notificationLogsTable">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>Timestamp</th>
                                        <th>Recipient User ID</th>
                                        <th>Type & Channel</th>
                                        <th>Title & Body</th>
                                        <th>Delivery Status</th>
                                        <th>Payload</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr><td colspan="7" class="text-center text-muted">Loading notification logs...</td></tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>'''

new_cards_3_4 = '''                <!-- Card 3: Scheduled Broadcasts -->
                <div class="panel-card mt-4">
                    <div class="card-header justify-between flex-wrap gap-2">
                        <h3><i class="fa-solid fa-calendar-check"></i> Scheduled Broadcasts</h3>
                        <div class="d-flex align-center flex-wrap gap-2">
                            <select id="scheduledStatusFilter" class="form-control form-control-sm" style="width: 150px;" onchange="loadScheduledNotifications()">
                                <option value="">All Statuses</option>
                                <option value="PENDING" selected>Pending</option>
                                <option value="SENT">Sent / Dispatched</option>
                                <option value="CANCELLED">Cancelled</option>
                                <option value="FAILED">Failed</option>
                            </select>
                            <button class="btn btn-outline-secondary btn-sm" onclick="loadScheduledNotifications()">
                                <i class="fa-solid fa-rotate-right"></i> Refresh Queue
                            </button>
                        </div>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="data-table" id="scheduledNotificationsTable">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>Scheduled For (UTC / Local)</th>
                                        <th>Title</th>
                                        <th>Audience & Target</th>
                                        <th>Channel</th>
                                        <th>Status</th>
                                        <th>Action</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr><td colspan="7" class="text-center text-muted">Loading scheduled queue...</td></tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                <!-- Card 4: Notification Delivery & Audit History -->
                <div class="panel-card mt-4">
                    <div class="card-header justify-between flex-wrap gap-2">
                        <div class="d-flex align-center gap-2">
                            <h3><i class="fa-solid fa-list-check"></i> Notification Delivery & Audit Logs</h3>
                            <span id="notifLogsShowingBadge" class="badge badge-secondary" style="font-size: 0.78rem;">Loading...</span>
                        </div>
                        <div class="d-flex align-center flex-wrap gap-2">
                            <select id="notifLogTypeFilter" class="form-control form-control-sm" style="width: 170px;" onchange="resetNotifLogsPageAndLoad()">
                                <option value="">All Types</option>
                                <option value="ADMIN">ADMIN (Broadcasts)</option>
                                <option value="NEXT_CLASS_STUDENT">NEXT_CLASS_STUDENT</option>
                                <option value="NEXT_CLASS_FACULTY">NEXT_CLASS_FACULTY</option>
                                <option value="ATTENDANCE">ATTENDANCE</option>
                                <option value="ACCOUNT">ACCOUNT</option>
                            </select>
                            <select id="notifLogStatusFilter" class="form-control form-control-sm" style="width: 150px;" onchange="resetNotifLogsPageAndLoad()">
                                <option value="">All Statuses</option>
                                <option value="PROVIDER_ACCEPTED">FCM Accepted</option>
                                <option value="STORED">In-App Only</option>
                                <option value="SIMULATED">Simulated</option>
                                <option value="FAILED">Failed</option>
                            </select>
                            <button class="btn btn-outline-secondary btn-sm" onclick="loadNotificationLogs()">
                                <i class="fa-solid fa-rotate-right"></i> Refresh
                            </button>
                        </div>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="data-table" id="notificationLogsTable">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>Timestamp</th>
                                        <th>Recipient</th>
                                        <th>Type & Channel</th>
                                        <th>Title & Message</th>
                                        <th>Delivery Status</th>
                                        <th>Payload</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr><td colspan="7" class="text-center text-muted">Loading notification logs...</td></tr>
                                </tbody>
                            </table>
                        </div>
                        <div class="d-flex justify-between align-center mt-3 pt-2 flex-wrap gap-2" style="border-top: 1px solid var(--border-color);">
                            <div class="text-muted" style="font-size: 0.85rem;" id="notifLogsPaginationInfo">Page 1</div>
                            <div class="d-flex gap-2">
                                <button type="button" id="btnPrevNotifLogs" class="btn btn-sm btn-outline-secondary" onclick="changeNotifLogsPage(-1)" disabled>
                                    <i class="fa-solid fa-chevron-left mr-1"></i> Previous
                                </button>
                                <button type="button" id="btnNextNotifLogs" class="btn btn-sm btn-outline-secondary" onclick="changeNotifLogsPage(1)">
                                    Next <i class="fa-solid fa-chevron-right ml-1"></i>
                                </button>
                            </div>
                        </div>
                    </div>
                </div>'''

# Normalize newlines
text_norm = text.replace('\r\n', '\n')
old_card_norm = old_card.replace('\r\n', '\n')
new_card_norm = new_card.replace('\r\n', '\n')
old_user_norm = old_user_group.replace('\r\n', '\n')
new_user_norm = new_user_group.replace('\r\n', '\n')
old_c34_norm = old_cards_3_4.replace('\r\n', '\n')
new_c34_norm = new_cards_3_4.replace('\r\n', '\n')

assert old_card_norm in text_norm, 'old_card_norm not found'
text_norm = text_norm.replace(old_card_norm, new_card_norm, 1)

assert old_user_norm in text_norm, 'old_user_norm not found'
text_norm = text_norm.replace(old_user_norm, new_user_norm, 1)

assert old_c34_norm in text_norm, 'old_c34_norm not found'
text_norm = text_norm.replace(old_c34_norm, new_c34_norm, 1)

if '\r\n' in text:
    text_norm = text_norm.replace('\n', '\r\n')

with open(path, 'w', encoding='utf-8') as f:
    f.write(text_norm)

print('Successfully updated app/templates/admin_panel.html')
