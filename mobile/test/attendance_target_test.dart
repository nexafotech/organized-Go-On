import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'unmarked_attendance_entry_test.dart';

void main() {
  for (final size in const [Size(360, 800), Size(390, 844), Size(412, 915)]) {
    testWidgets('Status controls are named, selectable and 48 dp at $size',
        (tester) async {
      tester.view.devicePixelRatio = 1;
      tester.view.physicalSize = size;
      addTearDown(tester.view.resetDevicePixelRatio);
      addTearDown(tester.view.resetPhysicalSize);
      final service = MockFacultyServiceForUnmarked();
      await tester.pumpWidget(createEntryScreen(service));
      await tester.pumpAndSettle();
      for (final label in ['Present', 'Absent', 'On duty']) {
        final control = find.byWidgetPredicate((w) =>
            w is Semantics && w.properties.button == true &&
            w.properties.label == label).first;
        expect(tester.getSize(control).shortestSide,
            greaterThanOrEqualTo(kMinInteractiveDimension));
        if (label == 'On duty') continue;
        await tester.tap(control);
        await tester.pumpAndSettle();
        expect(tester.widget<Semantics>(control).properties.selected, isTrue);
        expect(service.submitCalled, isFalse);
      }
    });
  }

  testWidgets('A 200% roster can scroll past the summary to the last student',
      (tester) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(360, 800);
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.view.resetDevicePixelRatio);
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    final service = MockFacultyServiceForUnmarked();
    await tester.pumpWidget(createEntryScreen(service));
    await tester.pumpAndSettle();
    final first = find.byType(CustomScrollView);
    await tester.drag(first, const Offset(0, -1200));
    await tester.pumpAndSettle();
    expect(find.text('P').hitTestable(), findsWidgets);
    expect(find.text('Submit Attendance').hitTestable(), findsOneWidget);
    expect(service.submitCalled, isFalse);
  });
}