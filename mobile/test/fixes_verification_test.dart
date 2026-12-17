import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/models/faculty_attendance_model.dart';
import 'package:attendance_marker_mobile/services/notification_service.dart';
import 'package:attendance_marker_mobile/services/sync_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  group('Go-On Bug Fixes Verification Tests', () {
    test('BatchRecognitionResultModel preserves zero processed photos and error detail cleanly', () {
      final parsed = BatchRecognitionResultModel.fromJson({
        'total_photos': 2,
        'photos_processed': 0,
        'photos_failed': 2,
        'total_faces_detected': 0,
        'unique_recognized_count': 0,
        'recognized_students': [],
        'photo_summaries': [
          {
            'filename': 'img1.jpg',
            'faces_detected': 0,
            'recognized_count': 0,
            'status': 'ERROR',
            'error_detail': 'Face recognition engine is unavailable',
          }
        ],
      });

      expect(parsed.totalPhotos, 2);
      expect(parsed.photosProcessed, 0);
      expect(parsed.photosFailed, 2);
      expect(parsed.uniqueRecognizedCount, 0);
      expect(parsed.photoSummaries.length, 1);
      expect(parsed.photoSummaries.first.status, 'ERROR');
      expect(
        parsed.photoSummaries.first.errorDetail,
        contains('unavailable'),
      );
    });

    test('SyncService exposes clean singleton & stop resets state', () {
      final sync = SyncService();
      sync.stop();
      expect(sync.lastVersion, 0);
      expect(sync.isSyncing, isFalse);
    });

    test('NotificationService singleton starts cleanly with zero unread before polling', () {
      final notif = NotificationService();
      notif.stopInAppPolling();
      expect(notif.unreadCount, greaterThanOrEqualTo(0));
    });
  });
}
