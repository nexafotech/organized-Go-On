import os

def patch():
    path = "app/static/js/admin_app.js"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # Normalize newlines
    content = content.replace("\r\n", "\n")

    # 1. Update status badge logic in renderImportRecordsTable
    old_status_logic = """                    let badgeClass = 'badge-secondary';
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
                    }"""

    new_status_logic = """                    let badgeClass = 'badge-secondary';
                    let statusLabel = r.status || 'INFO';
                    if (r.status === 'VALID' || r.status === 'CREATED') {
                        badgeClass = 'badge-success';
                        statusLabel = 'VALID';
                    } else if (r.status === 'SKIPPED') {
                        badgeClass = 'badge-secondary';
                        statusLabel = 'SKIPPED';
                    } else if (r.status === 'VERIFICATION_REQUIRED' || r.verification_required) {
                        badgeClass = 'badge-warning';
                        statusLabel = 'UNVERIFIED';
                    } else if (r.status === 'CONFLICT') {
                        badgeClass = 'badge-danger';
                        statusLabel = 'CONFLICT';
                    } else if (r.status === 'ERROR' || r.blocking) {
                        badgeClass = 'badge-danger';
                        statusLabel = 'BLOCKING ERROR';
                    }"""

    if old_status_logic in content:
        content = content.replace(old_status_logic, new_status_logic)
        print("Patched status badge logic in admin_app.js")
    else:
        print("Status badge logic target not found")

    # 2. Update filter counts and button labels in filterBar
    old_filter_logic = """    let records = data.records;
    if (currentImportFilter === 'errors') {
        records = records.filter(r => r.status === 'ERROR' || r.blocking === true);
    } else if (currentImportFilter === 'warnings') {
        records = records.filter(r => r.status === 'WARNING' || r.status === 'VERIFICATION_REQUIRED');
    } else if (currentImportFilter === 'valid') {
        records = records.filter(r => r.status === 'VALID' || r.status === 'CREATED');
    }"""

    new_filter_logic = """    let records = data.records;
    if (currentImportFilter === 'errors') {
        records = records.filter(r => r.status === 'ERROR' || r.status === 'CONFLICT' || (r.blocking === true && r.status !== 'VERIFICATION_REQUIRED'));
    } else if (currentImportFilter === 'warnings') {
        records = records.filter(r => r.status === 'WARNING' || r.status === 'VERIFICATION_REQUIRED');
    } else if (currentImportFilter === 'valid') {
        records = records.filter(r => r.status === 'VALID' || r.status === 'CREATED');
    }"""

    if old_filter_logic in content:
        content = content.replace(old_filter_logic, new_filter_logic)
        print("Patched filter records logic in admin_app.js")
    else:
        print("Filter records logic target not found")

    # 3. Update filter counts and button rendering
    old_counts_and_buttons = """        const errCount = data.records.filter(r => r.status === 'ERROR' || r.blocking).length;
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
        `;"""

    new_counts_and_buttons = """        const errCount = data.records.filter(r => r.status === 'ERROR' || r.status === 'CONFLICT' || (r.blocking === true && r.status !== 'VERIFICATION_REQUIRED')).length;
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
                    Unverified / Warnings (${warnCount})
                </button>
                <button type="button" class="btn btn-sm btn-outline-success import-filter-btn ${currentImportFilter === 'valid' ? 'active' : ''}" data-filter="valid" onclick="filterImportResults('valid')">
                    Valid (${validCount})
                </button>
            </div>
            <span class="small text-muted">Showing ${currentImportFilter.toUpperCase()} records</span>
        `;"""

    if old_counts_and_buttons in content:
        content = content.replace(old_counts_and_buttons, new_counts_and_buttons)
        print("Patched filter bar counts and buttons in admin_app.js")
    else:
        print("Filter counts and buttons target not found")

    with open(path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(content)
    print("Saved admin_app.js")

if __name__ == "__main__":
    patch()
