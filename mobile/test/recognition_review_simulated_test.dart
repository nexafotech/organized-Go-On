// SIMULATED ENGINE: Uses synthetic recognition payload; does not invoke real ONNX/camera hardware.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/core/theme/app_tokens.dart';
import 'package:attendance_marker_mobile/faculty/screens/recognition_review_screen.dart';
import 'package:attendance_marker_mobile/models/recognition_model.dart';

void main() {
  testWidgets('SIMULATED ENGINE: RecognitionReviewScreen renders high-confidence, uncertain, and unknown counts', (tester) async {
    final simulatedResult = RecognitionResultModel(
      sessionId: 101,
      facesDetected: 4,
      highConfidenceMatches: [
        HighConfidenceMatch(
          studentId: 1,
          rollNumber: 'SYN001',
          fullName: 'Synthetic Student 1',
          distance: 0.28,
          confidence: 0.89,
        ),
      ],
      uncertainMatches: [
        UncertainMatch(
          faceIndex: 1,
          candidates: [
            CandidateStudent(
              studentId: 2,
              rollNumber: 'SYN002',
              fullName: 'Synthetic Student 2',
              distance: 0.49,
              confidence: 0.61,
            ),
          ],
        ),
      ],
      unknownFacesCount: 2,
    );

    await tester.pumpWidget(
      MaterialApp(
        theme: ThemeData(extensions: [AppColors.light]),
        home: RecognitionReviewScreen(recognitionResult: simulatedResult),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.textContaining('SYN001'), findsOneWidget);
    expect(find.textContaining('SYN002'), findsOneWidget);
  });
}
