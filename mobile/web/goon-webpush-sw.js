// ==============================================================================
// Go-On Attendance System - Cross-Platform Web Push Service Worker
// Supports Chrome, Edge, Firefox, Android browsers, and iOS 16.4+ (PWA)
// ==============================================================================

const CACHE_NAME = 'goon-webpush-v2';

self.addEventListener('install', (event) => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim());
});

// ------------------------------------------------------------------------------
// Push Event Handler: Receives RFC 8291 / RFC 8292 encrypted Web Push payloads
// ------------------------------------------------------------------------------
self.addEventListener('push', (event) => {
  let payload = {};
  if (event.data) {
    try {
      payload = event.data.json();
    } catch (e) {
      payload = {
        title: 'Go-On Notification',
        body: event.data.text() || 'You have a new update from Go-On.',
      };
    }
  } else {
    payload = {
      title: 'Go-On Attendance',
      body: 'New notification available.',
    };
  }

  const title = (payload.title || 'Go-On Notification').trim();
  const body = (payload.body || '').trim();

  // Content validation: do not display completely blank notifications
  if (!title && !body) {
    return;
  }

  const route = (payload.data && (payload.data.route || payload.data.target_route)) || '/';
  const tag = payload.tag || (payload.data && payload.data.notification_id ? `goon-${payload.data.notification_id}` : `goon-${Date.now()}`);

  // Resolve icon and badge URLs
  let iconUrl = '/icons/Icon-192.png';
  let badgeUrl = '/favicon.png';
  try {
    iconUrl = new URL(payload.icon || 'icons/Icon-192.png', self.location.href).href;
    badgeUrl = new URL(payload.badge || 'favicon.png', self.location.href).href;
  } catch (_) {}

  const options = {
    body: body,
    icon: iconUrl,
    badge: badgeUrl,
    tag: tag,
    renotify: false,
    vibrate: [200, 100, 200],
    requireInteraction: payload.requireInteraction === true,
    data: {
      route: route,
      timestamp: payload.timestamp || Date.now(),
      raw: payload.data || {},
    },
    actions: [
      { action: 'open', title: 'Open Go-On' },
      { action: 'dismiss', title: 'Dismiss' }
    ]
  };

  event.waitUntil(
    self.registration.getNotifications({ tag: tag }).then((existing) => {
      if (existing && existing.length > 0) {
        return Promise.resolve();
      }
      return self.registration.showNotification(title, options).then(() => {
        return self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clients) => {
          for (const client of clients) {
            try {
              client.postMessage({ type: 'GO_ON_PUSH_SHOWN', tag: tag });
            } catch (_) {}
          }
        });
      });
    }).catch(() => self.registration.showNotification(title, options))
  );
});

const ALLOWED_DEEP_LINK_ROUTES = new Set([
  'student_attendance',
  'student_timetable',
  'faculty_attendance',
  'faculty_timetable',
  'reports',
  'notifications',
  'announcements',
  'support_tickets',
  'dashboard',
  'profile',
]);

function sanitizeRoute(rawRoute) {
  const clean = String(rawRoute || '').replace(/^\/+/, '').trim();
  return ALLOWED_DEEP_LINK_ROUTES.has(clean) ? clean : 'notifications';
}

// ------------------------------------------------------------------------------
// Notification Click Handler: Deep linking, window focus, and in-app navigation
// ------------------------------------------------------------------------------
self.addEventListener('notificationclick', (event) => {
  event.notification.close();

  if (event.action === 'dismiss') {
    return;
  }

  const notifData = event.notification.data || {};
  const targetRoute = sanitizeRoute(notifData.route || 'student_attendance');
  const rawPayload = notifData.raw || {};

  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((windowClients) => {
      // 1. If an existing window is open, focus it and post a navigation message
      for (let client of windowClients) {
        if ('focus' in client) {
          client.postMessage({
            type: 'GO_ON_NAVIGATE',
            route: targetRoute,
            data: rawPayload,
            notificationData: notifData,
          });
          return client.focus();
        }
      }

      // 2. If no window is currently open, launch a new window with validated route parameters
      if (self.clients.openWindow) {
        const appBase = self.location.pathname.indexOf('/app') !== -1 ? '/app/' : '/';
        const url = new URL(appBase, self.location.origin);
        url.searchParams.set('route', targetRoute);
        if (rawPayload.notification_id || rawPayload.id) {
          url.searchParams.set('notification_id', String(rawPayload.notification_id || rawPayload.id));
        }
        if (rawPayload.date) {
          url.searchParams.set('date', String(rawPayload.date));
        }
        url.hash = '#/' + targetRoute;
        return self.clients.openWindow(url.href);
      }
    })
  );
});

function readAuthMetaFromIdb() {
  return new Promise((resolve) => {
    try {
      const req = indexedDB.open('goon_webpush_meta', 1);
      req.onupgradeneeded = (e) => {
        const db = e.target.result;
        if (!db.objectStoreNames.contains('meta')) db.createObjectStore('meta');
      };
      req.onsuccess = (e) => {
        try {
          const db = e.target.result;
          if (!db.objectStoreNames.contains('meta')) { resolve(null); return; }
          const tx = db.transaction('meta', 'readonly');
          const getReq = tx.objectStore('meta').get('auth');
          getReq.onsuccess = () => resolve(getReq.result || null);
          getReq.onerror = () => resolve(null);
        } catch (_) { resolve(null); }
      };
      req.onerror = () => resolve(null);
    } catch (_) { resolve(null); }
  });
}

function swArrayBufferToBase64(buffer) {
  if (!buffer) return '';
  const bytes = new Uint8Array(buffer);
  let binary = '';
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary);
}

// ------------------------------------------------------------------------------
// Subscription Change Handler: Re-sync updated subscription via HttpOnly cookie auth
// ------------------------------------------------------------------------------
self.addEventListener('pushsubscriptionchange', (event) => {
  event.waitUntil(
    Promise.all([
      self.registration.pushManager.subscribe(event.oldSubscription ? event.oldSubscription.options : { userVisibleOnly: true }),
      readAuthMetaFromIdb(),
    ])
      .then(([newSubscription, authMeta]) => {
        let backendUrl = (authMeta && authMeta.backendUrl) || self.location.origin;
        if (
          self.location.origin.includes('.development.catalystserverless.in') ||
          self.location.origin.includes('.development.catalystappsail.in')
        ) {
          backendUrl = 'https://go-on-backend-50047625121.development.catalystappsail.in';
        } else if (
          self.location.origin.includes('catalystserverless.in') ||
          self.location.origin.includes('catalystappsail.in') ||
          self.location.origin.includes('nexafotech.com')
        ) {
          backendUrl = 'https://goonapi.catalystappsail.in';
        }
        return fetch(backendUrl + '/api/v1/notifications/web-push/subscribe', {
          method: 'POST',
          credentials: 'include',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            endpoint: newSubscription.endpoint,
            keys: {
              p256dh: newSubscription.getKey ? swArrayBufferToBase64(newSubscription.getKey('p256dh')) : '',
              auth: newSubscription.getKey ? swArrayBufferToBase64(newSubscription.getKey('auth')) : '',
            },
            platform: 'web',
          }),
        });
      })
      .catch((err) => {
        console.error('[WebPush SW] pushsubscriptionchange failed:', err);
      })
  );
});
