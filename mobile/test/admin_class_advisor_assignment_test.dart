import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:attendance_marker_mobile/models/admin_class_advisor_model.dart';
import 'package:attendance_marker_mobile/services/admin_service.dart';
import 'package:attendance_marker_mobile/admin/screens/admin_class_advisor_screen.dart';

class MockAdminService extends ChangeNotifier implements AdminService {
  List<AdminClassSectionModel> _classes = [];
  List<AdminFacultyOptionModel> _eligibleFaculty = [];
  bool _isLoading = false;
  bool _isActionLoading = false;
  String? _errorMessage;
  String? _successMessage;

  @override
  List<AdminClassSectionModel> get classes => _classes;
  set mockClasses(List<AdminClassSectionModel> list) {
    _classes = list;
    notifyListeners();
  }

  @override
  List<AdminFacultyOptionModel> get eligibleFaculty => _eligibleFaculty;
  set mockFaculty(List<AdminFacultyOptionModel> list) {
    _eligibleFaculty = list;
    notifyListeners();
  }

  @override
  bool get isLoading => _isLoading;
  @override
  bool get isActionLoading => _isActionLoading;
  @override
  String? get errorMessage => _errorMessage;
  @override
  String? get successMessage => _successMessage;

  bool fetchClassesCalled = false;
  bool fetchEligibleFacultyCalled = false;
  int? assignedClassId;
  int? assignedFacultyId;
  int? removedClassId;

  @override
  Future<List<AdminClassSectionModel>> fetchClasses() async {
    fetchClassesCalled = true;
    return _classes;
  }

  @override
  Future<List<AdminFacultyOptionModel>> fetchEligibleFaculty() async {
    fetchEligibleFacultyCalled = true;
    return _eligibleFaculty;
  }

  @override
  Future<bool> assignClassAdvisor({
    required int classId,
    required int facultyId,
  }) async {
    assignedClassId = classId;
    assignedFacultyId = facultyId;
    _successMessage = 'Class Advisor assigned successfully';
    notifyListeners();
    return true;
  }

  @override
  Future<bool> removeClassAdvisor(int classId) async {
    removedClassId = classId;
    _successMessage = 'Class Advisor removed successfully';
    notifyListeners();
    return true;
  }

