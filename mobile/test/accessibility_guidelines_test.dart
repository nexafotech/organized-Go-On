import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/core/theme/app_tokens.dart';
import 'package:attendance_marker_mobile/widgets/avatar/user_avatar_widget.dart';
import 'package:attendance_marker_mobile/widgets/common/server_unreachable_view.dart';

void main() {
  for (final brightness in [Brightness.light, Brightness.dark]) {
    final label = brightness == Brightness.light ? 'light' : 'dark';
    final appColors = brightness == Brightness.light ? AppColors.light : AppColors.dark;

    testWidgets('Shared widgets meet Flutter accessibility guidelines ($label)', (tester) async {
      final SemanticsHandle handle = tester.ensureSemantics();
      try {
        await tester.pumpWidget(
          MaterialApp(
            theme: ThemeData(
              brightness: brightness,
              extensions: [appColors],
            ),
            home: Scaffold(
              body: Column(
                children: [
                  Semantics(
                    label: 'Open profile',
                    button: true,
                    child: UserAvatarWidget(
                      fallbackSeed: 'fac01',
                      radius: 20,
                      onTap: () {},
                    ),
                  ),
                  Expanded(
                    child: ServerConnectionFailureView(
                      title: 'Service Unavailable',
                      message: 'The server is temporarily unavailable.',
                      onRetry: () async {},
                    ),
                  ),
                ],
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
        await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
        await expectLater(tester, meetsGuideline(textContrastGuideline));
      } finally {
        handle.dispose();
      }
    });
  }
}
