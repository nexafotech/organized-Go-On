path_service = 'mobile/lib/services/hod_service.dart'
with open(path_service, 'r', encoding='utf-8') as f:
    s = f.read()

target_srv = """  Future<List<HodStudentItem>> fetchStudents({
    int? classId,
    String? search,
    String? semester,
    bool shortageOnly = false,
    int page = 1,
    int pageSize = 50,
    bool clearPrevious = false,
  }) async {
    if (clearPrevious) {
      _students = [];
      _totalStudents = 0;
    }
    _isLoading = true;"""

repl_srv = """  Future<List<HodStudentItem>> fetchStudents({
    int? classId,
    String? search,
    String? semester,
    bool shortageOnly = false,
    int page = 1,
    int pageSize = 50,
  }) async {
    _isLoading = true;"""

if target_srv in s:
    s = s.replace(target_srv, repl_srv, 1)
    with open(path_service, 'w', encoding='utf-8') as f:
        f.write(s)
    print("Fixed hod_service.dart")
else:
    print("hod_service already fixed or not matched")

path_screen = 'mobile/lib/hod/screens/hod_dashboard_screen.dart'
with open(path_screen, 'r', encoding='utf-8') as f:
    d = f.read()

d = d.replace("HodClassItem(id: 0, name: 'All Classes', semester: '', department: '')", "HodClassItem(id: 0, name: 'All Classes', advisorName: '', studentCount: 0)")
d = d.replace("HodClassItem(id: 0, name: '', semester: '', department: '')", "HodClassItem(id: 0, name: '', advisorName: '', studentCount: 0)")
d = d.replace("clearPrevious: true,", "")

with open(path_screen, 'w', encoding='utf-8') as f:
    d = f.write(d)
print("Fixed hod_dashboard_screen.dart")
