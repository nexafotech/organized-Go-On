path = 'mobile/test/app_version_sync_test.dart'
with open(path, 'r', encoding='utf-8') as f:
    c = f.read()

c = c.replace("expect(find.text('2.2.6'), findsOneWidget);", "expect(find.text('2.2.8'), findsOneWidget);")

# update dynamic synchronization test
old_dyn = """      // Simulate app update installation and version refresh
      AppVersionService.setMockVersion(
        versionName: '2.2.6',
        versionCode: 26,
      );

      await tester.pump();

      // Verified both widgets updated synchronously
      expect(find.text('Go-On v2.2.8'), findsOneWidget);
      expect(find.text('Go-On Attendance v2.2.8 (Build 28)'), findsOneWidget);
      expect(find.text('Go-On v2.2.8'), findsNothing);"""

new_dyn = """      // Simulate app update installation and version refresh
      AppVersionService.setMockVersion(
        versionName: '2.3.0',
        versionCode: 30,
      );

      await tester.pump();

      // Verified both widgets updated synchronously
      expect(find.text('Go-On v2.3.0'), findsOneWidget);
      expect(find.text('Go-On Attendance v2.3.0 (Build 30)'), findsOneWidget);
      expect(find.text('Go-On v2.2.8'), findsNothing);"""

c = c.replace(old_dyn, new_dyn)

# update student and faculty dynamic test
old_fac = """      // After dynamic update
      AppVersionService.setMockVersion(versionName: '2.2.6', versionCode: 22);
      await tester.pump();

      expect(find.text('Go-On v2.2.8'), findsNWidgets(2));"""

new_fac = """      // After dynamic update
      AppVersionService.setMockVersion(versionName: '2.3.0', versionCode: 30);
      await tester.pump();

      expect(find.text('Go-On v2.3.0'), findsNWidgets(2));"""

c = c.replace(old_fac, new_fac)

with open(path, 'w', encoding='utf-8') as f:
    f.write(c)

print('Updated app_version_sync_test.dart assertions successfully')
