/* Service worker for Build a Robot Brain: makes the installed app work offline.
   The app shell is cached at install. Python (py/) is cached by the page into its own
   long-lived cache, so a course update never downloads Python again. */
var VERSION = '{{VERSION}}';
var SHELL = 'brb-shell-' + VERSION;
var PRECACHE = {{PRECACHE}};

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(SHELL).then(function (c) { return c.addAll(PRECACHE.map(function (u) { return new Request(u, {cache: 'reload'}); })); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k.indexOf('brb-shell-') === 0 && k !== SHELL; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener('message', function (e) { if (e.data === 'skip') self.skipWaiting(); });

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (req.mode === 'navigate') {
    e.respondWith(caches.match('./index.html', {cacheName: SHELL}).then(function (hit) {
      return hit || fetch(req);
    }).catch(function () { return fetch(req); }));
    return;
  }
  e.respondWith(caches.match(req, {ignoreSearch: true}).then(function (hit) {
    if (hit) return hit;
    return fetch(req).then(function (res) {
      // Keep a copy of other same-origin files (the PDF, the zip) once they have been opened.
      if (res.ok && res.type === 'basic' && /\.(pdf|zip|txt|png|svg|json)$/.test(url.pathname)) {
        var copy = res.clone();
        caches.open('brb-extra').then(function (c) { c.put(req, copy); });
      }
      return res;
    });
  }));
});
