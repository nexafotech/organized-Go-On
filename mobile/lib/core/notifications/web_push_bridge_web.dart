import 'dart:async';
import 'dart:convert';
import 'dart:js_interop';

@JS('GoOnWebPush.getStatus')
external JSPromise<JSAny> _getStatusJS();

@JS('GoOnWebPush.subscribe')
external JSPromise<JSAny> _subscribeJS([JSString? token]);

@JS('GoOnWebPush.unsubscribe')
external JSPromise<JSAny> _unsubscribeJS([JSString? token]);

@JS('GoOnWebPush.sendTest')
external JSPromise<JSAny> _sendTestJS([JSString? token]);

@JS('GoOnWebPush.showSystemNotification')
external JSPromise<JSAny> _showSystemNotificationJS(JSAny options);

@JS('GoOnWebPush.registerNavigationHandler')
external void _registerNavigationHandlerJS(JSFunction handler);

@JS('GoOnWebPush.registerSyncHandler')
external void _registerSyncHandlerJS(JSFunction handler);

@JS('GoOnWebPush.broadcastSync')
external void _broadcastSyncJS(JSString eventType, [JSNumber? userId]);

@JS('JSON.parse')
external JSAny _parseJS(JSString text);

@JS('JSON.stringify')
external String _stringifyJS(JSAny? value);

Future<Map<String, dynamic>> getWebPushStatusNative() async {
  try {
    final jsAny = await _getStatusJS().toDart;
    final jsonStr = _stringifyJS(jsAny);
    return Map<String, dynamic>.from(jsonDecode(jsonStr));
  } catch (e) {
    return {'state': 'not_enabled', 'error': e.toString()};
  }
}

Future<Map<String, dynamic>> subscribeWebPushNative([String? token]) async {
  try {
    final jsAny = await _subscribeJS(token?.toJS).toDart;
    final jsonStr = _stringifyJS(jsAny);
    return Map<String, dynamic>.from(jsonDecode(jsonStr));
  } catch (e) {
    return {'success': false, 'error': e.toString()};
  }
}

Future<Map<String, dynamic>> unsubscribeWebPushNative([String? token]) async {
  try {
    final jsAny = await _unsubscribeJS(token?.toJS).toDart;
    final jsonStr = _stringifyJS(jsAny);
    return Map<String, dynamic>.from(jsonDecode(jsonStr));
  } catch (e) {
    return {'success': false, 'error': e.toString()};
  }
}

Future<Map<String, dynamic>> sendTestWebPushNative([String? token]) async {
  try {
    final jsAny = await _sendTestJS(token?.toJS).toDart;
    final jsonStr = _stringifyJS(jsAny);
    return Map<String, dynamic>.from(jsonDecode(jsonStr));
  } catch (e) {
    return {'success': false, 'error': e.toString()};
  }
}

Future<Map<String, dynamic>> showSystemNotificationNative({
  required String title,
  required String body,
  String tag = '',
  String route = 'student_attendance',
  Map<String, dynamic>? data,
}) async {
  try {
    final payloadJson = jsonEncode({
      'title': title,
      'body': body,
      'tag': tag,
      'route': route,
      'data': data ?? <String, dynamic>{},
    });
    final jsOpts = _parseJS(payloadJson.toJS);
    final jsRes = await _showSystemNotificationJS(jsOpts).toDart;
    final jsonStr = _stringifyJS(jsRes);
    return Map<String, dynamic>.from(jsonDecode(jsonStr));
  } catch (e) {
    return {'shown': false, 'reason': 'error', 'error': e.toString()};
  }
}

void registerNavigationHandlerNative(void Function(Map<String, dynamic> data) callback) {
  try {
    final jsFunc = ((JSString jsonStr) {
      try {
        final dartStr = jsonStr.toDart;
        final map = Map<String, dynamic>.from(jsonDecode(dartStr));
        callback(map);
      } catch (e) {
        // ignore JSON decode error
      }
    }).toJS;
    _registerNavigationHandlerJS(jsFunc);
  } catch (e) {
    // ignore JS interop error
  }
}

void registerSyncHandlerNative(void Function(Map<String, dynamic> data) callback) {
  try {
    final jsFunc = ((JSString jsonStr) {
      try {
        final dartStr = jsonStr.toDart;
        final map = Map<String, dynamic>.from(jsonDecode(dartStr));
        callback(map);
      } catch (_) {}
    }).toJS;
    _registerSyncHandlerJS(jsFunc);
  } catch (_) {}
}

void broadcastSyncNative(String eventType, [int? userId]) {
  try {
    _broadcastSyncJS(eventType.toJS, userId?.toJS);
  } catch (_) {}
}

