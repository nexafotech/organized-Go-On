// ==============================================================================
// Go-On Attendance System - Cross-Platform Mobile & Desktop Web Push Manager
// Standard W3C Push API + VAPID for Chrome, Edge, Firefox, Android, and iOS 16.4+ (PWA)
// ==============================================================================

(function(window) {
  'use strict';

  function getBackendBaseUrl() {
    try {
      localStorage.removeItem('flutter.pref_custom_backend_url');
      localStorage.removeItem('custom_backend_url');
      localStorage.removeItem('pref_custom_backend_url');
    } catch (_) {}

    var origin = window.location.origin || '';
    if (origin.indexOf('.development.catalystserverless.in') !== -1 ||
        origin.indexOf('.development.catalystappsail.in') !== -1) {
      return 'https://go-on-backend-50047625121.development.catalystappsail.in';
    }
    if (origin.indexOf('catalystserverless.in') !== -1 ||
        origin.indexOf('catalystappsail.in') !== -1 ||
        origin.indexOf('nexafotech.com') !== -1) {
      return 'https://goonapi.catalystappsail.in';
    }
    if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
      if (window.location.port === '3000' || window.location.port === '3001' || window.location.port === '5000' || window.location.port === '8080') {
        return window.location.protocol + '//' + window.location.hostname + ':8000';
      }
    }
    return origin;
  }

  function saveAuthMetaToIdb(_token, backendUrl) {
    // SEC-007: Do not store raw JWT tokens in IndexedDB; purge any legacy auth entry and store non-secret backend URL only.
    try {
      if (!('indexedDB' in window)) return;
      var req = indexedDB.open('goon_webpush_meta', 1);
      req.onupgradeneeded = function(e) {
        var db = e.target.result;
        if (!db.objectStoreNames.contains('meta')) db.createObjectStore('meta');
      };
      req.onsuccess = function(e) {
        try {
          var db = e.target.result;
          var tx = db.transaction('meta', 'readwrite');
          tx.objectStore('meta').put({ backendUrl: backendUrl || '' }, 'auth');
        } catch (_) {}
      };
    } catch (_) {}
  }

  function clearAuthMetaFromIdb() {
    try {
      if (!('indexedDB' in window)) return;
      var req = indexedDB.open('goon_webpush_meta', 1);
      req.onsuccess = function(e) {
        try {
          var db = e.target.result;
          if (db.objectStoreNames.contains('meta')) {
            db.transaction('meta', 'readwrite').objectStore('meta').delete('auth');
          }
        } catch (_) {}
      };
    } catch (_) {}
  }

  function getServiceWorkerUrl() {
    if (document.baseURI) {
      try {
        return new URL('goon-webpush-sw.js', document.baseURI).href;
      } catch (_) {}
    }
    var path = window.location.pathname;
    if (path.indexOf('/app') !== -1) {
      return window.location.origin + '/app/goon-webpush-sw.js';
    }
    return '/goon-webpush-sw.js';
  }

  function getServiceWorkerScope() {
    if (document.baseURI) {
      try {
        return new URL('./', document.baseURI).pathname;
      } catch (_) {}
    }
    var path = window.location.pathname;
    if (path.indexOf('/app') !== -1) {
      return '/app/';
    }
    return '/';
  }

  function urlBase64ToUint8Array(base64String) {
    var padding = '='.repeat((4 - (base64String.length % 4)) % 4);
    var base64 = (base64String + padding).replace(/\-/g, '+').replace(/_/g, '/');
    var rawData = window.atob(base64);
    var outputArray = new Uint8Array(rawData.length);
    for (var i = 0; i < rawData.length; ++i) {
      outputArray[i] = rawData.charCodeAt(i);
    }
    return outputArray;
  }

  function arrayBufferToBase64(buffer) {
    var binary = '';
    var bytes = new Uint8Array(buffer);
    for (var i = 0; i < bytes.byteLength; i++) {
      binary += String.fromCharCode(bytes[i]);
    }
    return window.btoa(binary);
  }

  function isIOS() {
    return /iPad|iPhone|iPod/.test(navigator.userAgent) ||
      (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  }

  function isStandalone() {
    return (window.navigator.standalone === true) ||
      (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches);
  }

  function isAndroid() {
    return /Android/i.test(navigator.userAgent);
  }

  function getStoredToken(explicitToken) {
    if (explicitToken && typeof explicitToken === 'string' && explicitToken.trim().length > 10) {
      return explicitToken.trim().replace(/^"|"$/g, '');
    }
    try {
      // SEC-007 / Pass 8: Never read plaintext JWTs from localStorage/sessionStorage; purge legacy keys instead.
      var legacyKeys = [
        'pref_backup_auth_token', 'pref_auth_token', 'auth_access_token',
        'auth_token', 'access_token', 'token', 'jwt_token', 'backup_auth_token'
      ];
      [window.localStorage, window.sessionStorage].forEach(function(store) {
        if (!store) return;
        for (var k = 0; k < legacyKeys.length; k++) {
          store.removeItem(legacyKeys[k]);
          store.removeItem('flutter.' + legacyKeys[k]);
        }
      });
      var cookies = document.cookie.split(';');
      for (var j = 0; j < cookies.length; j++) {
        var c = cookies[j].trim();
        if (c.indexOf('attendance_session=') === 0) {
          return c.substring('attendance_session='.length);
        }
        if (c.indexOf('am_token=') === 0) {
          return c.substring('am_token='.length);
        }
      }
    } catch (e) {}
    return null;
  }

  var _navHandler = null;
  var _syncHandler = null;
  var _syncChannel = null;
  var _syncStorageKey = 'goon_notif_sync_event';

  function _emitSyncToDart(payload) {
    if (!payload || typeof payload !== 'object') return;
    if (typeof _syncHandler === 'function') {
      try {
        _syncHandler(JSON.stringify(payload));
      } catch (e) {
        console.warn('[GoOnWebPush] Error executing _syncHandler:', e);
      }
    }
  }

  function _ensureSyncChannel() {
    if (typeof BroadcastChannel === 'undefined') return null;
    if (!_syncChannel) {
      try {
        _syncChannel = new BroadcastChannel('goon_notifications_sync');
        _syncChannel.onmessage = function(event) {
          _emitSyncToDart(event && event.data);
        };
      } catch (_) {
        _syncChannel = null;
      }
    }
    return _syncChannel;
  }

  var GoOnWebPush = {
    getBackendUrl: getBackendBaseUrl,

    registerNavigationHandler: function(handler) {
      _navHandler = handler;
    },

    registerSyncHandler: function(handler) {
      _syncHandler = handler;
      _ensureSyncChannel();
    },

    broadcastSync: function(eventType, userId) {
      var payload = {
        type: (eventType || 'sync').toString(),
        user_id: userId === undefined || userId === null ? null : userId,
        ts: Date.now()
      };
      try {
        var ch = _ensureSyncChannel();
        if (ch) ch.postMessage(payload);
      } catch (_) {}
      try {
        window.localStorage.setItem(_syncStorageKey, JSON.stringify(payload));
      } catch (_) {}
      return payload;
    },

    // --------------------------------------------------------------------------
    // 1. Detect Support and Current Permission State
    // --------------------------------------------------------------------------
    getStatus: async function() {
      var ios = isIOS();
      var standalone = isStandalone();

      if (ios && !standalone) {
        return {
          state: 'ios_pwa_required',
          platform: 'ios',
          isStandalone: false,
          permission: 'default',
          message: 'To enable notifications on iPhone, add Go-On to your Home Screen first.'
        };
      }

      if (!('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window)) {
        return {
          state: 'unsupported',
          platform: ios ? 'ios' : (isAndroid() ? 'android' : 'desktop'),
          permission: 'unsupported',
          message: 'Push notifications are not supported by this browser.'
        };
      }

      var perm = Notification.permission;
      if (perm === 'denied') {
        return {
          state: 'denied',
          platform: ios ? 'ios_pwa' : (isAndroid() ? 'android_web' : 'desktop_web'),
          permission: 'denied',
          message: 'Notifications are blocked in your browser settings.'
        };
      }

      try {
        var swUrl = getServiceWorkerUrl();
        var swScope = getServiceWorkerScope();
        var reg = await navigator.serviceWorker.getRegistration(swScope);
        if (!reg) {
          reg = await navigator.serviceWorker.getRegistration();
        }
        var sub = reg ? await reg.pushManager.getSubscription() : null;

        if (perm === 'granted' && sub) {
          return {
            state: 'enabled',
            platform: ios ? 'ios_pwa' : (isAndroid() ? 'android_web' : 'desktop_web'),
            permission: 'granted',
            endpoint: sub.endpoint,
            message: 'Push notifications are enabled on this device.'
          };
        }
      } catch (e) {
        console.warn('[GoOnWebPush] Error inspecting pushManager:', e);
      }

      return {
        state: 'not_enabled',
        platform: ios ? 'ios_pwa' : (isAndroid() ? 'android_web' : 'desktop_web'),
        permission: perm,
        message: 'Push notifications are not yet enabled.'
      };
    },

    // --------------------------------------------------------------------------
    // 2. Subscribe (Must be called from explicit user gesture / click)
    // --------------------------------------------------------------------------
    subscribe: async function(explicitToken) {
      var status = await this.getStatus();
      if (status.state === 'ios_pwa_required') {
        throw new Error('IOS_PWA_REQUIRED');
      }
      if (status.state === 'unsupported') {
        throw new Error('PUSH_UNSUPPORTED');
      }

      // 1. Request permission on explicit gesture
      var permission = await Notification.requestPermission();
      if (permission !== 'granted') {
        return { success: false, state: 'denied', message: 'Notification permission was denied.' };
      }

      var backendBase = getBackendBaseUrl();

      // 2. Fetch VAPID public key from backend
      var vapidRes = await fetch(backendBase + '/api/v1/notifications/web-push/vapid-public-key');
      if (!vapidRes.ok) {
        throw new Error('Failed to fetch VAPID key from backend (HTTP ' + vapidRes.status + ')');
      }
      var vapidData = await vapidRes.json();
      var vapidPublicKey = vapidData.public_key;

      // 3. Register service worker with correct scope
      var swUrl = getServiceWorkerUrl();
      var swScope = getServiceWorkerScope();
      var registration = await navigator.serviceWorker.register(swUrl, { scope: swScope });
      await navigator.serviceWorker.ready;

      // 4. Create Push Subscription
      var convertedVapidKey = urlBase64ToUint8Array(vapidPublicKey);
      var subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: convertedVapidKey
      });

      // 5. Extract keys
      var p256dhKey = subscription.getKey('p256dh');
      var authKey = subscription.getKey('auth');
      var p256dh = p256dhKey ? arrayBufferToBase64(p256dhKey) : '';
      var auth = authKey ? arrayBufferToBase64(authKey) : '';

      var platform = isIOS() ? 'ios_pwa' : (isAndroid() ? 'android_web' : 'desktop_web');

      // 6. Post subscription to backend
      var token = getStoredToken(explicitToken);
      var headers = {
        'Content-Type': 'application/json'
      };
      if (token) {
        headers['Authorization'] = 'Bearer ' + token;
        saveAuthMetaToIdb(token, backendBase);
      }

      var subPayload = {
        endpoint: subscription.endpoint,
        keys: {
          p256dh: p256dh,
          auth: auth
        },
        user_agent: navigator.userAgent,
        platform: platform
      };

      var backendRes = await fetch(backendBase + '/api/v1/notifications/web-push/subscribe', {
        method: 'POST',
        credentials: 'include',
        headers: headers,
        body: JSON.stringify(subPayload)
      });

      if (!backendRes.ok) {
        var errText = await backendRes.text();
        throw new Error('Backend registration failed: ' + errText);
      }

      var backendData = await backendRes.json();
      return {
        success: true,
        state: 'enabled',
        subscriptionId: backendData.subscription_id,
        platform: platform,
        message: 'Web push notifications successfully enabled!'
      };
    },

    // --------------------------------------------------------------------------
    // 3. Unsubscribe
    // --------------------------------------------------------------------------
    unsubscribe: async function(explicitToken) {
      try {
        var swScope = getServiceWorkerScope();
        var reg = await navigator.serviceWorker.getRegistration(swScope);
        if (!reg) reg = await navigator.serviceWorker.getRegistration();
        if (reg) {
          var sub = await reg.pushManager.getSubscription();
          if (sub) {
            var endpoint = sub.endpoint;
            await sub.unsubscribe();

            var token = getStoredToken(explicitToken);
            var headers = { 'Content-Type': 'application/json' };
            if (token) headers['Authorization'] = 'Bearer ' + token;

            var backendBase = getBackendBaseUrl();
            await fetch(backendBase + '/api/v1/notifications/web-push/unsubscribe', {
              method: 'POST',
              credentials: 'include',
              headers: headers,
              body: JSON.stringify({ endpoint: endpoint })
            });
            clearAuthMetaFromIdb();
          }
        }
        return { success: true, state: 'not_enabled', message: 'Notifications disabled.' };
      } catch (e) {
        console.error('[GoOnWebPush] Unsubscribe error:', e);
        return { success: false, error: e.message };
      }
    },

    // --------------------------------------------------------------------------
    // 4. Send Test Notification
    // --------------------------------------------------------------------------
    sendTest: async function(explicitToken) {
      var token = getStoredToken(explicitToken);
      var headers = { 'Content-Type': 'application/json' };
      if (token) headers['Authorization'] = 'Bearer ' + token;

      var backendBase = getBackendBaseUrl();
      var res = await fetch(backendBase + '/api/v1/notifications/web-push/test', {
        method: 'POST',
        credentials: 'include',
        headers: headers,
        body: JSON.stringify({
          title: 'Go-On — Web Notification Active',
          body: 'Browser push notifications are configured and working properly on your device!',
          route: '/notifications'
        })
      });
      if (!res.ok) {
        throw new Error('Test push failed with HTTP ' + res.status);
      }
      return await res.json();
    },

    // --------------------------------------------------------------------------
    // 5. Foreground System Notification (Web Notifications API + Deduplication)
    // --------------------------------------------------------------------------
    showSystemNotification: async function(opts) {
      opts = opts || {};
      if (!('Notification' in window)) {
        return { shown: false, reason: 'unsupported' };
      }
      // Strictly never show a system notification if permission is denied or not granted
      if (Notification.permission !== 'granted') {
        return { shown: false, reason: Notification.permission || 'default' };
      }
      try {
        if (localStorage.getItem('flutter.pref_browser_notifications_enabled') === 'false') {
          return { shown: false, reason: 'disabled_by_user' };
        }
      } catch (_) {}

      var title = (opts.title || 'Go-On Notification').toString().trim();
      var body = (opts.body || '').toString().trim();
      if (!body) {
        return { shown: false, reason: 'empty_body' };
      }

      var tag = (opts.tag || '').toString().trim();
      var shownKey = 'goon_shown_notif_tags_v1';
      try {
        var rawCache = sessionStorage.getItem(shownKey) || '[]';
        var tagList = JSON.parse(rawCache);
        if (!Array.isArray(tagList)) tagList = [];
        if (tag && tagList.indexOf(tag) !== -1) {
          return { shown: false, reason: 'duplicate_suppressed' };
        }
        if (tag) {
          tagList.push(tag);
          if (tagList.length > 80) tagList = tagList.slice(-80);
          sessionStorage.setItem(shownKey, JSON.stringify(tagList));
        }
      } catch (_) {}

      var route = (opts.route || 'student_attendance').toString().trim();
      var payloadData = opts.data || {};
      var iconUrl = '/icons/Icon-192.png';
      var badgeUrl = '/favicon.png';
      try {
        iconUrl = new URL('icons/Icon-192.png', document.baseURI || window.location.href).href;
        badgeUrl = new URL('favicon.png', document.baseURI || window.location.href).href;
      } catch (_) {}

      try {
        if ('serviceWorker' in navigator) {
          var swScope = getServiceWorkerScope();
          var reg = await navigator.serviceWorker.getRegistration(swScope);
          if (!reg) reg = await navigator.serviceWorker.getRegistration();
          if (reg) {
            if (tag && typeof reg.getNotifications === 'function') {
              var existing = await reg.getNotifications({ tag: tag });
              if (existing && existing.length > 0) {
                return { shown: false, reason: 'already_visible_in_tray' };
              }
            }
            await reg.showNotification(title, {
              body: body,
              icon: iconUrl,
              badge: badgeUrl,
              tag: tag || undefined,
              renotify: false,
              data: {
                route: route,
                timestamp: Date.now(),
                raw: payloadData
              }
            });
            return { shown: true, via: 'service_worker' };
          }
        }
      } catch (_) {}

      try {
        var n = new Notification(title, {
          body: body,
          icon: iconUrl,
          tag: tag || undefined,
          renotify: false
        });
        n.onclick = function() {
          try { window.focus(); } catch (_) {}
          if (typeof _navHandler === 'function') {
            try {
              _navHandler(JSON.stringify({
                type: 'GO_ON_NAVIGATE',
                route: route,
                data: payloadData,
                notificationData: { route: route, raw: payloadData }
              }));
            } catch (_) {}
          }
          try { n.close(); } catch (_) {}
        };
        return { shown: true, via: 'window_notification' };
      } catch (err) {
        return { shown: false, reason: 'error', error: String(err) };
      }
    }
  };

  window.GoOnWebPush = GoOnWebPush;
  _ensureSyncChannel();
  window.addEventListener('storage', function(e) {
    if (e && e.key === _syncStorageKey && e.newValue) {
      try {
        _emitSyncToDart(JSON.parse(e.newValue));
      } catch (_) {}
    }
  });
  // Clean up any legacy token written by older versions to IDB on load.
  try {
    if ('indexedDB' in window) {
      var idbCleanupReq = indexedDB.open('goon_webpush_meta', 1);
      idbCleanupReq.onsuccess = function(e) {
        try {
          var db = e.target.result;
          if (db.objectStoreNames.contains('meta')) {
            var tx = db.transaction('meta', 'readwrite');
            var store = tx.objectStore('meta');
            var getReq = store.get('auth');
            getReq.onsuccess = function() {
              if (getReq.result && getReq.result.token) {
                store.put({ backendUrl: getReq.result.backendUrl || '' }, 'auth');
              }
            };
          }
        } catch (_) {}
      };
    }
  } catch (_) {}

  // Background registration listener for notification clicks
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.addEventListener('message', function(event) {
      if (event.data && event.data.type === 'GO_ON_PUSH_SHOWN') {
        if (event.data.tag) {
          try {
            var shownKey = 'goon_shown_notif_tags_v1';
            var rawCache = sessionStorage.getItem(shownKey) || '[]';
            var tagList = JSON.parse(rawCache);
            if (!Array.isArray(tagList)) tagList = [];
            if (tagList.indexOf(event.data.tag) === -1) {
              tagList.push(event.data.tag);
              if (tagList.length > 80) tagList = tagList.slice(-80);
              sessionStorage.setItem(shownKey, JSON.stringify(tagList));
            }
          } catch (_) {}
        }
        _emitSyncToDart({ type: 'push_received', ts: Date.now() });
      }
      if (event.data && event.data.type === 'GO_ON_NAVIGATE') {
        var route = event.data.route || '/';
        var payloadData = event.data.data || {};
        if (typeof _navHandler === 'function') {
          try {
            _navHandler(JSON.stringify(event.data));
          } catch (e) {
            console.error('[GoOnWebPush] Error executing _navHandler:', e);
          }
        }
        window.dispatchEvent(new CustomEvent('go-on-navigate', { detail: { route: route, data: payloadData } }));
        if (window.location.hash !== undefined && route) {
          var cleanRoute = route.startsWith('/') ? route.substring(1) : route;
          window.location.hash = '#/' + cleanRoute;
        }
      }
    });

    window.addEventListener('DOMContentLoaded', function() {
      try {
        // Retire any legacy Firebase SW so goon-webpush-sw.js owns 100% of Web Push events.
        if (typeof navigator.serviceWorker.getRegistrations === 'function') {
          navigator.serviceWorker.getRegistrations().then(function(regs) {
            regs.forEach(function(reg) {
              var scriptUrl = (reg.active && reg.active.scriptURL) || (reg.installing && reg.installing.scriptURL) || (reg.waiting && reg.waiting.scriptURL) || '';
              if (scriptUrl.indexOf('firebase-messaging-sw.js') !== -1) {
                reg.unregister().catch(function() {});
              }
            });
          }).catch(function() {});
        }
        if (!isIOS() || isStandalone()) {
          var swUrl = getServiceWorkerUrl();
          var swScope = getServiceWorkerScope();
          navigator.serviceWorker.register(swUrl, { scope: swScope })
            .catch(function(e) { console.debug('[GoOnWebPush] SW pre-registration note:', e); });
        }
      } catch (_) {}
    });
  }

})(window);
