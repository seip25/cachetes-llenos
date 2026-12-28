/* Deja el juego listo para abrir sin conexión. Al cambiar archivos, subí el número de VERSION. */
const VERSION = 'cachetes-12';
const THREE_JS = 'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js';
const BASE = ['./', 'manifest.json', 'iconos/icono-192.png', 'iconos/icono-512.png', 'modelos/bosque.js', 'modelos/texturas.js', THREE_JS];
const VOCES = "i1 i2 i3 i4 i5 i6 a1 a2 a3 a4 a5 a6 b1 b2 b3 b4 b5 b6 b7 c1 c2 c3 c4 c5 d1 d2 d3 d4 d5 e1 e2 e3 e4 e5 f1 f2 f3 f4 f5 g1 g2 g3 g4 g5 g6 g7 g8 h0 h1 h2 h3 v1 v2 v3 v4 v5 v6 v7 v8 v9 hola cap2 cap3 cap4 cap5 bellota1 bellota2 bellota3 nuez1 nuez2 enterrada1 baya1 baya2 llenos1 llenos2 llenos3 guarda1 guarda2 guarda3 gato1 gato2 gato3 gato4 zorro1 zorro2 zorro3 halcon1 halcon2 halcon3 halcon4 esconde1 esconde2 esconde3 esconde4 olfato1 olfato2 tierra1 pista1 pista2 pista3 pipo1 pipo2 pipo3 dorada1 nieva1 esquiva1 esquiva2 esquiva3 salto1 salto2 salto3 fin1 s0a s0b s0c s0d s0e s0f s1a s1b s1c s1d s2a s2b s2c s2d s2e s3a s3b s3c s3d s4a s4b s4c s4d s4e s4f s4g s4h s4i s4j s4k s4l s4m s4n s4o s4p s4q s4r s4s s4t s5a s5b lila/hola lila/cap4 lila/gato1 lila/halcon4 lila/esconde3 lila/esquiva3 lila/salto2 lila/s0a lila/fin1".split(' ').map(i => `audio/${i}.mp3`);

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
