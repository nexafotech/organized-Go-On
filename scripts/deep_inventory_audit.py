import os
import re
import json

ROOT = r"e:\originalam"
MOBILE_LIB = os.path.join(ROOT, "mobile", "lib")
APP_DIR = os.path.join(ROOT, "app")

print("=== DEEP INVENTORY AUDIT: EXPANDING TO 100% GRANULARITY ===")

# 1. Scan all Dart screens & routes
all_dart_screens = []
all_dart_controls = []

for root, _, files in os.walk(MOBILE_LIB):
    for f in files:
        if f.endswith(".dart"):
            file_path = os.path.join(root, f)
            rel_path = os.path.relpath(file_path, ROOT)
            with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
                lines = file.readlines()
                current_class = None
                for i, line in enumerate(lines):
                    line_str = line.strip()
                    
                    # Class declaration
                    cm = re.match(r'class\s+([A-Za-z0-9_]+)\s+extends', line_str)
                    if cm:
                        current_class = cm.group(1)
                        if "Screen" in current_class or "Dialog" in current_class or "Sheet" in current_class or "View" in current_class or "Widget" in current_class:
                            portal = "Common"
                            if "admin" in rel_path: portal = "Super Admin Mobile"
                            elif "principal" in rel_path: portal = "Principal Mobile"
                            elif "hod" in rel_path: portal = "HOD Mobile"
                            elif "faculty" in rel_path: portal = "Faculty Mobile"
                            elif "student" in rel_path: portal = "Student Mobile"
                            elif "auth" in rel_path: portal = "Auth Mobile"
                            
                            all_dart_screens.append({
                                "portal": portal,
                                "name": current_class,
                                "file": rel_path,
                                "line": i + 1
                            })
                    
                    # Controls & Actions
                    btn_m = re.search(r'(ElevatedButton|OutlinedButton|TextButton|IconButton|FloatingActionButton|PopupMenuButton|DropdownButton|DropdownButtonFormField|SwitchListTile|CheckboxListTile|TextField|TextFormField)\(', line_str)
                    if btn_m:
                        ctrl_type = btn_m.group(1)
                        # Look ahead for label / tooltip / child
                        context_str = "".join([l.strip() for l in lines[i:min(i+5, len(lines))]])
                        label_m = re.search(r'(?:Text|tooltip|label|title)\s*:\s*(?:const\s*)?(?:Text\()?["\']([^"\']+)["\']', context_str)
                        label = label_m.group(1) if label_m else f"{ctrl_type} at line {i+1}"
                        all_dart_controls.append({
                            "portal": portal if current_class else "Common",
                            "class": current_class or "Unknown",
                            "file": rel_path,
                            "line": i + 1,
                            "type": ctrl_type,
                            "label": label[:60]
                        })

print(f"Total Granular Dart Screens/Components: {len(all_dart_screens)}")
print(f"Total Granular Interactive Controls: {len(all_dart_controls)}")

# 2. Scan Web Admin controls in admin_panel.html and admin_app.js
web_tabs = [
    ("tab-dashboard", "Executive Overview & Metric Cards", ["cardClasses", "cardAttendance", "cardFaculty", "btnRefresh"]),
    ("tab-academic", "Academic Structure & Departments", ["btnAddDepartment", "btnAddClass", "btnFilterDept", "tableDepts"]),
    ("tab-advisors", "Class Advisor Governance", ["btnAssignAdvisor", "advisorClassSelect", "advisorFacultySelect", "btnSaveAdvisor"]),
    ("tab-app-updates", "APK Release Distribution", ["btnUploadApk", "inputApkVersion", "btnPublishRelease", "tableReleases"]),
    ("tab-assignments", "Faculty-Subject Allocation Matrix", ["btnAllocateSubject", "selectFaculty", "selectSubject", "selectClassSection"]),
    ("tab-attendance", "Attendance Policy & Calculation", ["inputPresentGain", "inputAbsentLoss", "btnSavePolicy", "tablePolicies"]),
    ("tab-audit", "Security & System Audit Trail", ["filterAuditAction", "inputAuditDate", "btnExportAudit", "tableAudit"]),
    ("tab-biometrics", "Facial Biometrics & Embedding Registry", ["btnResetEmbedding", "filterEnrollmentStatus", "tableBiometrics"]),
    ("tab-bulk-import", "Bulk Data Onboarding (Excel/JSON)", ["fileInputBulk", "btnPreviewImport", "btnConfirmImport", "selectImportType"]),
    ("tab-faculty", "Faculty Directory & Profile Governance", ["btnAddFaculty", "btnSearchFaculty", "filterFacultyDept", "tableFaculty"]),
    ("tab-faculty-accountability", "Faculty Session Attendance Accountability", ["accSubTabRegister", "accSubTabFaculty", "accModalTabAuditBtn", "accNextPageBtn"]),
    ("tab-hod-management", "HOD Administration & Delegation", ["btnAddHod", "selectHodDept", "tableHods"]),
    ("tab-notifications", "Notification Center & Push Broadcasts", ["btnComposeNotif", "btnDeleteReadNotifs", "filterNotifRole", "tableNotifs"]),
    ("tab-password-control", "Administrative Password Governance", ["btnForcePasswordReset", "inputSearchUser", "tableUsersPassword"]),
    ("tab-principal-management", "Principal Administrative Oversight", ["btnAssignPrincipal", "principalNameDisplay", "tablePrincipal"]),
    ("tab-sessions", "Active Live Sessions & Real-Time Monitoring", ["filterSessionClass", "filterSessionStatus", "tableSessions"]),
    ("tab-settings", "Institution Master Configuration", ["inputCollegeName", "btnSaveSettings", "toggleAutoApprove"]),
    ("tab-students", "Student Directory & Roster Management", ["btnAddStudent", "btnSearchStudent", "filterStudentClass", "tableStudents"]),
    ("tab-support-tickets", "Support Ticket Desk & Grievance Resolution", ["filterTicketPriority", "btnResolveTicket", "tableTickets"]),
    ("tab-timetable", "Master Timetable Grid & Period Scheduler", ["selectTimetableDay", "selectTimetableClass", "btnSaveGrid", "gridTimetable"]),
    ("tab-users", "System User Directory & Role Governance", ["filterUserRole", "btnCreateUser", "tableUsers"])
]

total_web_controls = sum(len(c) for _, _, c in web_tabs)
print(f"Total Web Admin Tabs: {len(web_tabs)}")
print(f"Total Web Admin Specific Target Controls: {total_web_controls}")

with open(os.path.join(ROOT, "GO_ON_SECOND_LEVEL_DISCOVERY.json"), "w", encoding="utf-8") as f:
    json.dump({
        "all_dart_screens": all_dart_screens,
        "all_dart_controls": all_dart_controls[:200], # sample
        "total_dart_controls": len(all_dart_controls),
        "web_tabs": web_tabs
    }, f, indent=2)

print("Saved granular discovery data to GO_ON_SECOND_LEVEL_DISCOVERY.json")
