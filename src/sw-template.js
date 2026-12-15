// Service worker du mode hors ligne (généré dans dist/sw.js par vite.config.js).
// - pages : réseau d'abord, copie locale si la connexion manque ;
// - fichiers (images, maquettes, scripts) : copie locale d'abord, gardée à chaque visite ;
// - message « tout-telecharger » : enregistre tout le site (bouton « Préparer le mode hors ligne »).
const VERSION = '__VERSION__';
const FILES = __FILES__;
const CACHE = `tdu-${VERSION}`;
const SHELL = ['./', 'index.html', 'residence.html'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k.startsWith('tdu-') && k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).then((r) => {
      const copy = r.clone(); caches.open(CACHE).then((c) => c.put(new URL(req.url).pathname, copy));
      return r;
    }).catch(() => caches.match(new URL(req.url).pathname, { ignoreSearch: true, ignoreVary: true }).then((r) => r || caches.match('index.html'))));
    return;
  }
  e.respondWith(caches.match(req, { ignoreSearch: true, ignoreVary: true }).then((hit) => hit || fetch(req).then((r) => {
    if (r.ok && r.type === 'basic') { const copy = r.clone(); caches.open(CACHE).then((c) => c.put(req, copy)); }
    return r;
  })));
});

self.addEventListener('message', async (e) => {
  if (e.data !== 'tout-telecharger') return;
  const client = e.source;
  const cache = await caches.open(CACHE);
  let done = 0, failed = 0;
  const queue = [...FILES];
  const worker = async () => {
    while (queue.length) {
      const f = queue.shift();
      try {
        if (!(await cache.match(f))) {
          const r = await fetch(f, { cache: 'reload' });
          if (r.ok) await cache.put(f, r); else failed++;
        }
      } catch { failed++; }
      done++;
      if (done % 5 === 0 || done === FILES.length) client.postMessage({ type: 'progression', done, total: FILES.length, failed });
    }
  };
  await Promise.all([worker(), worker(), worker(), worker()]);
  client.postMessage({ type: 'termine', total: FILES.length, failed });
});
