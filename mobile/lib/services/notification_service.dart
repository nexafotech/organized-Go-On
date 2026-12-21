import 'package:shared_preferences/shared_preferences.dart';

import 'dart:async';

import 'dart:convert';

import 'package:flutter/foundation.dart';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'package:firebase_core/firebase_core.dart';

import 'package:firebase_messaging/firebase_messaging.dart';

import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:provider/provider.dart';

import '../core/config/api_config.dart';

import '../core/network/api_client.dart';

import '../models/notification_model.dart';

import '../models/user_model.dart';

import 'auth_service.dart';

import '../student/screens/student_timetable_screen.dart';

import '../student/screens/student_attendance_report_screen.dart';

import '../faculty/screens/faculty_attendance_screen.dart';

import '../faculty/screens/faculty_attendance_report_screen.dart';

import '../faculty/screens/faculty_notification_history_screen.dart';

import '../models/app_update_model.dart';

import '../services/app_update_service.dart';

import '../widgets/update/app_update_dialog.dart';
import '../hod/screens/hod_notifications_sheet.dart';
import '../hod/screens/hod_support_detail_screen.dart';
import '../principal/screens/principal_notifications_sheet.dart';
import '../principal/screens/principal_support_detail_screen.dart';
import '../core/notifications/web_push_bridge.dart';
import '../utils/timezone_utils.dart';
import '../widgets/common/notification_toast.dart';



/// Top-level background message handler required by Firebase Messaging

@pragma('vm:entry-point')

Future<void> firebaseMessagingBackgroundHandler(RemoteMessage message) async {

  WidgetsFlutterBinding.ensureInitialized();

  try {

    await Firebase.initializeApp();

  } catch (_) {}



  // Instrument and log background message latency

  final String? dispatchedStr = message.data['fcm_dispatched_at_utc'];

  int latencyMs = -1;

  if (dispatchedStr != null) {

    try {

      final dispatchedAt = TimezoneUtils.parseUtc(dispatchedStr);

      latencyMs = DateTime.now().toUtc().difference(dispatchedAt).inMilliseconds;

    } catch (_) {}

  }



  final String rawTitle = (message.notification?.title ?? message.data['title'] ?? '').toString().trim();

  final String rawBody = (message.notification?.body ?? message.data['body'] ?? '').toString().trim();

  final String? cid = message.data['correlation_id'];



  if (kDebugMode) {

    print(

        '[Go-On BG Notification] title="$rawTitle", body="$rawBody", latency=${latencyMs}ms, cid=$cid, hasNotificationPayload=${message.notification != null}');

  }



  // 1. CRITICAL: Never display a notification if message body is empty.

  // Displaying an empty notification produces the repeated blank "Go-On" notification shade entries.

  if (rawBody.isEmpty) {

    if (kDebugMode) {

      print('[Go-On BG Notification] Suppressed empty notification with no body content. (cid=$cid)');

    }

    return;

  }



  // 2. Resolve meaningful contextual title (never fallback to generic 'Go-On')

  String title = rawTitle;

  if (title.isEmpty || title == 'Go-On') {

    final msgType = (message.data['type'] ?? message.data['action'] ?? '').toString().toLowerCase();

    final channel = (message.data['channel_id'] ?? '').toString().toLowerCase();

    if (msgType.contains('attendance') || channel.contains('attendance')) {

      title = 'Attendance Update';

    } else if (msgType.contains('next_class') || channel.contains('next_class')) {

      title = 'Next Class Reminder';

    } else if (msgType.contains('admin') || channel.contains('admin')) {

      title = 'College Announcement';

    } else if (msgType.contains('update')) {

      title = 'App Update Available';

    } else {

      title = 'College Alert';

    }

  }



  // 3. Deterministic integer ID calculation

  final int notifId = int.tryParse(message.data['id']?.toString() ?? '') ??

      int.tryParse(message.data['notification_id']?.toString() ?? '') ??

      (message.messageId?.hashCode ?? (title + rawBody).hashCode & 0x7FFFFFFF);



  // 4. Deduplicate using persistent storage (ALWAYS record seen IDs so subsequent polls know)

  try {

    final prefs = await SharedPreferences.getInstance();

    final displayedList = prefs.getStringList('pref_displayed_notif_ids') ?? [];

    final idStr = notifId.toString();

    if (displayedList.contains(idStr)) {

      if (kDebugMode) {

        print('[Go-On BG Notification] Suppressed duplicate notification ID $notifId');

      }

      return;

    }

    displayedList.add(idStr);

    if (displayedList.length > 100) {

      displayedList.removeAt(0);

    }

    await prefs.setStringList('pref_displayed_notif_ids', displayedList);

    final bgSig = '${title.trim().toLowerCase()}|${rawBody.trim().toLowerCase()}';
    final nowMs = DateTime.now().toUtc().millisecondsSinceEpoch;
    final bgSigs = prefs.getStringList('pref_displayed_tray_sigs') ?? [];
    bgSigs.add('$bgSig|$nowMs');
    if (bgSigs.length > 50) {
      bgSigs.removeRange(0, bgSigs.length - 50);
    }
    await prefs.setStringList('pref_displayed_tray_sigs', bgSigs);

  } catch (_) {}



  // 5. If Android OS already displayed this notification via FCM system tray (notification payload present),

  // do NOT duplicate it by showing another local notification!

  if (message.notification != null) {

    return;

  }



  // 6. Display formatted local notification for verified non-empty data push

  try {

    final localPlugin = FlutterLocalNotificationsPlugin();

    const androidInit = AndroidInitializationSettings('ic_notification');

    await localPlugin.initialize(

      settings: const InitializationSettings(android: androidInit),

    );



    final channelId = (message.data['channel_id'] ?? 'GO_ON_ATTENDANCE').toString();

    final selectedChannel = NotificationService.resolveChannelStatic(channelId);

    final androidDetails = NotificationService.buildAndroidNotificationDetails(
      selectedChannel,
      title: title,
      body: rawBody,
    );



    await localPlugin.show(

      id: notifId,

      title: title,

      body: rawBody,

      notificationDetails: NotificationDetails(android: androidDetails),

      payload: jsonEncode(message.data),

    );

  } catch (e) {

    if (kDebugMode) print('[Go-On BG Local Show Error] $e');

  }

}



// Keep private alias for backwards compatibility

@pragma('vm:entry-point')

Future<void> _firebaseMessagingBackgroundHandler(RemoteMessage message) =>

    firebaseMessagingBackgroundHandler(message);



enum NotificationPermissionState {
  unknown,
  granted,
  denied,
  permanentlyDenied,
}

class NotificationService extends ChangeNotifier {

  static final NotificationService _instance = NotificationService._internal();

  factory NotificationService() => _instance;

  NotificationService._internal();

  static const String _kPermStateKey = 'notif_perm_state_v1';
  static const String _kPermDenialsKey = 'notif_perm_denials_v1';
  static const MethodChannel _appUpdateChannel =
      MethodChannel('com.aifaceattendance.mobile_app/app_update');

  Future<bool>? _inFlightPermissionRequest;
  NotificationPermissionState _permissionState =
      NotificationPermissionState.unknown;
  int _permissionDenialCount = 0;
  bool _permissionNoticeDismissed = false;

  @visibleForTesting
  Future<bool?> Function()? permissionRequestOverride;

  @visibleForTesting
  Future<bool?> Function()? permissionCheckOverride;

  NotificationPermissionState get permissionState => _permissionState;
  bool get isPermissionDenied =>
      _permissionState == NotificationPermissionState.denied;
  bool get isPermissionPermanentlyDenied =>
      _permissionState == NotificationPermissionState.permanentlyDenied;
  bool get shouldShowPermissionNotice =>
      !kIsWeb &&
      !_permissionNoticeDismissed &&
      (_permissionState == NotificationPermissionState.denied ||
          _permissionState == NotificationPermissionState.permanentlyDenied);

  void dismissPermissionNotice() {
    _permissionNoticeDismissed = true;
    notifyListeners();
  }

  @visibleForTesting
  void resetPermissionStateForTest() {
    _inFlightPermissionRequest = null;
    _permissionState = NotificationPermissionState.unknown;
    _permissionDenialCount = 0;
    _permissionNoticeDismissed = false;
    permissionRequestOverride = null;
    permissionCheckOverride = null;
  }



  final FlutterLocalNotificationsPlugin _localNotifications =

      FlutterLocalNotificationsPlugin();

  bool _isInitialized = false;

  String? _currentFcmToken;

  DateTime? _lastTokenSyncAt;

