import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/models/faculty_avatar_model.dart';
import 'package:attendance_marker_mobile/models/student_model.dart';
import 'package:attendance_marker_mobile/widgets/avatar/avatar_picker_sheet.dart';
import 'package:attendance_marker_mobile/widgets/avatar/user_avatar_widget.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('Faculty Avatar Catalog & Models', () {
    test('Catalog contains 15 unique avatars (7 male, 8 female)', () {
      final catalog = FacultyAvatarItemModel.catalog;
      expect(catalog.length, 15);

      final maleAvatars =
          catalog.where((a) => a.category == 'masculine').toList();
      final femaleAvatars =
          catalog.where((a) => a.category == 'feminine').toList();

      expect(maleAvatars.length, 7);
      expect(femaleAvatars.length, 8);

      // Verify naming convention
      for (int i = 1; i <= 7; i++) {
        final expectedMaleId = 'faculty_male_${i.toString().padLeft(2, '0')}';
        expect(maleAvatars.any((a) => a.id == expectedMaleId), isTrue,
            reason: 'Missing $expectedMaleId');
      }
      for (int i = 1; i <= 8; i++) {
        final expectedFemaleId =
            'faculty_female_${i.toString().padLeft(2, '0')}';
        expect(femaleAvatars.any((a) => a.id == expectedFemaleId), isTrue,
            reason: 'Missing $expectedFemaleId');
      }

      // Verify asset paths
      for (final avatar in catalog) {
        expect(avatar.assetPath, startsWith('assets/avatars/faculty/'));
        expect(avatar.assetPath, endsWith('${avatar.id}.png'));
        expect(avatar.name.isNotEmpty, isTrue);
        expect(avatar.tags.isNotEmpty, isTrue);
      }
    });

    test('FacultyAvatarItemModel.findById retrieves correct avatar or default',
        () {
      final f1 = FacultyAvatarItemModel.findById('faculty_male_01');
      expect(f1.id, 'faculty_male_01');
      expect(f1.name, contains('Marcus'));

      final fFem = FacultyAvatarItemModel.findById('faculty_female_02');
      expect(fFem.id, 'faculty_female_02');
      expect(fFem.name, contains('Clara'));

      // Graceful fallback for unknown/null
      final fallbackNull = FacultyAvatarItemModel.findById(null);
      expect(fallbackNull.id, 'faculty_male_01');

      final fallbackUnknown =
          FacultyAvatarItemModel.findById('non_existent_id');
      expect(fallbackUnknown.id, 'faculty_male_01');
    });

    test('Deterministic resolution for faculty fallback seeds', () {
      final res1 =
          FacultyAvatarItemModel.resolveAsset(null, fallbackSeed: 'prof_smith');
      final res2 =
          FacultyAvatarItemModel.resolveAsset(null, fallbackSeed: 'prof_smith');
      expect(res1, res2, reason: 'Deterministic seed resolution must match');
      expect(res1, startsWith('assets/avatars/faculty/faculty_'));

      // Different seed produces valid faculty asset
      final res3 =
          FacultyAvatarItemModel.resolveAsset(null, fallbackSeed: 'dr_watson');
      expect(res3, startsWith('assets/avatars/faculty/faculty_'));
    });

    test('AvatarItemModel resolves faculty avatar IDs seamlessly', () {
      final path = AvatarItemModel.resolveAsset('faculty_female_04');
      expect(path, 'assets/avatars/faculty/faculty_female_04.png');

      // Student avatar resolution unchanged
      final studentPath = AvatarItemModel.resolveAsset('avatar_m1');
      expect(studentPath, 'assets/avatars/avatar_m1.png');
    });
  });

  group('UserAvatarWidget Role-Based Rendering', () {
    testWidgets('Renders faculty avatar when isFaculty is true',
        (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.lightTheme,
          home: const Scaffold(
            body: Center(
              child: UserAvatarWidget(
                avatarId: 'faculty_male_02',
                isFaculty: true,
                radius: 40,
              ),
            ),
          ),
        ),
      );

      final imageFinder = find.byType(Image);
      expect(imageFinder, findsOneWidget);
      final imageWidget = tester.widget<Image>(imageFinder);
      expect((imageWidget.image as AssetImage).assetName,
          'assets/avatars/faculty/faculty_male_02.png');
    });

    testWidgets('Renders student avatar when isFaculty is false (default)',
        (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.lightTheme,
          home: const Scaffold(
            body: Center(
              child: UserAvatarWidget(
                avatarId: 'avatar_f3',
                radius: 36,
              ),
            ),
          ),
        ),
      );

      final imageFinder = find.byType(Image);
      expect(imageFinder, findsOneWidget);
      final imageWidget = tester.widget<Image>(imageFinder);
      expect((imageWidget.image as AssetImage).assetName,
          'assets/avatars/avatar_f3.png');
    });

    testWidgets('Fallback seed for faculty resolves to faculty avatar',
        (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.darkTheme,
          home: const Scaffold(
            body: Center(
              child: UserAvatarWidget(
                avatarId: null,
                fallbackSeed: 'faculty_user_01',
                isFaculty: true,
                radius: 46,
              ),
            ),
          ),
        ),
      );

      final imageFinder = find.byType(Image);
      expect(imageFinder, findsOneWidget);
      final imageWidget = tester.widget<Image>(imageFinder);
      expect((imageWidget.image as AssetImage).assetName,
          startsWith('assets/avatars/faculty/'));
    });
  });

  group('AvatarPickerSheet Faculty Integration & Scope Isolation', () {
    testWidgets('Faculty mode shows 15 avatars and 3 category chips',
        (tester) async {
      String? savedAvatar;

      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.lightTheme,
          home: Scaffold(
            body: AvatarPickerSheet(
              currentAvatarId: 'faculty_male_01',
              userSeed: 'prof_john',
              isFaculty: true,
              title: 'Choose Faculty Avatar',
              subtitle: 'Select an illustrated character for your profile',
              onSave: (id) async {
                savedAvatar = id;
                return true;
              },
            ),
          ),
        ),
      );

      await tester.pumpAndSettle();

      // Verify custom title & subtitle
      expect(find.text('Choose Faculty Avatar'), findsOneWidget);
      expect(find.text('Select an illustrated character for your profile'),
          findsOneWidget);

      // Verify 3 categories for faculty (15 total, 7 masc, 8 fem, 0 neutral)
      expect(find.text('All (15)'), findsOneWidget);
      expect(find.text('Masculine (7)'), findsOneWidget);
      expect(find.text('Feminine (8)'), findsOneWidget);
      expect(find.textContaining('Neutral'), findsNothing);

      // Filter to feminine avatars
      await tester.tap(find.text('Feminine (8)'));
      await tester.pumpAndSettle();

      // Tap on a female avatar card
      final femaleCard = find.byKey(const ValueKey('faculty_female_01'));
      expect(femaleCard, findsOneWidget);
      await tester.tap(femaleCard);
      await tester.pumpAndSettle();

      // Tap save button
      final saveButton = find.text('Save Avatar');
      expect(saveButton, findsOneWidget);
      await tester.tap(saveButton);
      await tester.pumpAndSettle();

      expect(savedAvatar, isNotNull);
    });

    testWidgets('Student mode preserves 16 avatars and 4 category chips',
        (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.lightTheme,
          home: Scaffold(
            body: AvatarPickerSheet(
              currentAvatarId: 'avatar_m1',
              userSeed: 'student_2026',
              isFaculty: false,
              onSave: (id) async => true,
            ),
          ),
        ),
      );

      await tester.pumpAndSettle();

      // Student default headers
      expect(find.text('Choose Your Avatar'), findsOneWidget);

      // 4 categories for students (16 total, 8 masc, 8 fem, 6 neutral)
      expect(find.text('All (16)'), findsOneWidget);
      expect(find.text('Masculine (8)'), findsOneWidget);
      expect(find.text('Feminine (8)'), findsOneWidget);
      expect(find.text('Neutral (6)'), findsOneWidget);
    });
  });
}
