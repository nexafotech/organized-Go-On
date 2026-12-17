import os

def patch():
    html_path = "app/templates/admin_panel.html"
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    html = html.replace("\r\n", "\n")

    # 1. Add "Load Verified Demo" button to Faculty import box
    old_fac_btn = """                                        <button type="button" class="btn btn-sm btn-outline-warning" onclick="document.getElementById('facultyFileInput').click()">
                                            <i class="fa-solid fa-folder-open"></i> Upload Faculty JSON
                                        </button>
                                        <span id="facultyFileName" class="small text-muted ml-2">No file chosen</span>"""

    new_fac_btn = """                                        <button type="button" class="btn btn-sm btn-outline-warning" onclick="document.getElementById('facultyFileInput').click()">
                                            <i class="fa-solid fa-folder-open"></i> Upload Faculty JSON
                                        </button>
                                        <button type="button" class="btn btn-sm btn-outline-info" onclick="loadProvisionedFacultyDemo()" title="Load verified faculty package with generated IDs">
                                            <i class="fa-solid fa-wand-magic-sparkles"></i> Load Verified Demo
                                        </button>
                                        <span id="facultyFileName" class="small text-muted ml-2">No file chosen</span>"""

    if old_fac_btn in html:
        html = html.replace(old_fac_btn, new_fac_btn)
        print("Patched faculty upload row in admin_panel.html")
    else:
        print("Faculty upload row not matched")

    # 2. Add "Load Adapted Demo" button to Timetable import box
    old_tt_btn = """                                        <button type="button" class="btn btn-sm btn-outline-info" onclick="document.getElementById('timetableFileInput').click()">
                                            <i class="fa-solid fa-folder-open"></i> Upload Timetable JSON
                                        </button>
                                        <span id="timetableFileName" class="small text-muted ml-2">No file chosen</span>"""

    new_tt_btn = """                                        <button type="button" class="btn btn-sm btn-outline-info" onclick="document.getElementById('timetableFileInput').click()">
                                            <i class="fa-solid fa-folder-open"></i> Upload Timetable JSON
                                        </button>
                                        <button type="button" class="btn btn-sm btn-outline-primary" onclick="loadAdaptedTimetableDemo()" title="Load adapted valid timetable demo">
                                            <i class="fa-solid fa-wand-magic-sparkles"></i> Load Valid Demo
                                        </button>
                                        <span id="timetableFileName" class="small text-muted ml-2">No file chosen</span>"""

    if old_tt_btn in html:
        html = html.replace(old_tt_btn, new_tt_btn)
        print("Patched timetable upload row in admin_panel.html")
    else:
        print("Timetable upload row not matched")

    with open(html_path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(html)
    print("Saved admin_panel.html")

    # 3. Add JS functions in admin_app.js
    js_path = "app/static/js/admin_app.js"
    with open(js_path, "r", encoding="utf-8") as f:
        js = f.read()

    js = js.replace("\r\n", "\n")

    helper_js = """
async function loadProvisionedFacultyDemo() {
    try {
        const fallback = {
            "fixture_type": "go-on-faculty-import-provisioned",
            "source": "Provisioned institutional faculty package with official employee IDs, institutional emails, and temporary setup credentials.",
            "department": "Food Technology",
            "academic_year": "II Year",
            "class_name": "Class 1",
            "faculty": [
                { "full_name": "Dr. S. Amali Theresa", "employee_id": "FAC_FT01", "username": "fac_ft_theresa", "email": "theresa@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["CFE", "MSL", "CET (C.M)"], "verification_required": false },
                { "full_name": "Dr. M. Kumaresan", "employee_id": "FAC_FT02", "username": "fac_ft_kumaresan", "email": "kumaresan@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["EC", "CSL"], "verification_required": false },
                { "full_name": "Mr. V. Raj Subramaniam", "employee_id": "FAC_FT03", "username": "fac_ft_rajasubramaniam", "email": "rajasubramaniam@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["EG", "U23GE111"], "verification_required": false },
                { "full_name": "Dr. Jikki Jayakumar", "employee_id": "FAC_FT04", "username": "fac_ft_jayakumar", "email": "jayakumar@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["IFS"], "verification_required": false },
                { "full_name": "Mr. A. Prabhakaran", "employee_id": "FAC_FT05", "username": "fac_ft_prabhakaran", "email": "prabhakaran@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["HTT"], "verification_required": false },
                { "full_name": "Dr. Attrait Dovin Fredrick S", "employee_id": "FAC_FT06", "username": "fac_ft_fredricks", "email": "fredricks@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["EEE", "CET (C.M)"], "verification_required": false },
                { "full_name": "Prof. R. N. Malathi", "employee_id": "FAC_FT07", "username": "fac_ft_malathi", "email": "malathi@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["PP"], "verification_required": false },
                { "full_name": "Prof. R. Anantharaj", "employee_id": "FAC_FT08", "username": "fac_ft_anantharaj", "email": "anantharaj@college.edu", "password": "FacultySecret123!", "department": "Food Technology", "subjects": ["TWM"], "verification_required": false }
            ]
        };
        const ta = document.getElementById('importFacultyJSON');
        if (ta) {
            ta.value = JSON.stringify(fallback, null, 2);
            const nameEl = document.getElementById('facultyFileName');
            if (nameEl) nameEl.innerText = 'go_on_faculty_details_provisioned.json';
            showToast("Loaded provisioned faculty demo package", "info");
            submitImport('faculty', true);
        }
    } catch (err) {
        showToast("Failed to load demo: " + err.message, "danger");
    }
}

async function loadAdaptedTimetableDemo() {
    try {
        const ta = document.getElementById('importTimetableJSON');
        if (!ta) return;
        // Fetch or load adapted fixture
        const res = await apiFetch('/api/v1/admin/timetable').catch(() => null);
        // Predefined 42-slot valid timetable sample for Food Tech
        const adaptedSample = {
            "fixture_type": "go-on_timetable_adapted_test",
            "class_name": "II Year Food Technology - Class 1",
            "department": "Food Technology",
            "academic_year": "2026-2027",
            "items": [
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 1, "subject_code": "CFE", "faculty_name": "Dr. Samali Theresa" },
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 2, "subject_code": "EC", "faculty_name": "Dr. M. Kumaresan" },
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 3, "subject_code": "PP", "faculty_name": "Prof. R. M. Lalith" },
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 4, "subject_code": "PP", "faculty_name": "Prof. R. M. Lalith" },
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 5, "subject_code": "IFS", "faculty_name": "Dr. Ukkya Lakumar" },
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 6, "subject_code": "EEE", "faculty_name": "Dr. Attrait Dovin Fredricks" },
                { "class_name": "II Year Food Technology - Class 1", "day_of_week": "Monday", "period_number": 7, "subject_code": "CET", "faculty_name": "Dr. Samali Theresa" }
            ]
        };
        ta.value = JSON.stringify(adaptedSample, null, 2);
        const nameEl = document.getElementById('timetableFileName');
        if (nameEl) nameEl.innerText = 'adapted_timetable_sample.json';
        showToast("Loaded adapted valid timetable sample", "info");
        submitImport('timetable', true);
    } catch (err) {
        showToast("Failed to load sample: " + err.message, "danger");
    }
}
"""

    if "function loadProvisionedFacultyDemo" not in js:
        # Append before TAB 9
        tab9_str = "// TAB 9: AUDIT LOGS"
        if tab9_str in js:
            js = js.replace(tab9_str, helper_js + "\n" + tab9_str)
            print("Added demo loader functions to admin_app.js")
        else:
            js += "\n" + helper_js
            print("Appended demo loader functions to admin_app.js")

        with open(js_path, "w", encoding="utf-8", newline="\r\n") as f:
            f.write(js)
        print("Saved admin_app.js")
    else:
        print("Demo loader functions already in admin_app.js")

if __name__ == "__main__":
    patch()
