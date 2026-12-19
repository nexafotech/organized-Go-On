# go-On Super Admin Bulk Import Audit, Working Fixtures & Automatic ID Assignment Report

**Repository:** `E:\originalam`  
**Application Portals:** `http://localhost:8000/admin#bulk-import`  
**Execution Timestamp:** 2026-10-23T20:25:00+05:30  
**Verification Mode:** Desktop Browser (Playwright 1440x1050), Mobile Viewport (390x844), Backend API, and Pytest Suite  

---

## 1. Executive Summary & UI Audit Observations

A visual and structural audit of the Super Admin Bulk Import Center (`/admin#bulk-import`) was conducted against the running application at `http://localhost:8000`.

### What the Real UI Showed
1. **Cards & Controls**:
   - **Official College Seed Bundle**: Action button for automated seed package ingestion.
   - **Import Timetable Schedule (JSON)**: File upload (`.json`), textarea, *Load Valid Demo*, *Preview & Validate*, *Confirm Import*, and *Clear*.
   - **Import Students (JSON)**: File upload, textarea, *Preview & Validate*, *Confirm Import*, and *Clear*.
   - **Import Faculty (JSON)**: File upload, textarea, *Load Verified Demo*, *Preview & Validate*, *Confirm Import*, and *Clear*.
   - **Import Subjects / Classes (JSON)**: File upload, textarea, *Preview & Validate*, *Confirm Import*, and *Clear*.
   - **Header Export Controls**: Dedicated high-fidelity PDF and Excel export buttons (`exportAdminPage('bulk-import', 'pdf')` and `exportAdminPage('bulk-import', 'excel')`).
2. **Interactive UI Verification**:
   - Upload controls accept `.json` files and immediately load content into corresponding code textareas, triggering immediate dry-run preview.
   - Malformed JSON triggers an explicit red toast notification: `Invalid JSON syntax: ...` and keeps the *Confirm Import* action locked.
   - Previews accurately display field-level validation errors, categorized root causes, and badges (`Total`, `Valid`, `Skipped`, `Conflicts`, `Errors`, `Ready to Commit` / `Import Blocked`).
   - Narrow responsive layout (390px mobile) renders all cards, buttons, and badges cleanly without text clipping or button obscuration.
   - PDF and Excel export controls generate non-empty documents (PDF: 42,856 bytes; Excel: 5,917 bytes) containing real database catalog tables.

---

## 2. Proven Root Causes of Import Failures & ID Gaps

1. **Missing Server-Side Auto-ID Assignment**:
   - *Previous behavior*: When faculty JSON or manual creation omitted `employee_id`, the system threw blocking validation errors: `Missing required credentials/identifiers: employee_id`. Similarly, missing `roll_number` in student imports caused `Row X: roll_number and full_name are required`.
   - *Resolution*: Implemented server-side deterministic ID generators (`generate_next_faculty_id` and `generate_next_student_registration`). If an identifier is omitted or specified as `"AUTO"`, the server dynamically assigns the next sequential identifier conforming to institutional rules.

2. **Timetable Dry-Run Preview `can_import` Flag Inversion**:
   - *Previous behavior*: In `import_timetable`, `can_import` was checked via `len(errors) == 0 and len(created) > 0`. Because `dry_run=True` never writes to `created`, `can_import` was always `False` even when 100% of the timetable records were valid.
   - *Resolution*: Corrected `valid_count = len(created) if not dry_run else len([r for r in preview_records if r.get("status") == "VALID"])` and `can_import = len(errors) == 0 and (valid_count > 0 or len(skipped) > 0)`.

3. **Combined Subjects & Classes UI Mismatch**:
   - *Previous behavior*: The UI presented a combined box: "Import Subjects / Classes (JSON)" pointing to `/api/v1/admin/import/subjects`. When users provided a bundle with both `"classes"` and `"subjects"`, the backend only extracted subjects and dropped classes.
   - *Resolution*: Upgraded `/api/v1/admin/import/subjects` to detect combined payloads containing both `"classes"` and `"subjects"`, orchestrating class registration first followed by subject creation in a single transaction.

4. **Multi-Entity College Seed Bundle Dry-Run Isolation**:
   - *Previous behavior*: When previewing a consolidated seed bundle, dependent timetable slots failed because classes, periods, and subjects were not committed in prior dry-run steps.
   - *Resolution*: Implemented nested transaction savepoint validation (`db.begin_nested()`). In `dry_run` mode, entities are staged within the savepoint for relational verification and then rolled back completely.

