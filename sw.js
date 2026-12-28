/* Deja el juego listo para abrir sin conexión. Al cambiar archivos, subí el número de VERSION. */
const VERSION = 'cachetes-10';
const THREE_JS = 'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js';
const BASE = ['./', 'manifest.json', 'iconos/icono-192.png', 'iconos/icono-512.png', 'modelos/bosque.js', 'modelos/texturas.js', THREE_JS];
const VOCES = "i1 i2 i3 i4 i5 i6 a1 a2 a3 a4 a5 a6 b1 b2 b3 b4 b5 b6 b7 c1 c2 c3 c4 c5 d1 d2 d3 d4 d5 e1 e2 e3 e4 e5 f1 f2 f3 f4 f5 g1 g2 g3 g4 g5 g6 g7 g8 h0 h1 h2 h3 v1 v2 v3 v4 v5 v6 v7 v8 v9".split(' ').map(i => `audio/${i}.mp3`);

self.addEventListener('install', e => e.waitUntil((async () => {
  const c = await caches.open(VERSION);
  await c.addAll(BASE);
  // una voz que falle no impide instalar: el juego sigue con subtítulos
  await Promise.allSettled(VOCES.map(v => c.add(v)));
  await self.skipWaiting();
})()));

self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k.startsWith('cachetes-') && k !== VERSION) await caches.delete(k);
  await self.clients.claim();
})()));

self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || !u.protocol.startsWith('http')) return;
  const nuestro = u.origin === location.origin, fuente = /^fonts\.(googleapis|gstatic)\.com$/.test(u.hostname);
  if (!nuestro && !fuente && r.url !== THREE_JS) return;
  e.respondWith((async () => {
    const c = await caches.open(VERSION);
    if (r.mode === 'navigate') { // la página: primero la red, así llegan las novedades
      try { const n = await fetch(r); if (n.ok) c.put('./', n.clone()); return n; }
      catch { return (await c.match('./')) || Response.error(); }
    }
    const listo = await c.match(r.url, { ignoreVary: true });
    if (listo) return listo;
    const n = await fetch(r);
    if (n.status === 200 || n.type === 'opaque') c.put(r.url, n.clone());
    return n;
  })());
});
