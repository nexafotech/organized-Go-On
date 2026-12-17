import re
import os

def patch_admin_panel():
    path = "app/templates/admin_panel.html"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Timetable import box buttons & clear
    old_timetable = '''                                <div class="file-upload-row mb-2">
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
                                </div>'''

    new_timetable = '''                                <div class="file-upload-row mb-2 d-flex align-items-center justify-between">
                                    <div class="d-flex align-items-center gap-2">
                                        <input type="file" id="timetableFileInput" accept=".json" style="display:none" onchange="handleImportFileSelected('timetable', this)">
                                        <button type="button" class="btn btn-sm btn-outline-info" onclick="document.getElementById('timetableFileInput').click()">
                                            <i class="fa-solid fa-folder-open"></i> Upload Timetable JSON
                                        </button>
                                        <span id="timetableFileName" class="small text-muted ml-2">No file chosen</span>
                                    </div>
                                    <button type="button" class="btn btn-sm btn-outline-secondary" onclick="clearImportBox('timetable')" title="Clear input">
                                        <i class="fa-solid fa-eraser"></i> Clear
                                    </button>
                                </div>
                                <textarea id="importTimetableJSON" class="form-control code-input" rows="4" placeholder='[{"class_name": "Class 1", "day_of_week": "Monday", "period_number": 1, "subject_code": "FDS"}]'></textarea>
                                <div class="btn-group w-100 gap-2 mt-2">
                                    <button id="btnPreviewTimetable" class="btn btn-outline-info flex-1" onclick="submitImport('timetable', true)">
                                        <i class="fa-solid fa-magnifying-glass"></i> Preview & Validate
                                    </button>
                                    <button id="btnConfirmTimetable" class="btn btn-primary flex-1" onclick="submitImport('timetable', false)">
                                        <i class="fa-solid fa-cloud-arrow-up"></i> Confirm Import
                                    </button>
                                </div>'''

    # Normalize line endings for replacement
    content = content.replace("\r\n", "\n")
    old_timetable = old_timetable.replace("\r\n", "\n")
    new_timetable = new_timetable.replace("\r\n", "\n")

    if old_timetable in content:
        content = content.replace(old_timetable, new_timetable)
        print("Patched timetable box in admin_panel.html")
    else:
        print("Timetable pattern not found in admin_panel.html")

    # 2. Students import box
    old_students = '''                                <div class="file-upload-row mb-2">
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
                                </div>'''

    new_students = '''                                <div class="file-upload-row mb-2 d-flex align-items-center justify-between">
                                    <div class="d-flex align-items-center gap-2">
                                        <input type="file" id="studentsFileInput" accept=".json" style="display:none" onchange="handleImportFileSelected('students', this)">
                                        <button type="button" class="btn btn-sm btn-outline-success" onclick="document.getElementById('studentsFileInput').click()">
                                            <i class="fa-solid fa-folder-open"></i> Upload Students JSON
                                        </button>
                                        <span id="studentsFileName" class="small text-muted ml-2">No file chosen</span>
                                    </div>
                                    <button type="button" class="btn btn-sm btn-outline-secondary" onclick="clearImportBox('students')" title="Clear input">
                                        <i class="fa-solid fa-eraser"></i> Clear
                                    </button>
                                </div>
                                <textarea id="importStudentsJSON" class="form-control code-input" rows="4" placeholder='[{"roll_number": "STU001", "full_name": "John Doe", "class_name": "Class 1"}]'></textarea>
                                <div class="btn-group w-100 gap-2 mt-2">
                                    <button id="btnPreviewStudents" class="btn btn-outline-info flex-1" onclick="submitImport('students', true)">
                                        <i class="fa-solid fa-magnifying-glass"></i> Preview & Validate
                                    </button>
                                    <button id="btnConfirmStudents" class="btn btn-success flex-1" onclick="submitImport('students', false)">
                                        <i class="fa-solid fa-user-plus"></i> Confirm Import
                                    </button>
                                </div>'''

    old_students = old_students.replace("\r\n", "\n")
    new_students = new_students.replace("\r\n", "\n")
    if old_students in content:
        content = content.replace(old_students, new_students)
        print("Patched students box in admin_panel.html")

    # 3. Faculty import box
    old_faculty = '''                                <div class="file-upload-row mb-2">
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
                                </div>'''

    new_faculty = '''                                <div class="file-upload-row mb-2 d-flex align-items-center justify-between">
                                    <div class="d-flex align-items-center gap-2">
                                        <input type="file" id="facultyFileInput" accept=".json" style="display:none" onchange="handleImportFileSelected('faculty', this)">
                                        <button type="button" class="btn btn-sm btn-outline-warning" onclick="document.getElementById('facultyFileInput').click()">
                                            <i class="fa-solid fa-folder-open"></i> Upload Faculty JSON
                                        </button>
                                        <span id="facultyFileName" class="small text-muted ml-2">No file chosen</span>
                                    </div>
                                    <button type="button" class="btn btn-sm btn-outline-secondary" onclick="clearImportBox('faculty')" title="Clear input">
                                        <i class="fa-solid fa-eraser"></i> Clear
                                    </button>
                                </div>
                                <textarea id="importFacultyJSON" class="form-control code-input" rows="4" placeholder='[{"username": "prof_smith", "email": "smith@college.edu", "employee_id": "FAC001", "full_name": "Dr. Smith"}]'></textarea>
                                <div class="btn-group w-100 gap-2 mt-2">
                                    <button id="btnPreviewFaculty" class="btn btn-outline-info flex-1" onclick="submitImport('faculty', true)">
                                        <i class="fa-solid fa-magnifying-glass"></i> Preview & Validate
                                    </button>
                                    <button id="btnConfirmFaculty" class="btn btn-warning flex-1" onclick="submitImport('faculty', false)">
                                        <i class="fa-solid fa-user-tie"></i> Confirm Import
                                    </button>
                                </div>'''

    old_faculty = old_faculty.replace("\r\n", "\n")
    new_faculty = new_faculty.replace("\r\n", "\n")
    if old_faculty in content:
        content = content.replace(old_faculty, new_faculty)
        print("Patched faculty box in admin_panel.html")

    # 4. Subjects import box
    old_subjects = '''                                <div class="file-upload-row mb-2">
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
                                </div>'''

    new_subjects = '''                                <div class="file-upload-row mb-2 d-flex align-items-center justify-between">
                                    <div class="d-flex align-items-center gap-2">
                                        <input type="file" id="subjectsFileInput" accept=".json" style="display:none" onchange="handleImportFileSelected('subjects', this)">
                                        <button type="button" class="btn btn-sm btn-outline-secondary" onclick="document.getElementById('subjectsFileInput').click()">
                                            <i class="fa-solid fa-folder-open"></i> Upload Subjects JSON
                                        </button>
                                        <span id="subjectsFileName" class="small text-muted ml-2">No file chosen</span>
                                    </div>
                                    <button type="button" class="btn btn-sm btn-outline-secondary" onclick="clearImportBox('subjects')" title="Clear input">
                                        <i class="fa-solid fa-eraser"></i> Clear
                                    </button>
                                </div>
                                <textarea id="importSubjectsJSON" class="form-control code-input" rows="4" placeholder='[{"code": "FDS", "name": "Foundations of Data Science"}]'></textarea>
                                <div class="btn-group w-100 gap-2 mt-2">
                                    <button id="btnPreviewSubjects" class="btn btn-outline-info flex-1" onclick="submitImport('subjects', true)">
                                        <i class="fa-solid fa-magnifying-glass"></i> Preview & Validate
                                    </button>
                                    <button id="btnConfirmSubjects" class="btn btn-secondary flex-1" onclick="submitImport('subjects', false)">
                                        <i class="fa-solid fa-file-import"></i> Confirm Import
                                    </button>
                                </div>'''

    old_subjects = old_subjects.replace("\r\n", "\n")
    new_subjects = new_subjects.replace("\r\n", "\n")
    if old_subjects in content:
        content = content.replace(old_subjects, new_subjects)
        print("Patched subjects box in admin_panel.html")

    # 5. Results box header dismiss button
    old_res_header = '''                                <h4 id="importResultHeaderTitle"><i class="fa-solid fa-square-poll-vertical"></i> Import Execution Summary</h4>
                                <div id="importSummaryBadges" class="d-flex flex-wrap gap-2"></div>'''

    new_res_header = '''                                <div class="d-flex align-items-center gap-2">
                                    <h4 id="importResultHeaderTitle" class="mb-0"><i class="fa-solid fa-square-poll-vertical"></i> Import Execution Summary</h4>
                                    <button type="button" class="btn btn-sm btn-outline-secondary" onclick="document.getElementById('importResultsBox').classList.add('hidden')" title="Dismiss Results">
                                        <i class="fa-solid fa-xmark"></i>
                                    </button>
                                </div>
                                <div id="importSummaryBadges" class="d-flex flex-wrap gap-2"></div>'''

    old_res_header = old_res_header.replace("\r\n", "\n")
    new_res_header = new_res_header.replace("\r\n", "\n")
    if old_res_header in content:
        content = content.replace(old_res_header, new_res_header)
        print("Patched results box header in admin_panel.html")

    with open(path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(content)
    print("Saved admin_panel.html")

if __name__ == "__main__":
    patch_admin_panel()
