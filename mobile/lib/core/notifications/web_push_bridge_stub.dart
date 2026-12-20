// Stub implementation for native Android / iOS / Desktop (non-web)

Future<Map<String, dynamic>> getWebPushStatusNative() async {
  return {
    'state': 'native_mobile',
    'supported': false,
    'message': 'Native mobile app uses Firebase Cloud Messaging',
  };
}

Future<Map<String, dynamic>> subscribeWebPushNative([String? token]) async {
  return {
    'success': false,
    'message': 'Web push is only available in web browsers',
  };
}

Future<Map<String, dynamic>> unsubscribeWebPushNative([String? token]) async {
  return {
    'success': true,
  };
}

Future<Map<String, dynamic>> sendTestWebPushNative([String? token]) async {
  return {
    'success': false,
    'message': 'Web push is only available in web browsers',
  };
}

Future<Map<String, dynamic>> showSystemNotificationNative({
  required String title,
  required String body,
  String tag = '',
  String route = 'student_attendance',
  Map<String, dynamic>? data,
}) async {
  return {'shown': false, 'reason': 'native_mobile'};
}

void registerNavigationHandlerNative(void Function(Map<String, dynamic> data) callback) {}

void registerSyncHandlerNative(void Function(Map<String, dynamic> data) callback) {}

void broadcastSyncNative(String eventType, [int? userId]) {}

