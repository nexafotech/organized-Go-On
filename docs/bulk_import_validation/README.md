# go-On Bulk Data Import & Automatic ID Assignment Guide

This document specifies the official bulk import schemas, exact dependency order, required and optional fields, automatic server-side ID generation rules, and step-by-step UI workflow for the go-On Super Admin Bulk Import Center (`/admin#bulk-import`).

---

## 1. Import Order & Dependency Matrix

To maintain relational integrity, datasets must be imported in the following order:

```mermaid
flowchart TD
    Step1["Step 1: Classes & Subjects\n(go_on_subjects_classes_import_valid.json)"] --> Step2["Step 2: Faculty Accounts\n(go_on_faculty_import_valid.json)"]
    Step1 --> Step3["Step 3: Student Roster\n(go_on_student_import_valid.json)"]
    Step2 --> Step4["Step 4: Timetable Schedule\n(go_on_timetable_import_valid.json)"]
    
    Seed["Consolidated Alternative:\nOfficial College Seed Bundle\n(go_on_college_seed_bundle_valid.json)"]
```

| Step | Import Category | Target Endpoint | Prerequisite Records |
| :--- | :--- | :--- | :--- |
| **1** | Classes & Subjects | `POST /api/v1/admin/import/subjects`<br>`POST /api/v1/admin/import/classes` | Academic periods configured |
| **2** | Faculty | `POST /api/v1/admin/import/faculty` | Departments exist |
| **3** | Students | `POST /api/v1/admin/import/students` | Target Class Section must exist from Step 1 |
| **4** | Timetable Schedule | `POST /api/v1/admin/import/timetable` | Class Section (Step 1), Subjects (Step 1), and Faculty (Step 2) |
| **All-in-One** | College Seed Bundle | `POST /api/v1/admin/import/college-seed` | Consolidated package executes Steps 1-4 automatically |

---

## 2. Server-Side Automatic Identifier Policies

### A. Faculty Employee ID Generation (`generate_next_faculty_id`)
* **Policy**: When a new faculty member is created via manual entry, bulk JSON import, or seed bundle without an `employee_id` (or with `employee_id: "AUTO"`), the server automatically generates the next sequential identifier.
* **Institutional Convention**:
  * If the database contains existing 2-digit IDs (e.g. `FAC01`..`FAC08`), the system seamlessly continues the sequence: `FAC09`, `FAC10`, `FAC11`...
  * If the database contains 3-digit IDs (e.g. `FAC001`) or is empty, it uses 3-digit formatting: `FAC001`, `FAC002`, `FAC003`...
* **Uniqueness & Safety**: Concurrency-safe, checks both `Faculty.employee_id` and `User.login_identifier`, and never overwrites historical records.

### B. Student Registration Number Generation (`generate_next_student_registration`)
* **Policy**: When a student is created without a `roll_number` (or with `roll_number: "AUTO"`), the server assigns a unique sequential 12-digit registration number following institutional rules.
* **12-Digit Structure**:
  * `7210`: Institution college code
  * `25` / `24` / `26`: 2-digit admission year derived from the student's class grade level (II Year = `25`, III Year = `24`, I Year = `26`)
  * `149`: 3-digit department code (`149` for Cyber Security / Computer Science)
  * `xxx`: 3-digit student roll sequence (`001` through `299`, strictly segregated from lateral entries at `301+`).
* **Uniqueness**: Sequence is scoped to the target class and prefix, guaranteeing that existing students are never renumbered or collided with.

---

## 3. Supported JSON Fixture Schemas

### 1. `go_on_subjects_classes_import_valid.json`
* **Root**: Object containing `"classes"` array and `"subjects"` array (or raw array of subjects).
* **Fields per Class**:
  * `name` *(string, required)*: Full class section name (e.g. `"II Year Food Technology - Class 1"`).
  * `grade_level` *(string, required)*: `"I Year"`, `"II Year"`, `"III Year"`, `"IV Year"`.
  * `academic_year` *(string, required)*: Academic session (e.g. `"2026-2027"`).
