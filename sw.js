/* Tapsolutely service worker: fast repeat loads and offline pictures.
   Pages always try the network first, so updates show up right away.
   Pictures and sounds are kept on the phone after the first load. */
const V = 'tap-v1';
const IMG = 'tap-img-v1';

self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    const keep = [V, IMG];
    for (const k of await caches.keys()) if (!keep.includes(k)) await caches.delete(k);
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;                // Supabase, Stripe, fonts: leave alone
  if (url.pathname.endsWith('/version.json') || url.pathname.endsWith('/config.js')) return;

  // Pages: network first, fall back to the saved copy when offline
  if (req.mode === 'navigate' || url.pathname.endsWith('.html') || url.pathname.endsWith('/')) {
    e.respondWith((async () => {
      try {
        const res = await fetch(req, { cache: 'no-store' });
        if (res.ok) { const c = await caches.open(V); c.put(req, res.clone()); }
        return res;
      } catch (err) {
        const hit = await caches.match(req, { ignoreSearch: true });
        return hit || Response.error();
      }
    })());
    return;
  }

  // Pictures: saved after the first load (file names carry a ?v= version)
  if (url.pathname.includes('/img/') || /\.(webp|png|jpg|jpeg|svg)$/.test(url.pathname)) {
    e.respondWith((async () => {
      const c = await caches.open(IMG);
      const hit = await c.match(req);
      if (hit) return hit;
      const res = await fetch(req);
      if (res.ok) c.put(req, res.clone());
      return res;
    })());
    return;
  }

  // Scripts and the rest: use the saved copy right away, refresh it in the background
  e.respondWith((async () => {
    const c = await caches.open(V);
    const hit = await c.match(req);
    const net = fetch(req).then(res => { if (res.ok) c.put(req, res.clone()); return res; }).catch(() => hit);
    return hit || net;
  })());
});