  bool _isTokenSyncing = false;

  StreamSubscription<String>? _tokenRefreshSub;

  GlobalKey<NavigatorState>? _navigatorKey;



  // In-App Notification State

  int _unreadCount = 0;

  int? _authoritativeUnreadCount;

  int? _authoritativeTotalCount;

  int _countRequestSeq = 0;

  int _listRequestSeq = 0;

  int _lastFetchLimit = 50;

  int? _activeSyncUserId;

  bool _crossTabSyncBound = false;

  List<NotificationItem> _notifications = [];

  bool _isLoading = false;

  String? _errorMessage;

  Timer? _pollTimer;

  ApiClient? _pollingApiClient;

  final Set<int> _knownNotificationIds = {};

  final Map<int, DateTime> _knownNotificationTimestamps = {};

  final Set<int> _deletedNotificationIds = {};

  int _lastSeenNotificationId = 0;

  bool _initialPollDone = false;

  bool _isBulkDeleting = false;



  Future<void> _loadHandledNotificationIds() async {

    try {

      final prefs = await SharedPreferences.getInstance();

      final list = prefs.getStringList('pref_displayed_notif_ids') ?? [];

      for (final s in list) {

        final parsed = int.tryParse(s);

        if (parsed != null) {

          _knownNotificationIds.add(parsed);

        }

      }

      final sigList = prefs.getStringList('pref_displayed_tray_sigs') ?? [];
      final nowUtc = DateTime.now().toUtc();
      for (final entry in sigList) {
        final sep = entry.lastIndexOf('|');
        if (sep <= 0) continue;
        final sig = entry.substring(0, sep);
        final tsMs = int.tryParse(entry.substring(sep + 1));
        if (tsMs == null) continue;
        final dt = DateTime.fromMillisecondsSinceEpoch(tsMs, isUtc: true);
        if (nowUtc.difference(dt).inSeconds <= 120) {
          _recentTraySignatures[sig] = dt;
        }
      }

    } catch (_) {}

  }



  Future<void> _recordDisplayedNotificationId(int notifId) async {

    try {

      final prefs = await SharedPreferences.getInstance();

      final list = prefs.getStringList('pref_displayed_notif_ids') ?? [];

      final idStr = notifId.toString();

      if (!list.contains(idStr)) {

        list.add(idStr);

        if (list.length > 100) {

          list.removeAt(0);

        }

        await prefs.setStringList('pref_displayed_notif_ids', list);

      }

    } catch (_) {}

  }



  bool get isInitialized => _isInitialized;

  String? get currentFcmToken => _currentFcmToken;

  int get unreadCount => _unreadCount;

  int? get authoritativeUnreadCount => _authoritativeUnreadCount;

  int? get authoritativeTotalCount => _authoritativeTotalCount;

  static int? readAuthoritativeUnread(NotificationService? service) {
    if (service == null) return null;
    try {
      return service.authoritativeUnreadCount;
    } catch (_) {
      return null;
    }
  }

  static int? readAuthoritativeTotal(NotificationService? service) {
    if (service == null) return null;
    try {
      return service.authoritativeTotalCount;
    } catch (_) {
      return null;
    }
  }

  int get totalCount =>
      _authoritativeTotalCount ??
      _notifications.where((n) => !n.isDeleted).length;

  int get readCount => (totalCount - _unreadCount).clamp(0, 999999);

  List<NotificationItem> get notifications => _notifications;

  bool get isLoading => _isLoading;

  bool get isBulkDeleting => _isBulkDeleting;

  String? get errorMessage => _errorMessage;

  Set<int> get knownNotificationIds => Set.unmodifiable(_knownNotificationIds);

  bool isNotificationPinned(int id) =>

      _notifications.any((n) => n.id == id && n.isPinned);



  final Set<int> _shownInAppIds = {};
  final Map<String, DateTime> _recentInAppSignatures = {};
  final Map<String, DateTime> _recentTraySignatures = {};

  static String _notificationSignature(String title, String body) =>
      '${title.trim().toLowerCase()}|${body.trim().toLowerCase()}';

  bool _claimTrayNotificationSlot(int notifId, String title, String body) {
    if (_knownNotificationIds.contains(notifId)) return false;
    final now = DateTime.now().toUtc();
    _recentTraySignatures.removeWhere((_, ts) => now.difference(ts).inSeconds > 120);
    final sig = _notificationSignature(title, body);
    final prevTs = _recentTraySignatures[sig];
    if (prevTs != null && now.difference(prevTs).inSeconds <= 120) {
      _knownNotificationIds.add(notifId);
      return false;
    }
    _knownNotificationIds.add(notifId);
    _recentTraySignatures[sig] = now;
    _recordDisplayedNotificationId(notifId);
    return true;
  }

  void applyAuthoritativeCounts({
    required int unreadCount,
    int? totalCount,
    String? broadcastEvent,
  }) {
    final normalizedUnread = unreadCount.clamp(0, 999999);
    _unreadCount = normalizedUnread;
    _authoritativeUnreadCount = normalizedUnread;
    if (totalCount != null) {
      _authoritativeTotalCount =
          totalCount < normalizedUnread ? normalizedUnread : totalCount.clamp(0, 999999);
    }
    notifyListeners();
    if (broadcastEvent != null && broadcastEvent.isNotEmpty) {
      WebPushBridge.broadcastNotificationSync(broadcastEvent, _activeSyncUserId);
    }
  }

  void initCrossTabSync(ApiClient apiClient, {int? userId}) {
    _pollingApiClient = apiClient;
    if (userId != null) {
      _activeSyncUserId = userId;
    }
    if (_crossTabSyncBound || !kIsWeb) return;
    _crossTabSyncBound = true;
    WebPushBridge.registerSyncHandler((evt) {
      final evtUserId = evt['user_id'];
      if (_activeSyncUserId != null &&
          evtUserId != null &&
          evtUserId.toString() != _activeSyncUserId.toString()) {
        return;
      }
      final evtType = (evt['type'] ?? '').toString();
      if (evtType == 'logout') {
        clearUserData();
        return;
      }
      final client = _pollingApiClient ?? apiClient;
      unawaited(refreshUnreadCount(client));
      unawaited(fetchNotifications(client, limit: _lastFetchLimit));
    });
  }

  void clearUserData({bool broadcastSync = false}) {

    final previousUserId = _activeSyncUserId;

    _countRequestSeq++;

    _listRequestSeq++;

    _lastFetchLimit = 50;

    _notifications = [];

    _unreadCount = 0;

    _authoritativeUnreadCount = null;

    _authoritativeTotalCount = null;

    _activeSyncUserId = null;

    _deletedNotificationIds.clear();

    _knownNotificationIds.clear();

    _shownInAppIds.clear();

    _recentInAppSignatures.clear();

    _recentTraySignatures.clear();

    _knownNotificationTimestamps.clear();

    _lastSeenNotificationId = 0;

    _initialPollDone = false;

    _isBulkDeleting = false;

    _errorMessage = null;

    SharedPreferences.getInstance()

        .then((prefs) async {
          await prefs.remove('pref_displayed_notif_ids');
          await prefs.remove('pref_displayed_tray_sigs');
          return true;
        })

        .catchError((_) => false);

    notifyListeners();

    if (broadcastSync) {
      WebPushBridge.broadcastNotificationSync('logout', previousUserId);
    }

  }



  Map<String, dynamic>? _pendingDeepLinkData;

  bool _isAppReadyForNavigation = false;



  bool get isAppReadyForNavigation => _isAppReadyForNavigation;



  void setAppReadyForNavigation(bool ready) {

    _isAppReadyForNavigation = ready;

    if (ready) {

      _dispatchPendingDeepLink();

    }

  }



  GlobalKey<NavigatorState>? get navigatorKey => _navigatorKey;

  void setNavigatorKey(GlobalKey<NavigatorState> key) {

    _navigatorKey = key;

    _dispatchPendingDeepLink();

  }



  void dispatchPendingDeepLink() {

    _dispatchPendingDeepLink();

  }



  void _dispatchPendingDeepLink() {

    if (_pendingDeepLinkData != null && _isAppReadyForNavigation && _navigatorKey?.currentContext != null) {

      final data = _pendingDeepLinkData!;

      _pendingDeepLinkData = null;

      WidgetsBinding.instance.addPostFrameCallback((_) {

        navigateForData(data);

      });

    }

  }