---

## 3. Actual Endpoints & Schema Requirements

| Workflow | HTTP Endpoint | Accepted Root Structure | Required Fields | Optional Fields |
| :--- | :--- | :--- | :--- | :--- |
| **Classes & Subjects** | `POST /api/v1/admin/import/subjects` | Object `{"classes": [...], "subjects": [...]}` or Array `[...]` | Classes: `name`, `grade_level`<br>Subjects: `code`, `name` | Classes: `academic_year`<br>Subjects: `subject_code`, `department`, `credits` |
| **Faculty Accounts** | `POST /api/v1/admin/import/faculty` | Array `[...]` or Object `{"faculty": [...]}` | `full_name` | `employee_id` (auto-generated if omitted), `username`, `email`, `department`, `password` |
| **Student Roster** | `POST /api/v1/admin/import/students` | Array `[...]` or Object `{"students": [...]}` | `full_name`, `class_name` | `roll_number` (auto-generated if omitted), `email`, `department`, `semester`, `password` |
| **Timetable Schedule** | `POST /api/v1/admin/import/timetable` | Object `{"class_name": "...", "items": [...]}` or Array `[...]` | `class_name`, `day_of_week`, `period_number`, `subject_code` | `faculty_employee_id`, `department`, `academic_year` |
| **College Seed Bundle** | `POST /api/v1/admin/import/college-seed` | Object `{"bundle_name": "...", ...}` | `class_sections`, `periods`, `subjects`, `faculty`, `timetable` | `faculty_assignments`, `academic_year`, `department` |

---

## 4. Automatic ID Generation Policies

### Faculty Employee ID Policy (`generate_next_faculty_id`)
* **Prefix & Numbering**:
  * Scans `Faculty.employee_id` and `User.login_identifier` for `FAC(\d+)`.
  * If existing database uses 2-digit format (e.g. `FAC01`..`FAC08`), it generates `FAC09`, `FAC10`, `FAC11`...
  * If existing database uses 3-digit format (e.g. `FAC001`) or table is empty, it generates `FAC001`, `FAC002`...
* **Concurrency & Gaps**: Uses in-batch `exclude_set` to guarantee that concurrent creation or multi-row bulk imports assign strictly distinct sequential IDs.
* **Deterministic Behavior**: Preserves historical IDs; never overwrites or renumbers existing faculty records.

### Student Registration Number Policy (`generate_next_student_registration`)
* **12-Digit Institutional Standard**:
  * **Digits 1–4**: Institution code (`7210`).
  * **Digits 5–6**: Admission year (`25` for II Year, `24` for III Year, `26` for I Year).
  * **Digits 7–9**: Department code (`149` for CSE / Cyber Security).
  * **Digits 10–12**: Sequential sequence (`001`, `002`, ..., `064`...), with regular admissions strictly segregated below 300 to avoid colliding with lateral entries (`301+`).
* **Class Scoping**: Automatically queries existing students in the target class section to inherit the established class prefix.

---

## 5. Working JSON Fixtures Produced

All 5 valid JSON fixtures are stored in `docs/bulk_import_validation/`:

