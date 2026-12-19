import 'dart:io';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'package:attendance_marker_mobile/models/biometric_enrollment_model.dart';
import 'package:attendance_marker_mobile/services/biometric_enrollment_service.dart';
import 'package:attendance_marker_mobile/student/screens/biometric_enrollment_screen.dart';
import 'package:attendance_marker_mobile/student/widgets/face_movement_animation.dart';

class MockBiometricServiceForAnimation extends ChangeNotifier
    implements BiometricEnrollmentService {
  EnrollmentStatusModel? _status;
  PoseValidationResultModel? _lastValidation;
  bool _isLoading = false;
  String? _errorMessage;
  String? _successMessage;

  @override
  int? get lastErrorStatusCode => null;
  @override
  bool get isNetworkError => false;

  MockBiometricServiceForAnimation({EnrollmentStatusModel? initialStatus})
      : _status = initialStatus ??
            const EnrollmentStatusModel(
              status: 'ENROLLMENT_INCOMPLETE',
              templatesCount: 0,
              requiredTemplates: 3,
              completedSteps: [],
              nextStep: 'FRONTAL',
              message: 'Enrollment incomplete: 0 of 3 captures accepted.',
            );

  @override
  EnrollmentStatusModel? get status => _status;
  @override
  PoseValidationResultModel? get lastValidation => _lastValidation;
  @override
  bool get isLoading => _isLoading;
  @override
  String? get errorMessage => _errorMessage;
  @override
  String? get successMessage => _successMessage;

  @override
  Future<void> fetchEnrollmentStatus() async {}

  @override
  Future<PoseValidationResultModel?> validatePose(File imageFile, String step,
          {bool mirrored = false}) async =>
      _lastValidation;

  @override
  Future<bool> captureTemplate(File imageFile, String step,
          {bool mirrored = false}) async =>
      true;

  @override
  Future<PoseValidationResultModel?> validatePoseBytes(
          Uint8List imageBytes, String filename, String step,
          {bool mirrored = false}) async =>
      _lastValidation;

  @override
  Future<bool> captureTemplateBytes(
          Uint8List imageBytes, String filename, String step,
          {bool mirrored = false}) async =>
      true;

  @override
  Future<bool> resetEnrollment() async {
    _status = const EnrollmentStatusModel(
      status: 'ENROLLMENT_INCOMPLETE',
      templatesCount: 0,
      requiredTemplates: 3,
      completedSteps: [],
      nextStep: 'FRONTAL',
      message: 'Enrollment incomplete: 0 of 3 captures accepted.',
    );
    notifyListeners();
    return true;
  }

  @override
  void clearStatus() {
    _status = null;
    _errorMessage = null;
    _successMessage = null;
    notifyListeners();
  }

  @override
  void clearValidation() {
    _lastValidation = null;
    notifyListeners();
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('FaceMovementPose & Enum Tests', () {
    test('Resolves from step strings accurately', () {
      expect(FaceMovementPoseExt.fromStep('FRONTAL'), FaceMovementPose.front);
      expect(FaceMovementPoseExt.fromStep('LEFT_15'), FaceMovementPose.left);
      expect(FaceMovementPoseExt.fromStep('RIGHT_15'), FaceMovementPose.right);
      expect(FaceMovementPoseExt.fromStep('UP'), FaceMovementPose.up);
      expect(FaceMovementPoseExt.fromStep('DOWN'), FaceMovementPose.down);
    });

    test('Titles and subtitles match specification', () {
      expect(FaceMovementPose.front.title, 'Look at the camera');
      expect(FaceMovementPose.left.title, 'Turn your head to the LEFT');
      expect(FaceMovementPose.right.title, 'Turn your head to the RIGHT');
      expect(FaceMovementPose.up.title, 'Look UP');
      expect(FaceMovementPose.down.title, 'Look DOWN');

      expect(FaceMovementPose.front.subtitle, 'Keep your face inside the circle.');
      expect(FaceMovementPose.left.subtitle, contains('~15° left'));
      expect(FaceMovementPose.right.subtitle, contains('~15° right'));
    });
  });

  group('FaceMovement Widget Component Tests', () {
    testWidgets('FaceMovementTopCard displays correct titles and progress bar',
        (WidgetTester tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: Column(
              children: [
                FaceMovementTopCard(
                  pose: FaceMovementPose.front,
                  holdProgress: 0.0,
                ),
                FaceMovementTopCard(
                  pose: FaceMovementPose.left,
                  holdProgress: 0.6,
                ),
                FaceMovementTopCard(
                  pose: FaceMovementPose.right,
                  holdProgress: 0.8,
                ),
                FaceMovementTopCard(
                  pose: FaceMovementPose.up,
                  holdProgress: 0.4,
                ),
                FaceMovementTopCard(
                  pose: FaceMovementPose.down,
                  holdProgress: 0.2,
                ),
              ],
            ),
          ),
        ),
      );

      expect(find.text('Look at the camera'), findsOneWidget);
      expect(find.text('Keep your face inside the circle.'), findsOneWidget);
      expect(find.text('Turn your head to the LEFT'), findsOneWidget);
      expect(find.text('Turn your head to the RIGHT'), findsOneWidget);
      expect(find.text('Look UP'), findsOneWidget);
      expect(find.text('Look DOWN'), findsOneWidget);

      // Verify linear progress indicators exist for directional poses
      expect(find.byType(LinearProgressIndicator), findsNWidgets(4));
    });

    testWidgets('FaceMovementStatusPill renders status text and follow instruction',
        (WidgetTester tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: Column(
              children: [
                FaceMovementStatusPill(
                  pose: FaceMovementPose.front,
                  isDetected: true,
                ),
                FaceMovementStatusPill(
                  pose: FaceMovementPose.left,
                  isDetected: true,
                ),
              ],
            ),
          ),
        ),
      );

      expect(find.text('Face detected'), findsOneWidget);
      expect(find.text('Good! Hold for a moment...'), findsOneWidget);
      expect(find.text('Please follow the animation'), findsNWidgets(2));
      expect(find.byIcon(Icons.check_circle_rounded), findsNWidgets(2));
    });

    testWidgets('FacePoseSelectorRow renders all 5 poses and handles selection',
        (WidgetTester tester) async {
      FaceMovementPose? selected;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: FacePoseSelectorRow(
              currentPose: FaceMovementPose.front,
              completedSteps: const ['FRONTAL'],
              onPoseSelected: (p) => selected = p,
            ),
          ),
        ),
      );

      expect(find.text('Front'), findsOneWidget);
      expect(find.text('Left'), findsOneWidget);
      expect(find.text('Right'), findsOneWidget);
      expect(find.text('Up'), findsOneWidget);
      expect(find.text('Down'), findsOneWidget);

      // Tap on 'Left' pose
      await tester.tap(find.text('Left'));
      await tester.pump();
      expect(selected, FaceMovementPose.left);

      // Tap on 'Right' pose
      await tester.tap(find.text('Right'));
      await tester.pump();
      expect(selected, FaceMovementPose.right);
    });

    testWidgets('FaceMovementOverlayPainter paints without throwing errors',
        (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SizedBox(
              width: 360,
              height: 360,
              child: CustomPaint(
                painter: FaceMovementOverlayPainter(
                  pose: FaceMovementPose.left,
                  animationValue: 0.5,
                  primaryGreen: const Color(0xFF22C55E),
                ),
              ),
            ),
          ),
        ),
      );

      expect(tester.takeException(), isNull);
    });
  });

  group('BiometricEnrollmentScreen Live Camera & Responsive Layout Tests', () {
    testWidgets('Tapping Take Photo launches live camera view with cancel button',
        (WidgetTester tester) async {
      final mockService = MockBiometricServiceForAnimation();

      await tester.pumpWidget(
        MaterialApp(
          home: ChangeNotifierProvider<BiometricEnrollmentService>.value(
            value: mockService,
            child: const BiometricEnrollmentScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Dismiss intro with ensureVisible
      await tester.ensureVisible(find.text('Start Enrollment'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Start Enrollment'));
      await tester.pumpAndSettle();

      // Tap 'Take Photo for FRONTAL'
      await tester.ensureVisible(find.text('Take Photo for FRONTAL'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Take Photo for FRONTAL'));
      // Pump one frame to start live capture mode
      await tester.pump(const Duration(milliseconds: 100));

      // Should now show the Top Card and Cancel button
      expect(find.text('Look at the camera'), findsOneWidget);
      expect(find.text('✕ Cancel'), findsOneWidget);
      expect(find.byType(FaceMovementTopCard), findsOneWidget);
      expect(find.byType(FaceMovementStatusPill), findsOneWidget);
      expect(find.byType(FacePoseSelectorRow), findsOneWidget);

      // Scroll slightly down to make Cancel button fully tappable
      await tester.drag(find.byType(SingleChildScrollView), const Offset(0, -250));
      await tester.pump(const Duration(milliseconds: 50));

      // Tapping Cancel stops live camera and returns to dashboard
      await tester.tap(find.text('✕ Cancel'));
      await tester.pumpAndSettle();

      expect(find.text('Take Photo for FRONTAL'), findsOneWidget);
      expect(find.text('✕ Cancel'), findsNothing);
    });

    testWidgets('Live Camera View on Narrow Phone (320x640) has 0 overflow',
        (WidgetTester tester) async {
      tester.view.physicalSize = const Size(320, 640);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() => tester.view.resetPhysicalSize());

      final mockService = MockBiometricServiceForAnimation();

      await tester.pumpWidget(
        MaterialApp(
          home: ChangeNotifierProvider<BiometricEnrollmentService>.value(
            value: mockService,
            child: const BiometricEnrollmentScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Start Enrollment'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Start Enrollment'));
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Take Photo for FRONTAL'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Take Photo for FRONTAL'));
      await tester.pump(const Duration(milliseconds: 100));

      expect(tester.takeException(), isNull);
      expect(find.text('✕ Cancel'), findsOneWidget);

      // Scroll and Cancel to clean up
      await tester.drag(find.byType(SingleChildScrollView), const Offset(0, -250));
      await tester.pump(const Duration(milliseconds: 50));
      await tester.tap(find.text('✕ Cancel'));
      await tester.pumpAndSettle();
    });

    testWidgets('Live Camera View on Galaxy S24 (390x844) has 0 overflow',
        (WidgetTester tester) async {
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() => tester.view.resetPhysicalSize());

      final mockService = MockBiometricServiceForAnimation();

      await tester.pumpWidget(
        MaterialApp(
          home: ChangeNotifierProvider<BiometricEnrollmentService>.value(
            value: mockService,
            child: const BiometricEnrollmentScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Start Enrollment'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Start Enrollment'));
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Take Photo for FRONTAL'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Take Photo for FRONTAL'));
      await tester.pump(const Duration(milliseconds: 100));

      expect(tester.takeException(), isNull);
      expect(find.text('✕ Cancel'), findsOneWidget);

      await tester.drag(find.byType(SingleChildScrollView), const Offset(0, -200));
      await tester.pump(const Duration(milliseconds: 50));
      await tester.tap(find.text('✕ Cancel'));
      await tester.pumpAndSettle();
    });

    testWidgets(
        'Switching poses via FacePoseSelectorRow during live capture updates state',
        (WidgetTester tester) async {
      final mockService = MockBiometricServiceForAnimation();

      await tester.pumpWidget(
        MaterialApp(
          home: ChangeNotifierProvider<BiometricEnrollmentService>.value(
            value: mockService,
            child: const BiometricEnrollmentScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Start Enrollment'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Start Enrollment'));
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Take Photo for FRONTAL'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Take Photo for FRONTAL'));
      await tester.pump(const Duration(milliseconds: 100));

      expect(find.text('Look at the camera'), findsOneWidget);

      // Scroll down to see selector row
      await tester.drag(find.byType(SingleChildScrollView), const Offset(0, -150));
      await tester.pump(const Duration(milliseconds: 50));

      // Tap 'Left' pose in selector row
      await tester.tap(find.text('Left'));
      await tester.pump(const Duration(milliseconds: 50));
      expect(find.text('Turn your head to the LEFT'), findsOneWidget);

      // Tap 'Right' pose in selector row
      await tester.tap(find.text('Right'));
      await tester.pump(const Duration(milliseconds: 50));
      expect(find.text('Turn your head to the RIGHT'), findsOneWidget);

      // Tap 'Up' pose in selector row
      await tester.tap(find.text('Up'));
      await tester.pump(const Duration(milliseconds: 50));
      expect(find.text('Look UP'), findsOneWidget);

      // Tap 'Down' pose in selector row
      await tester.tap(find.text('Down'));
      await tester.pump(const Duration(milliseconds: 50));
      expect(find.text('Look DOWN'), findsOneWidget);

      await tester.drag(find.byType(SingleChildScrollView), const Offset(0, -150));
      await tester.pump(const Duration(milliseconds: 50));
      await tester.tap(find.text('✕ Cancel'));
      await tester.pumpAndSettle();
    });
  });
}
