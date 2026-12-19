// Yo'qlama AI — oflayn kesh
const APP = "yoqlama-app-v10", LIBS = "yoqlama-libs-v1";
const SHELL = ["./", "index.html", "manifest.webmanifest", "icon-192.png", "icon-512.png"];
self.addEventListener("install", e => { e.waitUntil(caches.open(APP).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== APP && k !== LIBS).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.hostname === "api.telegram.org") return;                       // Telegram — har doim tarmoqdan
  if (url.origin === location.origin){                                   // ilovaning o'zi — avval tarmoq, bo'lmasa kesh
    e.respondWith(fetch(req).then(r => { const c = r.clone(); caches.open(APP).then(k => k.put(req, c)); return r; })
      .catch(() => caches.match(req).then(r => r || caches.match("index.html"))));
    return;
  }
  if (/cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com|storage\.googleapis\.com|tfhub\.dev|kaggle/.test(url.hostname)){ // modellar — kesh
    e.respondWith(caches.open(LIBS).then(k => k.match(req).then(hit => hit || fetch(req).then(r => { if (r.ok || r.type === "opaque") k.put(req, r.clone()); return r; }))));
  }
});
