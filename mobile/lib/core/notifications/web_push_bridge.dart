// Universal cross-platform bridge for Web Push notifications
import 'package:flutter/foundation.dart';
import '../storage/secure_storage.dart';
import 'web_push_bridge_stub.dart'
    if (dart.library.js) 'web_push_bridge_web.dart' as bridge;

class WebPushBridge {
  static bool get isSupportedPlatform => kIsWeb;

  static Future<String?> _resolveToken([String? explicitToken]) async {
    if (explicitToken != null && explicitToken.isNotEmpty) return explicitToken;
    try {
      final token = await SecureStorageService().getAccessToken();
      if (token != null && token.isNotEmpty) return token;
    } catch (_) {}
    return null;
  }

  static Future<Map<String, dynamic>> getStatus() async {
    if (!kIsWeb) {
      return {'state': 'native_mobile', 'supported': false};
    }
    return await bridge.getWebPushStatusNative();
  }

  static Future<Map<String, dynamic>> subscribe([String? token]) async {
    if (!kIsWeb) {
      return {'success': false, 'message': 'Not a web browser'};
    }
    final resolved = await _resolveToken(token);
    return await bridge.subscribeWebPushNative(resolved);
  }

  static Future<Map<String, dynamic>> unsubscribe([String? token]) async {
    if (!kIsWeb) {
      return {'success': true};
    }
    final resolved = await _resolveToken(token);
    return await bridge.unsubscribeWebPushNative(resolved);
  }

  static Future<Map<String, dynamic>> sendTest([String? token]) async {
    if (!kIsWeb) {
      return {'success': false, 'message': 'Not a web browser'};
    }
    final resolved = await _resolveToken(token);
    return await bridge.sendTestWebPushNative(resolved);
  }

  static Future<Map<String, dynamic>> showSystemNotification({
    required String title,
    required String body,
    String tag = '',
    String route = 'student_attendance',
    Map<String, dynamic>? data,
  }) async {
    if (!kIsWeb) {
      return {'shown': false, 'reason': 'native_mobile'};
    }
    return await bridge.showSystemNotificationNative(
      title: title,
      body: body,
      tag: tag,
      route: route,
      data: data,
    );
  }

  static void registerNavigationHandler(void Function(Map<String, dynamic> data) callback) {
    if (kIsWeb) {
      bridge.registerNavigationHandlerNative(callback);
    }
  }

  static void registerSyncHandler(void Function(Map<String, dynamic> data) callback) {
    if (kIsWeb) {
      bridge.registerSyncHandlerNative(callback);
    }
  }

  static void broadcastNotificationSync(String eventType, [int? userId]) {
    if (kIsWeb) {
      bridge.broadcastSyncNative(eventType, userId);
    }
  }
}
