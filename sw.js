// İkimize Ait · service worker
// Two jobs. Notifications: show the one that arrives, and bring the journal to the
// front, at the right page, when it is tapped. And the page itself: it is always
// fetched fresh when there is a connection (so updates arrive at once) and the last
// copy is kept on the phone, so the journal still opens without internet.
const CACHE = 'ikimize-ait-sayfa-1';
const SHELL = ['./', 'index.html', 'gsap.min.js', 'manifest.webmanifest', 'icon-180.png', 'icon-192.png'];

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await Promise.allSettled(SHELL.map(path => cache.add(new Request(path, { cache: 'reload' }))));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) if (name.startsWith('ikimize-ait-sayfa-') && name !== CACHE) await caches.delete(name);
    await self.clients.claim();
  })());
});

// Network first; the kept copy only when the network fails or takes too long.
self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  const scope = new URL(self.registration.scope);
  if (url.origin !== scope.origin || !url.pathname.startsWith(scope.pathname)) return;
  const page = request.mode === 'navigate';
  const name = url.pathname.slice(scope.pathname.length);
  if (!page && !SHELL.includes(name)) return;
  const key = page ? scope.href : url.origin + url.pathname;
  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const network = fetch(request).then(response => {
      if (response.ok && response.type === 'basic') cache.put(key, response.clone());
      return response;
    });
    event.waitUntil(network.catch(() => {}));
    const kept = await cache.match(key, { ignoreSearch: true });
    if (!kept) return network;
    return Promise.race([
      network.catch(() => kept),
      new Promise(resolve => setTimeout(() => resolve(kept), 4000)),
    ]);
  })());
});

// The number on the app icon: the page writes the exact count when it is open;
// while it is closed (or in the background), every notification adds one.
async function bumpBadge() {
  // the journal is open on screen: it fetches the news itself and counts only what is unseen
  const windows = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
  const open = windows.filter(client => client.visibilityState === 'visible');
  if (open.length) { for (const client of open) client.postMessage({ fresh: true }); return; }
  if (!('setAppBadge' in self.navigator)) return;
  try {
    const store = await caches.open('ikimize-ait-rozet');
    const kept = await store.match('rozet');
    const count = (parseInt(kept ? await kept.text() : '0', 10) || 0) + 1;
    await store.put('rozet', new Response(String(count)));
    await self.navigator.setAppBadge(count);
  } catch {}
}

self.addEventListener('push', event => {
  let data = {};
  try { data = event.data ? event.data.json() : {}; } catch {}
  event.waitUntil(Promise.all([
    self.registration.showNotification(data.title || 'İkimize Ait', {
      body: data.body || 'Günlüğünde yeni bir şey var ♡',
      icon: 'icon-192.png',
      badge: 'icon-192.png',
      tag: data.tag || 'ikimize-ait',
      // a new one of the same kind still rings and buzzes instead of replacing the old one silently
      renotify: true,
      silent: false,
      vibrate: [120, 60, 120],
      lang: 'tr',
    }),
    bumpBadge(),
  ]));
});

self.addEventListener('notificationclick', event => {
  event.notification.close();
  event.waitUntil((async () => {
    // the notification's tag says what it is about; the page opens at that place
    const about = /^[A-Za-z]{1,20}$/.test(event.notification.tag || '') && event.notification.tag !== 'ikimize' ? event.notification.tag : '';
    const windows = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    for (const client of windows) {
      if (client.url.startsWith(self.registration.scope) && 'focus' in client) {
        if (about) client.postMessage({ go: about });
        return client.focus();
      }
    }
    return self.clients.openWindow(self.registration.scope + (about ? '#bildirim=' + about : ''));
  })());
});