1. [`go_on_subjects_classes_import_valid.json`](file:///E:/originalam/docs/bulk_import_validation/go_on_subjects_classes_import_valid.json):
   - 1 Class Section (`II Year Food Technology - Class 1`).
   - 9 Verified Subjects (`CFE`, `FTPO`, `FBC`, `FMI`, `PP`, `PP LAB`, `FBC LAB`, `LIB`, `MENTOR`).
2. [`go_on_faculty_import_valid.json`](file:///E:/originalam/docs/bulk_import_validation/go_on_faculty_import_valid.json):
   - 4 Faculty members (`FAC_FT_101` to `FAC_FT_104`) with temporary setup credentials.
3. [`go_on_student_import_valid.json`](file:///E:/originalam/docs/bulk_import_validation/go_on_student_import_valid.json):
   - 4 Students (`721025149801` to `721025149804`) linked to `II Year Food Technology - Class 1`.
4. [`go_on_timetable_import_valid.json`](file:///E:/originalam/docs/bulk_import_validation/go_on_timetable_import_valid.json):
   - 42 weekly slots (Monday–Saturday, Periods 1–7) including 3-period lab blocks (`FBC LAB` and `PP LAB`).
5. [`go_on_college_seed_bundle_valid.json`](file:///E:/originalam/docs/bulk_import_validation/go_on_college_seed_bundle_valid.json):
   - Complete package linking classes, periods, subjects, faculty, assignments, and timetable schedule.
6. [`README.md`](file:///E:/originalam/docs/bulk_import_validation/README.md):
   - Step-by-step documentation on import prerequisites, field schemas, and UI execution.

---

## 6. Code Files Modified

1. `app/services/college_importer.py`:
   - Added `generate_next_faculty_id(db, department, exclude_set)`.
   - Added `generate_next_student_registration(db, class_id, department, grade_level, exclude_set)`.
   - Enhanced `import_faculty` to auto-generate IDs and usernames when omitted or set to `"AUTO"`.
   - Enhanced `import_students` to auto-generate 12-digit registration numbers when omitted or set to `"AUTO"`.
   - Fixed `import_timetable` dry-run return values (`valid_count` and `can_import` calculation).
2. `app/api/admin.py`:
   - Updated `create_faculty` to auto-generate `employee_id` and username on manual entry.
   - Updated `create_student` to auto-generate `roll_number` on manual entry.
   - Updated `admin_import_subjects` to support combined payloads with both classes and subjects.
   - Updated `admin_import_college_seed` with savepoint-backed dry-run relational validation.
3. `app/schemas/user.py`:
   - Made `employee_id`, `username`, and `email` optional in `FacultyCreate`.
4. `app/schemas/student.py`:
   - Made `roll_number` optional in `StudentCreate` and `StudentCreateWithAuth`.

---

## 7. Verification & Test Execution Results

All 21 automated backend tests passed cleanly:

```
tests\test_super_admin_bulk_import_audit.py ..........                   [ 47%]
tests\test_super_admin_bulk_import_validation.py ...........             [100%]
============================= 21 passed in 18.17s =============================
```

### Detailed Test Coverage
1. `test_faculty_auto_id_sequential_and_gap_handling`: Verified sequential progression (`FAC01`..`FAC08` -> `FAC09` -> `FAC10`) and empty DB baseline (`FAC001`).
2. `test_student_auto_registration_12_digit_and_class_prefix`: Verified 12-digit generation (`721025149001` -> `721025149002`), class grade prefix derivation, and lateral entry segregation.
3. `test_validate_go_on_subjects_classes_fixture`: 100% valid preview (`dry_run=true`) for classes and subjects.
4. `test_validate_go_on_faculty_fixture`: 100% valid preview for faculty fixtures.
5. `test_validate_go_on_faculty_fixture_with_auto_ids`: Verified auto-assignment of IDs in bulk preview (`FAC001`, `FAC002`).
6. `test_validate_go_on_student_fixture`: 100% valid preview for student fixtures.
7. `test_validate_go_on_student_fixture_with_auto_registration`: Verified auto-assignment of 12-digit registration numbers in bulk preview (`721025149001`, `721025149002`).
8. `test_validate_go_on_timetable_fixture`: Verified 42-period schedule preview with verified periods and multi-period lab blocks.
9. `test_validate_go_on_college_seed_bundle_fixture`: Verified dry-run savepoint preview for the full seed bundle.
10. `test_full_fixture_import_and_database_readback`: Transactional commit and read-back verification of classes, subjects, faculty, students, and timetable entries.
11. `test_manual_faculty_and_student_creation_auto_id`: Verified manual creation via API endpoints auto-assigns server-side IDs.
12. `test_non_admin_cannot_import`: Verified role-based access control (403 Forbidden for non-admin accounts).
13. `test_timetable_slot_collision_conflict`: Verified conflict detection on double-booked timetable slots.

### UI & Browser Artifacts Captured
- `bulk_import_desktop_clean.png`: Initial Super Admin bulk import view at 1440x1050.
- `bulk_import_timetable_demo_preview.png`: Interactive preview of 42-period timetable schedule with green badges.
- `bulk_import_faculty_demo_preview.png`: Interactive preview of verified faculty package.
- `bulk_import_invalid_json_toast.png`: Error toast and blocked confirmation gate on malformed JSON.
- `bulk_import_subjects_classes_preview.png`: Preview of combined classes and subjects fixture.
- `bulk_import_mobile_responsive.png`: Responsive 390px mobile audit verifying all controls remain accessible.