  @override
  void clearMessages() {
    _errorMessage = null;
    _successMessage = null;
    notifyListeners();
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  group('Admin Class Advisor Model Tests', () {
    test('AdminClassSectionModel parses assigned advisor correctly', () {
      final json = {
        'id': 10,
        'name': 'CSE-A',
        'academic_year': '2025-2026',
        'grade_level': 'II CSE',
        'student_count': 45,
        'class_advisor_id': 5,
        'class_advisor_name': 'Dr. Alan Turing',
        'class_advisor_employee_id': 'EMP005',
        'class_advisor_department': 'Computer Science',
      };

      final model = AdminClassSectionModel.fromJson(json);

      expect(model.id, 10);
      expect(model.name, 'CSE-A');
      expect(model.academicYear, '2025-2026');
      expect(model.gradeLevel, 'II CSE');
      expect(model.studentCount, 45);
      expect(model.classAdvisorId, 5);
      expect(model.classAdvisorName, 'Dr. Alan Turing');
      expect(model.classAdvisorEmployeeId, 'EMP005');
      expect(model.classAdvisorDepartment, 'Computer Science');
      expect(model.hasAdvisor, true);
    });

    test('AdminClassSectionModel parses unassigned advisor correctly', () {
      final json = {
        'id': 20,
        'name': 'ECE-B',
        'academic_year': '2025-2026',
        'grade_level': null,
        'student_count': 30,
        'class_advisor_id': null,
        'class_advisor_name': null,
        'class_advisor_employee_id': null,
      };

      final model = AdminClassSectionModel.fromJson(json);

      expect(model.id, 20);
      expect(model.name, 'ECE-B');
      expect(model.hasAdvisor, false);
      expect(model.classAdvisorId, isNull);
    });

    test('AdminFacultyOptionModel parses correctly', () {
      final json = {
        'id': 7,
        'employee_id': 'EMP007',
        'full_name': 'Grace Hopper',
        'department': 'Computer Science',
        'is_active': true,
      };

      final model = AdminFacultyOptionModel.fromJson(json);

      expect(model.id, 7);
      expect(model.employeeId, 'EMP007');
      expect(model.fullName, 'Grace Hopper');
      expect(model.department, 'Computer Science');
      expect(model.isActive, true);
    });
  });

  group('AdminClassAdvisorScreen Widget Tests', () {
    late MockAdminService mockService;

    final testClasses = [
      const AdminClassSectionModel(
        id: 1,
        name: 'CSE-A',
        academicYear: '2025-2026',
        gradeLevel: 'II CSE',
        studentCount: 40,
        classAdvisorId: 101,
        classAdvisorName: 'Dr. Alan Turing',
        classAdvisorEmployeeId: 'EMP101',
        classAdvisorDepartment: 'Computer Science',
      ),
      const AdminClassSectionModel(
        id: 2,
        name: 'CSE-B',
        academicYear: '2025-2026',
        gradeLevel: 'II CSE',
        studentCount: 42,
        classAdvisorId: null,
        classAdvisorName: null,
        classAdvisorEmployeeId: null,
      ),
      const AdminClassSectionModel(
        id: 3,
        name: 'ECE-A',
        academicYear: '2024-2025',
        gradeLevel: 'III ECE',
        studentCount: 38,
        classAdvisorId: null,
        classAdvisorName: null,
      ),
    ];

    final testFaculty = [
      const AdminFacultyOptionModel(
        id: 101,
        employeeId: 'EMP101',
        fullName: 'Dr. Alan Turing',
        department: 'Computer Science',
        isActive: true,
      ),
      const AdminFacultyOptionModel(
        id: 102,
        employeeId: 'EMP102',
        fullName: 'Dr. Ada Lovelace',
        department: 'Information Technology',
        isActive: true,
      ),
    ];

    setUp(() {
      mockService = MockAdminService();
      mockService.mockClasses = testClasses;
      mockService.mockFaculty = testFaculty;
    });

    Widget createTestWidget() {
      return ChangeNotifierProvider<AdminService>.value(
        value: mockService,
        child: const MaterialApp(
          home: AdminClassAdvisorScreen(),
        ),
      );
    }

    testWidgets('Renders AppBar, Overview Metrics, and Class Cards',
        (WidgetTester tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() => tester.view.resetPhysicalSize());

      await tester.pumpWidget(createTestWidget());
      await tester.pumpAndSettle();

      // Check AppBar
      expect(find.text('Class Advisor Assignment'), findsOneWidget);
      expect(find.text('Institutional Class Supervision'), findsOneWidget);

      // Check Metrics
      expect(find.text('Total Classes'), findsOneWidget);
      expect(find.text('3'), findsOneWidget); // Total
      expect(find.text('Assigned'), findsWidgets);
      expect(find.text('Unassigned'), findsWidgets);
      expect(find.text('Faculty'), findsOneWidget);

      // Check Class Cards
      expect(find.text('CSE-A'), findsOneWidget);
      expect(find.text('CSE-B'), findsOneWidget);
      expect(find.text('ECE-A'), findsOneWidget);

      // Check Advisor status text
      expect(find.text('Dr. Alan Turing'), findsOneWidget);
      expect(find.text('No Class Advisor Designated'), findsNWidgets(2));
    });

    testWidgets('Filter by Status Chips (All, Assigned, Unassigned)',
        (WidgetTester tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() => tester.view.resetPhysicalSize());

      await tester.pumpWidget(createTestWidget());
      await tester.pumpAndSettle();

      final assignedChipFinder = find.descendant(
        of: find.byType(SingleChildScrollView),
        matching: find.text('Assigned'),
      );
      final unassignedChipFinder = find.descendant(
        of: find.byType(SingleChildScrollView),
        matching: find.text('Unassigned'),
      );
      final allChipFinder = find.descendant(
        of: find.byType(SingleChildScrollView),
        matching: find.text('All'),
      );

      // Tap 'Assigned' filter chip
      await tester.tap(assignedChipFinder);
      await tester.pumpAndSettle();

      expect(find.text('CSE-A'), findsOneWidget);
      expect(find.text('CSE-B'), findsNothing);
      expect(find.text('ECE-A'), findsNothing);

      // Tap 'Unassigned' filter chip
      await tester.tap(unassignedChipFinder);
      await tester.pumpAndSettle();

      expect(find.text('CSE-A'), findsNothing);
      expect(find.text('CSE-B'), findsOneWidget);
      expect(find.text('ECE-A'), findsOneWidget);

      // Tap 'All' filter chip
      await tester.tap(allChipFinder);
      await tester.pumpAndSettle();

      expect(find.text('CSE-A'), findsOneWidget);
      expect(find.text('CSE-B'), findsOneWidget);
      expect(find.text('ECE-A'), findsOneWidget);
    });

    testWidgets('Search query filters classes dynamically',
        (WidgetTester tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() => tester.view.resetPhysicalSize());

      await tester.pumpWidget(createTestWidget());
      await tester.pumpAndSettle();

      // Search for ECE
      await tester.enterText(
          find.byType(TextField).first, 'ECE');
      await tester.pumpAndSettle();

      expect(find.text('ECE-A'), findsOneWidget);
      expect(find.text('CSE-A'), findsNothing);
      expect(find.text('CSE-B'), findsNothing);
    });

