// İkimize Ait · service worker
// Its only job is notifications: show the one that arrives, and bring the
// journal to the front, at the right page, when it is tapped. It caches nothing, so
// the page you open is always the current one.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));

self.addEventListener('push', event => {
  let data = {};
  try { data = event.data ? event.data.json() : {}; } catch {}
  event.waitUntil(self.registration.showNotification(data.title || 'İkimize Ait', {
    body: data.body || 'Günlüğünde yeni bir şey var ♡',
    icon: 'icon-192.png',
    badge: 'icon-192.png',
    tag: data.tag || 'ikimize-ait',
    lang: 'tr',
  }));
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