* **Fields per Subject**:
  * `code` *(string, required)*: Short subject code (e.g. `"CFE"`, `"PP"`).
  * `name` *(string, required)*: Full subject title.
  * `department` *(string, optional)*: Department name.
  * `subject_code` *(string, optional)*: Official university syllabus code (e.g. `"U23MA102"`).

### 2. `go_on_faculty_import_valid.json`
* **Root**: JSON array of faculty objects.
* **Fields per Faculty**:
  * `full_name` *(string, required)*: Faculty member's name.
  * `employee_id` *(string, optional)*: Official ID (e.g. `"FAC_FT_101"`). If omitted, server assigns next available sequential ID.
  * `username` *(string, optional)*: Login username. Defaults to lowercase employee ID.
  * `email` *(string, optional)*: Institutional email. Defaults to `{username}@college.edu`.
  * `department` *(string, optional)*: Academic department (e.g. `"Food Technology"`).
  * `password` *(string, optional)*: Initial setup password. If omitted, a temporary setup password is generated.

### 3. `go_on_student_import_valid.json`
* **Root**: JSON array of student objects.
* **Fields per Student**:
  * `full_name` *(string, required)*: Student's full name.
  * `class_name` *(string, required)*: Name of registered ClassSection (must exist in database).
  * `roll_number` *(string, optional)*: 12-digit registration number. If omitted, server generates sequential registration number.
  * `email` *(string, optional)*: Student email. Defaults to `{roll_number}@student.college.edu`.
  * `department` *(string, optional)*: Academic department.
  * `semester` *(string, optional)*: Current semester number (e.g. `"3"`).
  * `password` *(string, optional)*: Initial password. Defaults to temporary student credentials.

### 4. `go_on_timetable_import_valid.json`
* **Root**: Object containing `"class_name"`, `"department"`, `"academic_year"`, and `"items"` array (or raw array of items).
* **Fields per Slot Item**:
  * `class_name` *(string, required)*: Target class section.
  * `day_of_week` *(string, required)*: `"Monday"` through `"Saturday"`.
  * `period_number` *(integer, required)*: 1 through 7.
  * `subject_code` *(string, required)*: Must match a registered subject code.
  * `faculty_employee_id` *(string, optional)*: Assigned faculty identifier.
* **Multi-period Labs**: Consecutive periods (e.g. Periods 5, 6, 7 on Friday) with the same lab subject represent multi-period blocks.

### 5. `go_on_college_seed_bundle_valid.json`
* **Root**: Consolidated dictionary containing:
  * `"class_sections"`
  * `"periods"`
  * `"subjects"`
  * `"faculty"`
  * `"faculty_assignments"`
  * `"timetable"`

---

## 4. UI Execution Workflow in Super Admin Portal

1. Navigate to `http://localhost:8000/admin#bulk-import` (or Cloudflare tunnel URL).
2. Select the import category box:
   * **Timetable Schedule**: Upload JSON or paste into textarea.
   * **Students**: Upload JSON or paste into textarea.
   * **Faculty**: Upload JSON or paste into textarea.
   * **Subjects / Classes**: Upload JSON or paste into textarea.
3. Click **"Preview & Validate"** (`dry_run=true`):
   * Inspect the **Import Execution Summary** panel.
   * Badges display `Total Records`, `Valid`, `Skipped`, `Conflicts`, and `Errors`.
   * If blocking discrepancies exist, the **"Confirm Import"** button is automatically disabled and actionable guidance is displayed.
4. If validation succeeds (`Ready to Commit` badge appears), click **"Confirm Import"** (`dry_run=false`):
   * Data is committed transactionally.
   * Toast notification confirms created and skipped counts.
   * Database read-back confirms records are persisted.
5. Use **"Clear"** button to reset textareas and file inputs for subsequent imports.
6. Use **"PDF"** and **"Excel"** export buttons in the card header to export the bulk import registry at any time.