    testWidgets('Assign Advisor button opens faculty selection sheet',
        (WidgetTester tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() => tester.view.resetPhysicalSize());

      await tester.pumpWidget(createTestWidget());
      await tester.pumpAndSettle();

      // Find 'Assign Advisor' on unassigned CSE-B
      final assignButton = find.widgetWithText(ElevatedButton, 'Assign Advisor');
      expect(assignButton, findsWidgets);

      await tester.tap(assignButton.first);
      await tester.pumpAndSettle();

      // Bottom sheet header
      expect(find.text('Assign Class Advisor'), findsOneWidget);
      expect(find.text('Target Class: CSE-B'), findsOneWidget);

      // Eligible faculty list
      expect(find.text('Dr. Ada Lovelace'), findsOneWidget);
      expect(find.text('Dr. Alan Turing'), findsWidgets);
    });

    testWidgets('Reassign Advisor button shows replacement confirmation dialog',
        (WidgetTester tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() => tester.view.resetPhysicalSize());

      await tester.pumpWidget(createTestWidget());
      await tester.pumpAndSettle();

      // Find 'Change Advisor' button on assigned CSE-A
      final changeButton = find.widgetWithText(ElevatedButton, 'Change Advisor');
      expect(changeButton, findsOneWidget);

      await tester.tap(changeButton);
      await tester.pumpAndSettle();

      // Sheet opens
      expect(find.text('Change Class Advisor'), findsOneWidget);
      expect(find.text('Target Class: CSE-A'), findsOneWidget);

      // Select new faculty Dr. Ada Lovelace (id 102)
      await tester.tap(find.text('Dr. Ada Lovelace'));
      await tester.pumpAndSettle();

      // Tap 'Save Assignment'
      final saveButton = find.widgetWithText(ElevatedButton, 'Save Assignment');
      await tester.tap(saveButton);
      await tester.pumpAndSettle();

      // Replacement confirmation dialog
      expect(find.text('Confirm Reassignment'), findsOneWidget);
      expect(find.textContaining('Dr. Alan Turing'), findsWidgets);
      expect(find.textContaining('Dr. Ada Lovelace'), findsWidgets);
      expect(find.text('Confirm'), findsOneWidget);

      // Confirm reassignment
      await tester.tap(find.text('Confirm'));
      await tester.pumpAndSettle();

      expect(mockService.assignedClassId, 1);
      expect(mockService.assignedFacultyId, 102);
    });

    testWidgets('Remove Advisor button shows remove confirmation dialog',
        (WidgetTester tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() => tester.view.resetPhysicalSize());

      await tester.pumpWidget(createTestWidget());
      await tester.pumpAndSettle();

      // Find Remove Advisor text button on CSE-A
      final removeButton = find.widgetWithText(TextButton, 'Remove');
      expect(removeButton, findsOneWidget);

      await tester.tap(removeButton);
      await tester.pumpAndSettle();

      // Remove confirmation dialog
      expect(find.text('Remove Class Advisor'), findsOneWidget);
      expect(find.textContaining('Dr. Alan Turing'), findsWidgets);
      expect(find.text('Remove Advisor'), findsOneWidget);

      // Confirm remove
      await tester.tap(find.text('Remove Advisor'));
      await tester.pumpAndSettle();

      expect(mockService.removedClassId, 1);
    });
  });
}