  Future<void> _sendUpdateTelemetry(String event, {int? releaseId, int? versionCode}) async {

    if (kIsWeb) return;

    try {

      final client = _pollingApiClient ?? ApiClient();

      await client.post('/api/v1/app-updates/telemetry', body: {

        'event': event,

        if (releaseId != null) 'release_id': releaseId,

        if (versionCode != null) 'version_code': versionCode,

        'client_version_code': AppUpdateService.currentVersionCode,

      });

    } catch (_) {}

  }



  // ---------------------------------------------------------------------------

  // Android Notification Channels (All Elevated to Importance.max for Immediate Heads-Up)

  // ---------------------------------------------------------------------------

  static const AndroidNotificationChannel channelNextClass =

      AndroidNotificationChannel(

    'GO_ON_NEXT_CLASS',

    'Next Class Reminders',

    description: 'Timetable and upcoming class reminders',

    importance: Importance.max,

    playSound: true,

    enableVibration: true,

  );



  static const AndroidNotificationChannel channelAttendance =

      AndroidNotificationChannel(

    'GO_ON_ATTENDANCE',

    'Attendance Alerts',

    description: 'Attendance markings, session open/close, and alerts',

    importance: Importance.max,

    playSound: true,

    enableVibration: true,

  );



  static const AndroidNotificationChannel channelAdmin =

      AndroidNotificationChannel(

    'GO_ON_ADMIN',

    'Administration Announcements',

    description:

        'Official announcements and notices from college administration',

    importance: Importance.max,

    playSound: true,

    enableVibration: true,

  );



  static const AndroidNotificationChannel channelAccount =

      AndroidNotificationChannel(

    'GO_ON_ACCOUNT',

    'Account & Security',

    description: 'Account security and credentials updates',

    importance: Importance.max,

    playSound: true,

    enableVibration: true,

  );



  static const AndroidNotificationChannel channelGeneral =

      AndroidNotificationChannel(

    'GO_ON_GENERAL',

    'General Updates',

    description: 'General system notifications',

    importance: Importance.max,

    playSound: true,

    enableVibration: true,

  );



  // ---------------------------------------------------------------------------

  // Initialization

  // ---------------------------------------------------------------------------

  Future<void> initialize() async {

    if (_isInitialized) return;



    if (kIsWeb) {

      if (kDebugMode)

        print(

            '[Go-On Notifications] Web environment detected - running web stub.');

      _isInitialized = true;

      return;

    }



    // 1. Initialize Local Notifications & Android Channels FIRST (Guaranteed resilience)

    try {

      const AndroidInitializationSettings androidSettings =

          AndroidInitializationSettings('ic_notification');

      const DarwinInitializationSettings iosSettings =

          DarwinInitializationSettings(

        requestAlertPermission: false,

        requestBadgePermission: false,

        requestSoundPermission: false,

      );

      const InitializationSettings initSettings = InitializationSettings(

        android: androidSettings,

        iOS: iosSettings,

      );



      await _localNotifications.initialize(

        settings: initSettings,

        onDidReceiveNotificationResponse: (NotificationResponse response) {

          if (response.payload != null && response.payload!.isNotEmpty) {

            _handleNotificationTapPayload(response.payload!);

          }

        },

      );



      final androidPlugin =

          _localNotifications.resolvePlatformSpecificImplementation<

              AndroidFlutterLocalNotificationsPlugin>();

      if (androidPlugin != null) {

        await androidPlugin.createNotificationChannel(channelNextClass);

        await androidPlugin.createNotificationChannel(channelAttendance);

        await androidPlugin.createNotificationChannel(channelAdmin);

        await androidPlugin.createNotificationChannel(channelAccount);

        await androidPlugin.createNotificationChannel(channelGeneral);

      }



      // Check if launched by tapping a local notification from terminated state

      final launchDetails =

          await _localNotifications.getNotificationAppLaunchDetails();

      if (launchDetails != null &&

          launchDetails.didNotificationLaunchApp &&

          launchDetails.notificationResponse?.payload != null) {

        _handleNotificationTapPayload(

            launchDetails.notificationResponse!.payload!);

      }

    } catch (e) {

      if (kDebugMode)

        print(

            '[Go-On Notifications] Local notification initialization error: $e');

    }



    // 2. Initialize Firebase (Guarded so lack of cloud credentials never blocks local engine)

    try {

      await Firebase.initializeApp();



      await FirebaseMessaging.instance

          .setForegroundNotificationPresentationOptions(

        alert: true,

        badge: true,

        sound: true,

      );



      FirebaseMessaging.onMessage.listen((RemoteMessage message) {

        _handleForegroundMessage(message);

      });



      FirebaseMessaging.onMessageOpenedApp.listen((RemoteMessage message) {

        _handleNotificationOpenMessage(message);

      });



      final initialMessage =

          await FirebaseMessaging.instance.getInitialMessage();

      if (initialMessage != null) {

        _handleNotificationOpenMessage(initialMessage);

      }

    } catch (e) {

      debugPrint(

          '[Go-On Notifications] Firebase Cloud Messaging not configured or unavailable: $e');

    }



    _isInitialized = true;

    if (kDebugMode)

      print(

          '[Go-On Notifications] Notification engine initialized successfully.');

  }



  // ---------------------------------------------------------------------------

  // Permissions (Android 13+ & iOS)

  // ---------------------------------------------------------------------------

  Future<void> _loadPersistedPermissionState() async {
    if (_permissionState != NotificationPermissionState.unknown) return;
    try {
      final prefs = await SharedPreferences.getInstance();
      final saved = prefs.getString(_kPermStateKey);
      _permissionDenialCount = prefs.getInt(_kPermDenialsKey) ?? 0;
      if (saved == 'granted') {
        _permissionState = NotificationPermissionState.granted;
      } else if (saved == 'permanently_denied') {
        _permissionState = NotificationPermissionState.permanentlyDenied;
      } else if (saved == 'denied') {
        _permissionState = NotificationPermissionState.denied;
      }
    } catch (_) {}
  }

