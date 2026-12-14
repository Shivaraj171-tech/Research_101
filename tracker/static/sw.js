// Network-first service worker: keeps the page shell usable if the server is briefly unreachable.
// Data (/api/) is never cached. Service workers only run on https:// or localhost.
const CACHE = "lumen-v50";
const SHELL = ["/", "/style.css", "/app.js", "/sketch.js", "/deck.js", "/citemap.js", "/writing.js", "/planner.js", "/video.js", "/md.js", "/icon.svg", "/manifest.webmanifest", "/reader.html", "/reader.js", "/reader.css"];
self.addEventListener("install", (e) => e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL))));
self.addEventListener("activate", (e) => e.waitUntil(
  caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))));
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || /^\/(api|pdf|repo)\//.test(url.pathname)) return;
  e.respondWith(fetch(e.request).then((r) => {
    const copy = r.clone();
    caches.open(CACHE).then((c) => c.put(e.request, copy));
    return r;
  }).catch(() => caches.match(e.request)));
});
