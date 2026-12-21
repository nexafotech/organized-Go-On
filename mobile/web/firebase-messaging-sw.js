// Clean retirement shim: W3C Web Push (goon-webpush-sw.js) is the single Web Push Service Worker.
self.addEventListener('install', () => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    self.registration.unregister().catch(() => undefined)
  );
});
