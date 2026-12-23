// Alice service worker — offline pack 2026-12-18.
// Network-first for pages and API so the face is never stale when the
// bridge is reachable; cache-first for the local offline assets.
var CACHE = 'alice-offline-v2';
var ASSETS = [
  'assets/alice-mobile.css',
  'images/alice-pwa-icon.svg',
  'manifest.webmanifest'
];
self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(ASSETS); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener('fetch', function (e) {
  var url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.pathname.indexOf('/api/') !== -1) return;
  // Network-first for everything (pages and assets) so a wiring fix is
  // never masked by a stale cache; cache is the offline fallback only.
  e.respondWith(fetch(e.request).then(function (res) {
    if (res && res.ok) {
      var copy = res.clone();
      caches.open(CACHE).then(function (c) { c.put(e.request, copy); });
    }
    return res;
  }).catch(function () { return caches.match(e.request); }));
});
