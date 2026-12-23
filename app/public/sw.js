// Verkko ensin, muisti varalla: sovellus aukeaa ilman yhteyttäkin, mutta päivitykset näkyvät heti.
// Nosta CACHE-nimen numeroa, kun app/public-kansio muuttuu, ja lisää uudet tiedostot listaan SHELL.
const CACHE = "antell-v5";
const SHELL = ["./", "style.css", "app.js", "users.js", "antell-lounas-card.js", "manifest.webmanifest", "icon-192.png", "made-by-pilcq.svg", "made-by-pilcq-dark.svg", "buy-me-a-coffee.png", "kulppa-labs.svg", "data/restaurants.json"];
const TIMEOUT = 8000;

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE)
      .then((c) => c.addAll(SHELL.map((url) => new Request(url, { cache: "reload" }))))
      .then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("antell-") && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  e.respondWith(networkFirst(e.request));
});

async function networkFirst(request) {
  const cache = await caches.open(CACHE);
  try {
    // Selaimen oma välimuisti ohitetaan, jotta uusi sivu ei saa rinnalleen vanhaa tyyliä tai koodia.
    const resp = await fetch(request, { cache: "no-cache", signal: AbortSignal.timeout(TIMEOUT) });
    if (resp.ok) await cache.put(request, resp.clone());
    if (resp.status < 500) return resp;
    return (await fromCache(cache, request)) || resp;
  } catch (err) {
    const cached = await fromCache(cache, request);
    if (cached) return cached;
    throw err;
  }
}

async function fromCache(cache, request) {
  const cached = await cache.match(request, { ignoreSearch: request.mode === "navigate" });
  if (!cached) return undefined;
  const headers = new Headers(cached.headers);
  headers.set("X-From-Cache", "1");
  return new Response(cached.body, { status: cached.status, headers });
}