  Future<void> _persistPermissionState() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final str = switch (_permissionState) {
        NotificationPermissionState.granted => 'granted',
        NotificationPermissionState.denied => 'denied',
        NotificationPermissionState.permanentlyDenied => 'permanently_denied',
        NotificationPermissionState.unknown => 'unknown',
      };
      await prefs.setString(_kPermStateKey, str);
      await prefs.setInt(_kPermDenialsKey, _permissionDenialCount);
    } catch (_) {}
  }

  Future<bool?> _checkOsNotificationsEnabled() async {
    if (permissionCheckOverride != null) {
      return await permissionCheckOverride!();
    }
    try {
      final androidPlugin = _localNotifications
          .resolvePlatformSpecificImplementation<
              AndroidFlutterLocalNotificationsPlugin>();
      if (androidPlugin != null) {
        return await androidPlugin.areNotificationsEnabled();
      }
    } catch (_) {}
    return null;
  }

  Future<bool> openNotificationSettings() async {
    if (kIsWeb) return false;
    try {
      final ok = await _appUpdateChannel.invokeMethod<bool>('openNotificationSettings');
      return ok == true;
    } catch (e) {
      if (kDebugMode) {
        print('[Go-On Notifications] Failed to open settings: $e');
      }
      return false;
    }
  }

  Future<bool> requestNotificationPermissions({bool userInitiated = false}) {
    if (kIsWeb) return Future.value(true);
    final active = _inFlightPermissionRequest;
    if (active != null) return active;

    final future = _coordinatePermissionRequest(userInitiated: userInitiated);
    _inFlightPermissionRequest = future;
    future.whenComplete(() {
      if (identical(_inFlightPermissionRequest, future)) {
        _inFlightPermissionRequest = null;
      }
    });
    return future;
  }

  Future<bool> _coordinatePermissionRequest({required bool userInitiated}) async {
    await _loadPersistedPermissionState();

    // Check current OS permission state first without prompting
    final osEnabled = await _checkOsNotificationsEnabled();
    if (osEnabled == true) {
      _permissionState = NotificationPermissionState.granted;
      _permissionDenialCount = 0;
      _permissionNoticeDismissed = false;
      await _persistPermissionState();
      notifyListeners();
      return true;
    }

    // Never re-prompt automatically after a user denial
    if (!userInitiated &&
        (_permissionState == NotificationPermissionState.denied ||
            _permissionState == NotificationPermissionState.permanentlyDenied)) {
      return false;
    }

    bool granted = false;

    if (permissionRequestOverride != null) {
      granted = (await permissionRequestOverride!()) == true;
    } else {
      // 1. Android 13+ runtime POST_NOTIFICATIONS permission
      try {
        final androidPlugin = _localNotifications
            .resolvePlatformSpecificImplementation<
                AndroidFlutterLocalNotificationsPlugin>();
        if (androidPlugin != null) {
          final localGranted =
              await androidPlugin.requestNotificationsPermission();
          if (localGranted == true) granted = true;
        }
      } catch (e) {
        if (kDebugMode) {
          print('[Go-On Notifications] Local permission check notice: $e');
        }
      }

      // 2. iOS local notification permissions
      if (defaultTargetPlatform == TargetPlatform.iOS) {
        try {
          final iosPlugin = _localNotifications
              .resolvePlatformSpecificImplementation<
                  IOSFlutterLocalNotificationsPlugin>();
          if (iosPlugin != null) {
            final iosGranted = await iosPlugin.requestPermissions(
              alert: true,
              badge: true,
              sound: true,
            );
            if (iosGranted == true) granted = true;
          }
        } catch (e) {
          if (kDebugMode) {
            print('[Go-On Notifications] iOS permission check notice: $e');
          }
        }
      }

      // 3. Firebase Messaging permission only if not already denied on Android
      if (granted || defaultTargetPlatform == TargetPlatform.iOS) {
        try {
          final settings = await FirebaseMessaging.instance.requestPermission(
            alert: true,
            announcement: false,
            badge: true,
            carPlay: false,
            criticalAlert: false,
            provisional: false,
            sound: true,
          );
          if (settings.authorizationStatus == AuthorizationStatus.authorized ||
              settings.authorizationStatus == AuthorizationStatus.provisional) {
            granted = true;
          }
        } catch (e) {
          if (kDebugMode) {
            print('[Go-On Notifications] Firebase Messaging permission notice: $e');
          }
        }
      }
    }

    if (granted) {
      _permissionState = NotificationPermissionState.granted;
      _permissionDenialCount = 0;
      _permissionNoticeDismissed = false;
    } else {
      _permissionDenialCount += 1;
      _permissionNoticeDismissed = false;
      _permissionState = _permissionDenialCount >= 2
          ? NotificationPermissionState.permanentlyDenied
          : NotificationPermissionState.denied;
    }
    await _persistPermissionState();
    notifyListeners();
    return granted;
  }



  // ---------------------------------------------------------------------------

  // Device Token Lifecycle (Cross-Platform)

  // ---------------------------------------------------------------------------

  Future<void> registerTokenWithBackend(ApiClient apiClient,

      {UserModel? user}) async {

    if (kIsWeb) {
      try {
        final status = await WebPushBridge.getStatus();
        if (status['state'] == 'enabled') {
          unawaited(WebPushBridge.subscribe());
        }
      } catch (_) {}
      return;
    }

    try {

      await initialize();

      final permGranted = await requestNotificationPermissions(userInitiated: false);
      if (!permGranted) return;



      if (defaultTargetPlatform == TargetPlatform.iOS) {

        try {

          await FirebaseMessaging.instance.getAPNSToken();

        } catch (_) {}

      }



      final token = await FirebaseMessaging.instance.getToken();

      if (token == null || token.isEmpty) return;



      _currentFcmToken = token;

      notifyListeners();



      final platformStr =

          defaultTargetPlatform == TargetPlatform.iOS ? 'ios' : 'android';

      final deviceNameStr = defaultTargetPlatform == TargetPlatform.iOS

          ? 'iOS Device'

          : 'Android Device';



      await apiClient.post(

        ApiConfig.notificationDeviceToken,

        body: {

          'token': token,

          'platform': platformStr,

          'device_name': deviceNameStr,

        },

      );

      _lastTokenSyncAt = DateTime.now().toUtc();

      debugPrint(

          '[Go-On Notifications] FCM Token registered with backend ($platformStr): ${token.substring(0, 10)}...');



      await _tokenRefreshSub?.cancel();
      _tokenRefreshSub =
          FirebaseMessaging.instance.onTokenRefresh.listen((newToken) async {
        _currentFcmToken = newToken;
        notifyListeners();
        try {
          await apiClient.post(
            ApiConfig.notificationDeviceToken,
            body: {
              'token': newToken,
              'platform': platformStr,
              'device_name': deviceNameStr,
            },
          );
        } catch (_) {}
      });
    } catch (e, stack) {

      debugPrint(

          '[Go-On Notifications] FCM token registration skipped or failed: $e\n$stack');

    }

  }

  /// Ensures the active session's FCM token is synced and missed notifications are polled
  /// whenever the app resumes from background or detects a backend restart.
  Future<void> syncOnAppResumed(
    ApiClient apiClient, {
    UserModel? user,
    bool forceTokenSync = false,
  }) async {
    if (forceTokenSync) {
      _lastSeenNotificationId = 0;
      _knownNotificationTimestamps.clear();
      _shownInAppIds.clear();
    }

    if (!kIsWeb &&
        !_isTokenSyncing &&
        _permissionState != NotificationPermissionState.denied &&
        _permissionState != NotificationPermissionState.permanentlyDenied) {
      final nowUtc = DateTime.now().toUtc();
      final tokenStale = _currentFcmToken == null ||
          _lastTokenSyncAt == null ||
          nowUtc.difference(_lastTokenSyncAt!).inMinutes >= 5;
      if (forceTokenSync || tokenStale) {
        _isTokenSyncing = true;
        try {
          await registerTokenWithBackend(apiClient, user: user);
        } finally {
          _isTokenSyncing = false;
        }
      }
    }

    if (_pollingApiClient == null) {
      startInAppPolling(apiClient);
    } else if (_initialPollDone) {
      await pollInAppNow();
    }
  }



  Future<void> unregisterTokenFromBackend(ApiClient apiClient) async {
    await _tokenRefreshSub?.cancel();
    _tokenRefreshSub = null;

    if (kIsWeb) {
      try {
        await WebPushBridge.unsubscribe();
      } catch (_) {}
    }

    String? tokenToRemove = _currentFcmToken;
    if ((tokenToRemove == null || tokenToRemove.isEmpty) && !kIsWeb) {
      try {
        tokenToRemove = await FirebaseMessaging.instance.getToken();
      } catch (_) {}
    }

    if (tokenToRemove != null && tokenToRemove.isNotEmpty) {
      try {
        await apiClient.delete(
          '${ApiConfig.notificationDeviceToken}?token=${Uri.encodeQueryComponent(tokenToRemove)}',
        );
      } catch (_) {}
    }
    _currentFcmToken = null;
    notifyListeners();
  }

  // ---------------------------------------------------------------------------

  // Authenticated In-App Notification History & Actions

  // ---------------------------------------------------------------------------

  Future<List<NotificationItem>> fetchNotifications(

    ApiClient apiClient, {

    bool unreadOnly = false,

    int limit = 50,

  }) async {

    final int reqSeq = ++_listRequestSeq;
    final int effectiveLimit = limit.clamp(1, 200);
    if (!unreadOnly && effectiveLimit > _lastFetchLimit) {
      _lastFetchLimit = effectiveLimit > 100 ? 100 : effectiveLimit;
    }

    _isLoading = true;

    _errorMessage = null;

    notifyListeners();



    try {

      final res = await apiClient.get(

        '${ApiConfig.notificationHistory}?limit=$effectiveLimit&unread_only=$unreadOnly',

      );

      if (reqSeq != _listRequestSeq) {
        return _notifications;
      }



      final List<NotificationItem> items = [];

      if (res is List) {

        for (final entry in res) {

          if (entry is Map<String, dynamic>) {

            final item = NotificationItem.fromJson(entry);

            if (!item.isDeleted && !_deletedNotificationIds.contains(item.id)) {

              items.add(item);

            }

          } else if (entry is Map) {

            final item =

                NotificationItem.fromJson(Map<String, dynamic>.from(entry));

            if (!item.isDeleted && !_deletedNotificationIds.contains(item.id)) {

              items.add(item);

            }

          }

        }

      }



      _notifications = items;

      _sortNotifications();

      _initialPollDone = true;

      _isLoading = false;



      // Authoritative count alignment: never replace total/unread counts with a partial page length.

      final activeUnread = items.where((n) => !n.isRead && !n.isDeleted).length;

      if (!unreadOnly && items.length < effectiveLimit) {
        _unreadCount = activeUnread;
        _authoritativeUnreadCount = activeUnread;
        _authoritativeTotalCount = items.length;
        notifyListeners();
      } else {
        _unreadCount = _authoritativeUnreadCount ?? activeUnread;
        notifyListeners();
        unawaited(refreshUnreadCount(apiClient));
      }

      return items;

    } catch (e) {

      if (reqSeq != _listRequestSeq) {
        return _notifications;
      }

      _isLoading = false;

      _errorMessage = 'Failed to load notifications: $e';

      notifyListeners();

      return [];

    }

  }



  void _sortNotifications() {

    _notifications.sort((a, b) {

      // Pinned first

      if (a.isPinned && !b.isPinned) return -1;

      if (!a.isPinned && b.isPinned) return 1;

      if (a.isPinned && b.isPinned) {

        final aPin = a.pinnedAt ?? a.createdAt;

        final bPin = b.pinnedAt ?? b.createdAt;

        final cmp = bPin.compareTo(aPin);

        if (cmp != 0) return cmp;

      }

      return b.createdAt.compareTo(a.createdAt);

    });

  }



  void removeNotificationLocally(int notificationId) {

    final existingIndex =

        _notifications.indexWhere((n) => n.id == notificationId);

    if (existingIndex != -1) {

      if (_notifications[existingIndex].isPinned) {

        if (kDebugMode)

          print(

              '[Go-On Notifications] Blocked local removal of pinned notification: $notificationId');

        return;

      }

      _deletedNotificationIds.add(notificationId);

      _notifications.removeAt(existingIndex);

      _unreadCount =

          _notifications.where((n) => !n.isRead && !n.isDeleted).length;

      notifyListeners();

    }

  }



  Future<bool> deleteNotification(

      ApiClient apiClient, int notificationId) async {

    final existingIndex =

        _notifications.indexWhere((n) => n.id == notificationId);

    if (existingIndex != -1 && _notifications[existingIndex].isPinned) {

      if (kDebugMode)

        print(

            '[Go-On Notifications] Blocked deletion of pinned notification: $notificationId');

      return false;

    }

    _deletedNotificationIds.add(notificationId);

    NotificationItem? removedItem;

    if (existingIndex != -1) {

      removedItem = _notifications.removeAt(existingIndex);

      _unreadCount =

          _notifications.where((n) => !n.isRead && !n.isDeleted).length;

      notifyListeners();

    }



    try {

      final res = await apiClient.delete(ApiConfig.notificationDelete(notificationId));

      if (res is Map && res['unread_count'] != null) {
        applyAuthoritativeCounts(
          unreadCount: (res['unread_count'] as num).toInt(),
          totalCount: (res['total_count'] as num?)?.toInt(),
        );
      } else {
        if (removedItem != null && !removedItem.isRead && _authoritativeUnreadCount != null && _authoritativeUnreadCount! > 0) {
          _authoritativeUnreadCount = _authoritativeUnreadCount! - 1;
          _unreadCount = _authoritativeUnreadCount!;
        }
        if (_authoritativeTotalCount != null && _authoritativeTotalCount! > 0) {
          _authoritativeTotalCount = _authoritativeTotalCount! - 1;
        }
        notifyListeners();
        unawaited(refreshUnreadCount(apiClient));
      }

      WebPushBridge.broadcastNotificationSync('delete', _activeSyncUserId);

      return true;

    } catch (e) {

      if (kDebugMode)

        print(

            '[Go-On Notifications] Failed to delete notification on server: $e');

      if (removedItem != null) {

        _deletedNotificationIds.remove(notificationId);

        _notifications.insert(existingIndex, removedItem);

        _unreadCount =

            _notifications.where((n) => !n.isRead && !n.isDeleted).length;

        _sortNotifications();

        notifyListeners();

      }

      return false;

    }

  }



  Future<Map<String, dynamic>> deleteAllUnpinnedNotifications(

      ApiClient apiClient) async {

    if (_isBulkDeleting) {

      return {

        'success': false,

        'message': 'Bulk deletion is already in progress.',

        'deleted_count': 0,

        'pinned_preserved_count':

            _notifications.where((n) => n.isPinned).length,

      };

    }



    final unpinned =

        _notifications.where((n) => !n.isPinned && !n.isDeleted).toList();

    final pinned =

        _notifications.where((n) => n.isPinned && !n.isDeleted).toList();



    if (unpinned.isEmpty) {

      return {

        'success': true,

        'deleted_count': 0,

        'pinned_preserved_count': pinned.length,

        'message': pinned.isNotEmpty

            ? 'All notifications are pinned. None were deleted.'

            : 'No notifications available to delete.',

      };

    }



    _isBulkDeleting = true;

    notifyListeners();



    // Snapshot state for rollback on error

    final previousNotifications = List<NotificationItem>.from(_notifications);

    final previousUnreadCount = _unreadCount;

    final deletedIds = unpinned.map((n) => n.id).toSet();



    // Optimistically track deleted IDs and remove unpinned from active list

    _deletedNotificationIds.addAll(deletedIds);

    _notifications = pinned;

    _unreadCount = _notifications.where((n) => !n.isRead).length;

    _sortNotifications();

    notifyListeners();



    try {

      final res = await apiClient.delete(ApiConfig.notificationDeleteUnpinned);

      _isBulkDeleting = false;



      int deletedCount = unpinned.length;

      int pinnedPreserved = pinned.length;



      if (res is Map) {

        if (res['deleted_count'] is int)

          deletedCount = res['deleted_count'] as int;

        if (res['pinned_preserved_count'] is int)

          pinnedPreserved = res['pinned_preserved_count'] as int;

        if (res['unread_count'] is num) {
          applyAuthoritativeCounts(
            unreadCount: (res['unread_count'] as num).toInt(),
            totalCount: (res['total_count'] as num?)?.toInt(),
          );
        }

      }



      notifyListeners();

      unawaited(refreshUnreadCount(apiClient));

      WebPushBridge.broadcastNotificationSync('delete_unpinned', _activeSyncUserId);

      return {

        'success': true,

        'deleted_count': deletedCount,

        'pinned_preserved_count': pinnedPreserved,

        'message':

            'Deleted $deletedCount unpinned notification(s); kept $pinnedPreserved pinned.',

      };

    } catch (e) {

      _isBulkDeleting = false;

      if (kDebugMode)

        print('[Go-On Notifications] Bulk delete failed on server: $e');



      // Reconcile / rollback to previous state

      for (final id in deletedIds) {

        _deletedNotificationIds.remove(id);

      }

      _notifications = previousNotifications;

      _unreadCount = previousUnreadCount;

      _sortNotifications();

      notifyListeners();



      return {

        'success': false,

        'deleted_count': 0,

        'pinned_preserved_count': pinned.length,

        'error': e.toString(),

        'message': 'Failed to delete unpinned notifications on server: $e',

      };

    }

  }



  Future<bool> pinNotification(ApiClient apiClient, int notificationId) async {

    final idx = _notifications.indexWhere((n) => n.id == notificationId);

    if (idx != -1) {

      _notifications[idx] = _notifications[idx].copyWith(

        isPinned: true,

        pinnedAt: DateTime.now(),

      );

      _sortNotifications();

      notifyListeners();

    }



    try {

      await apiClient.post(ApiConfig.notificationPin(notificationId));

      return true;

    } catch (e) {

      if (kDebugMode)

        print('[Go-On Notifications] Failed to pin notification on server: $e');

      if (idx != -1 && idx < _notifications.length) {

        _notifications[idx] = _notifications[idx].copyWith(

          isPinned: false,

          pinnedAt: null,

        );

        _sortNotifications();

        notifyListeners();

      }

      return false;

    }

  }



  Future<bool> unpinNotification(

      ApiClient apiClient, int notificationId) async {

    final idx = _notifications.indexWhere((n) => n.id == notificationId);

    DateTime? oldPinnedAt;

    if (idx != -1) {

      oldPinnedAt = _notifications[idx].pinnedAt;

      _notifications[idx] = _notifications[idx].copyWith(

        isPinned: false,

        pinnedAt: null,

      );

      _sortNotifications();

      notifyListeners();

    }



    try {

      await apiClient.post(ApiConfig.notificationUnpin(notificationId));

      return true;

    } catch (e) {

      if (kDebugMode)

        print(

            '[Go-On Notifications] Failed to unpin notification on server: $e');

      if (idx != -1 && idx < _notifications.length) {

        _notifications[idx] = _notifications[idx].copyWith(

          isPinned: true,

          pinnedAt: oldPinnedAt,

        );

        _sortNotifications();

        notifyListeners();

      }

      return false;

    }

  }



  Future<int> refreshUnreadCount(ApiClient apiClient) async {

    final int reqSeq = ++_countRequestSeq;

    try {

      final res = await apiClient.get(ApiConfig.notificationUnreadCount);

      if (reqSeq != _countRequestSeq) {
        return _unreadCount;
      }

      if (res is Map && res['unread_count'] != null) {

        final verifiedCount = (res['unread_count'] as num).toInt().clamp(0, 999999);
        final verifiedTotal = (res['total_count'] as num?)?.toInt().clamp(0, 999999);

        applyAuthoritativeCounts(
          unreadCount: verifiedCount,
          totalCount: verifiedTotal,
        );

        return _unreadCount;

      }

    } catch (_) {}

    return _unreadCount;

  }



  Future<bool> markAsRead(ApiClient apiClient, int notificationId) async {

    try {

      final res = await apiClient.post(ApiConfig.notificationMarkRead(notificationId));



      // Locally update item

      final idx = _notifications.indexWhere((n) => n.id == notificationId);

      bool wasUnread = false;

      if (idx != -1) {

        wasUnread = !_notifications[idx].isRead;

        _notifications[idx] =

            _notifications[idx].copyWith(isRead: true, readAt: DateTime.now());

      }

      if (res is Map && res['unread_count'] != null) {
        applyAuthoritativeCounts(
          unreadCount: (res['unread_count'] as num).toInt(),
          totalCount: (res['total_count'] as num?)?.toInt(),
        );
      } else if (_authoritativeUnreadCount != null) {
        if (wasUnread && _authoritativeUnreadCount! > 0) {
          _authoritativeUnreadCount = _authoritativeUnreadCount! - 1;
          _unreadCount = _authoritativeUnreadCount!;
        }
        notifyListeners();
        unawaited(refreshUnreadCount(apiClient));
      } else {
        _unreadCount =
            _notifications.where((n) => !n.isRead && !n.isDeleted).length;
        notifyListeners();
      }

      WebPushBridge.broadcastNotificationSync('read', _activeSyncUserId);

      return true;

    } catch (e) {

      if (kDebugMode)

        print('[Go-On Notifications] Failed to mark notification read: $e');

      return false;

    }

  }



  Future<int> markAllAsRead(ApiClient apiClient) async {

    try {

      final res = await apiClient.post(ApiConfig.notificationReadAll);

      final count = res is Map && res['count'] != null

          ? (res['count'] as num).toInt()

          : _unreadCount;



      _notifications = _notifications

          .map((n) => n.copyWith(isRead: true, readAt: DateTime.now()))

          .toList();

      if (res is Map && res['unread_count'] != null) {
        applyAuthoritativeCounts(
          unreadCount: (res['unread_count'] as num).toInt(),
          totalCount: (res['total_count'] as num?)?.toInt(),
        );
      } else {
        applyAuthoritativeCounts(
          unreadCount: 0,
          totalCount: _authoritativeTotalCount,
        );
      }

      WebPushBridge.broadcastNotificationSync('read_all', _activeSyncUserId);

      return count;

    } catch (e) {

      if (kDebugMode)

        print(

            '[Go-On Notifications] Failed to mark all notifications read: $e');

      return 0;

    }

  }



  // ---------------------------------------------------------------------------

  // In-App Real-Time Polling & Local Notification Surfacing

  // ---------------------------------------------------------------------------

  void startInAppPolling(ApiClient apiClient,

      {Duration interval = const Duration(seconds: 25)}) {

    _pollingApiClient = apiClient;

    initCrossTabSync(apiClient);

    stopInAppPolling();



    // 1. Load persistent handled IDs first, then seed historical items (surfacing brand-new missed alerts)

    _initialPollDone = false;

    refreshUnreadCount(apiClient);

    _loadHandledNotificationIds().then((_) => fetchNotifications(apiClient, limit: 50)).then((items) {

      final freshCutoff = DateTime.now().toUtc().subtract(const Duration(minutes: 2));
      bool surfacedMissedLaunchBanner = false;

      for (final item in items) {

        final itemUtc = item.createdAt.toUtc();
        _knownNotificationTimestamps[item.id] = itemUtc;

        if (item.id > _lastSeenNotificationId) {

          _lastSeenNotificationId = item.id;

        }

        if (!kIsWeb &&
            !surfacedMissedLaunchBanner &&
            !item.isRead &&
            !item.isDeleted &&
            !_knownNotificationIds.contains(item.id) &&
            !_shownInAppIds.contains(item.id) &&
            itemUtc.isAfter(freshCutoff)) {
          surfacedMissedLaunchBanner = true;
          unawaited(showLocalNotification(item));
          _showForegroundInAppBanner(
            title: item.title,
            body: item.body,
            data: _decodeNotificationData(item),
            senderLabel: _resolveSenderLabel(
              channelId: item.channelId,
              notificationType: item.notificationType,
            ),
            notifId: item.id,
          );
        }

        _shownInAppIds.add(item.id);

      }

      _initialPollDone = true;

    }).catchError((_) {

      _initialPollDone = true;

    });



    _pollTimer = Timer.periodic(interval, (_) async {

      await pollInAppNow();

    });

  }

  static Map<String, dynamic> _decodeNotificationData(NotificationItem item) {
    Map<String, dynamic> navMap = <String, dynamic>{};
    if (item.dataPayload != null && item.dataPayload!.isNotEmpty) {
      try {
        final decoded = jsonDecode(item.dataPayload!);
        if (decoded is Map) {
          navMap = Map<String, dynamic>.from(decoded);
        }
      } catch (_) {}
    }
    navMap.putIfAbsent('notification_id', () => item.id.toString());
    if (item.targetRoute != null && item.targetRoute!.isNotEmpty) {
      navMap.putIfAbsent('route', () => item.targetRoute!);
    }
    return navMap;
  }

  static String _resolveSenderLabel({
    String? channelId,
    String? notificationType,
  }) {
    final t = (notificationType ?? '').trim().toUpperCase();
    final c = (channelId ?? '').trim().toUpperCase();
    if (t == 'NEXT_CLASS_STUDENT' ||
        t == 'NEXT_CLASS_FACULTY' ||
        c == 'GO_ON_NEXT_CLASS') {
      return 'Class Reminder';
    }
    if (t == 'ATTENDANCE' ||
        t == 'ATTENDANCE_ALERT' ||
        c == 'GO_ON_ATTENDANCE') {
      return 'Attendance Update';
    }
    if (t == 'APP_UPDATE') {
      return 'Go-On Update';
    }
    if (t == 'ADMIN' || c == 'GO_ON_ADMIN') {
      return 'Admin Notice';
    }
    return 'Go-On Notification';
  }

  void _showForegroundInAppBanner({
    required String title,
    required String body,
    required Map<String, dynamic> data,
    required String senderLabel,
    int? notifId,
  }) {
    if (body.trim().isEmpty) return;
    final sig = '${title.trim().toLowerCase()}|${body.trim().toLowerCase()}';
    final now = DateTime.now().toUtc();
    _recentInAppSignatures.removeWhere((_, ts) => now.difference(ts).inSeconds > 60);
    if (notifId != null && notifId > 0 && _shownInAppIds.contains(notifId)) {
      return;
    }
    final prevSigTs = _recentInAppSignatures[sig];
    if (prevSigTs != null && now.difference(prevSigTs).inSeconds < 60) {
      if (notifId != null && notifId > 0) _shownInAppIds.add(notifId);
      return;
    }
    if (notifId != null && notifId > 0) {
      _shownInAppIds.add(notifId);
    }
    _recentInAppSignatures[sig] = now;

    final overlay = _navigatorKey?.currentState?.overlay;
    final ctx = _navigatorKey?.currentContext;
    if ((overlay != null && overlay.mounted) || (ctx != null && ctx.mounted)) {
      final navContext = ctx ?? overlay!.context;
      NotificationToast.showInAppMessagePopup(
        navContext,
        overlay: overlay,
        senderName: senderLabel,
        title: title,
        message: body,
        onOpen: () {
          navigateForData(data);
        },
      );
    }
  }

  Future<void> pollInAppNow() async {
    if (_pollingApiClient == null || !_initialPollDone) return;
    try {
      final prevUnread = _unreadCount;
      final newCount = await refreshUnreadCount(_pollingApiClient!);
      if (newCount > 0 || newCount != prevUnread) {
        final items = await fetchNotifications(_pollingApiClient!, limit: _lastFetchLimit);
        final cutoff = DateTime.now().toUtc().subtract(const Duration(minutes: 10));
        int surfacedCount = 0;
        for (final item in items) {
          final itemUtc = item.createdAt.toUtc();
          final prevTs = _knownNotificationTimestamps[item.id];
          final isReusedUpdated = prevTs != null &&
              itemUtc.isAfter(prevTs.add(const Duration(seconds: 1)));
          final isBrandNew = !_shownInAppIds.contains(item.id) &&
              item.id > _lastSeenNotificationId;
          final isNewUnread = !item.isRead &&
              !item.isDeleted &&
              (isBrandNew || isReusedUpdated);
          if (prevTs == null || itemUtc.isAfter(prevTs)) {
            _knownNotificationTimestamps[item.id] = itemUtc;
          }
          if (item.id > _lastSeenNotificationId) {
            _lastSeenNotificationId = item.id;
          }
          if (isNewUnread && itemUtc.isAfter(cutoff)) {
            final navMap = _decodeNotificationData(item);
            final senderLabel = _resolveSenderLabel(
              channelId: item.channelId,
              notificationType: item.notificationType,
            );

            if (kIsWeb) {
              final webRoute = (navMap['route']?.toString().trim().isNotEmpty == true)
                  ? navMap['route'].toString().trim()
                  : 'student_attendance';
              final timeSuffix = TimezoneUtils.formatIstTime(item.createdAt);
              final webBody = timeSuffix.isNotEmpty
                  ? '${item.body} • $timeSuffix'
                  : item.body;
              final tagSuffix = isReusedUpdated
                  ? '${item.id}-${itemUtc.millisecondsSinceEpoch}'
                  : '${item.id}';
              _shownInAppIds.add(item.id);
              // Deliver strictly via Browser/OS System Notification API on Web.
              // Never fall back to embedded/in-app popups when denied, default, or already suppressed.
              await WebPushBridge.showSystemNotification(
                title: item.title.isNotEmpty ? item.title : 'Go-On Notification',
                body: webBody,
                tag: 'goon-$tagSuffix',
                route: webRoute,
                data: navMap,
              );
            } else {
              unawaited(showLocalNotification(item));
              _showForegroundInAppBanner(
                title: item.title,
                body: item.body,
                data: navMap,
                senderLabel: senderLabel,
                notifId: item.id,
              );
            }
            surfacedCount++;
            if (surfacedCount >= 3) break;
          } else {
            _shownInAppIds.add(item.id);
          }
        }
      }
    } catch (_) {}
  }

  void stopInAppPolling() {

    _pollTimer?.cancel();

    _pollTimer = null;

  }



  // ---------------------------------------------------------------------------

  // Foreground & Local System Display

  // ---------------------------------------------------------------------------

  Future<void> showLocalNotification(NotificationItem item) async {

    if (kIsWeb) return;



    // Never display a notification if message body is empty

    if (item.body.trim().isEmpty) return;



    final int notifId = item.id != 0

        ? (item.id & 0x7FFFFFFF)

        : ((item.title + item.body).hashCode & 0x7FFFFFFF);

    final String effectiveTitle =
        item.title.trim().isNotEmpty ? item.title.trim() : 'Go-On Alert';

    if (!_claimTrayNotificationSlot(notifId, effectiveTitle, item.body)) {
      return;
    }



    final selectedChannel = _resolveChannel(item.channelId);

    final androidDetails = buildAndroidNotificationDetails(
      selectedChannel,
      title: effectiveTitle,
      body: item.body,
    );



    const iosDetails = DarwinNotificationDetails(

      presentAlert: true,

      presentBadge: true,

      presentSound: true,

    );



    final notificationDetails = NotificationDetails(

      android: androidDetails,

      iOS: iosDetails,

    );



    final payloadMap = {

      'id': item.id,

      'route': item.targetRoute ?? 'dashboard',

      'channel_id': item.channelId,

      'title': item.title,

      'body': item.body,

    };



    try {

      await _localNotifications.show(

        id: notifId,

        title: effectiveTitle,

        body: item.body,

        notificationDetails: notificationDetails,

        payload: jsonEncode(payloadMap),

      );

    } catch (e) {

      if (kDebugMode) {

        print('[Go-On Notifications] Local notification display notice: $e');

      }

    }

  }



  static AndroidNotificationChannel resolveChannelStatic(String channelId) {
    switch (channelId.trim().toUpperCase()) {
      case 'GO_ON_NEXT_CLASS':
        return channelNextClass;
      case 'GO_ON_ATTENDANCE':
        return channelAttendance;
      case 'GO_ON_ADMIN':
        return channelAdmin;
      case 'GO_ON_ACCOUNT':
        return channelAccount;
      default:
        return channelGeneral;
    }
  }

  static AndroidNotificationDetails buildAndroidNotificationDetails(
    AndroidNotificationChannel selectedChannel, {
    required String title,
    required String body,
  }) {
    final category = selectedChannel.id == 'GO_ON_NEXT_CLASS'
        ? AndroidNotificationCategory.reminder
        : AndroidNotificationCategory.message;
    return AndroidNotificationDetails(
      selectedChannel.id,
      selectedChannel.name,
      channelDescription: selectedChannel.description,
      importance: selectedChannel.importance,
      priority: Priority.max,
      icon: 'ic_notification',
      playSound: true,
      enableVibration: true,
      visibility: NotificationVisibility.public,
      category: category,
      ticker: title,
      styleInformation: BigTextStyleInformation(
        body,
        contentTitle: title,
      ),
    );
  }

  AndroidNotificationChannel _resolveChannel(String channelId) =>
      resolveChannelStatic(channelId);



  @visibleForTesting
  void handleForegroundMessageForTest(RemoteMessage message) {
    _handleForegroundMessage(message);
  }

  void _handleForegroundMessage(RemoteMessage message) {

    final rawTitle = (message.notification?.title ?? message.data['title'] ?? '').toString().trim();

    final rawBody = (message.notification?.body ?? message.data['body'] ?? '').toString().trim();

    final channelId = message.data['channel_id'] ?? 'GO_ON_GENERAL';

    final selectedChannel = _resolveChannel(channelId);



    // Instrument and log foreground latency

    final String? dispatchedStr = message.data['fcm_dispatched_at_utc'];

    int latencyMs = -1;

    if (dispatchedStr != null) {

      try {

        final dispatchedAt = TimezoneUtils.parseUtc(dispatchedStr);

        latencyMs = DateTime.now().toUtc().difference(dispatchedAt).inMilliseconds;

      } catch (_) {}

    }



    final String? cid = message.data['correlation_id'];

    if (kDebugMode) {

      print(

          '[Go-On FG Notification] title="$rawTitle", body="$rawBody", latency=${latencyMs}ms, cid=$cid');

    }



    final String? msgType = message.data['type'] ?? message.data['action'];

    if (msgType == 'app_update') {

      _sendUpdateTelemetry(

        'received',

        releaseId: int.tryParse(message.data['release_id']?.toString() ?? ''),

        versionCode: int.tryParse(message.data['version_code']?.toString() ?? ''),

      );

      AppUpdateService.clearUpdateCache();

      final context = _navigatorKey?.currentContext;

      if (context != null && context.mounted) {

        AppUpdateService.checkForUpdate(forceRefresh: true).then((info) {

          if (info != null && info.updateAvailable && context.mounted) {

            AppUpdateDialog.show(context, info);

          }

        });

      }

    }



    // CRITICAL: If body is empty, do not display a blank notification in system tray

    if (rawBody.isEmpty) {

      if (kDebugMode) {

        print('[Go-On FG Notification] Suppressed empty notification with no body content. (cid=$cid)');

      }

      return;

    }



    // Resolve contextual title (never generic 'Go-On')

    String title = rawTitle;

    if (title.isEmpty || title == 'Go-On') {

      final t = (msgType ?? '').toString().toLowerCase();

      final c = channelId.toLowerCase();

      if (t.contains('attendance') || c.contains('attendance')) {

        title = 'Attendance Update';

      } else if (t.contains('next_class') || c.contains('next_class')) {

        title = 'Next Class Reminder';

      } else if (t.contains('admin') || c.contains('admin')) {

        title = 'College Announcement';

      } else if (t.contains('update')) {

        title = 'App Update Available';

      } else {

        title = 'College Alert';

      }

    }



    // Deterministic positive 31-bit notification ID

    final int? serverLogId = int.tryParse(message.data['id']?.toString() ?? '') ??

        int.tryParse(message.data['notification_id']?.toString() ?? '');

    final int notifId = serverLogId ??

        ((message.messageId?.hashCode ?? (title + rawBody).hashCode) & 0x7FFFFFFF);



    // Deduplicate OS system-tray notification per FCM delivery and by recent content signature

    if (!_claimTrayNotificationSlot(notifId, title, rawBody)) {

      return;

    }

    final androidDetails = buildAndroidNotificationDetails(
      selectedChannel,
      title: title,
      body: rawBody,
    );



    const iosDetails = DarwinNotificationDetails(

      presentAlert: true,

      presentBadge: true,

      presentSound: true,

    );



    final notificationDetails = NotificationDetails(

      android: androidDetails,

      iOS: iosDetails,

    );

    final payloadJson = jsonEncode(message.data);



    if (kIsWeb) {
      final webRoute = (message.data['route']?.toString().trim().isNotEmpty == true)
          ? message.data['route'].toString().trim()
          : 'student_attendance';
      unawaited(
        WebPushBridge.showSystemNotification(
          title: title,
          body: rawBody,
          tag: 'goon-$notifId',
          route: webRoute,
          data: Map<String, dynamic>.from(message.data),
        ),
      );
      if (_pollingApiClient != null) {
        refreshUnreadCount(_pollingApiClient!);
        fetchNotifications(_pollingApiClient!, limit: 20);
      }
      return;
    }

    unawaited(
      _localNotifications
          .show(
            id: notifId,
            title: title,
            body: rawBody,
            notificationDetails: notificationDetails,
            payload: payloadJson,
          )
          .catchError((Object e) {
            debugPrint('[Go-On Notifications] Foreground local show error: $e');
          }),
    );

    final senderLabel = _resolveSenderLabel(
      channelId: selectedChannel.id,
      notificationType: msgType,
    );

    _showForegroundInAppBanner(
      title: title,
      body: rawBody,
      data: Map<String, dynamic>.from(message.data),
      senderLabel: senderLabel,
      notifId: serverLogId,
    );



    // Refresh unread count if apiClient is active

    if (_pollingApiClient != null) {

      refreshUnreadCount(_pollingApiClient!);

      fetchNotifications(_pollingApiClient!, limit: _lastFetchLimit);

    }

  }



  void _markNotificationReadFromData(Map<String, dynamic> data) {

    final rawId = data['id'] ?? data['notification_id'];

    final id = int.tryParse(rawId?.toString() ?? '');

    if (id != null && id > 0) {

      final client = _pollingApiClient ?? ApiClient();

      markAsRead(client, id);

    }

  }



  void _handleNotificationOpenMessage(RemoteMessage message) {

    if (message.data.isNotEmpty) {

      _markNotificationReadFromData(message.data);

      navigateForData(message.data);

    }

  }



  void _handleNotificationTapPayload(String payloadStr) {

    try {

      final data = jsonDecode(payloadStr) as Map<String, dynamic>;

      _markNotificationReadFromData(data);

      navigateForData(data);

    } catch (e) {

      if (kDebugMode)

        print('[Go-On Notifications] Could not parse tap payload: $e');

    }

  }



  void navigateForData(Map<String, dynamic> data) {

    if (!_isAppReadyForNavigation) {

      if (kDebugMode) {

        print(

            '[Go-On Notifications] App not ready for direct navigation yet, queuing pending deep link: $data');

      }

      _pendingDeepLinkData = data;

      return;

    }

    final route = (data['route'] as String?) ??

        (data['action'] as String?) ??

        (data['type'] as String?);

    final navState = _navigatorKey?.currentState;
    final context = _navigatorKey?.currentContext;

    if (context == null) {

      if (kDebugMode) {

        print(

            '[Go-On Notifications] Navigator context not ready, queuing pending deep link: $data');

      }

      _pendingDeepLinkData = data;

      return;

    }

    if (route == null) return;



    if (kDebugMode)

      print('[Go-On Notifications] Deep-linking to route: $route');



    final rawNotifId = data['notification_id'] ?? data['id'];
    final notifId = int.tryParse(rawNotifId?.toString() ?? '');
    if (notifId != null && notifId > 0) {
      unawaited(markAsRead(_pollingApiClient ?? ApiClient(), notifId));
    }

    String? currentRole;
    try {
      currentRole = Provider.of<AuthService>(context, listen: false).currentUser?.role.toUpperCase();
    } catch (_) {}

    void pushRoute(Widget screen) {
      if (navState != null) {
        navState.push(MaterialPageRoute(builder: (_) => screen));
      } else {
        Navigator.of(context).push(MaterialPageRoute(builder: (_) => screen));
      }
    }

    switch (route) {

      case 'student_attendance':

      case 'attendance':

        if (currentRole != null && currentRole != 'STUDENT') {
          pushRoute(const FacultyNotificationHistoryScreen());
          break;
        }

        pushRoute(
          StudentAttendanceReportScreen(
            initialDate: data['date']?.toString(),
          ),
        );

        break;

      case 'student_timetable':
      case 'substitution_student':
      case 'substitution_student_cancelled':

        if (currentRole != null && currentRole != 'STUDENT') {
          pushRoute(const FacultyNotificationHistoryScreen());
          break;
        }

        pushRoute(const StudentTimetableScreen());

        break;

      case 'schedule':

      case 'faculty_timetable':

      case 'faculty_attendance':
      case 'substitution_faculty':
      case 'substitution_assigned':
      case 'substitution_cancelled':
      case 'substitution_original_faculty':
      case 'substitution_original_cancelled':

        Navigator.of(context).push(

          MaterialPageRoute(builder: (_) => const FacultyAttendanceScreen()),

        );

        break;

      case 'reports':

        Navigator.of(context).push(

          MaterialPageRoute(

              builder: (_) => const FacultyAttendanceReportScreen()),

        );

        break;

      case 'notifications':

      case 'announcements':

      case 'admin_custom':

      case 'inbox':
        String activeRole = '';
        try {
          activeRole = Provider.of<AuthService>(context, listen: false)
                  .currentUser
                  ?.role
                  .toUpperCase() ??
              '';
        } catch (_) {}
        if (activeRole == 'HOD') {
          HodNotificationsSheet.show(context);
        } else if (activeRole == 'PRINCIPAL') {
          PrincipalNotificationsSheet.show(context);
        } else {
          Navigator.of(context).push(
            MaterialPageRoute(
                builder: (_) => const FacultyNotificationHistoryScreen()),
          );
        }

        break;

      case 'app_update':

        _sendUpdateTelemetry(

          'opened',

          releaseId: int.tryParse(data['release_id']?.toString() ?? ''),

          versionCode: int.tryParse(data['version_code']?.toString() ?? ''),

        );

        AppUpdateService.clearUpdateCache();

        AppUpdateService.checkForUpdate(forceRefresh: true).then((info) {

          if (info != null && info.updateAvailable && context.mounted) {

            AppUpdateDialog.show(context, info);

          } else if (context.mounted) {

            final candCode = int.tryParse(data['version_code']?.toString() ?? '0') ?? 0;

            final candName = data['version_name']?.toString() ?? '';

            final isMandatory = data['is_mandatory']?.toString().toLowerCase() == 'true';

            final downloadUrl = data['download_url']?.toString() ?? '';

            final checksum = data['sha256_checksum']?.toString() ?? '';



            if (candCode > AppUpdateService.currentVersionCode && downloadUrl.isNotEmpty) {

              final fallbackInfo = AppUpdateInfo(

                updateAvailable: true,

                versionName: candName,

                versionCode: candCode,

                downloadUrl: downloadUrl,

                sha256Checksum: checksum,

                isMandatory: isMandatory,

                releaseNotes: data['release_notes']?.toString() ??

                    'A new Go-On update (v$candName) is available.',

              );

              AppUpdateDialog.show(context, fallbackInfo);

            }

          }

        });

        break;

      case 'support_tickets':
      case 'support_message':
      case 'support_reply':
        final rawId = data['ticket_id'] ?? data['id'] ?? data['entity_id'];
        final ticketId = int.tryParse(rawId?.toString() ?? '');
        if (ticketId != null) {
          String activeRole = '';
          try {
            activeRole = Provider.of<AuthService>(context, listen: false)
                    .currentUser
                    ?.role
                    .toUpperCase() ??
                '';
          } catch (_) {}
          final msgRole = (data['role'] ?? data['creator_role'] ?? '').toString().toUpperCase();
          if (msgRole == 'PRINCIPAL' || activeRole == 'PRINCIPAL') {
            Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => PrincipalSupportDetailScreen(ticketId: ticketId)),
            );
          } else {
            Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => HodSupportDetailScreen(ticketId: ticketId)),
            );
          }
        }
        break;

      case 'dashboard':
      case 'profile':
        Navigator.of(context).popUntil((r) => r.isFirst);
        break;
      default:
        break;

    }

  }



  @override

  void dispose() {

    stopInAppPolling();

    super.dispose();

  }

}

